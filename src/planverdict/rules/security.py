"""Security rules (PV-SEC-001 through PV-SEC-010)."""

from __future__ import annotations

from typing import Any

from planverdict.iam_utils import (
    iter_statements,
    parse_policy_document,
    statement_allows_all_principals,
    statement_has_condition,
)
from planverdict.models import ChangeKind, EvidenceItem, Finding, ResourceChange, Severity
from planverdict.rules import RuleContext, RuleSpec, rule

SENSITIVE_PORTS: dict[int, str] = {
    22: "SSH",
    3389: "RDP",
    3306: "MySQL",
    5432: "PostgreSQL",
    1433: "MSSQL",
    6379: "Redis",
    27017: "MongoDB",
    9200: "Elasticsearch",
}

OPEN_CIDRS: frozenset[str] = frozenset({"0.0.0.0/0", "::/0"})


def _extract_ingress_rules(change: ResourceChange) -> list[dict[str, Any]]:
    state = change.active_state()
    if change.type == "aws_security_group":
        raw = state.get("ingress")
        return [r for r in raw if isinstance(r, dict)] if isinstance(raw, list) else []
    if change.type == "aws_security_group_rule":
        if str(state.get("type") or "").lower() != "ingress":
            return []
        return [state]
    if change.type == "aws_vpc_security_group_ingress_rule":
        cidr4 = state.get("cidr_ipv4")
        cidr6 = state.get("cidr_ipv6")
        return [
            {
                "from_port": state.get("from_port"),
                "to_port": state.get("to_port"),
                "protocol": state.get("ip_protocol"),
                "cidr_blocks": [cidr4] if isinstance(cidr4, str) else [],
                "ipv6_cidr_blocks": [cidr6] if isinstance(cidr6, str) else [],
            }
        ]
    return []


def _open_cidrs_in_rule(r: dict[str, Any]) -> list[str]:
    cidrs: list[str] = []
    for key in ("cidr_blocks", "ipv6_cidr_blocks"):
        vals = r.get(key)
        if isinstance(vals, list):
            for c in vals:
                if isinstance(c, str) and c in OPEN_CIDRS:
                    cidrs.append(c)
    return cidrs


def _is_all_ports_proto(r: dict[str, Any]) -> bool:
    proto = str(r.get("protocol") or r.get("ip_protocol") or "").lower()
    if proto in {"-1", "all"}:
        return True
    fp = r.get("from_port")
    tp = r.get("to_port")
    return fp == 0 and tp in (0, 65535)


@rule(
    id="PV-SEC-001",
    category="security",
    title="Security group exposes a sensitive port to the internet",
    severity=Severity.CRITICAL,
    resource_types=[
        "aws_security_group",
        "aws_security_group_rule",
        "aws_vpc_security_group_ingress_rule",
    ],
    rationale="Admin and database ports reachable from 0.0.0.0/0 or ::/0 are continuously scanned and attacked within minutes of exposure.",
    remediation="Restrict CIDR blocks to known corporate/VPN ranges, or replace direct SSH/RDP with AWS Systems Manager Session Manager.",
    false_positive_notes="Public bastion hosts protected by strict host auth or NACL rules may intentionally expose port 22; suppress with an expiring reason.",
    references=["https://docs.aws.amazon.com/vpc/latest/userguide/security-group-rules.html"],
)
def open_sensitive_ingress(
    change: ResourceChange, ctx: RuleContext, spec: RuleSpec
) -> list[Finding]:
    if change.kind == ChangeKind.DELETE:
        return []
    findings: list[Finding] = []
    pre_existing = change.kind == ChangeKind.UPDATE and not change.attr_changed("ingress") and not change.attr_changed("cidr_blocks") and not change.attr_changed("cidr_ipv4")
    for r in _extract_ingress_rules(change):
        open_cidrs = _open_cidrs_in_rule(r)
        if not open_cidrs:
            continue
        if _is_all_ports_proto(r):
            # Handled by PV-SEC-002 to avoid duplicate spam
            continue
        fp = r.get("from_port")
        tp = r.get("to_port")
        if not isinstance(fp, int) or not isinstance(tp, int):
            continue
        exposed = [
            f"{port} ({label})"
            for port, label in SENSITIVE_PORTS.items()
            if fp <= port <= tp
        ]
        if exposed:
            findings.append(
                ctx.make_finding(
                    spec,
                    change.address,
                    f"Allows {', '.join(open_cidrs)} ingress on {', '.join(exposed)}.",
                    evidence=[
                        EvidenceItem(
                            path="ingress",
                            before=change.safe_before("ingress") if change.type == "aws_security_group" else change.safe_before("cidr_blocks"),
                            after=f"ports {fp}-{tp} from {', '.join(open_cidrs)}",
                        )
                    ],
                    fix_snippet='cidr_blocks = ["10.0.0.0/16"] # Replace with trusted VPN/office CIDR',
                    pre_existing=pre_existing,
                )
            )
    return findings


@rule(
    id="PV-SEC-002",
    category="security",
    title="Security group allows all protocols or ports from the internet",
    severity=Severity.HIGH,
    resource_types=[
        "aws_security_group",
        "aws_security_group_rule",
        "aws_vpc_security_group_ingress_rule",
    ],
    rationale="Wildcard ingress rules (protocol -1 or ports 0-65535) expose every listening service on attached workloads to the public internet.",
    remediation="Explicitly allow only required TCP/UDP ports and narrow source CIDRs to least-privilege ranges.",
    false_positive_notes="Rarely needed except on specialized network appliances behind strict upstream filtering.",
    references=["https://docs.aws.amazon.com/vpc/latest/userguide/vpc-security-groups.html"],
)
def open_all_ingress(
    change: ResourceChange, ctx: RuleContext, spec: RuleSpec
) -> list[Finding]:
    if change.kind == ChangeKind.DELETE:
        return []
    findings: list[Finding] = []
    for r in _extract_ingress_rules(change):
        open_cidrs = _open_cidrs_in_rule(r)
        if open_cidrs and _is_all_ports_proto(r):
            proto = r.get("protocol") or r.get("ip_protocol") or "-1"
            findings.append(
                ctx.make_finding(
                    spec,
                    change.address,
                    f"Allows all traffic (protocol={proto}) from {', '.join(open_cidrs)}.",
                    evidence=[
                        EvidenceItem(
                            path="ingress.protocol",
                            before=None,
                            after=f"protocol={proto}, cidrs={open_cidrs}",
                        )
                    ],
                    fix_snippet='from_port   = 443\nto_port     = 443\nprotocol    = "tcp"\ncidr_blocks = ["0.0.0.0/0"]',
                    pre_existing=change.kind == ChangeKind.UPDATE and not change.attr_changed("ingress"),
                )
            )
    return findings


@rule(
    id="PV-SEC-003",
    category="security",
    title="S3 public access block disabled or public ACL configured",
    severity=Severity.HIGH,
    resource_types=["aws_s3_bucket_public_access_block", "aws_s3_bucket_acl"],
    rationale="Disabling S3 Block Public Access or applying a public-read/public-read-write ACL can expose private objects to anyone on the internet.",
    remediation="Keep all four public access block flags set to true and use private ACLs (or disable ACLs with BucketOwnerEnforced).",
    false_positive_notes="Intentionally public static asset buckets should still prefer CloudFront with OAC; suppress if direct public S3 hosting is required.",
    references=["https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-control-block-public-access.html"],
)
def s3_public_access(
    change: ResourceChange, ctx: RuleContext, spec: RuleSpec
) -> list[Finding]:
    if change.kind == ChangeKind.DELETE:
        return []
    state = change.active_state()
    if change.type == "aws_s3_bucket_public_access_block":
        flags = (
            "block_public_acls",
            "block_public_policy",
            "ignore_public_acls",
            "restrict_public_buckets",
        )
        disabled = [f for f in flags if state.get(f) is False]
        if disabled:
            pre = change.kind == ChangeKind.UPDATE and not any(change.attr_changed(f) for f in disabled)
            return [
                ctx.make_finding(
                    spec,
                    change.address,
                    f"Public access block disabled for: {', '.join(disabled)}.",
                    evidence=[change.evidence(f) for f in disabled],
                    fix_snippet=(
                        "block_public_acls       = true\n"
                        "block_public_policy     = true\n"
                        "ignore_public_acls      = true\n"
                        "restrict_public_buckets = true"
                    ),
                    pre_existing=pre,
                )
            ]
    elif change.type == "aws_s3_bucket_acl":
        acl = str(state.get("acl") or "").lower()
        if acl in {"public-read", "public-read-write", "authenticated-read"}:
            return [
                ctx.make_finding(
                    spec,
                    change.address,
                    f"Bucket ACL is set to '{acl}', exposing bucket contents beyond the account.",
                    evidence=[change.evidence("acl")],
                    fix_snippet='acl = "private"',
                    pre_existing=change.kind == ChangeKind.UPDATE and not change.attr_changed("acl"),
                )
            ]
    return []


@rule(
    id="PV-SEC-004",
    category="security",
    title="S3 bucket policy allows anonymous public principal",
    severity=Severity.HIGH,
    resource_types=["aws_s3_bucket_policy"],
    rationale="An Allow statement with Principal '*' and no restricting Condition grants public access to anyone who discovers the bucket name.",
    remediation="Scope Principal to specific AWS accounts/roles, or add a Condition such as aws:SourceVpce, aws:SourceIp, or CloudFront OAC.",
    false_positive_notes="Deny statements using Principal '*' (e.g., enforcing HTTPS) are safe and ignored by this rule.",
    references=["https://docs.aws.amazon.com/AmazonS3/latest/userguide/example-bucket-policies.html"],
)
def s3_bucket_policy_public(
    change: ResourceChange, ctx: RuleContext, spec: RuleSpec
) -> list[Finding]:
    if change.kind == ChangeKind.DELETE:
        return []
    doc = parse_policy_document(change.active_state().get("policy"))
    if not doc:
        return []
    for stmt in iter_statements(doc):
        if str(stmt.get("Effect") or "").lower() != "allow":
            continue
        if statement_allows_all_principals(stmt) and not statement_has_condition(stmt):
            return [
                ctx.make_finding(
                    spec,
                    change.address,
                    "Bucket policy contains an unconditional Allow statement with Principal '*'.",
                    evidence=[
                        EvidenceItem(
                            path="policy.Statement",
                            before=None,
                            after={"Effect": "Allow", "Principal": stmt.get("Principal"), "Action": stmt.get("Action")},
                        )
                    ],
                    fix_snippet='"Principal": { "AWS": "arn:aws:iam::123456789012:root" }',
                    pre_existing=change.kind == ChangeKind.UPDATE and not change.attr_changed("policy"),
                )
            ]
    return []


@rule(
    id="PV-SEC-005",
    category="security",
    title="RDS instance is publicly accessible",
    severity=Severity.HIGH,
    resource_types=["aws_db_instance"],
    rationale="Setting publicly_accessible = true assigns a public IP and DNS name to the database, increasing exposure to brute-force and exploit attempts.",
    remediation="Set publicly_accessible = false and place databases in private subnets accessed via application servers or a bastion/VPN.",
    references=["https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_VPC.WorkingWithRDSInstanceinaVPC.html"],
)
def rds_publicly_accessible(
    change: ResourceChange, ctx: RuleContext, spec: RuleSpec
) -> list[Finding]:
    if change.kind == ChangeKind.DELETE:
        return []
    if change.active_state().get("publicly_accessible") is True:
        return [
            ctx.make_finding(
                spec,
                change.address,
                "RDS instance has publicly_accessible set to true.",
                evidence=[change.evidence("publicly_accessible")],
                fix_snippet="publicly_accessible = false",
                pre_existing=change.kind == ChangeKind.UPDATE and not change.attr_changed("publicly_accessible"),
            )
        ]
    return []


@rule(
    id="PV-SEC-006",
    category="security",
    title="Storage encryption at rest is disabled",
    severity=Severity.MEDIUM,
    resource_types=["aws_db_instance", "aws_ebs_volume", "aws_efs_file_system"],
    rationale="Unencrypted disks, databases, and file systems risk data exposure if underlying storage or snapshots are misrouted or shared.",
    remediation="Enable encryption at rest (storage_encrypted = true for RDS, encrypted = true for EBS/EFS). Note: enabling encryption on existing RDS/EBS forces replacement.",
    references=["https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Overview.Encryption.html"],
)
def storage_encryption_off(
    change: ResourceChange, ctx: RuleContext, spec: RuleSpec
) -> list[Finding]:
    if change.kind == ChangeKind.DELETE:
        return []
    state = change.active_state()
    attr = "storage_encrypted" if change.type == "aws_db_instance" else "encrypted"
    if state.get(attr) is False:
        return [
            ctx.make_finding(
                spec,
                change.address,
                f"Attribute '{attr}' is explicitly false on {change.type}.",
                evidence=[change.evidence(attr)],
                fix_snippet=f"{attr} = true",
                pre_existing=change.kind == ChangeKind.UPDATE and not change.attr_changed(attr),
            )
        ]
    return []


@rule(
    id="PV-SEC-007",
    category="security",
    title="EC2 instance or launch template does not require IMDSv2",
    severity=Severity.MEDIUM,
    resource_types=["aws_instance", "aws_launch_template"],
    rationale="IMDSv1 is vulnerable to SSRF attacks that can steal temporary IAM role credentials from the instance metadata endpoint.",
    remediation="Set metadata_options.http_tokens = 'required' to enforce session-oriented IMDSv2.",
    false_positive_notes="Legacy software that does not support IMDSv2 headers may temporarily need 'optional'.",
    references=["https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/configuring-instance-metadata-service.html"],
)
def imdsv2_not_required(
    change: ResourceChange, ctx: RuleContext, spec: RuleSpec
) -> list[Finding]:
    if change.kind == ChangeKind.DELETE:
        return []
    state = change.active_state()
    meta = state.get("metadata_options")
    http_tokens: str | None = None
    if isinstance(meta, list) and meta and isinstance(meta[0], dict):
        raw_tokens = meta[0].get("http_tokens")
        http_tokens = str(raw_tokens) if raw_tokens is not None else None
    elif isinstance(meta, dict):
        raw_tokens = meta.get("http_tokens")
        http_tokens = str(raw_tokens) if raw_tokens is not None else None

    if http_tokens != "required":
        # Only report when metadata_options is missing/optional explicitly or created without required
        return [
            ctx.make_finding(
                spec,
                change.address,
                f"metadata_options.http_tokens is '{http_tokens or 'unset (defaults to optional on older AMIs)'}' instead of 'required'.",
                evidence=[
                    EvidenceItem(
                        path="metadata_options.http_tokens",
                        before=None,
                        after=http_tokens or "unset",
                    )
                ],
                fix_snippet='metadata_options {\n  http_endpoint = "enabled"\n  http_tokens   = "required"\n}',
                pre_existing=change.kind == ChangeKind.UPDATE and not change.attr_changed("metadata_options"),
            )
        ]
    return []


@rule(
    id="PV-SEC-008",
    category="security",
    title="EKS cluster public endpoint is open to 0.0.0.0/0",
    severity=Severity.MEDIUM,
    resource_types=["aws_eks_cluster"],
    rationale="Leaving the Kubernetes API server reachable from the entire internet broadens the attack surface against control-plane authentication.",
    remediation="Restrict public_access_cidrs to known CI/VPN ranges, or disable endpoint_public_access and reach the API via private endpoint/VPN.",
    references=["https://docs.aws.amazon.com/eks/latest/userguide/cluster-endpoint.html"],
)
def eks_public_endpoint_open(
    change: ResourceChange, ctx: RuleContext, spec: RuleSpec
) -> list[Finding]:
    if change.kind == ChangeKind.DELETE:
        return []
    state = change.active_state()
    vpc_cfg = state.get("vpc_config")
    cfg = vpc_cfg[0] if isinstance(vpc_cfg, list) and vpc_cfg and isinstance(vpc_cfg[0], dict) else (vpc_cfg if isinstance(vpc_cfg, dict) else {})
    if cfg.get("endpoint_public_access") is True:
        cidrs = cfg.get("public_access_cidrs")
        if cidrs is None or (isinstance(cidrs, list) and ("0.0.0.0/0" in cidrs or len(cidrs) == 0)):
            return [
                ctx.make_finding(
                    spec,
                    change.address,
                    "EKS API server public endpoint is enabled with unrestricted public_access_cidrs (0.0.0.0/0).",
                    evidence=[
                        EvidenceItem(
                            path="vpc_config.public_access_cidrs",
                            before=None,
                            after=cidrs if cidrs else ["0.0.0.0/0 (default)"],
                        )
                    ],
                    fix_snippet='vpc_config {\n  endpoint_public_access = true\n  public_access_cidrs    = ["203.0.113.0/24"]\n}',
                    pre_existing=change.kind == ChangeKind.UPDATE and not change.attr_changed("vpc_config"),
                )
            ]
    return []


@rule(
    id="PV-SEC-009",
    category="security",
    title="Lambda function URL has no authentication",
    severity=Severity.HIGH,
    resource_types=["aws_lambda_function_url"],
    rationale="Setting authorization_type = 'NONE' exposes the Lambda invocation endpoint publicly to unauthenticated requests and potential cost spikes.",
    remediation="Use authorization_type = 'AWS_IAM', or front the function with API Gateway / CloudFront with WAF and authentication.",
    false_positive_notes="Webhook receivers that verify cryptographic signatures inside application code may intentionally use NONE.",
    references=["https://docs.aws.amazon.com/lambda/latest/dg/urls-auth.html"],
)
def lambda_url_unauthenticated(
    change: ResourceChange, ctx: RuleContext, spec: RuleSpec
) -> list[Finding]:
    if change.kind == ChangeKind.DELETE:
        return []
    auth = str(change.active_state().get("authorization_type") or "").upper()
    if auth == "NONE":
        return [
            ctx.make_finding(
                spec,
                change.address,
                "Lambda function URL is configured with authorization_type = 'NONE'.",
                evidence=[change.evidence("authorization_type")],
                fix_snippet='authorization_type = "AWS_IAM"',
                pre_existing=change.kind == ChangeKind.UPDATE and not change.attr_changed("authorization_type"),
            )
        ]
    return []


@rule(
    id="PV-SEC-010",
    category="security",
    title="KMS key automatic rotation is disabled",
    severity=Severity.LOW,
    resource_types=["aws_kms_key"],
    rationale="Enabling annual key rotation reduces the blast radius of a compromised key without requiring applications to update aliases.",
    remediation="Set enable_key_rotation = true on symmetric encryption KMS keys.",
    false_positive_notes="Asymmetric keys and imported key material do not support automatic AWS KMS rotation.",
    references=["https://docs.aws.amazon.com/kms/latest/developerguide/rotate-keys.html"],
)
def kms_rotation_disabled(
    change: ResourceChange, ctx: RuleContext, spec: RuleSpec
) -> list[Finding]:
    if change.kind == ChangeKind.DELETE:
        return []
    state = change.active_state()
    key_spec = str(state.get("customer_master_key_spec") or "SYMMETRIC_DEFAULT")
    if key_spec == "SYMMETRIC_DEFAULT" and state.get("enable_key_rotation") is False:
        return [
            ctx.make_finding(
                spec,
                change.address,
                "Symmetric KMS key has enable_key_rotation set to false.",
                evidence=[change.evidence("enable_key_rotation")],
                fix_snippet="enable_key_rotation = true",
                pre_existing=change.kind == ChangeKind.UPDATE and not change.attr_changed("enable_key_rotation"),
            )
        ]
    return []

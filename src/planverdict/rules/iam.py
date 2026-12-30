"""IAM rules (PV-IAM-001 through PV-IAM-006)."""

from __future__ import annotations

from planverdict.iam_utils import (
    iter_statements,
    matched_privesc_actions,
    parse_policy_document,
    statement_allows_all_principals,
    statement_has_condition,
    statement_has_service_wildcard,
    statement_has_wildcard_action,
    statement_targets_wildcard_resource,
)
from planverdict.models import ChangeKind, EvidenceItem, Finding, ResourceChange, Severity
from planverdict.rules import RuleContext, RuleSpec, rule

IAM_POLICY_TYPES = [
    "aws_iam_policy",
    "aws_iam_role_policy",
    "aws_iam_user_policy",
    "aws_iam_group_policy",
]

PRIVESC_ACTIONS: tuple[str, ...] = (
    "iam:PassRole",
    "iam:CreatePolicyVersion",
    "iam:SetDefaultPolicyVersion",
    "iam:AttachUserPolicy",
    "iam:AttachRolePolicy",
    "iam:AttachGroupPolicy",
    "iam:PutUserPolicy",
    "iam:PutRolePolicy",
    "iam:PutGroupPolicy",
    "iam:UpdateAssumeRolePolicy",
    "iam:CreateAccessKey",
    "iam:CreateLoginProfile",
    "iam:UpdateLoginProfile",
    "sts:AssumeRole",
)


@rule(
    id="PV-IAM-001",
    category="iam",
    title="IAM policy grants full wildcard (*:*) permissions",
    severity=Severity.CRITICAL,
    resource_types=IAM_POLICY_TYPES,
    rationale="Allowing Action '*' on Resource '*' grants unrestricted administrative control across every AWS service in the account.",
    remediation="Replace '*' with the exact actions and resource ARNs required by the workload.",
    references=["https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html#grant-least-privilege"],
)
def iam_full_wildcard(
    change: ResourceChange, ctx: RuleContext, spec: RuleSpec
) -> list[Finding]:
    if change.kind == ChangeKind.DELETE:
        return []
    doc = parse_policy_document(change.active_state().get("policy"))
    if not doc:
        return []
    for idx, stmt in enumerate(iter_statements(doc)):
        if str(stmt.get("Effect") or "").lower() != "allow":
            continue
        if statement_has_wildcard_action(stmt) and statement_targets_wildcard_resource(stmt):
            return [
                ctx.make_finding(
                    spec,
                    change.address,
                    f"Statement[{idx}] allows Action '*' on Resource '*'.",
                    evidence=[
                        EvidenceItem(
                            path=f"policy.Statement[{idx}]",
                            before=None,
                            after={"Effect": "Allow", "Action": stmt.get("Action"), "Resource": stmt.get("Resource") or stmt.get("NotResource")},
                        )
                    ],
                    fix_snippet='"Action": ["s3:GetObject"],\n"Resource": ["arn:aws:s3:::my-bucket/*"]',
                    pre_existing=change.kind == ChangeKind.UPDATE and not change.attr_changed("policy"),
                )
            ]
    return []


@rule(
    id="PV-IAM-002",
    category="iam",
    title="IAM policy grants service-wide wildcard on all resources",
    severity=Severity.HIGH,
    resource_types=IAM_POLICY_TYPES,
    rationale="Service wildcards like 's3:*' or 'iam:*' on Resource '*' grant destructive and administrative actions across every resource in that service.",
    remediation="Scope actions to the minimal read/write subset and bind Resource to specific ARNs or prefixes.",
    references=["https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html"],
)
def iam_service_wildcard(
    change: ResourceChange, ctx: RuleContext, spec: RuleSpec
) -> list[Finding]:
    if change.kind == ChangeKind.DELETE:
        return []
    doc = parse_policy_document(change.active_state().get("policy"))
    if not doc:
        return []
    findings: list[Finding] = []
    for idx, stmt in enumerate(iter_statements(doc)):
        if str(stmt.get("Effect") or "").lower() != "allow":
            continue
        if not statement_targets_wildcard_resource(stmt):
            continue
        wildcards = statement_has_service_wildcard(stmt)
        if wildcards:
            findings.append(
                ctx.make_finding(
                    spec,
                    change.address,
                    f"Statement[{idx}] allows service wildcard ({', '.join(wildcards)}) on Resource '*'.",
                    evidence=[
                        EvidenceItem(
                            path=f"policy.Statement[{idx}].Action",
                            before=None,
                            after=wildcards,
                        )
                    ],
                    fix_snippet="# Replace 'service:*' with explicit actions and narrow Resource ARNs",
                    pre_existing=change.kind == ChangeKind.UPDATE and not change.attr_changed("policy"),
                )
            )
    return findings


@rule(
    id="PV-IAM-003",
    category="iam",
    title="IAM policy permits privilege-escalation actions on *",
    severity=Severity.HIGH,
    resource_types=IAM_POLICY_TYPES,
    rationale="Actions such as iam:PassRole, iam:CreatePolicyVersion, and iam:AttachRolePolicy on '*' allow a principal to escalate to administrator privileges.",
    remediation="Restrict Resource to specific role/policy ARNs and add Condition keys such as iam:PassedToService or permissions boundaries.",
    false_positive_notes="CI/CD deployment roles may need scoped iam:PassRole; restrict it with iam:PassedToService.",
    references=["https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_iam-condition-keys.html"],
)
def iam_privesc_actions(
    change: ResourceChange, ctx: RuleContext, spec: RuleSpec
) -> list[Finding]:
    if change.kind == ChangeKind.DELETE:
        return []
    doc = parse_policy_document(change.active_state().get("policy"))
    if not doc:
        return []
    findings: list[Finding] = []
    for idx, stmt in enumerate(iter_statements(doc)):
        if str(stmt.get("Effect") or "").lower() != "allow":
            continue
        if not statement_targets_wildcard_resource(stmt):
            continue
        hits = matched_privesc_actions(stmt, PRIVESC_ACTIONS)
        if hits:
            findings.append(
                ctx.make_finding(
                    spec,
                    change.address,
                    f"Statement[{idx}] grants privilege-escalation action(s) {', '.join(hits)} on Resource '*'.",
                    evidence=[
                        EvidenceItem(
                            path=f"policy.Statement[{idx}].Action",
                            before=None,
                            after=hits,
                        )
                    ],
                    fix_snippet='"Resource": "arn:aws:iam::123456789012:role/app-*",\n"Condition": { "StringEquals": { "iam:PassedToService": "ecs-tasks.amazonaws.com" } }',
                    pre_existing=change.kind == ChangeKind.UPDATE and not change.attr_changed("policy"),
                )
            )
    return findings


@rule(
    id="PV-IAM-004",
    category="iam",
    title="IAM role trust policy allows any principal without condition",
    severity=Severity.CRITICAL,
    resource_types=["aws_iam_role"],
    rationale="An assume_role_policy allowing Principal '*' with no Condition allows any AWS account or external identity to assume the role.",
    remediation="Restrict Principal to explicit AWS account ARNs or service principals, and enforce aws:SourceAccount or sts:ExternalId conditions.",
    references=["https://docs.aws.amazon.com/IAM/latest/UserGuide/confused-deputy.html"],
)
def iam_open_trust_policy(
    change: ResourceChange, ctx: RuleContext, spec: RuleSpec
) -> list[Finding]:
    if change.kind == ChangeKind.DELETE:
        return []
    doc = parse_policy_document(change.active_state().get("assume_role_policy"))
    if not doc:
        return []
    for idx, stmt in enumerate(iter_statements(doc)):
        if str(stmt.get("Effect") or "").lower() != "allow":
            continue
        if statement_allows_all_principals(stmt) and not statement_has_condition(stmt):
            return [
                ctx.make_finding(
                    spec,
                    change.address,
                    f"Trust policy Statement[{idx}] allows Principal '*' with no Condition.",
                    evidence=[
                        EvidenceItem(
                            path=f"assume_role_policy.Statement[{idx}].Principal",
                            before=None,
                            after=stmt.get("Principal"),
                        )
                    ],
                    fix_snippet='"Principal": { "AWS": "arn:aws:iam::123456789012:root" },\n"Condition": { "StringEquals": { "sts:ExternalId": "your-external-id" } }',
                    pre_existing=change.kind == ChangeKind.UPDATE and not change.attr_changed("assume_role_policy"),
                )
            ]
    return []


@rule(
    id="PV-IAM-005",
    category="iam",
    title="AdministratorAccess managed policy is attached",
    severity=Severity.HIGH,
    resource_types=[
        "aws_iam_role_policy_attachment",
        "aws_iam_user_policy_attachment",
        "aws_iam_group_policy_attachment",
    ],
    rationale="Attaching AWS's AdministratorAccess managed policy grants unrestricted full-account permissions to the target identity.",
    remediation="Replace AdministratorAccess with scoped job-function or custom least-privilege policies.",
    references=["https://docs.aws.amazon.com/aws-managed-policy/latest/reference/AdministratorAccess.html"],
)
def iam_admin_policy_attached(
    change: ResourceChange, ctx: RuleContext, spec: RuleSpec
) -> list[Finding]:
    if change.kind == ChangeKind.DELETE:
        return []
    arn = str(change.active_state().get("policy_arn") or "")
    if arn.endswith(":policy/AdministratorAccess"):
        return [
            ctx.make_finding(
                spec,
                change.address,
                f"Attaches {arn}.",
                evidence=[change.evidence("policy_arn")],
                fix_snippet='policy_arn = aws_iam_policy.least_privilege.arn',
                pre_existing=change.kind == ChangeKind.UPDATE and not change.attr_changed("policy_arn"),
            )
        ]
    return []


@rule(
    id="PV-IAM-006",
    category="iam",
    title="Long-lived IAM user access key created",
    severity=Severity.MEDIUM,
    resource_types=["aws_iam_access_key"],
    rationale="Static IAM access keys do not expire automatically and frequently leak through code commits, logs, or state files.",
    remediation="Prefer short-lived credentials via IAM roles, IAM Identity Center (SSO), or OIDC federation (e.g., GitHub Actions OIDC).",
    references=["https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html#use-roles-with-temporary-credentials"],
)
def iam_access_key_created(
    change: ResourceChange, ctx: RuleContext, spec: RuleSpec
) -> list[Finding]:
    if change.kind not in {ChangeKind.CREATE, ChangeKind.REPLACE}:
        return []
    user = change.safe_after("user") or "unknown"
    return [
        ctx.make_finding(
            spec,
            change.address,
            f"Creates a static IAM access key for user '{user}'.",
            evidence=[EvidenceItem(path="user", before=change.safe_before("user"), after=user)],
            fix_snippet="# Prefer aws_iam_role with OIDC / sts:AssumeRole instead of static keys",
        )
    ]

#!/usr/bin/env python3
"""Generate the 6 realistic Terraform `show -json` (format_version 1.2) sample plans."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
SAMPLES_DIR = ROOT / "samples"
PUBLIC_SAMPLES_DIR = ROOT / "public" / "samples"


def _res(
    address: str,
    rtype: str,
    name: str,
    actions: list[str],
    *,
    before: dict[str, Any] | None = None,
    after: dict[str, Any] | None = None,
    after_unknown: dict[str, Any] | None = None,
    before_sensitive: dict[str, Any] | None = None,
    after_sensitive: dict[str, Any] | None = None,
    replace_paths: list[list[str | int]] | None = None,
    module_address: str = "",
    index: int | str | None = None,
    action_reason: str | None = None,
) -> dict[str, Any]:
    entry: dict[str, Any] = {
        "address": address,
        "module_address": module_address,
        "mode": "managed",
        "type": rtype,
        "name": name,
        "provider_name": "registry.terraform.io/hashicorp/aws",
        "change": {
            "actions": actions,
            "before": before,
            "after": after,
            "after_unknown": after_unknown or {},
            "before_sensitive": before_sensitive or {},
            "after_sensitive": after_sensitive or {},
            "replace_paths": replace_paths or [],
        },
    }
    if index is not None:
        entry["index"] = index
    if action_reason is not None:
        entry["action_reason"] = action_reason
    return entry


def _cfg_res(address: str, rtype: str, name: str, refs: list[str]) -> dict[str, Any]:
    return {
        "address": address,
        "mode": "managed",
        "type": rtype,
        "name": name,
        "provider_config_key": "aws",
        "expressions": {"_refs": {"references": refs}} if refs else {},
    }


def _plan(
    resource_changes: list[dict[str, Any]],
    cfg_resources: list[dict[str, Any]],
    region: str = "us-east-1",
    drift: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    return {
        "format_version": "1.2",
        "terraform_version": "1.17.2",
        "applyable": True,
        "complete": True,
        "errored": False,
        "resource_changes": resource_changes,
        "resource_drift": drift or [],
        "configuration": {
            "provider_config": {
                "aws": {
                    "name": "aws",
                    "full_name": "registry.terraform.io/hashicorp/aws",
                    "expressions": {"region": {"constant_value": region}},
                }
            },
            "root_module": {"resources": cfg_resources},
        },
    }


def sample_prod_db_replacement() -> dict[str, Any]:
    """RDS instance replaced because identifier changed, with dependent app tier & security group."""
    before_db = {
        "identifier": "prod-orders-db",
        "engine": "postgres",
        "engine_version": "15.4",
        "instance_class": "db.m5.large",
        "allocated_storage": 100,
        "storage_type": "gp3",
        "multi_az": True,
        "storage_encrypted": True,
        "publicly_accessible": False,
        "deletion_protection": False,
        "skip_final_snapshot": True,
        "backup_retention_period": 14,
        "password": "OLD_REDACTED_PASSWORD",
        "tags": {"Owner": "platform", "Environment": "prod"},
    }
    after_db = {
        **before_db,
        "identifier": "prod-orders-db-v2",
        "engine_version": "16.3",
        "instance_class": "db.r6g.xlarge",
        "allocated_storage": 250,
        "backup_retention_period": 7,
        "password": "NEW_REDACTED_PASSWORD",
    }
    changes = [
        _res("aws_vpc.main", "aws_vpc", "main", ["no-op"], before={"cidr_block": "10.0.0.0/16"}, after={"cidr_block": "10.0.0.0/16"}),
        _res("aws_security_group.db", "aws_security_group", "db", ["update"], before={"name": "prod-db-sg"}, after={"name": "prod-db-sg", "description": "Orders DB access"}),
        _res(
            "aws_db_instance.main",
            "aws_db_instance",
            "main",
            ["delete", "create"],
            before=before_db,
            after=after_db,
            after_unknown={"endpoint": True, "arn": True},
            before_sensitive={"password": True},
            after_sensitive={"password": True},
            replace_paths=[["identifier"]],
            action_reason="replace_because_cannot_update",
        ),
        _res(
            "aws_instance.api_a",
            "aws_instance",
            "api_a",
            ["update"],
            before={"instance_type": "m6i.large", "metadata_options": [{"http_tokens": "required"}], "tags": {"Owner": "platform", "Environment": "prod"}},
            after={"instance_type": "m6i.large", "metadata_options": [{"http_tokens": "required"}], "tags": {"Owner": "platform", "Environment": "prod", "DbHost": "prod-orders-db-v2"}},
        ),
        _res(
            "aws_instance.api_b",
            "aws_instance",
            "api_b",
            ["update"],
            before={"instance_type": "m6i.large", "metadata_options": [{"http_tokens": "required"}], "tags": {"Owner": "platform", "Environment": "prod"}},
            after={"instance_type": "m6i.large", "metadata_options": [{"http_tokens": "required"}], "tags": {"Owner": "platform", "Environment": "prod", "DbHost": "prod-orders-db-v2"}},
        ),
        _res(
            "aws_instance.worker",
            "aws_instance",
            "worker",
            ["no-op"],
            before={"instance_type": "t3.large", "metadata_options": [{"http_tokens": "required"}]},
            after={"instance_type": "t3.large", "metadata_options": [{"http_tokens": "required"}]},
        ),
        _res(
            "aws_lb.api",
            "aws_lb",
            "api",
            ["no-op"],
            before={"load_balancer_type": "application"},
            after={"load_balancer_type": "application"},
        ),
        _res(
            "aws_cloudwatch_log_group.api",
            "aws_cloudwatch_log_group",
            "api",
            ["create"],
            after={"name": "/prod/orders-api", "retention_in_days": None},
        ),
        _res(
            "aws_ssm_parameter.db_url",
            "aws_ssm_parameter",
            "db_url",
            ["update"],
            before={"name": "/prod/db-url", "value": "OLD_SECRET_VALUE"},
            after={"name": "/prod/db-url", "value": "NEW_SECRET_VALUE"},
            before_sensitive={"value": True},
            after_sensitive={"value": True},
        ),
    ]
    cfg = [
        _cfg_res("aws_vpc.main", "aws_vpc", "main", []),
        _cfg_res("aws_security_group.db", "aws_security_group", "db", ["aws_vpc.main.id"]),
        _cfg_res("aws_db_instance.main", "aws_db_instance", "main", ["aws_security_group.db.id"]),
        _cfg_res("aws_instance.api_a", "aws_instance", "api_a", ["aws_db_instance.main.endpoint"]),
        _cfg_res("aws_instance.api_b", "aws_instance", "api_b", ["aws_db_instance.main.endpoint"]),
        _cfg_res("aws_instance.worker", "aws_instance", "worker", ["aws_db_instance.main.endpoint"]),
        _cfg_res("aws_lb.api", "aws_lb", "api", ["aws_instance.api_a.id", "aws_instance.api_b.id"]),
        _cfg_res("aws_ssm_parameter.db_url", "aws_ssm_parameter", "db_url", ["aws_db_instance.main.endpoint"]),
        _cfg_res("aws_cloudwatch_log_group.api", "aws_cloudwatch_log_group", "api", ["aws_instance.api_a.id"]),
    ]
    drift = [
        {"address": "aws_security_group.db", "type": "aws_security_group", "name": "db", "change": {"actions": ["update"]}}
    ]
    return _plan(changes, cfg, region="us-east-1", drift=drift)


def sample_open_bastion() -> dict[str, Any]:
    """Security group exposing SSH and PostgreSQL to 0.0.0.0/0 and EC2 without IMDSv2."""
    changes = [
        _res("aws_vpc.edge", "aws_vpc", "edge", ["no-op"], before={"cidr_block": "10.10.0.0/16"}, after={"cidr_block": "10.10.0.0/16"}),
        _res(
            "aws_security_group.bastion",
            "aws_security_group",
            "bastion",
            ["create"],
            after={
                "name": "bastion-sg",
                "ingress": [
                    {"from_port": 22, "to_port": 22, "protocol": "tcp", "cidr_blocks": ["0.0.0.0/0"]},
                    {"from_port": 5432, "to_port": 5432, "protocol": "tcp", "cidr_blocks": ["0.0.0.0/0"]},
                ],
            },
        ),
        _res(
            "aws_instance.bastion",
            "aws_instance",
            "bastion",
            ["create"],
            after={
                "instance_type": "t3.small",
                "metadata_options": [{"http_endpoint": "enabled", "http_tokens": "optional"}],
                "tags": {"Name": "bastion"},
            },
            after_unknown={"id": True, "public_ip": True},
        ),
        _res(
            "aws_eip.bastion",
            "aws_eip",
            "bastion",
            ["create"],
            after={"domain": "vpc"},
            after_unknown={"public_ip": True},
        ),
        _res(
            "aws_ebs_volume.bastion_scratch",
            "aws_ebs_volume",
            "bastion_scratch",
            ["create"],
            after={"type": "gp3", "size": 50, "encrypted": False, "tags": {"Owner": "infra", "Environment": "staging"}},
        ),
    ]
    cfg = [
        _cfg_res("aws_vpc.edge", "aws_vpc", "edge", []),
        _cfg_res("aws_security_group.bastion", "aws_security_group", "bastion", ["aws_vpc.edge.id"]),
        _cfg_res("aws_instance.bastion", "aws_instance", "bastion", ["aws_security_group.bastion.id"]),
        _cfg_res("aws_eip.bastion", "aws_eip", "bastion", ["aws_instance.bastion.id"]),
        _cfg_res("aws_ebs_volume.bastion_scratch", "aws_ebs_volume", "bastion_scratch", ["aws_instance.bastion.id"]),
    ]
    return _plan(changes, cfg, region="us-east-1")


def sample_iam_wildcards() -> dict[str, Any]:
    """Over-permissive IAM role, *:* inline policy, privesc actions, public trust policy, static key."""
    changes = [
        _res(
            "aws_iam_role.deployer",
            "aws_iam_role",
            "deployer",
            ["create"],
            after={
                "name": "ci-deployer",
                "assume_role_policy": json.dumps({
                    "Version": "2012-10-17",
                    "Statement": [
                        {"Effect": "Allow", "Principal": "*", "Action": "sts:AssumeRole"}
                    ],
                }),
            },
        ),
        _res(
            "aws_iam_role_policy.full_admin",
            "aws_iam_role_policy",
            "full_admin",
            ["create"],
            after={
                "name": "allow-everything",
                "role": "ci-deployer",
                "policy": json.dumps({
                    "Version": "2012-10-17",
                    "Statement": [
                        {"Effect": "Allow", "Action": "*", "Resource": "*"}
                    ],
                }),
            },
        ),
        _res(
            "aws_iam_policy.privesc_helper",
            "aws_iam_policy",
            "privesc_helper",
            ["create"],
            after={
                "name": "role-manager",
                "policy": json.dumps({
                    "Version": "2012-10-17",
                    "Statement": [
                        {
                            "Effect": "Allow",
                            "Action": ["iam:PassRole", "iam:AttachRolePolicy", "iam:CreatePolicyVersion"],
                            "Resource": "*",
                        },
                        {
                            "Effect": "Allow",
                            "Action": ["s3:*"],
                            "Resource": "*",
                        },
                    ],
                }),
            },
        ),
        _res(
            "aws_iam_role_policy_attachment.admin",
            "aws_iam_role_policy_attachment",
            "admin",
            ["create"],
            after={
                "role": "ci-deployer",
                "policy_arn": "arn:aws:iam::aws:policy/AdministratorAccess",
            },
        ),
        _res(
            "aws_iam_access_key.ci_bot",
            "aws_iam_access_key",
            "ci_bot",
            ["create"],
            after={"user": "ci-legacy-bot", "secret": "REDACTED_SECRET_KEY"},
            after_sensitive={"secret": True},
        ),
    ]
    cfg = [
        _cfg_res("aws_iam_role.deployer", "aws_iam_role", "deployer", []),
        _cfg_res("aws_iam_role_policy.full_admin", "aws_iam_role_policy", "full_admin", ["aws_iam_role.deployer.id"]),
        _cfg_res("aws_iam_policy.privesc_helper", "aws_iam_policy", "privesc_helper", []),
        _cfg_res("aws_iam_role_policy_attachment.admin", "aws_iam_role_policy_attachment", "admin", ["aws_iam_role.deployer.name"]),
        _cfg_res("aws_iam_access_key.ci_bot", "aws_iam_access_key", "ci_bot", []),
    ]
    return _plan(changes, cfg, region="us-east-1")


def sample_eks_platform() -> dict[str, Any]:
    """New VPC + 3 NAT Gateways + EKS cluster + managed node group + ALB + cache."""
    changes = [
        _res("aws_vpc.eks", "aws_vpc", "eks", ["create"], after={"cidr_block": "10.20.0.0/16", "tags": {"Owner": "sre", "Environment": "prod"}}),
        _res("aws_subnet.pub_a", "aws_subnet", "pub_a", ["create"], after={"cidr_block": "10.20.1.0/24", "availability_zone": "eu-west-1a"}),
        _res("aws_subnet.pub_b", "aws_subnet", "pub_b", ["create"], after={"cidr_block": "10.20.2.0/24", "availability_zone": "eu-west-1b"}),
        _res("aws_subnet.pub_c", "aws_subnet", "pub_c", ["create"], after={"cidr_block": "10.20.3.0/24", "availability_zone": "eu-west-1c"}),
        _res("aws_nat_gateway.az[0]", "aws_nat_gateway", "az", ["create"], index=0, after={"subnet_id": "subnet-a", "tags": {"Owner": "sre", "Environment": "prod"}}),
        _res("aws_nat_gateway.az[1]", "aws_nat_gateway", "az", ["create"], index=1, after={"subnet_id": "subnet-b", "tags": {"Owner": "sre", "Environment": "prod"}}),
        _res("aws_nat_gateway.az[2]", "aws_nat_gateway", "az", ["create"], index=2, after={"subnet_id": "subnet-c", "tags": {"Owner": "sre", "Environment": "prod"}}),
        _res("aws_eip.nat[0]", "aws_eip", "nat", ["create"], index=0, after={"domain": "vpc"}),
        _res("aws_eip.nat[1]", "aws_eip", "nat", ["create"], index=1, after={"domain": "vpc"}),
        _res("aws_eip.nat[2]", "aws_eip", "nat", ["create"], index=2, after={"domain": "vpc"}),
        _res(
            "aws_eks_cluster.core",
            "aws_eks_cluster",
            "core",
            ["create"],
            after={
                "name": "core-prod",
                "version": "1.32",
                "vpc_config": [{"endpoint_public_access": True, "public_access_cidrs": ["0.0.0.0/0"]}],
                "tags": {"Owner": "sre", "Environment": "prod"},
            },
        ),
        _res(
            "aws_eks_node_group.general",
            "aws_eks_node_group",
            "general",
            ["create"],
            after={
                "cluster_name": "core-prod",
                "instance_types": ["m6i.xlarge"],
                "scaling_config": [{"desired_size": 4, "min_size": 2, "max_size": 8}],
            },
        ),
        _res("aws_lb.ingress", "aws_lb", "ingress", ["create"], after={"load_balancer_type": "application", "tags": {"Owner": "sre", "Environment": "prod"}}),
        _res("aws_elasticache_cluster.sessions", "aws_elasticache_cluster", "sessions", ["create"], after={"engine": "redis", "node_type": "cache.r6g.large", "num_cache_nodes": 2, "tags": {"Owner": "sre", "Environment": "prod"}}),
        _res("aws_cloudwatch_log_group.eks", "aws_cloudwatch_log_group", "eks", ["create"], after={"name": "/aws/eks/core-prod/cluster", "retention_in_days": 90}),
    ]
    cfg = [
        _cfg_res("aws_vpc.eks", "aws_vpc", "eks", []),
        _cfg_res("aws_subnet.pub_a", "aws_subnet", "pub_a", ["aws_vpc.eks.id"]),
        _cfg_res("aws_subnet.pub_b", "aws_subnet", "pub_b", ["aws_vpc.eks.id"]),
        _cfg_res("aws_subnet.pub_c", "aws_subnet", "pub_c", ["aws_vpc.eks.id"]),
        _cfg_res("aws_nat_gateway.az", "aws_nat_gateway", "az", ["aws_subnet.pub_a.id", "aws_eip.nat.id"]),
        _cfg_res("aws_eip.nat", "aws_eip", "nat", ["aws_vpc.eks.id"]),
        _cfg_res("aws_eks_cluster.core", "aws_eks_cluster", "core", ["aws_subnet.pub_a.id", "aws_subnet.pub_b.id", "aws_subnet.pub_c.id"]),
        _cfg_res("aws_eks_node_group.general", "aws_eks_node_group", "general", ["aws_eks_cluster.core.name", "aws_nat_gateway.az.id"]),
        _cfg_res("aws_lb.ingress", "aws_lb", "ingress", ["aws_vpc.eks.id", "aws_eks_node_group.general.id"]),
        _cfg_res("aws_elasticache_cluster.sessions", "aws_elasticache_cluster", "sessions", ["aws_vpc.eks.id"]),
        _cfg_res("aws_cloudwatch_log_group.eks", "aws_cloudwatch_log_group", "eks", ["aws_eks_cluster.core.name"]),
    ]
    return _plan(changes, cfg, region="eu-west-1")


def sample_s3_public_leak() -> dict[str, Any]:
    """S3 bucket with public ACL, disabled public access block, anonymous policy, no log retention."""
    changes = [
        _res("aws_s3_bucket.exports", "aws_s3_bucket", "exports", ["create"], after={"bucket": "acme-customer-exports", "tags": {"Environment": "prod"}}),
        _res(
            "aws_s3_bucket_public_access_block.exports",
            "aws_s3_bucket_public_access_block",
            "exports",
            ["create"],
            after={
                "bucket": "acme-customer-exports",
                "block_public_acls": False,
                "block_public_policy": False,
                "ignore_public_acls": True,
                "restrict_public_buckets": False,
            },
        ),
        _res("aws_s3_bucket_acl.exports", "aws_s3_bucket_acl", "exports", ["create"], after={"bucket": "acme-customer-exports", "acl": "public-read"}),
        _res(
            "aws_s3_bucket_policy.exports",
            "aws_s3_bucket_policy",
            "exports",
            ["create"],
            after={
                "bucket": "acme-customer-exports",
                "policy": json.dumps({
                    "Version": "2012-10-17",
                    "Statement": [
                        {"Effect": "Allow", "Principal": "*", "Action": "s3:GetObject", "Resource": "arn:aws:s3:::acme-customer-exports/*"}
                    ],
                }),
            },
        ),
        _res("aws_lambda_function_url.webhook", "aws_lambda_function_url", "webhook", ["create"], after={"function_name": "export-trigger", "authorization_type": "NONE"}),
        _res("aws_cloudwatch_log_group.exports", "aws_cloudwatch_log_group", "exports", ["create"], after={"name": "/aws/lambda/export-trigger", "retention_in_days": None}),
        _res("aws_kms_key.exports", "aws_kms_key", "exports", ["create"], after={"customer_master_key_spec": "SYMMETRIC_DEFAULT", "enable_key_rotation": False}),
    ]
    cfg = [
        _cfg_res("aws_s3_bucket.exports", "aws_s3_bucket", "exports", []),
        _cfg_res("aws_s3_bucket_public_access_block.exports", "aws_s3_bucket_public_access_block", "exports", ["aws_s3_bucket.exports.id"]),
        _cfg_res("aws_s3_bucket_acl.exports", "aws_s3_bucket_acl", "exports", ["aws_s3_bucket.exports.id"]),
        _cfg_res("aws_s3_bucket_policy.exports", "aws_s3_bucket_policy", "exports", ["aws_s3_bucket.exports.id"]),
        _cfg_res("aws_lambda_function_url.webhook", "aws_lambda_function_url", "webhook", ["aws_s3_bucket.exports.id"]),
        _cfg_res("aws_cloudwatch_log_group.exports", "aws_cloudwatch_log_group", "exports", []),
        _cfg_res("aws_kms_key.exports", "aws_kms_key", "exports", []),
    ]
    return _plan(changes, cfg, region="ap-south-1")


def sample_clean_change() -> dict[str, Any]:
    """Safe tag update, minor instance right-sizing (downsize), and log retention configured."""
    changes = [
        _res(
            "aws_instance.app",
            "aws_instance",
            "app",
            ["update"],
            before={"instance_type": "m6i.large", "metadata_options": [{"http_tokens": "required"}], "tags": {"Owner": "checkout", "Environment": "prod"}},
            after={"instance_type": "t3.large", "metadata_options": [{"http_tokens": "required"}], "tags": {"Owner": "checkout", "Environment": "prod", "CostCenter": "cc-401"}},
        ),
        _res(
            "aws_ebs_volume.data",
            "aws_ebs_volume",
            "data",
            ["update"],
            before={"type": "gp3", "size": 100, "encrypted": True, "tags": {"Owner": "checkout", "Environment": "prod"}},
            after={"type": "gp3", "size": 100, "encrypted": True, "tags": {"Owner": "checkout", "Environment": "prod", "CostCenter": "cc-401"}},
        ),
        _res(
            "aws_cloudwatch_log_group.app",
            "aws_cloudwatch_log_group",
            "app",
            ["update"],
            before={"name": "/prod/checkout", "retention_in_days": 30},
            after={"name": "/prod/checkout", "retention_in_days": 90},
        ),
        _res(
            "aws_kms_key.app",
            "aws_kms_key",
            "app",
            ["update"],
            before={"customer_master_key_spec": "SYMMETRIC_DEFAULT", "enable_key_rotation": True},
            after={"customer_master_key_spec": "SYMMETRIC_DEFAULT", "enable_key_rotation": True, "description": "Checkout app encryption key"},
        ),
    ]
    cfg = [
        _cfg_res("aws_kms_key.app", "aws_kms_key", "app", []),
        _cfg_res("aws_ebs_volume.data", "aws_ebs_volume", "data", ["aws_kms_key.app.arn"]),
        _cfg_res("aws_instance.app", "aws_instance", "app", ["aws_ebs_volume.data.id"]),
        _cfg_res("aws_cloudwatch_log_group.app", "aws_cloudwatch_log_group", "app", ["aws_instance.app.id"]),
    ]
    return _plan(changes, cfg, region="us-east-1")


MANIFEST = [
    {
        "id": "prod-db-replacement",
        "title": "Production DB Replacement",
        "subtitle": "RDS identifier change forces destroy & recreate",
        "description": "A production PostgreSQL database is replaced because an immutable attribute (`identifier`) changed, with dependent API servers, SSM parameter, drift, and sensitive values masked.",
        "region": "us-east-1",
        "highlights": ["PV-DST-001", "PV-DST-002", "Blast radius", "Cost delta"],
    },
    {
        "id": "open-bastion",
        "title": "Open Bastion & SSH Exposure",
        "subtitle": "0.0.0.0/0 on ports 22 & 5432, IMDSv1",
        "description": "New bastion host exposing SSH and PostgreSQL to the entire internet, leaving IMDSv2 optional and creating an unencrypted EBS scratch volume.",
        "region": "us-east-1",
        "highlights": ["PV-SEC-001", "PV-SEC-006", "PV-SEC-007"],
    },
    {
        "id": "iam-wildcards",
        "title": "IAM Wildcard Escalation",
        "subtitle": "*:*, PassRole, public trust policy",
        "description": "CI deployer role with an unconditional Principal '*' trust policy, *:* inline policy, AdministratorAccess attachment, privilege-escalation actions, and a static access key.",
        "region": "us-east-1",
        "highlights": ["PV-IAM-001", "PV-IAM-003", "PV-IAM-004"],
    },
    {
        "id": "eks-platform",
        "title": "EKS Platform Rollout",
        "subtitle": "VPC, 3 NAT Gateways, EKS & ElastiCache",
        "description": "Large greenfield EKS deployment in eu-west-1 showcasing multi-AZ NAT Gateway cost, node-group sizing, ElastiCache cost, public EKS endpoint, and dependency graph.",
        "region": "eu-west-1",
        "highlights": ["PV-CST-001", "PV-CST-002", "PV-SEC-008"],
    },
    {
        "id": "s3-public-leak",
        "title": "S3 Public Bucket Leak",
        "subtitle": "Public ACL, disabled block, unauth Lambda URL",
        "description": "Customer export bucket configured with public-read ACL, disabled public access block, Principal '*' bucket policy, and an unauthenticated Lambda function URL in ap-south-1.",
        "region": "ap-south-1",
        "highlights": ["PV-SEC-003", "PV-SEC-004", "PV-SEC-009"],
    },
    {
        "id": "clean-change",
        "title": "Clean Right-Sizing Change",
        "subtitle": "Zero findings, lower monthly bill",
        "description": "Safe tag addition, instance downsize from m6i.large to t3.large, and CloudWatch log retention increased from 30 to 90 days.",
        "region": "us-east-1",
        "highlights": ["0 findings", "Cost savings"],
    },
]


def main() -> None:
    SAMPLES_DIR.mkdir(parents=True, exist_ok=True)
    PUBLIC_SAMPLES_DIR.mkdir(parents=True, exist_ok=True)

    builders = {
        "prod-db-replacement": sample_prod_db_replacement,
        "open-bastion": sample_open_bastion,
        "iam-wildcards": sample_iam_wildcards,
        "eks-platform": sample_eks_platform,
        "s3-public-leak": sample_s3_public_leak,
        "clean-change": sample_clean_change,
    }
    for sid, fn in builders.items():
        data = json.dumps(fn(), indent=2) + "\n"
        (SAMPLES_DIR / f"{sid}.json").write_text(data, encoding="utf-8")
        (PUBLIC_SAMPLES_DIR / f"{sid}.json").write_text(data, encoding="utf-8")

    manifest_text = json.dumps(MANIFEST, indent=2) + "\n"
    (SAMPLES_DIR / "manifest.json").write_text(manifest_text, encoding="utf-8")
    (PUBLIC_SAMPLES_DIR / "manifest.json").write_text(manifest_text, encoding="utf-8")
    print(f"Generated {len(builders)} sample plans in {SAMPLES_DIR} and {PUBLIC_SAMPLES_DIR}")


if __name__ == "__main__":
    main()

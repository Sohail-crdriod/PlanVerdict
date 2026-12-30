"""Positive and negative unit tests for all 26 PlanVerdict rules."""

from __future__ import annotations

import json
from typing import Any

from planverdict import PlanVerdictConfig, get_all_rules, review


def _plan(changes: list[dict[str, Any]], cfg_resources: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    return {
        "format_version": "1.2",
        "terraform_version": "1.17.2",
        "resource_changes": changes,
        "configuration": {"root_module": {"resources": cfg_resources or []}},
    }


def _chg(
    address: str,
    rtype: str,
    actions: list[str] = ["create"],  # noqa: B006
    *,
    before: dict[str, Any] | None = None,
    after: dict[str, Any] | None = None,
    replace_paths: list[list[str | int]] | None = None,
) -> dict[str, Any]:
    name = address.split(".")[-1]
    return {
        "address": address,
        "mode": "managed",
        "type": rtype,
        "name": name,
        "change": {
            "actions": actions,
            "before": before,
            "after": after or {},
            "replace_paths": replace_paths or [],
        },
    }


def _rule_ids(plan: dict[str, Any], cfg: PlanVerdictConfig | None = None) -> set[str]:
    return {f.rule_id for f in review(plan, cfg).findings}


def test_rule_count_matches_catalog() -> None:
    ids = {r.id for r in get_all_rules()}
    assert len(ids) == 26


def test_pv_sec_001_pos_neg() -> None:
    bad = _plan([_chg("aws_security_group.a", "aws_security_group", after={"ingress": [{"from_port": 22, "to_port": 22, "protocol": "tcp", "cidr_blocks": ["0.0.0.0/0"]}]})])
    good = _plan([_chg("aws_security_group.a", "aws_security_group", after={"ingress": [{"from_port": 22, "to_port": 22, "protocol": "tcp", "cidr_blocks": ["10.0.0.0/16"]}]})])
    assert "PV-SEC-001" in _rule_ids(bad)
    assert "PV-SEC-001" not in _rule_ids(good)


def test_pv_sec_002_pos_neg() -> None:
    bad = _plan([_chg("aws_security_group.a", "aws_security_group", after={"ingress": [{"from_port": 0, "to_port": 0, "protocol": "-1", "cidr_blocks": ["0.0.0.0/0"]}]})])
    good = _plan([_chg("aws_security_group.a", "aws_security_group", after={"ingress": [{"from_port": 443, "to_port": 443, "protocol": "tcp", "cidr_blocks": ["0.0.0.0/0"]}]})])
    assert "PV-SEC-002" in _rule_ids(bad)
    assert "PV-SEC-002" not in _rule_ids(good)


def test_pv_sec_003_pos_neg() -> None:
    bad_pab = _plan([_chg("aws_s3_bucket_public_access_block.b", "aws_s3_bucket_public_access_block", after={"block_public_acls": False, "block_public_policy": True, "ignore_public_acls": True, "restrict_public_buckets": True})])
    bad_acl = _plan([_chg("aws_s3_bucket_acl.b", "aws_s3_bucket_acl", after={"acl": "public-read"})])
    good = _plan([_chg("aws_s3_bucket_public_access_block.b", "aws_s3_bucket_public_access_block", after={"block_public_acls": True, "block_public_policy": True, "ignore_public_acls": True, "restrict_public_buckets": True})])
    assert "PV-SEC-003" in _rule_ids(bad_pab)
    assert "PV-SEC-003" in _rule_ids(bad_acl)
    assert "PV-SEC-003" not in _rule_ids(good)


def test_pv_sec_004_pos_neg() -> None:
    bad = _plan([_chg("aws_s3_bucket_policy.b", "aws_s3_bucket_policy", after={"policy": json.dumps({"Statement": {"Effect": "Allow", "Principal": "*", "Action": "s3:GetObject", "Resource": "*"}})})])
    good = _plan([_chg("aws_s3_bucket_policy.b", "aws_s3_bucket_policy", after={"policy": json.dumps({"Statement": [{"Effect": "Deny", "Principal": "*", "Action": "s3:*", "Resource": "*"}]})})])
    assert "PV-SEC-004" in _rule_ids(bad)
    assert "PV-SEC-004" not in _rule_ids(good)


def test_pv_sec_005_pos_neg() -> None:
    bad = _plan([_chg("aws_db_instance.db", "aws_db_instance", after={"publicly_accessible": True})])
    good = _plan([_chg("aws_db_instance.db", "aws_db_instance", after={"publicly_accessible": False})])
    assert "PV-SEC-005" in _rule_ids(bad)
    assert "PV-SEC-005" not in _rule_ids(good)


def test_pv_sec_006_pos_neg() -> None:
    bad = _plan([_chg("aws_ebs_volume.v", "aws_ebs_volume", after={"size": 20, "type": "gp3", "encrypted": False})])
    good = _plan([_chg("aws_ebs_volume.v", "aws_ebs_volume", after={"size": 20, "type": "gp3", "encrypted": True})])
    assert "PV-SEC-006" in _rule_ids(bad)
    assert "PV-SEC-006" not in _rule_ids(good)


def test_pv_sec_007_pos_neg() -> None:
    bad = _plan([_chg("aws_instance.i", "aws_instance", after={"instance_type": "t3.micro", "metadata_options": [{"http_tokens": "optional"}]})])
    good = _plan([_chg("aws_instance.i", "aws_instance", after={"instance_type": "t3.micro", "metadata_options": [{"http_tokens": "required"}]})])
    assert "PV-SEC-007" in _rule_ids(bad)
    assert "PV-SEC-007" not in _rule_ids(good)


def test_pv_sec_008_pos_neg() -> None:
    bad = _plan([_chg("aws_eks_cluster.e", "aws_eks_cluster", after={"vpc_config": [{"endpoint_public_access": True, "public_access_cidrs": ["0.0.0.0/0"]}]})])
    good = _plan([_chg("aws_eks_cluster.e", "aws_eks_cluster", after={"vpc_config": [{"endpoint_public_access": True, "public_access_cidrs": ["203.0.113.0/24"]}]})])
    assert "PV-SEC-008" in _rule_ids(bad)
    assert "PV-SEC-008" not in _rule_ids(good)


def test_pv_sec_009_pos_neg() -> None:
    bad = _plan([_chg("aws_lambda_function_url.u", "aws_lambda_function_url", after={"authorization_type": "NONE"})])
    good = _plan([_chg("aws_lambda_function_url.u", "aws_lambda_function_url", after={"authorization_type": "AWS_IAM"})])
    assert "PV-SEC-009" in _rule_ids(bad)
    assert "PV-SEC-009" not in _rule_ids(good)


def test_pv_sec_010_pos_neg() -> None:
    bad = _plan([_chg("aws_kms_key.k", "aws_kms_key", after={"enable_key_rotation": False})])
    good = _plan([_chg("aws_kms_key.k", "aws_kms_key", after={"enable_key_rotation": True})])
    assert "PV-SEC-010" in _rule_ids(bad)
    assert "PV-SEC-010" not in _rule_ids(good)


def test_pv_iam_001_pos_neg() -> None:
    bad = _plan([_chg("aws_iam_policy.p", "aws_iam_policy", after={"policy": json.dumps({"Statement": [{"Effect": "Allow", "Action": "*", "Resource": "*"}]})})])
    good = _plan([_chg("aws_iam_policy.p", "aws_iam_policy", after={"policy": json.dumps({"Statement": [{"Effect": "Allow", "Action": "s3:GetObject", "Resource": "arn:aws:s3:::b/*"}]})})])
    assert "PV-IAM-001" in _rule_ids(bad)
    assert "PV-IAM-001" not in _rule_ids(good)


def test_pv_iam_002_pos_neg() -> None:
    bad = _plan([_chg("aws_iam_policy.p", "aws_iam_policy", after={"policy": json.dumps({"Statement": [{"Effect": "Allow", "Action": ["s3:*"], "Resource": "*"}]})})])
    good = _plan([_chg("aws_iam_policy.p", "aws_iam_policy", after={"policy": json.dumps({"Statement": [{"Effect": "Allow", "Action": ["s3:GetObject"], "Resource": "arn:aws:s3:::b/*"}]})})])
    assert "PV-IAM-002" in _rule_ids(bad)
    assert "PV-IAM-002" not in _rule_ids(good)


def test_pv_iam_003_pos_neg() -> None:
    bad = _plan([_chg("aws_iam_policy.p", "aws_iam_policy", after={"policy": json.dumps({"Statement": [{"Effect": "Allow", "Action": ["iam:PassRole"], "Resource": "*"}]})})])
    good = _plan([_chg("aws_iam_policy.p", "aws_iam_policy", after={"policy": json.dumps({"Statement": [{"Effect": "Allow", "Action": ["iam:PassRole"], "Resource": "arn:aws:iam::123456789012:role/app"}]})})])
    assert "PV-IAM-003" in _rule_ids(bad)
    assert "PV-IAM-003" not in _rule_ids(good)


def test_pv_iam_004_pos_neg() -> None:
    bad = _plan([_chg("aws_iam_role.r", "aws_iam_role", after={"assume_role_policy": json.dumps({"Statement": [{"Effect": "Allow", "Principal": {"AWS": "*"}, "Action": "sts:AssumeRole"}]})})])
    good = _plan([_chg("aws_iam_role.r", "aws_iam_role", after={"assume_role_policy": json.dumps({"Statement": [{"Effect": "Allow", "Principal": {"Service": "lambda.amazonaws.com"}, "Action": "sts:AssumeRole"}]})})])
    assert "PV-IAM-004" in _rule_ids(bad)
    assert "PV-IAM-004" not in _rule_ids(good)


def test_pv_iam_005_pos_neg() -> None:
    bad = _plan([_chg("aws_iam_role_policy_attachment.a", "aws_iam_role_policy_attachment", after={"policy_arn": "arn:aws:iam::aws:policy/AdministratorAccess"})])
    good = _plan([_chg("aws_iam_role_policy_attachment.a", "aws_iam_role_policy_attachment", after={"policy_arn": "arn:aws:iam::aws:policy/ReadOnlyAccess"})])
    assert "PV-IAM-005" in _rule_ids(bad)
    assert "PV-IAM-005" not in _rule_ids(good)


def test_pv_iam_006_pos_neg() -> None:
    bad = _plan([_chg("aws_iam_access_key.k", "aws_iam_access_key", after={"user": "bot"})])
    good = _plan([_chg("aws_iam_access_key.k", "aws_iam_access_key", actions=["delete"], before={"user": "bot"}, after=None)])
    assert "PV-IAM-006" in _rule_ids(bad)
    assert "PV-IAM-006" not in _rule_ids(good)


def test_pv_dst_001_and_003_pos_neg() -> None:
    bad = _plan([_chg("aws_db_instance.d", "aws_db_instance", actions=["delete", "create"], before={"identifier": "a", "skip_final_snapshot": True}, after={"identifier": "b", "skip_final_snapshot": True}, replace_paths=[["identifier"]])])
    good = _plan([_chg("aws_db_instance.d", "aws_db_instance", actions=["update"], before={"identifier": "a"}, after={"identifier": "a"})])
    assert {"PV-DST-001", "PV-DST-003"}.issubset(_rule_ids(bad))
    assert "PV-DST-001" not in _rule_ids(good)
    assert "PV-DST-003" not in _rule_ids(good)


def test_pv_dst_002_pos_neg() -> None:
    bad = _plan([_chg("aws_db_instance.d", "aws_db_instance", actions=["update"], before={"deletion_protection": True, "backup_retention_period": 7}, after={"deletion_protection": False, "backup_retention_period": 0})])
    good = _plan([_chg("aws_db_instance.d", "aws_db_instance", actions=["update"], before={"deletion_protection": False, "backup_retention_period": 0}, after={"deletion_protection": True, "backup_retention_period": 7})])
    assert "PV-DST-002" in _rule_ids(bad)
    assert "PV-DST-002" not in _rule_ids(good)


def test_pv_dst_004_pos_neg() -> None:
    many = _plan([_chg(f"null_resource.r{i}", "null_resource") for i in range(26)])
    few = _plan([_chg("null_resource.r0", "null_resource")])
    assert "PV-DST-004" in _rule_ids(many)
    assert "PV-DST-004" not in _rule_ids(few)


def test_pv_cst_001_002_003_pos_neg() -> None:
    expensive = _plan([
        _chg("aws_nat_gateway.n", "aws_nat_gateway", after={"subnet_id": "s-1"}),
        _chg("aws_db_instance.d", "aws_db_instance", after={"instance_class": "db.r6g.xlarge", "allocated_storage": 100}),
        _chg("aws_s3_bucket.b", "aws_s3_bucket", after={"bucket": "x"}),
    ])
    cheap = _plan([_chg("aws_instance.i", "aws_instance", after={"instance_type": "t3.micro", "metadata_options": [{"http_tokens": "required"}], "tags": {"Owner": "a", "Environment": "b"}})])
    assert {"PV-CST-001", "PV-CST-002", "PV-CST-003"}.issubset(_rule_ids(expensive))
    assert "PV-CST-001" not in _rule_ids(cheap)
    assert "PV-CST-002" not in _rule_ids(cheap)
    assert "PV-CST-003" not in _rule_ids(cheap)


def test_pv_ops_001_002_003_pos_neg() -> None:
    bad = _plan([
        _chg("aws_instance.i", "aws_instance", after={"instance_type": "t3.micro", "tags": {}}),
        _chg("aws_cloudwatch_log_group.l", "aws_cloudwatch_log_group", after={"name": "/app", "retention_in_days": None}),
        _chg("aws_dynamodb_table.t", "aws_dynamodb_table", after={"name": "tbl", "tags": {}}),
    ])
    good = _plan([
        _chg("aws_instance.i", "aws_instance", after={"instance_type": "t3.micro", "tags": {"Owner": "team", "Environment": "prod"}}),
        _chg("aws_cloudwatch_log_group.l", "aws_cloudwatch_log_group", after={"name": "/app", "retention_in_days": 30}),
        _chg("aws_dynamodb_table.t", "aws_dynamodb_table", after={"name": "tbl", "point_in_time_recovery": [{"enabled": True}], "tags": {"Owner": "team", "Environment": "prod"}}),
    ])
    assert {"PV-OPS-001", "PV-OPS-002", "PV-OPS-003"}.issubset(_rule_ids(bad))
    assert not ({"PV-OPS-001", "PV-OPS-002", "PV-OPS-003"} & _rule_ids(good))

"""Unit tests for cost estimation, blast radius graph, scoring, config & suppressions."""

from __future__ import annotations

from datetime import date

import pytest

from planverdict import PlanVerdictConfig, Severity, review
from planverdict.config import Suppression
from planverdict.cost.engine import estimate_cost
from planverdict.cost.pricing import PricingSnapshot, load_pricing_snapshot
from planverdict.parser import parse_plan


def test_cost_math_with_fixture_snapshot() -> None:
    snap = PricingSnapshot(
        generated_at="2026-12-01",
        source="fixture",
        regions=["us-east-1"],
        ec2_hourly={"us-east-1": {"t3.medium": 0.05}},
        ebs_gb_month={"us-east-1": {"gp3": 0.08}},
        ebs_iops_month={"us-east-1": {"gp3": 0.005}},
        ebs_throughput_mbps_month={"us-east-1": {"gp3": 0.04}},
        nat_gateway_hourly={"us-east-1": 0.045},
    )
    parsed = parse_plan(
        {
            "format_version": "1.2",
            "resource_changes": [
                {
                    "address": "aws_instance.web",
                    "type": "aws_instance",
                    "name": "web",
                    "change": {"actions": ["create"], "before": None, "after": {"instance_type": "t3.medium"}},
                },
                {
                    "address": "aws_ebs_volume.vol",
                    "type": "aws_ebs_volume",
                    "name": "vol",
                    "change": {"actions": ["create"], "before": None, "after": {"type": "gp3", "size": 100, "iops": 4000, "throughput": 250}},
                },
                {
                    "address": "aws_s3_bucket.logs",
                    "type": "aws_s3_bucket",
                    "name": "logs",
                    "change": {"actions": ["create"], "before": None, "after": {"bucket": "logs"}},
                },
            ],
        }
    )
    report = estimate_cost(parsed, region="us-east-1", snapshot=snap)
    # EC2: 0.05 * 730 = 36.50; EBS: 100*0.08 + 1000*0.005 + 125*0.04 = 8 + 5 + 5 = 18.00
    assert report.monthly_after == pytest.approx(54.50, abs=0.01)
    assert report.delta == pytest.approx(54.50, abs=0.01)
    assert len(report.unpriced) == 1
    assert report.unpriced[0].address == "aws_s3_bucket.logs"


def test_real_pricing_snapshot_covers_all_regions() -> None:
    snap = load_pricing_snapshot()
    assert set(snap.regions) == {"us-east-1", "eu-west-1", "ap-south-1"}
    for r in snap.regions:
        assert "t3.large" in snap.ec2_hourly[r]
        assert "db.r6g.xlarge" in snap.rds_hourly[r]
        assert snap.nat_gateway_hourly[r] > 0
        assert snap.eks_cluster_hourly[r] > 0
        assert snap.public_ipv4_hourly[r] > 0


def test_graph_handles_cycles_safely() -> None:
    raw = {
        "format_version": "1.2",
        "resource_changes": [
            {"address": "aws_security_group.a", "type": "aws_security_group", "name": "a", "change": {"actions": ["update"], "before": {}, "after": {}}},
            {"address": "aws_security_group.b", "type": "aws_security_group", "name": "b", "change": {"actions": ["update"], "before": {}, "after": {}}},
        ],
        "configuration": {
            "root_module": {
                "resources": [
                    {"address": "aws_security_group.a", "expressions": {"x": {"references": ["aws_security_group.b.id"]}}},
                    {"address": "aws_security_group.b", "expressions": {"x": {"references": ["aws_security_group.a.id"]}}},
                ]
            }
        },
    }
    res = review(raw)
    assert len(res.graph.nodes) == 2
    assert len(res.graph.edges) == 2


def test_suppressions_and_expiry() -> None:
    raw = {
        "format_version": "1.2",
        "resource_changes": [
            {
                "address": "aws_security_group.bastion",
                "type": "aws_security_group",
                "name": "bastion",
                "change": {
                    "actions": ["create"],
                    "before": None,
                    "after": {"ingress": [{"from_port": 22, "to_port": 22, "protocol": "tcp", "cidr_blocks": ["0.0.0.0/0"]}]},
                },
            }
        ],
    }
    active_cfg = PlanVerdictConfig(
        suppressions=[
            Suppression(rule="PV-SEC-001", resource="aws_security_group.bastion", reason="Tracked in INFRA-1", expires=date(2027, 1, 1))
        ]
    )
    res_sup = review(raw, active_cfg, today=date(2026, 12, 21))
    assert len(res_sup.findings) == 0
    assert len(res_sup.suppressed_findings) == 1

    res_exp = review(raw, active_cfg, today=date(2027, 2, 1))
    assert len(res_exp.findings) == 1
    assert len(res_exp.expired_suppressions) == 1


def test_config_override_disables_rule_and_changes_severity() -> None:
    raw = {
        "format_version": "1.2",
        "resource_changes": [
            {"address": "aws_kms_key.k", "type": "aws_kms_key", "name": "k", "change": {"actions": ["create"], "after": {"enable_key_rotation": False}}}
        ],
    }
    cfg = PlanVerdictConfig.model_validate({"rules": {"PV-SEC-010": {"severity": "high"}}})
    res = review(raw, cfg)
    assert res.findings[0].severity == Severity.HIGH

    cfg_off = PlanVerdictConfig.model_validate({"rules": {"PV-SEC-010": {"enabled": False}}})
    assert "PV-SEC-010" not in {f.rule_id for f in review(raw, cfg_off).findings}

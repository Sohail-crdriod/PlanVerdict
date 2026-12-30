"""Monthly AWS cost-delta estimator."""

from __future__ import annotations

from typing import Any

from planverdict.cost.pricing import PricingSnapshot, load_pricing_snapshot
from planverdict.models import (
    ChangeKind,
    CostConfidence,
    CostLineItem,
    CostReport,
    ParsedPlan,
    ResourceChange,
    UnpricedItem,
)

HOURS_PER_MONTH = 730

USAGE_DRIVEN_REASONS: dict[str, str] = {
    "aws_s3_bucket": "Storage volume, requests, and data transfer depend on usage.",
    "aws_lambda_function": "Cost depends on invocation count, duration, and memory usage.",
    "aws_lambda_function_url": "Cost depends on request count and data transfer.",
    "aws_dynamodb_table": "On-demand/provisioned RCUs, WCUs, and storage depend on usage.",
    "aws_cloudwatch_log_group": "Ingestion and retention volume depend on runtime logs.",
    "aws_efs_file_system": "Active storage size depends on runtime file data.",
    "aws_sqs_queue": "Cost depends on request volume.",
    "aws_sns_topic": "Cost depends on notifications published and delivered.",
    "aws_api_gateway_rest_api": "Cost depends on API call count and data transfer.",
    "aws_apigatewayv2_api": "Cost depends on API call count and data transfer.",
    "aws_cloudfront_distribution": "Cost depends on edge requests and egress bytes.",
    "aws_kms_key": "Fixed key fee plus API request volume not modeled in v1.",
}

SUPPORTED_PRICED_TYPES: frozenset[str] = frozenset(
    {
        "aws_instance",
        "aws_launch_template",
        "aws_db_instance",
        "aws_ebs_volume",
        "aws_nat_gateway",
        "aws_lb",
        "aws_alb",
        "aws_eks_cluster",
        "aws_eks_node_group",
        "aws_elasticache_cluster",
        "aws_eip",
    }
)


def _as_float(val: Any) -> float | None:
    if isinstance(val, bool) or val is None:
        return None
    if isinstance(val, (int, float)):
        return float(val)
    if isinstance(val, str):
        try:
            return float(val)
        except ValueError:
            return None
    return None


def _price_state(
    rtype: str,
    state: dict[str, Any] | None,
    snap: PricingSnapshot,
    region: str,
) -> tuple[float | None, CostConfidence, str]:
    """Estimate monthly USD cost for a single resource state dict."""
    if state is None:
        return 0.0, CostConfidence.PRICED, ""

    if rtype == "aws_instance":
        it = str(state.get("instance_type") or "")
        hourly = snap.ec2_hourly.get(region, {}).get(it)
        if hourly is None:
            return None, CostConfidence.UNPRICED, f"Unknown EC2 instance type '{it}' in {region}"
        return round(hourly * HOURS_PER_MONTH, 2), CostConfidence.PRICED, f"{it} (${hourly:.4f}/h)"

    if rtype == "aws_launch_template":
        it = str(state.get("instance_type") or "")
        if not it:
            return None, CostConfidence.UNPRICED, "No instance_type specified on launch template"
        hourly = snap.ec2_hourly.get(region, {}).get(it)
        if hourly is None:
            return None, CostConfidence.UNPRICED, f"Unknown instance type '{it}' in {region}"
        return (
            round(hourly * HOURS_PER_MONTH, 2),
            CostConfidence.PARTIAL,
            f"1× {it} base rate (ASGs may launch multiple instances)",
        )

    if rtype == "aws_db_instance":
        cls = str(state.get("instance_class") or "")
        hourly = snap.rds_hourly.get(region, {}).get(cls)
        if hourly is None:
            return None, CostConfidence.UNPRICED, f"Unknown RDS instance class '{cls}' in {region}"
        multi_az = bool(state.get("multi_az", False))
        mult = 2.0 if multi_az else 1.0
        compute = hourly * HOURS_PER_MONTH * mult

        storage_gb = _as_float(state.get("allocated_storage")) or 0.0
        storage_type = str(state.get("storage_type") or "gp3").lower()
        gb_rate = snap.rds_storage_gb_month.get(region, {}).get(storage_type, 0.115)
        storage = storage_gb * gb_rate * mult

        engine = str(state.get("engine") or "db")
        # Note: SQL Server / Oracle licensing surcharges are not modeled
        conf = CostConfidence.PARTIAL if any(x in engine.lower() for x in ("oracle", "sqlserver")) else CostConfidence.PRICED
        az_label = "Multi-AZ" if multi_az else "Single-AZ"
        detail = f"{cls} {az_label} + {storage_gb:.0f} GB {storage_type}"
        if conf == CostConfidence.PARTIAL:
            detail += " (commercial DB licensing excluded)"
        return round(compute + storage, 2), conf, detail

    if rtype == "aws_ebs_volume":
        vtype = str(state.get("type") or "gp3").lower()
        size_gb = _as_float(state.get("size")) or 0.0
        gb_rate_opt = snap.ebs_gb_month.get(region, {}).get(vtype)
        if gb_rate_opt is None:
            return None, CostConfidence.UNPRICED, f"Unknown EBS volume type '{vtype}'"
        total = size_gb * gb_rate_opt
        detail_parts = [f"{size_gb:.0f} GB {vtype}"]

        iops = _as_float(state.get("iops"))
        if vtype == "gp3" and iops and iops > 3000:
            iops_rate = snap.ebs_iops_month.get(region, {}).get("gp3", 0.005)
            total += (iops - 3000) * iops_rate
            detail_parts.append(f"{iops:.0f} IOPS")
        elif vtype in {"io1", "io2"} and iops:
            iops_rate = snap.ebs_iops_month.get(region, {}).get(vtype, 0.065)
            total += iops * iops_rate
            detail_parts.append(f"{iops:.0f} IOPS")

        throughput = _as_float(state.get("throughput"))
        if vtype == "gp3" and throughput and throughput > 125:
            tp_rate = snap.ebs_throughput_mbps_month.get(region, {}).get("gp3", 0.04)
            total += (throughput - 125) * tp_rate
            detail_parts.append(f"{throughput:.0f} MB/s")

        return round(total, 2), CostConfidence.PRICED, ", ".join(detail_parts)

    if rtype == "aws_nat_gateway":
        hourly = snap.nat_gateway_hourly.get(region)
        if hourly is None:
            return None, CostConfidence.UNPRICED, f"Missing NAT Gateway rate for {region}"
        return (
            round(hourly * HOURS_PER_MONTH, 2),
            CostConfidence.PARTIAL,
            f"Hourly base (${hourly:.3f}/h); data processing excluded",
        )

    if rtype in {"aws_lb", "aws_alb"}:
        lb_type = str(state.get("load_balancer_type") or "application").lower()
        hourly = snap.lb_hourly.get(region, {}).get(lb_type)
        if hourly is None:
            return None, CostConfidence.UNPRICED, f"Unknown LB type '{lb_type}'"
        return (
            round(hourly * HOURS_PER_MONTH, 2),
            CostConfidence.PARTIAL,
            f"{lb_type} LB base (${hourly:.4f}/h); LCU usage excluded",
        )

    if rtype == "aws_eks_cluster":
        hourly = snap.eks_cluster_hourly.get(region)
        if hourly is None:
            return None, CostConfidence.UNPRICED, f"Missing EKS control plane rate for {region}"
        return (
            round(hourly * HOURS_PER_MONTH, 2),
            CostConfidence.PRICED,
            f"EKS control plane (${hourly:.2f}/h)",
        )

    if rtype == "aws_eks_node_group":
        instance_types = state.get("instance_types")
        it = str(instance_types[0]) if isinstance(instance_types, list) and instance_types else ""
        scaling = state.get("scaling_config")
        desired = 0
        if isinstance(scaling, list) and scaling and isinstance(scaling[0], dict):
            desired = int(_as_float(scaling[0].get("desired_size")) or 0)
        elif isinstance(scaling, dict):
            desired = int(_as_float(scaling.get("desired_size")) or 0)
        hourly = snap.ec2_hourly.get(region, {}).get(it) if it else None
        if hourly is None or desired <= 0:
            return None, CostConfidence.UNPRICED, "Missing instance_types or desired_size for node group"
        return (
            round(hourly * HOURS_PER_MONTH * desired, 2),
            CostConfidence.PARTIAL,
            f"{desired}× {it} desired capacity (autoscaling range not modeled)",
        )

    if rtype == "aws_elasticache_cluster":
        node_type = str(state.get("node_type") or "")
        num_nodes = int(_as_float(state.get("num_cache_nodes")) or 1)
        hourly = snap.elasticache_hourly.get(region, {}).get(node_type)
        if hourly is None:
            return None, CostConfidence.UNPRICED, f"Unknown ElastiCache node type '{node_type}' in {region}"
        return (
            round(hourly * HOURS_PER_MONTH * num_nodes, 2),
            CostConfidence.PRICED,
            f"{num_nodes}× {node_type} (${hourly:.3f}/h each)",
        )

    if rtype == "aws_eip":
        hourly = snap.public_ipv4_hourly.get(region)
        if hourly is None:
            return None, CostConfidence.UNPRICED, f"Missing public IPv4 rate for {region}"
        return (
            round(hourly * HOURS_PER_MONTH, 2),
            CostConfidence.PRICED,
            f"Public IPv4 address (${hourly:.3f}/h)",
        )

    return None, CostConfidence.UNPRICED, "Resource type not covered by cost engine v1."


def _combine_confidence(a: CostConfidence, b: CostConfidence) -> CostConfidence:
    if CostConfidence.UNPRICED in {a, b}:
        return CostConfidence.UNPRICED
    if CostConfidence.PARTIAL in {a, b}:
        return CostConfidence.PARTIAL
    return CostConfidence.PRICED


def _is_meaningfully_unpriced(ch: ResourceChange) -> bool:
    """Only report newly created or replaced resources that plausibly incur unmodeled AWS spend."""
    if ch.kind not in {ChangeKind.CREATE, ChangeKind.REPLACE}:
        return False
    return ch.type in USAGE_DRIVEN_REASONS or ch.type in SUPPORTED_PRICED_TYPES


def estimate_cost(
    plan: ParsedPlan,
    region: str | None = None,
    snapshot: PricingSnapshot | None = None,
) -> CostReport:
    snap = snapshot or load_pricing_snapshot()
    requested_region = region or plan.provider_region or "us-east-1"
    eff_region, exact_region = snap.resolve_region(requested_region)

    lines: list[CostLineItem] = []
    unpriced: list[UnpricedItem] = []
    total_before = 0.0
    total_after = 0.0

    for ch in plan.actionable_changes:
        if ch.type in SUPPORTED_PRICED_TYPES:
            before_state = None if ch.kind == ChangeKind.CREATE else ch.before
            after_state = None if ch.kind == ChangeKind.DELETE else ch.after

            b_cost, b_conf, b_detail = _price_state(ch.type, before_state, snap, eff_region)
            a_cost, a_conf, a_detail = _price_state(ch.type, after_state, snap, eff_region)

            conf = _combine_confidence(b_conf, a_conf)
            if conf == CostConfidence.UNPRICED:
                reason = a_detail or b_detail or "Could not match resource attributes to snapshot."
                unpriced.append(UnpricedItem(address=ch.address, type=ch.type, reason=reason))
                lines.append(
                    CostLineItem(
                        address=ch.address,
                        type=ch.type,
                        action=ch.kind,
                        monthly_before=None,
                        monthly_after=None,
                        delta=None,
                        confidence=CostConfidence.UNPRICED,
                        details=reason,
                        region=eff_region,
                    )
                )
                continue

            b_val = b_cost or 0.0
            a_val = a_cost or 0.0
            delta = round(a_val - b_val, 2)
            total_before += b_val
            total_after += a_val
            detail = a_detail if ch.kind != ChangeKind.DELETE else f"Removed: {b_detail}"
            if ch.kind == ChangeKind.UPDATE and b_detail != a_detail:
                detail = f"{b_detail} → {a_detail}"
            lines.append(
                CostLineItem(
                    address=ch.address,
                    type=ch.type,
                    action=ch.kind,
                    monthly_before=b_val,
                    monthly_after=a_val,
                    delta=delta,
                    confidence=conf,
                    details=detail,
                    region=eff_region,
                )
            )
        elif _is_meaningfully_unpriced(ch):
            reason = USAGE_DRIVEN_REASONS.get(ch.type, "Resource type not modeled in cost engine v1.")
            unpriced.append(UnpricedItem(address=ch.address, type=ch.type, reason=reason))

    # Sort priced lines by absolute delta descending, then unpriced
    lines.sort(key=lambda item: (item.delta is None, -abs(item.delta or 0.0), item.address))

    total_before = round(total_before, 2)
    total_after = round(total_after, 2)
    delta_total = round(total_after - total_before, 2)
    delta_pct = round((delta_total / total_before) * 100.0, 1) if total_before > 0 else None

    assumptions = [
        f"Region: {eff_region}"
        + ("" if exact_region else f" (fallback from {requested_region}, not in snapshot)"),
        f"Hours per month: {HOURS_PER_MONTH}",
        "Pricing model: On-Demand, Linux, Shared tenancy (no Spot, Savings Plans, or free tier)",
        "Usage-based costs (data transfer, requests, LCUs, Lambda invocations, S3 storage) are excluded",
    ]

    return CostReport(
        currency="USD",
        region=eff_region,
        hours_per_month=HOURS_PER_MONTH,
        monthly_before=total_before,
        monthly_after=total_after,
        delta=delta_total,
        delta_pct=delta_pct,
        snapshot_date=snap.generated_at,
        pricing_source=snap.source,
        assumptions=assumptions,
        lines=lines,
        unpriced=unpriced,
    )

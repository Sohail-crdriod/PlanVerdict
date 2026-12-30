"""Cost rules (PV-CST-001 through PV-CST-003)."""

from __future__ import annotations

from planverdict.models import ChangeKind, EvidenceItem, Finding, ResourceChange, Severity
from planverdict.rules import RuleContext, RuleSpec, plan_rule, rule


@plan_rule(
    id="PV-CST-001",
    category="cost",
    title="Estimated monthly cost increase exceeds threshold",
    severity=Severity.MEDIUM,
    rationale="Unexpected recurring spend can silently accumulate after merge unless surfaced during plan review.",
    remediation="Verify instance sizing, Multi-AZ settings, and NAT Gateway counts match expected load and budget.",
    false_positive_notes="Based on a static On-Demand snapshot (730 h/mo); Reserved Instances and Savings Plans are not reflected.",
)
def cost_increase_threshold(ctx: RuleContext, spec: RuleSpec) -> list[Finding]:
    cost = ctx.cost
    if cost.delta <= 0:
        return []
    abs_limit = ctx.config.cost.increase_abs_usd
    pct_limit = ctx.config.cost.increase_pct
    exceeds_abs = cost.delta >= abs_limit
    exceeds_pct = cost.delta_pct is not None and cost.delta_pct >= pct_limit
    if not (exceeds_abs or exceeds_pct):
        return []

    sev = Severity.HIGH if cost.delta >= max(abs_limit * 5, 500.0) else spec.severity
    pct_text = f" (+{cost.delta_pct:.1f}%)" if cost.delta_pct is not None else ""
    return [
        ctx.make_finding(
            spec,
            "(plan)",
            f"Estimated recurring spend increases by +${cost.delta:,.2f}/mo{pct_text} (${cost.monthly_before:,.2f} → ${cost.monthly_after:,.2f}/mo).",
            severity=sev,
            evidence=[
                EvidenceItem(
                    path="cost.monthly_usd",
                    before=f"${cost.monthly_before:,.2f}",
                    after=f"${cost.monthly_after:,.2f}",
                )
            ],
        )
    ]


@rule(
    id="PV-CST-002",
    category="cost",
    title="NAT Gateway created (always-on hourly cost)",
    severity=Severity.LOW,
    resource_types=["aws_nat_gateway"],
    rationale="Each NAT Gateway incurs a fixed hourly charge plus per-GB data processing fees, typically deployed one per Availability Zone.",
    remediation="Use VPC Gateway Endpoints for S3/DynamoDB to avoid data-processing charges, or consolidate to a single NAT Gateway in non-production environments.",
    references=["https://aws.amazon.com/vpc/pricing/"],
)
def nat_gateway_created(
    change: ResourceChange, ctx: RuleContext, spec: RuleSpec
) -> list[Finding]:
    if change.kind not in {ChangeKind.CREATE, ChangeKind.REPLACE}:
        return []
    return [
        ctx.make_finding(
            spec,
            change.address,
            "Creates an AWS NAT Gateway with always-on hourly charges plus per-GB data processing fees.",
            evidence=[EvidenceItem(path="subnet_id", before=None, after=change.safe_after("subnet_id"))],
        )
    ]


@plan_rule(
    id="PV-CST-003",
    category="cost",
    title="Plan contains unpriced resources (partial cost coverage)",
    severity=Severity.INFO,
    rationale="Cost estimates must never masquerade as complete when usage-driven or unsupported resources are present in the change set.",
    remediation="Review the Cost tab's unpriced list for services billed by requests, storage volume, or data transfer.",
)
def unpriced_resources_disclosure(ctx: RuleContext, spec: RuleSpec) -> list[Finding]:
    n = len(ctx.cost.unpriced)
    if n == 0:
        return []
    noun = "resource is" if n == 1 else "resources are"
    sample = ", ".join(u.type for u in ctx.cost.unpriced[:4])
    if n > 4:
        sample += f", +{n - 4} more"
    return [
        ctx.make_finding(
            spec,
            "(plan)",
            f"{n} changed {noun} not covered by the static price estimate ({sample}). Actual bills may be higher.",
            evidence=[
                EvidenceItem(
                    path="cost.unpriced_count",
                    before=None,
                    after=n,
                )
            ],
        )
    ]

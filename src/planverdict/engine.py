"""Pure review orchestration engine."""

from __future__ import annotations

from collections import Counter
from datetime import date
from typing import Any

from planverdict.config import PlanVerdictConfig
from planverdict.cost.engine import estimate_cost
from planverdict.cost.pricing import PricingSnapshot
from planverdict.graph import STATEFUL_RESOURCE_TYPES, build_plan_graph
from planverdict.models import (
    ChangeEntry,
    ChangeKind,
    ChangeSummary,
    ExpiredSuppressionNotice,
    Finding,
    PlanMetadata,
    ResourceChange,
    Review,
    Severity,
    SeverityCounts,
)
from planverdict.parser import parse_plan
from planverdict.rules import RuleContext, get_all_rules
from planverdict.scoring import compute_risk_score

TOOL_VERSION = "0.1.0"


def _apply_suppressions(
    findings: list[Finding],
    config: PlanVerdictConfig,
    today: date,
) -> tuple[list[Finding], list[Finding], list[ExpiredSuppressionNotice]]:
    active: list[Finding] = []
    suppressed: list[Finding] = []
    expired_notices: list[ExpiredSuppressionNotice] = []
    usable = []

    for s in config.suppressions:
        if s.expires is not None and s.expires < today:
            expired_notices.append(
                ExpiredSuppressionNotice(
                    rule=s.rule,
                    resource=s.resource,
                    reason=s.reason,
                    expires=s.expires,
                )
            )
        else:
            usable.append(s)

    for f in findings:
        matched = None
        for s in usable:
            if s.rule == f.rule_id and (s.resource is None or s.resource == f.resource):
                matched = s
                break
        if matched is not None:
            f.suppressed = True
            f.suppression_reason = matched.reason
            f.suppression_expires = matched.expires
            suppressed.append(f)
        else:
            active.append(f)
    return active, suppressed, expired_notices


def review(
    plan_json: dict[str, Any] | Any,
    config: PlanVerdictConfig | None = None,
    *,
    region: str | None = None,
    snapshot: PricingSnapshot | None = None,
    today: date | None = None,
) -> Review:
    """Pure review function: parse plan JSON, evaluate rules, estimate cost, build blast radius, score risk."""
    cfg = config or PlanVerdictConfig()
    eval_date = today or date.today()
    parsed = parse_plan(plan_json)

    eff_region = region or cfg.region or parsed.provider_region or "us-east-1"
    cost_report = estimate_cost(parsed, region=eff_region, snapshot=snapshot)
    plan_graph = build_plan_graph(parsed)

    changes_by_type: dict[str, list[ResourceChange]] = {}
    for ch in parsed.actionable_changes:
        changes_by_type.setdefault(ch.type, []).append(ch)

    ctx = RuleContext(
        plan=parsed,
        config=cfg,
        cost=cost_report,
        graph=plan_graph,
        changes_by_type=changes_by_type,
    )

    raw_findings: list[Finding] = []
    for spec in get_all_rules():
        if not cfg.is_rule_enabled(spec.id):
            continue
        override_sev = cfg.rule_severity(spec.id, spec.severity)
        if spec.is_plan_level:
            hits = spec.fn(ctx, spec)
        else:
            hits = []
            targets = (
                parsed.actionable_changes
                if "*" in spec.resource_types
                else [
                    ch
                    for rtype in spec.resource_types
                    for ch in changes_by_type.get(rtype, [])
                ]
            )
            for ch in targets:
                hits.extend(spec.fn(ch, ctx, spec))
        for h in hits:
            if override_sev != spec.severity and h.rule_id == spec.id:
                h.severity = override_sev
            raw_findings.append(h)

    # Sort findings by severity desc, then rule_id, then resource
    raw_findings.sort(key=lambda f: (-f.severity.rank, f.rule_id, f.resource))

    active_findings, suppressed_findings, expired_notices = _apply_suppressions(
        raw_findings, cfg, eval_date
    )

    risk = compute_risk_score(active_findings, parsed, cost_report, cfg.scoring)

    # Summary counts
    kind_counts = Counter(c.kind for c in parsed.changes if c.mode == "managed")
    read_count = sum(1 for c in parsed.changes if c.kind == ChangeKind.READ)
    summary = ChangeSummary(
        create=kind_counts.get(ChangeKind.CREATE, 0),
        update=kind_counts.get(ChangeKind.UPDATE, 0),
        delete=kind_counts.get(ChangeKind.DELETE, 0),
        replace=kind_counts.get(ChangeKind.REPLACE, 0),
        no_op=kind_counts.get(ChangeKind.NOOP, 0),
        read=read_count,
        unknown=kind_counts.get(ChangeKind.UNKNOWN, 0),
    )

    sev_counts = Counter(f.severity for f in active_findings)
    severity_counts = SeverityCounts(
        critical=sev_counts.get(Severity.CRITICAL, 0),
        high=sev_counts.get(Severity.HIGH, 0),
        medium=sev_counts.get(Severity.MEDIUM, 0),
        low=sev_counts.get(Severity.LOW, 0),
        info=sev_counts.get(Severity.INFO, 0),
    )

    change_entries = [
        ChangeEntry(
            address=ch.address,
            module_address=ch.module_address,
            type=ch.type,
            name=ch.name,
            kind=ch.kind,
            create_before_destroy=ch.create_before_destroy,
            action_reason=ch.action_reason,
            replace_paths=ch.replace_path_strings,
            dependent_count=len(plan_graph.impact.get(ch.address, [])),
            is_stateful=ch.type in STATEFUL_RESOURCE_TYPES,
        )
        for ch in parsed.actionable_changes
    ]
    change_entries.sort(key=lambda c: (c.address,))

    warnings: list[str] = []
    if parsed.errored:
        warnings.append("Terraform reported errored=true for this plan; results may be incomplete.")
    if parsed.drift:
        warnings.append(
            f"Drift detected on {len(parsed.drift)} resource(s) outside Terraform state."
        )
    if expired_notices:
        warnings.append(
            f"{len(expired_notices)} expired suppression(s) were ignored and findings re-enabled."
        )

    return Review(
        schema_version="1",
        tool_version=TOOL_VERSION,
        plan=PlanMetadata(
            terraform_version=parsed.terraform_version,
            format_version=parsed.format_version,
            region=cost_report.region,
            resources_total=len(parsed.changes),
            resources_changed=len(parsed.actionable_changes),
            errored=parsed.errored,
            drift_count=len(parsed.drift),
        ),
        summary=summary,
        severity_counts=severity_counts,
        risk=risk,
        findings=active_findings,
        suppressed_findings=suppressed_findings,
        expired_suppressions=expired_notices,
        changes=change_entries,
        drift=parsed.drift,
        cost=cost_report,
        graph=plan_graph,
        warnings=warnings,
    )

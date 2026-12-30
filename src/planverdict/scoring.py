"""Deterministic, fully itemized risk scoring."""

from __future__ import annotations

from collections import Counter

from planverdict.config import ScoringConfig
from planverdict.graph import STATEFUL_RESOURCE_TYPES
from planverdict.models import (
    ChangeKind,
    CostReport,
    Finding,
    ParsedPlan,
    RiskBand,
    RiskScore,
    ScoreContribution,
    Severity,
)


def _band_for_score(score: int) -> RiskBand:
    if score >= 75:
        return RiskBand.CRITICAL
    if score >= 50:
        return RiskBand.HIGH
    if score >= 25:
        return RiskBand.MODERATE
    return RiskBand.LOW


def compute_risk_score(
    findings: list[Finding],
    plan: ParsedPlan,
    cost: CostReport,
    cfg: ScoringConfig,
) -> RiskScore:
    """Compute a transparent 0-100 risk score with per-line contribution breakdown."""
    active_findings = [f for f in findings if not f.suppressed]
    counts: Counter[Severity] = Counter(f.severity for f in active_findings)

    weight_map = {
        Severity.CRITICAL: cfg.weights.critical,
        Severity.HIGH: cfg.weights.high,
        Severity.MEDIUM: cfg.weights.medium,
        Severity.LOW: cfg.weights.low,
        Severity.INFO: cfg.weights.info,
    }
    cap_map = {
        Severity.CRITICAL: cfg.caps.critical,
        Severity.HIGH: cfg.caps.high,
        Severity.MEDIUM: cfg.caps.medium,
        Severity.LOW: cfg.caps.low,
        Severity.INFO: cfg.caps.info,
    }

    breakdown: list[ScoreContribution] = []
    total = 0

    for sev in (Severity.CRITICAL, Severity.HIGH, Severity.MEDIUM, Severity.LOW):
        n = counts.get(sev, 0)
        if n == 0:
            continue
        raw = n * weight_map[sev]
        cap = cap_map[sev]
        pts = min(raw, cap)
        capped = raw > cap
        noun = "finding" if n == 1 else "findings"
        reason = f"{n} {sev.value} {noun} × {weight_map[sev]} pts"
        if capped:
            reason += f" (capped at {cap})"
        breakdown.append(
            ScoreContribution(
                label=f"{sev.value.title()} findings",
                reason=reason,
                points=pts,
                raw_points=raw,
                capped=capped,
            )
        )
        total += pts

    stateful_destructive = [
        c
        for c in plan.actionable_changes
        if c.type in STATEFUL_RESOURCE_TYPES and c.kind in {ChangeKind.DELETE, ChangeKind.REPLACE}
    ]
    if stateful_destructive:
        n = len(stateful_destructive)
        noun = "resource" if n == 1 else "resources"
        breakdown.append(
            ScoreContribution(
                label="Destructive stateful change",
                reason=f"{n} stateful {noun} deleted or replaced",
                points=cfg.destructive_bonus,
            )
        )
        total += cfg.destructive_bonus

    if cost.delta > cfg.cost_bonus_min_usd and (
        cost.monthly_before == 0
        or (cost.delta_pct is not None and cost.delta_pct > cfg.cost_bonus_min_pct)
    ):
        pct_text = (
            f"+{cost.delta_pct:.0f}%"
            if cost.delta_pct is not None
            else "new recurring spend"
        )
        breakdown.append(
            ScoreContribution(
                label="Significant cost increase",
                reason=f"+${cost.delta:,.2f}/mo ({pct_text})",
                points=cfg.cost_bonus,
            )
        )
        total += cfg.cost_bonus

    score = max(0, min(100, total))
    return RiskScore(
        score=score,
        band=_band_for_score(score),
        breakdown=breakdown,
    )

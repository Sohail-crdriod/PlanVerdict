"""Destructive and reliability rules (PV-DST-001 through PV-DST-004)."""

from __future__ import annotations

from planverdict.graph import STATEFUL_RESOURCE_TYPES
from planverdict.models import ChangeKind, EvidenceItem, Finding, ResourceChange, Severity
from planverdict.rules import RuleContext, RuleSpec, plan_rule, rule


@rule(
    id="PV-DST-001",
    category="destructive",
    title="Stateful resource will be deleted or replaced",
    severity=Severity.HIGH,
    resource_types=sorted(STATEFUL_RESOURCE_TYPES),
    rationale="Destroying or replacing a stateful resource risks permanent data loss and service downtime for every dependent workload.",
    remediation="Confirm snapshots/backups exist, verify whether an in-place change is possible, and consider lifecycle { prevent_destroy = true }.",
    references=["https://developer.hashicorp.com/terraform/language/meta-arguments/lifecycle"],
)
def stateful_delete_or_replace(
    change: ResourceChange, ctx: RuleContext, spec: RuleSpec
) -> list[Finding]:
    if change.kind not in {ChangeKind.DELETE, ChangeKind.REPLACE}:
        return []
    before = change.before or {}
    after = change.after or {}
    severity = spec.severity
    reasons: list[str] = []
    if before.get("deletion_protection") is False or after.get("deletion_protection") is False:
        severity = Severity.CRITICAL
        reasons.append("deletion_protection is false")
    if before.get("skip_final_snapshot") is True or after.get("skip_final_snapshot") is True:
        severity = Severity.CRITICAL
        reasons.append("skip_final_snapshot is true")

    action_text = "deleted" if change.kind == ChangeKind.DELETE else "destroyed and recreated"
    if change.kind == ChangeKind.REPLACE:
        order = "create-before-destroy" if change.create_before_destroy else "destroy-before-create"
        action_text = f"replaced ({order})"

    dep_count = len(ctx.graph.impact.get(change.address, []))
    msg = f"{change.type} '{change.address}' will be {action_text}."
    if change.replace_path_strings:
        msg += f" Forced by: {', '.join(change.replace_path_strings)}."
    if reasons:
        msg += f" Escalated to critical because {' and '.join(reasons)}."
    if dep_count:
        noun = "resource depends" if dep_count == 1 else "resources depend"
        msg += f" {dep_count} dependent {noun} on it."

    evidence = [
        change.evidence(p) for p in change.replace_path_strings
    ] or [
        EvidenceItem(path="actions", before=change.actions, after=action_text)
    ]
    return [
        ctx.make_finding(
            spec,
            change.address,
            msg,
            severity=severity,
            evidence=evidence,
            fix_snippet="lifecycle {\n  prevent_destroy = true\n}",
        )
    ]


@rule(
    id="PV-DST-002",
    category="destructive",
    title="Data-safety protection regressed",
    severity=Severity.HIGH,
    resource_types=["aws_db_instance", "aws_rds_cluster", "aws_dynamodb_table"],
    rationale="Disabling deletion protection, Multi-AZ failover, or backups removes safeguards that protect production data from accidental deletion or outages.",
    remediation="Keep deletion_protection = true, multi_az = true for production databases, non-zero backup retention, and skip_final_snapshot = false.",
)
def data_safety_regression(
    change: ResourceChange, ctx: RuleContext, spec: RuleSpec
) -> list[Finding]:
    if change.kind not in {ChangeKind.UPDATE, ChangeKind.REPLACE}:
        return []
    before = change.before or {}
    after = change.after or {}
    regressions: list[tuple[str, str]] = []
    evidence: list[EvidenceItem] = []

    if before.get("deletion_protection") is True and after.get("deletion_protection") is False:
        regressions.append(("deletion_protection", "disabled (true → false)"))
        evidence.append(change.evidence("deletion_protection"))

    if before.get("multi_az") is True and after.get("multi_az") is False:
        regressions.append(("multi_az", "disabled (true → false)"))
        evidence.append(change.evidence("multi_az"))

    if before.get("skip_final_snapshot") is not True and after.get("skip_final_snapshot") is True:
        regressions.append(("skip_final_snapshot", "enabled (will skip final snapshot on delete)"))
        evidence.append(change.evidence("skip_final_snapshot"))

    b_ret = before.get("backup_retention_period")
    a_ret = after.get("backup_retention_period")
    if isinstance(b_ret, int) and isinstance(a_ret, int) and a_ret < b_ret:
        note = "reduced to 0 (backups disabled)" if a_ret == 0 else f"reduced ({b_ret} → {a_ret} days)"
        regressions.append(("backup_retention_period", note))
        evidence.append(change.evidence("backup_retention_period"))

    if not regressions:
        return []
    summary = "; ".join(f"{k} {desc}" for k, desc in regressions)
    return [
        ctx.make_finding(
            spec,
            change.address,
            f"Data-safety regression detected: {summary}.",
            evidence=evidence,
            fix_snippet="deletion_protection     = true\nmulti_az                = true\nskip_final_snapshot     = false\nbackup_retention_period = 7",
        )
    ]


@rule(
    id="PV-DST-003",
    category="destructive",
    title="Resource replacement forced by attribute change",
    severity=Severity.INFO,
    resource_types=["*"],
    rationale="Explains exactly which immutable attributes forced Terraform to destroy and recreate a resource instead of updating it in place.",
    remediation="If replacement is unintended, revert the listed attribute change or check provider documentation for in-place migration paths.",
)
def replacement_explained(
    change: ResourceChange, ctx: RuleContext, spec: RuleSpec
) -> list[Finding]:
    if change.kind != ChangeKind.REPLACE:
        return []
    paths = change.replace_path_strings
    order = "create_before_destroy" if change.create_before_destroy else "destroy then create"
    if paths:
        msg = f"Replaced ({order}) due to changes in: {', '.join(paths)}."
        evidence = [change.evidence(p) for p in paths]
    else:
        reason = change.action_reason or "immutable change or taint"
        msg = f"Replaced ({order}); reason: {reason}."
        evidence = [EvidenceItem(path="action_reason", before=None, after=reason)]
    return [ctx.make_finding(spec, change.address, msg, evidence=evidence)]


@plan_rule(
    id="PV-DST-004",
    category="destructive",
    title="Large change set in a single plan",
    severity=Severity.MEDIUM,
    rationale="Large applies are harder to review thoroughly and increase the chance of cascading failures or partial-apply state drift.",
    remediation="Split unrelated changes into smaller, focused pull requests or separate Terraform state workspaces.",
    false_positive_notes="Initial environment bootstraps legitimately create many resources at once.",
)
def large_change_set(ctx: RuleContext, spec: RuleSpec) -> list[Finding]:
    count = len(ctx.plan.actionable_changes)
    threshold = ctx.config.large_change_threshold
    if count > threshold:
        return [
            ctx.make_finding(
                spec,
                "(plan)",
                f"This plan modifies {count} resources, exceeding the configured threshold of {threshold}.",
                evidence=[
                    EvidenceItem(
                        path="resources_changed",
                        before=f"threshold: {threshold}",
                        after=count,
                    )
                ],
            )
        ]
    return []

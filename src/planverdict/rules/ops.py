"""Operational hygiene rules (PV-OPS-001 through PV-OPS-003)."""

from __future__ import annotations

from planverdict.models import ChangeKind, EvidenceItem, Finding, ResourceChange, Severity
from planverdict.rules import RuleContext, RuleSpec, rule

TAGGABLE_TYPES = [
    "aws_instance",
    "aws_db_instance",
    "aws_rds_cluster",
    "aws_s3_bucket",
    "aws_ebs_volume",
    "aws_vpc",
    "aws_nat_gateway",
    "aws_lb",
    "aws_alb",
    "aws_eks_cluster",
    "aws_dynamodb_table",
    "aws_efs_file_system",
    "aws_elasticache_cluster",
]


@rule(
    id="PV-OPS-001",
    category="ops",
    title="Taggable resource is missing required tags",
    severity=Severity.LOW,
    resource_types=TAGGABLE_TYPES,
    rationale="Consistent tagging enables cost allocation, incident ownership lookup, and automated lifecycle policies.",
    remediation="Add the missing tag keys (configured via required_tags in planverdict.yml) to the resource or provider default_tags.",
    false_positive_notes="Provider-level default_tags are usually merged into tags_all; this rule checks both tags and tags_all.",
)
def missing_required_tags(
    change: ResourceChange, ctx: RuleContext, spec: RuleSpec
) -> list[Finding]:
    if change.kind == ChangeKind.DELETE:
        return []
    required = ctx.config.required_tags
    if not required:
        return []
    state = change.active_state()
    tags: dict[str, object] = {}
    for key in ("tags", "tags_all"):
        raw = state.get(key)
        if isinstance(raw, dict):
            tags.update(raw)
    missing = [t for t in required if not tags.get(t)]
    if not missing:
        return []
    snippet_lines = "\n".join(f'  {k} = "CHANGE_ME"' for k in missing)
    return [
        ctx.make_finding(
            spec,
            change.address,
            f"Missing required tag(s): {', '.join(missing)}.",
            evidence=[
                EvidenceItem(
                    path="tags",
                    before=change.safe_before("tags"),
                    after=f"missing: {', '.join(missing)}",
                )
            ],
            fix_snippet=f"tags = {{\n{snippet_lines}\n}}",
            pre_existing=change.kind == ChangeKind.UPDATE and not change.attr_changed("tags") and not change.attr_changed("tags_all"),
        )
    ]


@rule(
    id="PV-OPS-002",
    category="ops",
    title="CloudWatch log group has no retention period",
    severity=Severity.LOW,
    resource_types=["aws_cloudwatch_log_group"],
    rationale="Log groups without retention_in_days store logs indefinitely, causing quietly growing storage bills and compliance risk.",
    remediation="Set retention_in_days explicitly (for example, 30, 90, or 365 days depending on compliance requirements).",
    references=["https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/Working-with-log-groups-and-streams.html"],
)
def log_group_no_retention(
    change: ResourceChange, ctx: RuleContext, spec: RuleSpec
) -> list[Finding]:
    if change.kind == ChangeKind.DELETE:
        return []
    ret = change.active_state().get("retention_in_days")
    if ret is None or ret == 0:
        return [
            ctx.make_finding(
                spec,
                change.address,
                "CloudWatch log group sets no retention_in_days (logs are kept forever).",
                evidence=[change.evidence("retention_in_days")],
                fix_snippet="retention_in_days = 30",
                pre_existing=change.kind == ChangeKind.UPDATE and not change.attr_changed("retention_in_days"),
            )
        ]
    return []


@rule(
    id="PV-OPS-003",
    category="ops",
    title="DynamoDB table lacks point-in-time recovery",
    severity=Severity.LOW,
    resource_types=["aws_dynamodb_table"],
    rationale="Point-in-time recovery (PITR) provides continuous backups for up to 35 days, guarding against accidental writes or deletes.",
    remediation="Enable point_in_time_recovery { enabled = true } on production DynamoDB tables.",
    references=["https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/PointInTimeRecovery.html"],
)
def dynamodb_no_pitr(
    change: ResourceChange, ctx: RuleContext, spec: RuleSpec
) -> list[Finding]:
    if change.kind == ChangeKind.DELETE:
        return []
    pitr = change.active_state().get("point_in_time_recovery")
    enabled = False
    if isinstance(pitr, list) and pitr and isinstance(pitr[0], dict):
        enabled = pitr[0].get("enabled") is True
    elif isinstance(pitr, dict):
        enabled = pitr.get("enabled") is True
    if not enabled:
        return [
            ctx.make_finding(
                spec,
                change.address,
                "DynamoDB table does not have point_in_time_recovery enabled.",
                evidence=[
                    EvidenceItem(
                        path="point_in_time_recovery.enabled",
                        before=None,
                        after=False,
                    )
                ],
                fix_snippet="point_in_time_recovery {\n  enabled = true\n}",
                pre_existing=change.kind == ChangeKind.UPDATE and not change.attr_changed("point_in_time_recovery"),
            )
        ]
    return []

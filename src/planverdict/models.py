"""Core normalized domain models for PlanVerdict."""

from __future__ import annotations

from datetime import date
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field

SENSITIVE_MASK = "(sensitive)"
UNKNOWN_MASK = "(known after apply)"


class Severity(StrEnum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"

    @property
    def rank(self) -> int:
        return _SEVERITY_RANK[self]


_SEVERITY_RANK: dict[Severity, int] = {
    Severity.INFO: 0,
    Severity.LOW: 1,
    Severity.MEDIUM: 2,
    Severity.HIGH: 3,
    Severity.CRITICAL: 4,
}


class ChangeKind(StrEnum):
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    REPLACE = "replace"
    NOOP = "no-op"
    READ = "read"
    UNKNOWN = "unknown"


class RiskBand(StrEnum):
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    CRITICAL = "critical"


class CostConfidence(StrEnum):
    PRICED = "priced"
    PARTIAL = "partial"
    UNPRICED = "unpriced"


class EvidenceItem(BaseModel):
    path: str
    before: Any = None
    after: Any = None


class ResourceChange(BaseModel):
    """Normalized representation of one Terraform resource_changes entry."""

    address: str
    module_address: str = ""
    mode: str = "managed"
    type: str
    name: str
    index: int | str | None = None
    provider_name: str = ""
    actions: list[str] = Field(default_factory=list)
    kind: ChangeKind = ChangeKind.UNKNOWN
    create_before_destroy: bool = False
    action_reason: str | None = None
    replace_paths: list[list[str | int]] = Field(default_factory=list)
    deposed: bool = False

    # Raw values (used internally ONLY for rule evaluation on non-secret fields)
    # API responses and renderers must ONLY expose sanitized_before / sanitized_after.
    before: dict[str, Any] | None = Field(default=None, exclude=True)
    after: dict[str, Any] | None = Field(default=None, exclude=True)
    after_unknown: dict[str, Any] | bool | None = Field(default=None, exclude=True)
    before_sensitive: dict[str, Any] | bool | None = Field(default=None, exclude=True)
    after_sensitive: dict[str, Any] | bool | None = Field(default=None, exclude=True)

    # Pre-sanitized snapshots safe for all outputs
    sanitized_before: dict[str, Any] | None = None
    sanitized_after: dict[str, Any] | None = None

    @property
    def is_actionable(self) -> bool:
        return self.mode == "managed" and self.kind in {
            ChangeKind.CREATE,
            ChangeKind.UPDATE,
            ChangeKind.DELETE,
            ChangeKind.REPLACE,
        }

    @property
    def replace_path_strings(self) -> list[str]:
        out: list[str] = []
        for path in self.replace_paths:
            parts: list[str] = []
            for seg in path:
                if isinstance(seg, int):
                    parts.append(f"[{seg}]")
                elif parts:
                    parts.append(f".{seg}")
                else:
                    parts.append(str(seg))
            if parts:
                out.append("".join(parts))
        return out

    def active_state(self) -> dict[str, Any]:
        """Return sanitized-free dict for rule logic: after for create/update/replace, else before."""
        if self.kind == ChangeKind.DELETE:
            return self.before or {}
        return self.after or {}

    def safe_before(self, path: str) -> Any:
        return _get_nested(self.sanitized_before, path)

    def safe_after(self, path: str) -> Any:
        return _get_nested(self.sanitized_after, path)

    def evidence(self, path: str) -> EvidenceItem:
        return EvidenceItem(
            path=path,
            before=self.safe_before(path),
            after=self.safe_after(path),
        )

    def attr_changed(self, path: str) -> bool:
        """True if attribute changed between before and after (or resource created/replaced)."""
        if self.kind in {ChangeKind.CREATE, ChangeKind.REPLACE}:
            return True
        if self.kind == ChangeKind.UPDATE:
            return bool(_get_nested(self.before, path) != _get_nested(self.after, path))
        return False


def _get_nested(obj: dict[str, Any] | None, path: str) -> Any:
    if obj is None:
        return None
    cur: Any = obj
    for part in path.split("."):
        if isinstance(cur, dict):
            cur = cur.get(part)
        elif isinstance(cur, list) and part.isdigit():
            idx = int(part)
            cur = cur[idx] if 0 <= idx < len(cur) else None
        else:
            return None
    return cur


class DriftItem(BaseModel):
    address: str
    type: str
    name: str
    actions: list[str] = Field(default_factory=list)


class GraphNode(BaseModel):
    id: str
    label: str
    type: str
    module_address: str = ""
    action: ChangeKind
    mode: str = "managed"
    is_stateful: bool = False
    dependent_count: int = 0


class GraphEdge(BaseModel):
    source: str
    target: str


class PlanGraph(BaseModel):
    nodes: list[GraphNode] = Field(default_factory=list)
    edges: list[GraphEdge] = Field(default_factory=list)
    # Mapping of resource_address -> sorted list of dependent resource addresses
    impact: dict[str, list[str]] = Field(default_factory=dict)
    collapsed_hint: bool = False


class ParsedPlan(BaseModel):
    format_version: str
    terraform_version: str = "unknown"
    provider_region: str | None = None
    changes: list[ResourceChange] = Field(default_factory=list)
    drift: list[DriftItem] = Field(default_factory=list)
    errored: bool = False
    applyable: bool | None = None
    complete: bool | None = None
    dependencies: dict[str, set[str]] = Field(default_factory=dict, exclude=True)

    @property
    def actionable_changes(self) -> list[ResourceChange]:
        return [c for c in self.changes if c.is_actionable]


class Finding(BaseModel):
    rule_id: str
    category: str
    severity: Severity
    resource: str
    title: str
    message: str
    why_it_matters: str
    remediation: str
    evidence: list[EvidenceItem] = Field(default_factory=list)
    references: list[str] = Field(default_factory=list)
    fix_snippet: str | None = None
    pre_existing: bool = False
    suppressed: bool = False
    suppression_reason: str | None = None
    suppression_expires: date | None = None


class ExpiredSuppressionNotice(BaseModel):
    rule: str
    resource: str | None = None
    reason: str
    expires: date


class CostLineItem(BaseModel):
    address: str
    type: str
    action: ChangeKind
    monthly_before: float | None = None
    monthly_after: float | None = None
    delta: float | None = None
    confidence: CostConfidence
    details: str = ""
    region: str = "us-east-1"


class UnpricedItem(BaseModel):
    address: str
    type: str
    reason: str


class CostReport(BaseModel):
    currency: str = "USD"
    region: str = "us-east-1"
    hours_per_month: int = 730
    monthly_before: float = 0.0
    monthly_after: float = 0.0
    delta: float = 0.0
    delta_pct: float | None = None
    snapshot_date: str
    pricing_source: str
    assumptions: list[str] = Field(default_factory=list)
    lines: list[CostLineItem] = Field(default_factory=list)
    unpriced: list[UnpricedItem] = Field(default_factory=list)


class ScoreContribution(BaseModel):
    label: str
    reason: str
    points: int
    raw_points: int | None = None
    capped: bool = False


class RiskScore(BaseModel):
    score: int = Field(ge=0, le=100)
    band: RiskBand
    breakdown: list[ScoreContribution] = Field(default_factory=list)


class PlanMetadata(BaseModel):
    terraform_version: str
    format_version: str
    region: str
    resources_total: int
    resources_changed: int
    errored: bool = False
    drift_count: int = 0


class ChangeSummary(BaseModel):
    create: int = 0
    update: int = 0
    delete: int = 0
    replace: int = 0
    no_op: int = 0
    read: int = 0
    unknown: int = 0


class ChangeEntry(BaseModel):
    address: str
    module_address: str = ""
    type: str
    name: str
    kind: ChangeKind
    create_before_destroy: bool = False
    action_reason: str | None = None
    replace_paths: list[str] = Field(default_factory=list)
    dependent_count: int = 0
    is_stateful: bool = False


class SeverityCounts(BaseModel):
    critical: int = 0
    high: int = 0
    medium: int = 0
    low: int = 0
    info: int = 0


class Review(BaseModel):
    schema_version: str = "1"
    tool_version: str
    plan: PlanMetadata
    summary: ChangeSummary
    severity_counts: SeverityCounts
    risk: RiskScore
    findings: list[Finding] = Field(default_factory=list)
    suppressed_findings: list[Finding] = Field(default_factory=list)
    expired_suppressions: list[ExpiredSuppressionNotice] = Field(default_factory=list)
    changes: list[ChangeEntry] = Field(default_factory=list)
    drift: list[DriftItem] = Field(default_factory=list)
    cost: CostReport
    graph: PlanGraph
    warnings: list[str] = Field(default_factory=list)

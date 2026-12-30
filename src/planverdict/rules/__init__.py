"""Rule registry, metadata decorator, and execution context."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from planverdict.config import PlanVerdictConfig
from planverdict.models import (
    CostReport,
    EvidenceItem,
    Finding,
    ParsedPlan,
    PlanGraph,
    ResourceChange,
    Severity,
)


@dataclass
class RuleContext:
    plan: ParsedPlan
    config: PlanVerdictConfig
    cost: CostReport
    graph: PlanGraph
    changes_by_type: dict[str, list[ResourceChange]] = field(default_factory=dict)

    def make_finding(
        self,
        spec: RuleSpec,
        resource: str,
        message: str,
        *,
        severity: Severity | None = None,
        evidence: list[EvidenceItem] | None = None,
        fix_snippet: str | None = None,
        pre_existing: bool = False,
    ) -> Finding:
        return Finding(
            rule_id=spec.id,
            category=spec.category,
            severity=severity or spec.severity,
            resource=resource,
            title=spec.title,
            message=message,
            why_it_matters=spec.rationale,
            remediation=spec.remediation,
            evidence=evidence or [],
            references=list(spec.references),
            fix_snippet=fix_snippet,
            pre_existing=pre_existing,
        )


@dataclass(frozen=True)
class RuleSpec:
    id: str
    category: str
    title: str
    severity: Severity
    resource_types: tuple[str, ...]
    rationale: str
    remediation: str
    false_positive_notes: str = ""
    references: tuple[str, ...] = ()
    is_plan_level: bool = False
    fn: Any = None

    def to_metadata(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "category": self.category,
            "title": self.title,
            "severity": self.severity.value,
            "resource_types": list(self.resource_types),
            "rationale": self.rationale,
            "remediation": self.remediation,
            "false_positive_notes": self.false_positive_notes,
            "references": list(self.references),
            "scope": "plan" if self.is_plan_level else "resource",
        }


RuleFn = Callable[[ResourceChange, RuleContext, RuleSpec], list[Finding]]
PlanRuleFn = Callable[[RuleContext, RuleSpec], list[Finding]]


_REGISTRY: dict[str, RuleSpec] = {}
_LOADED = False


def rule(
    *,
    id: str,
    category: str,
    title: str,
    severity: Severity,
    resource_types: list[str] | tuple[str, ...],
    rationale: str,
    remediation: str,
    false_positive_notes: str = "",
    references: list[str] | tuple[str, ...] = (),
) -> Callable[[RuleFn], RuleFn]:
    def decorator(fn: RuleFn) -> RuleFn:
        _REGISTRY[id] = RuleSpec(
            id=id,
            category=category,
            title=title,
            severity=severity,
            resource_types=tuple(resource_types),
            rationale=rationale,
            remediation=remediation,
            false_positive_notes=false_positive_notes,
            references=tuple(references),
            is_plan_level=False,
            fn=fn,
        )
        return fn

    return decorator


def plan_rule(
    *,
    id: str,
    category: str,
    title: str,
    severity: Severity,
    rationale: str,
    remediation: str,
    false_positive_notes: str = "",
    references: list[str] | tuple[str, ...] = (),
) -> Callable[[PlanRuleFn], PlanRuleFn]:
    def decorator(fn: PlanRuleFn) -> PlanRuleFn:
        _REGISTRY[id] = RuleSpec(
            id=id,
            category=category,
            title=title,
            severity=severity,
            resource_types=(),
            rationale=rationale,
            remediation=remediation,
            false_positive_notes=false_positive_notes,
            references=tuple(references),
            is_plan_level=True,
            fn=fn,
        )
        return fn

    return decorator


def load_builtin_rules() -> None:
    global _LOADED
    if _LOADED:
        return
    # Import rule modules solely to populate _REGISTRY
    from planverdict.rules import cost, destructive, iam, ops, security  # noqa: F401

    _LOADED = True


def get_all_rules() -> list[RuleSpec]:
    load_builtin_rules()
    return sorted(_REGISTRY.values(), key=lambda r: r.id)


def get_rule(rule_id: str) -> RuleSpec | None:
    load_builtin_rules()
    return _REGISTRY.get(rule_id)

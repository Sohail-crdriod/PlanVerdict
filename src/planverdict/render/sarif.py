"""SARIF 2.1.0 renderer."""

from __future__ import annotations

import json
from typing import Any

from planverdict.models import Review, Severity
from planverdict.rules import get_all_rules

_LEVEL_MAP: dict[Severity, str] = {
    Severity.CRITICAL: "error",
    Severity.HIGH: "error",
    Severity.MEDIUM: "warning",
    Severity.LOW: "note",
    Severity.INFO: "note",
}


def render_sarif(review: Review) -> str:
    rules_meta = []
    for spec in get_all_rules():
        rules_meta.append(
            {
                "id": spec.id,
                "name": spec.title,
                "shortDescription": {"text": spec.title},
                "fullDescription": {"text": spec.rationale},
                "help": {"text": spec.remediation},
                "properties": {
                    "category": spec.category,
                    "severity": spec.severity.value,
                },
            }
        )

    results: list[dict[str, Any]] = []
    for f in review.findings:
        results.append(
            {
                "ruleId": f.rule_id,
                "level": _LEVEL_MAP[f.severity],
                "message": {"text": f"{f.message} Remediation: {f.remediation}"},
                "locations": [
                    {
                        "logicalLocations": [
                            {
                                "fullyQualifiedName": f.resource,
                                "kind": "resource",
                            }
                        ]
                    }
                ],
                "properties": {
                    "severity": f.severity.value,
                    "category": f.category,
                    "pre_existing": f.pre_existing,
                },
            }
        )

    sarif: dict[str, Any] = {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "PlanVerdict",
                        "version": review.tool_version,
                        "informationUri": "https://github.com/planverdict/planverdict",
                        "rules": rules_meta,
                    }
                },
                "results": results,
                "invocations": [
                    {
                        "executionSuccessful": True,
                        "properties": {
                            "note": "Terraform JSON plans do not include HCL source file line numbers; resource addresses are reported as logicalLocations."
                        },
                    }
                ],
            }
        ],
    }
    return json.dumps(sarif, indent=2)

"""IAM policy JSON parsing and wildcard-matching utilities."""

from __future__ import annotations

import fnmatch
import json
from typing import Any


def parse_policy_document(raw: Any) -> dict[str, Any] | None:
    """Parse an IAM policy document from a JSON string or dict."""
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, str):
        text = raw.strip()
        if not text:
            return None
        try:
            parsed = json.loads(text)
        except (ValueError, TypeError):
            return None
        return parsed if isinstance(parsed, dict) else None
    return None


def iter_statements(doc: dict[str, Any]) -> list[dict[str, Any]]:
    stmt = doc.get("Statement")
    if isinstance(stmt, dict):
        return [stmt]
    if isinstance(stmt, list):
        return [s for s in stmt if isinstance(s, dict)]
    return []


def as_string_list(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [str(v) for v in value if isinstance(v, str)]
    return []


def iam_match(pattern: str, target: str, *, case_sensitive: bool = False) -> bool:
    """Match an IAM action or resource using IAM wildcard semantics (* and ?)."""
    p = pattern if case_sensitive else pattern.lower()
    t = target if case_sensitive else target.lower()
    return fnmatch.fnmatchcase(t, p)


def statement_has_wildcard_action(stmt: dict[str, Any]) -> bool:
    actions = as_string_list(stmt.get("Action"))
    return any(a.strip() == "*" for a in actions)


def statement_has_service_wildcard(stmt: dict[str, Any]) -> list[str]:
    """Return service-level wildcards such as 's3:*', 'iam:*', 'ec2:*' (excluding bare '*')."""
    matched: list[str] = []
    for action in as_string_list(stmt.get("Action")):
        stripped = action.strip()
        if stripped != "*" and stripped.endswith(":*"):
            matched.append(stripped)
    return matched


def statement_targets_wildcard_resource(stmt: dict[str, Any]) -> bool:
    """Return True if Resource includes '*' (or NotResource is present on an Allow statement)."""
    if stmt.get("NotResource") is not None:
        return True
    resources = as_string_list(stmt.get("Resource"))
    return any(r.strip() == "*" for r in resources)


def statement_allows_all_principals(stmt: dict[str, Any]) -> bool:
    """Return True if Principal is '*' or includes '*' under AWS/Federated/etc."""
    principal = stmt.get("Principal")
    if principal == "*":
        return True
    if isinstance(principal, dict):
        for val in principal.values():
            if any(p.strip() == "*" for p in as_string_list(val)):
                return True
    return False


def statement_has_condition(stmt: dict[str, Any]) -> bool:
    cond = stmt.get("Condition")
    return isinstance(cond, dict) and len(cond) > 0


def matched_privesc_actions(stmt: dict[str, Any], dangerous_actions: tuple[str, ...]) -> list[str]:
    """Find privilege-escalation actions granted by an IAM statement (including wildcards/NotAction)."""
    if stmt.get("NotAction") is not None:
        not_actions = as_string_list(stmt.get("NotAction"))
        return [
            da
            for da in dangerous_actions
            if not any(iam_match(na, da, case_sensitive=False) for na in not_actions)
        ]

    actions = as_string_list(stmt.get("Action"))
    matched: list[str] = []
    has_broad = any(a.strip() == "*" or a.strip().endswith(":*") for a in actions)
    for da in dangerous_actions:
        if not has_broad and any(iam_match(a, da, case_sensitive=False) for a in actions):
            # Ignore pure '*' and pure service:* which are already caught by IAM-001/002
            matched.append(da)
    return matched

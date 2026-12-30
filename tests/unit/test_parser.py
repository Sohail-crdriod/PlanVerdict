"""Unit tests for plan parser, sanitizer, and Hypothesis fuzzing."""

from __future__ import annotations

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from planverdict.models import SENSITIVE_MASK, UNKNOWN_MASK, ChangeKind
from planverdict.parser import PlanParseError, parse_plan, sanitize_value


def test_parse_rejects_unsupported_major_version() -> None:
    with pytest.raises(PlanParseError) as exc:
        parse_plan({"format_version": "2.0", "resource_changes": []})
    assert exc.value.code == "unsupported_format_version"


def test_parse_rejects_missing_version() -> None:
    with pytest.raises(PlanParseError) as exc:
        parse_plan({"resource_changes": []})
    assert exc.value.code == "missing_format_version"


def test_parse_rejects_non_dict_root() -> None:
    with pytest.raises(PlanParseError) as exc:
        parse_plan(["not", "a", "dict"])
    assert exc.value.code == "invalid_root"


def test_parse_accepts_unknown_action_gracefully() -> None:
    parsed = parse_plan(
        {
            "format_version": "1.2",
            "resource_changes": [
                {
                    "address": "aws_instance.x",
                    "type": "aws_instance",
                    "name": "x",
                    "change": {"actions": ["future-action"], "before": None, "after": {}},
                }
            ],
        }
    )
    assert parsed.changes[0].kind == ChangeKind.UNKNOWN


def test_parse_replace_order_sets_create_before_destroy() -> None:
    cbd = parse_plan(
        {
            "format_version": "1.2",
            "resource_changes": [
                {
                    "address": "aws_instance.a",
                    "type": "aws_instance",
                    "name": "a",
                    "change": {"actions": ["create", "delete"], "before": {}, "after": {}},
                }
            ],
        }
    )
    assert cbd.changes[0].kind == ChangeKind.REPLACE
    assert cbd.changes[0].create_before_destroy is True

    dbc = parse_plan(
        {
            "format_version": "1.2",
            "resource_changes": [
                {
                    "address": "aws_instance.a",
                    "type": "aws_instance",
                    "name": "a",
                    "change": {"actions": ["delete", "create"], "before": {}, "after": {}},
                }
            ],
        }
    )
    assert dbc.changes[0].kind == ChangeKind.REPLACE
    assert dbc.changes[0].create_before_destroy is False


def test_sanitize_masks_sensitive_and_unknown() -> None:
    value = {
        "password": "super-secret-value",
        "nested": {"token": "tok-123", "public": "ok"},
        "items": ["secret-item", "open-item"],
    }
    sensitive = {
        "password": True,
        "nested": {"token": True},
        "items": [True, False],
    }
    unknown = {"arn": True}
    sanitized = sanitize_value(value, sensitive, unknown)
    assert sanitized["password"] == SENSITIVE_MASK
    assert sanitized["nested"]["token"] == SENSITIVE_MASK
    assert sanitized["nested"]["public"] == "ok"
    assert sanitized["items"] == [SENSITIVE_MASK, "open-item"]
    assert sanitized["arn"] == UNKNOWN_MASK


def test_parse_handles_deep_nesting_error() -> None:
    nested: dict[str, object] = {"leaf": 1}
    for _ in range(70):
        nested = {"child": nested}
    with pytest.raises(PlanParseError) as exc:
        parse_plan({"format_version": "1.2", "resource_changes": [], "extra": nested})
    assert exc.value.code == "nesting_too_deep"


@settings(max_examples=40, deadline=None)
@given(
    actions=st.lists(st.sampled_from(["create", "update", "delete", "no-op", "read", "weird"]), max_size=3),
    index=st.one_of(st.none(), st.integers(min_value=0, max_value=10), st.text(max_size=6)),
    before=st.one_of(st.none(), st.dictionaries(st.text(max_size=8), st.integers(), max_size=4)),
    after=st.one_of(st.none(), st.dictionaries(st.text(max_size=8), st.text(max_size=8), max_size=4)),
)
def test_parser_fuzz_never_crashes(
    actions: list[str],
    index: int | str | None,
    before: dict[str, int] | None,
    after: dict[str, str] | None,
) -> None:
    raw = {
        "format_version": "1.2",
        "resource_changes": [
            {
                "address": "aws_instance.fuzz",
                "type": "aws_instance",
                "name": "fuzz",
                "index": index,
                "change": {"actions": actions, "before": before, "after": after},
            }
        ],
    }
    parsed = parse_plan(raw)
    assert len(parsed.changes) == 1

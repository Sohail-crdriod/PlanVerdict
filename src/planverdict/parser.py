"""Terraform JSON plan parser, sanitizer, and reference extractor."""

from __future__ import annotations

import re
from typing import Any

from planverdict.models import (
    SENSITIVE_MASK,
    UNKNOWN_MASK,
    ChangeKind,
    DriftItem,
    ParsedPlan,
    ResourceChange,
)

MAX_RESOURCES = 5000
MAX_NESTING_DEPTH = 64

_INDEX_SUFFIX_RE = re.compile(r"\[[^\]]+\]$")


class PlanParseError(ValueError):
    """Structured error raised when a Terraform JSON plan cannot be parsed."""

    def __init__(self, code: str, message: str, hint: str = "") -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.hint = hint


def check_depth(obj: Any, max_depth: int = MAX_NESTING_DEPTH, _depth: int = 0) -> None:
    if _depth > max_depth:
        raise PlanParseError(
            code="nesting_too_deep",
            message=f"Plan JSON exceeds maximum nesting depth of {max_depth}.",
            hint="Ensure you are uploading a valid `terraform show -json` output.",
        )
    if isinstance(obj, dict):
        for v in obj.values():
            if isinstance(v, (dict, list)):
                check_depth(v, max_depth, _depth + 1)
    elif isinstance(obj, list):
        for item in obj:
            if isinstance(item, (dict, list)):
                check_depth(item, max_depth, _depth + 1)


def _classify_actions(actions: list[str]) -> tuple[ChangeKind, bool]:
    if actions == ["no-op"]:
        return ChangeKind.NOOP, False
    if actions == ["read"]:
        return ChangeKind.READ, False
    if actions == ["create"]:
        return ChangeKind.CREATE, False
    if actions == ["update"]:
        return ChangeKind.UPDATE, False
    if actions == ["delete"]:
        return ChangeKind.DELETE, False
    if actions == ["delete", "create"]:
        return ChangeKind.REPLACE, False
    if actions == ["create", "delete"]:
        return ChangeKind.REPLACE, True
    if not actions:
        return ChangeKind.NOOP, False
    return ChangeKind.UNKNOWN, False


def sanitize_value(
    value: Any,
    sensitive: Any = None,
    unknown: Any = None,
) -> Any:
    """Recursively mask sensitive values and mark unknown (known after apply) values."""
    if sensitive is True:
        return SENSITIVE_MASK
    if unknown is True:
        return UNKNOWN_MASK

    if isinstance(value, dict):
        sens_map = sensitive if isinstance(sensitive, dict) else {}
        unk_map = unknown if isinstance(unknown, dict) else {}
        keys = set(value.keys()) | set(unk_map.keys())
        result: dict[str, Any] = {}
        for k in value:
            result[k] = sanitize_value(value[k], sens_map.get(k), unk_map.get(k))
        for k in keys:
            if k not in result and unk_map.get(k) is True:
                result[k] = SENSITIVE_MASK if sens_map.get(k) is True else UNKNOWN_MASK
        return result

    if isinstance(value, list):
        sens_list = sensitive if isinstance(sensitive, list) else []
        unk_list = unknown if isinstance(unknown, list) else []
        out: list[Any] = []
        for i, item in enumerate(value):
            s = sens_list[i] if i < len(sens_list) else (sensitive if sensitive is True else None)
            u = unk_list[i] if i < len(unk_list) else (unknown if unknown is True else None)
            out.append(sanitize_value(item, s, u))
        return out

    return value


def _extract_region(raw: dict[str, Any]) -> str | None:
    """Best-effort extraction of AWS provider region from plan configuration."""
    config = raw.get("configuration")
    if not isinstance(config, dict):
        return None
    provider_cfg = config.get("provider_config")
    if not isinstance(provider_cfg, dict):
        return None
    for key, cfg in provider_cfg.items():
        if not isinstance(cfg, dict):
            continue
        name = str(cfg.get("name", key))
        if "aws" not in name.lower():
            continue
        expressions = cfg.get("expressions")
        if isinstance(expressions, dict):
            region_expr = expressions.get("region")
            if isinstance(region_expr, dict):
                const_val = region_expr.get("constant_value")
                if isinstance(const_val, str) and const_val.strip():
                    return const_val.strip()
    return None


def _base_address(address: str) -> str:
    return _INDEX_SUFFIX_RE.sub("", address)


def _normalize_ref(ref: str, module_prefix: str) -> str | None:
    """Convert a Terraform expression reference string into a resource base address."""
    if not ref or ref.startswith(("var.", "local.", "path.", "terraform.", "self.", "each.", "count.")):
        return None

    parts = ref.split(".")
    if ref.startswith("data."):
        if len(parts) < 3:
            return None
        target = ".".join(parts[:3])
    elif ref.startswith("module."):
        # e.g. module.vpc.vpc_id -> skip raw module output refs (resolved via module calls)
        if len(parts) >= 4 and parts[2] == "data" and len(parts) >= 5:
            target = ".".join(parts[:5])
        elif len(parts) >= 4 and parts[2].startswith("aws_"):
            target = ".".join(parts[:4])
        else:
            return None
    else:
        if len(parts) < 2:
            return None
        target = ".".join(parts[:2])

    target = _base_address(target)
    if module_prefix and not target.startswith("module."):
        target = f"{module_prefix}.{target}"
    return target


def _collect_expression_refs(obj: Any, out: set[str]) -> None:
    if isinstance(obj, dict):
        refs = obj.get("references")
        if isinstance(refs, list):
            for r in refs:
                if isinstance(r, str):
                    out.add(r)
        for v in obj.values():
            if isinstance(v, (dict, list)):
                _collect_expression_refs(v, out)
    elif isinstance(obj, list):
        for item in obj:
            if isinstance(item, (dict, list)):
                _collect_expression_refs(item, out)


def _extract_module_dependencies(
    module_cfg: dict[str, Any],
    module_prefix: str,
    deps: dict[str, set[str]],
    module_outputs_to_sources: dict[str, set[str]],
) -> None:
    resources = module_cfg.get("resources")
    if isinstance(resources, list):
        for res in resources:
            if not isinstance(res, dict):
                continue
            addr = res.get("address")
            if not isinstance(addr, str):
                continue
            full_addr = f"{module_prefix}.{addr}" if module_prefix and not addr.startswith("module.") else addr
            full_addr = _base_address(full_addr)

            raw_refs: set[str] = set()
            _collect_expression_refs(res.get("expressions"), raw_refs)
            for dep in res.get("depends_on") or []:
                if isinstance(dep, str):
                    raw_refs.add(dep)

            target_set = deps.setdefault(full_addr, set())
            for r in raw_refs:
                norm = _normalize_ref(r, module_prefix)
                if norm and norm != full_addr:
                    target_set.add(norm)
                elif r.startswith("module."):
                    # keep raw module output reference for later resolution
                    target_set.add(f"__modref__:{r}")

    outputs = module_cfg.get("outputs")
    if isinstance(outputs, dict) and module_prefix:
        for out_name, out_cfg in outputs.items():
            if not isinstance(out_cfg, dict):
                continue
            raw_refs = set()
            _collect_expression_refs(out_cfg.get("expression"), raw_refs)
            resolved: set[str] = set()
            for r in raw_refs:
                norm = _normalize_ref(r, module_prefix)
                if norm:
                    resolved.add(norm)
            if resolved:
                module_outputs_to_sources[f"{module_prefix}.{out_name}"] = resolved

    module_calls = module_cfg.get("module_calls")
    if isinstance(module_calls, dict):
        for call_name, call_cfg in module_calls.items():
            if not isinstance(call_cfg, dict):
                continue
            child_prefix = f"{module_prefix}.module.{call_name}" if module_prefix else f"module.{call_name}"
            child_mod = call_cfg.get("module")
            if isinstance(child_mod, dict):
                _extract_module_dependencies(child_mod, child_prefix, deps, module_outputs_to_sources)


def _extract_dependencies(raw: dict[str, Any]) -> dict[str, set[str]]:
    config = raw.get("configuration")
    if not isinstance(config, dict):
        return {}
    root_module = config.get("root_module")
    if not isinstance(root_module, dict):
        return {}

    deps: dict[str, set[str]] = {}
    module_outputs: dict[str, set[str]] = {}
    _extract_module_dependencies(root_module, "", deps, module_outputs)

    # Resolve module output references where possible
    resolved_deps: dict[str, set[str]] = {}
    for src, targets in deps.items():
        clean: set[str] = set()
        for t in targets:
            if t.startswith("__modref__:"):
                ref = t[len("__modref__:") :]
                for out_key, out_sources in module_outputs.items():
                    if ref == out_key or ref.startswith(f"{out_key}."):
                        clean.update(out_sources)
            else:
                clean.add(t)
        clean.discard(src)
        resolved_deps[src] = clean
    return resolved_deps


def _validate_format_version(raw: dict[str, Any]) -> str:
    fmt = raw.get("format_version")
    if not isinstance(fmt, str) or not fmt.strip():
        raise PlanParseError(
            code="missing_format_version",
            message="Missing or invalid 'format_version' field in plan JSON.",
            hint="Generate the plan with `terraform plan -out=tfplan && terraform show -json tfplan > plan.json`.",
        )
    fmt = fmt.strip()
    major = fmt.split(".", 1)[0]
    if major != "1":
        raise PlanParseError(
            code="unsupported_format_version",
            message=f"Unsupported Terraform plan format_version '{fmt}'. Only major version 1.x is supported.",
            hint="Regenerate the plan using a Terraform 1.x (or compatible OpenTofu) binary.",
        )
    return fmt


def parse_plan(raw: Any) -> ParsedPlan:
    """Validate and normalize a raw `terraform show -json` dictionary."""
    if not isinstance(raw, dict):
        raise PlanParseError(
            code="invalid_root",
            message="Plan JSON root must be an object.",
            hint="Paste the full JSON output produced by `terraform show -json tfplan`.",
        )

    check_depth(raw)
    format_version = _validate_format_version(raw)

    raw_changes = raw.get("resource_changes")
    if raw_changes is None:
        raw_changes = []
    if not isinstance(raw_changes, list):
        raise PlanParseError(
            code="invalid_resource_changes",
            message="'resource_changes' must be an array when present.",
            hint="Check that the JSON was not truncated or altered.",
        )

    if len(raw_changes) > MAX_RESOURCES:
        raise PlanParseError(
            code="too_many_resources",
            message=f"Plan contains {len(raw_changes)} resource changes, exceeding the limit of {MAX_RESOURCES}.",
            hint="Run PlanVerdict via CLI for very large monorepo plans.",
        )

    changes: list[ResourceChange] = []
    for entry in raw_changes:
        if not isinstance(entry, dict):
            continue
        address = entry.get("address")
        rtype = entry.get("type")
        name = entry.get("name")
        if not isinstance(address, str) or not isinstance(rtype, str) or not isinstance(name, str):
            continue

        change_obj = entry.get("change")
        if not isinstance(change_obj, dict):
            change_obj = {}

        raw_actions = change_obj.get("actions")
        actions = [str(a) for a in raw_actions] if isinstance(raw_actions, list) else []
        kind, cbd = _classify_actions(actions)

        before = change_obj.get("before") if isinstance(change_obj.get("before"), dict) else None
        after = change_obj.get("after") if isinstance(change_obj.get("after"), dict) else None
        after_unknown = change_obj.get("after_unknown")
        before_sensitive = change_obj.get("before_sensitive")
        after_sensitive = change_obj.get("after_sensitive")

        raw_replace_paths = change_obj.get("replace_paths")
        replace_paths: list[list[str | int]] = []
        if isinstance(raw_replace_paths, list):
            for p in raw_replace_paths:
                if isinstance(p, list):
                    replace_paths.append([seg for seg in p if isinstance(seg, (str, int))])

        index_val = entry.get("index")
        if not isinstance(index_val, (int, str)):
            index_val = None

        raw_reason = entry.get("action_reason")
        action_reason = str(raw_reason) if isinstance(raw_reason, str) and raw_reason else None

        sanitized_before = (
            sanitize_value(before, before_sensitive, None) if before is not None else None
        )
        sanitized_after = (
            sanitize_value(after, after_sensitive, after_unknown) if after is not None else None
        )
        if not isinstance(sanitized_before, dict):
            sanitized_before = None
        if not isinstance(sanitized_after, dict):
            sanitized_after = None

        changes.append(
            ResourceChange(
                address=address,
                module_address=str(entry.get("module_address") or ""),
                mode=str(entry.get("mode") or "managed"),
                type=rtype,
                name=name,
                index=index_val,
                provider_name=str(entry.get("provider_name") or ""),
                actions=actions,
                kind=kind,
                create_before_destroy=cbd,
                action_reason=action_reason,
                replace_paths=replace_paths,
                deposed=bool(entry.get("deposed")),
                before=before,
                after=after,
                after_unknown=after_unknown if isinstance(after_unknown, (dict, bool)) else None,
                before_sensitive=(
                    before_sensitive if isinstance(before_sensitive, (dict, bool)) else None
                ),
                after_sensitive=(
                    after_sensitive if isinstance(after_sensitive, (dict, bool)) else None
                ),
                sanitized_before=sanitized_before,
                sanitized_after=sanitized_after,
            )
        )

    drift: list[DriftItem] = []
    raw_drift = raw.get("resource_drift")
    if isinstance(raw_drift, list):
        for d in raw_drift:
            if not isinstance(d, dict):
                continue
            d_addr = d.get("address")
            d_type = d.get("type")
            d_name = d.get("name")
            d_change_raw = d.get("change")
            d_change: dict[str, Any] = d_change_raw if isinstance(d_change_raw, dict) else {}
            if isinstance(d_addr, str) and isinstance(d_type, str) and isinstance(d_name, str):
                raw_d_actions = d_change.get("actions")
                d_actions = [str(a) for a in raw_d_actions] if isinstance(raw_d_actions, list) else []
                drift.append(DriftItem(address=d_addr, type=d_type, name=d_name, actions=d_actions))

    tf_version = raw.get("terraform_version")
    return ParsedPlan(
        format_version=format_version,
        terraform_version=str(tf_version) if isinstance(tf_version, str) and tf_version else "unknown",
        provider_region=_extract_region(raw),
        changes=changes,
        drift=drift,
        errored=bool(raw.get("errored", False)),
        applyable=raw.get("applyable") if isinstance(raw.get("applyable"), bool) else None,
        complete=raw.get("complete") if isinstance(raw.get("complete"), bool) else None,
        dependencies=_extract_dependencies(raw),
    )

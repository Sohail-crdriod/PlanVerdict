# ADR 0001: Terraform Plan JSON vs Raw HCL

- **Date:** 2026-12-21
- **Status:** Accepted

## Context

Infrastructure policies can be evaluated against raw HCL files or against `terraform show -json` plan output.

## Decision

Consume Terraform plan JSON (`format_version` major `1`, verified against HashiCorp's JSON Output Format docs).

## Consequences

- **Pros:** Variables, modules, `count`/`for_each`, and concrete before/after values are already resolved; `replace_paths` reveals exact attributes forcing replacement.
- **Cons:** Callers must run `terraform plan` first, and plan JSON omits HCL source line numbers (so SARIF reports logical resource addresses).

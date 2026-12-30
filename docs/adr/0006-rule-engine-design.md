# ADR 0006: Pure Decorator-Based Rule Engine

- **Date:** 2026-12-21
- **Status:** Accepted

## Context

Reviewed similar open-source tools including `readtheplan` (local deterministic plan-risk gate emitting proceed/warn/block tiers), `pyrrho` (adversarial prior-state comparison), and broader scanners (Checkov, Trivy). PlanVerdict avoids copying their rule names, scoring numbers, wording, or layout.

## Decision

Implement rules as pure functions registered with `@rule` / `@plan_rule` decorators declaring metadata (`id`, `category`, `title`, `severity`, `resource_types`, `rationale`, `remediation`, `false_positive_notes`, `references`). The registry serves as the single source of truth for execution, CLI `rules`, `/api/rules`, `docs/rules.md`, and the web `/rules` catalog.

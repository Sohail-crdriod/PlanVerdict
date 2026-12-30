# ADR 0002: Stateless Hosted API and Privacy Model

- **Date:** 2026-12-21
- **Status:** Accepted

## Decision

The hosted web API (`api/index.py`) is strictly stateless: no database, no accounts, no history links, and no request-body logging. Responses set `Cache-Control: no-store`. Sensitive values flagged in `before_sensitive` / `after_sensitive` are masked as `"(sensitive)"` before rules, renderers, or JSON serialization emit output. The browser trims `prior_state`, `planned_values`, and `variables` by default before sending.

## Consequences

Users can safely explore sample and non-sensitive plans without creating accounts. For private production plans, docs recommend the CLI, Docker image, or GitHub Action.

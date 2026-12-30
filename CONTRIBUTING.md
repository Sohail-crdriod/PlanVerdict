# Contributing to PlanVerdict

Contributions are welcome — especially bug fixes, false-positive reports, pricing-parser improvements, and well-tested rules.

## Local Setup

```bash
# Python engine + API
uv sync --extra dev
uv run pytest

# Web UI
npm install
npm run dev
```

## Quality Checks

Before opening a pull request:

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy src/
uv run pytest --cov=src/planverdict --cov-report=term-missing
npm run lint
npm run typecheck
npm run build
```

## Adding a Rule

1. Choose the appropriate module under `src/planverdict/rules/` (`security.py`, `iam.py`, `destructive.py`, `cost.py`, or `ops.py`).
2. Decorate your function with `@rule(...)`, filling out `id`, `category`, `title`, `severity`, `resource_types`, `rationale`, `remediation`, `false_positive_notes`, and `references`.
3. Add **at least one positive and one negative test fixture** in `tests/unit/`.
4. Regenerate rule documentation and web catalog data:
   ```bash
   uv run python scripts/generate_rule_docs.py
   ```
5. Never echo raw sensitive values; always read from `change.sanitized_before` / `change.sanitized_after` or use `change.get_evidence(...)`.

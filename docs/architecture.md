# Architecture

PlanVerdict is designed around a single pure Python package (`planverdict`) with no network calls, no database, and no side effects.

## Data Flow

1. **Input normalization (`parser.py`)**: Validates `format_version` major version `1`, enforces resource count (`5,000`) and nesting depth (`64`), classifies actions into `ChangeKind`, extracts expression references, and masks sensitive values into `sanitized_before` / `sanitized_after`.
2. **Cost estimation (`cost/engine.py`)**: Computes before/after monthly USD totals from a lazily loaded static JSON snapshot (`pricing_snapshot.json`), marking each line as `priced`, `partial`, or `unpriced`.
3. **Blast radius (`graph.py`)**: Builds a directed `networkx` graph where edge `A → B` means `A` depends on `B`. For deleted/replaced resources (and updated shared infra), computes `nx.ancestors` as downstream dependents.
4. **Rule engine (`rules/*`)**: Dispatches registered `@rule` functions by resource type (plus `@plan_rule` functions for whole-plan checks).
5. **Suppressions & overrides (`engine.py`, `config.py`)**: Applies per-rule severity overrides, enable/disable toggles, and expiring audited suppressions.
6. **Risk scoring (`scoring.py`)**: Produces a deterministic 0–100 score and an itemized breakdown of contributions.
7. **Renderers (`render/*`)**: Serializes `Review` into JSON, Markdown (GitHub PR comment), SARIF 2.1.0, or Rich terminal output.

## Delivery Surfaces

- **Web workspace (`app/`, `components/`)**: Next.js App Router calling the stateless FastAPI function (`api/index.py`).
- **CLI (`src/planverdict/cli.py`)**: Typer CLI installed as `planverdict`.
- **GitHub Action (`action.yml`)**: Composite action posting/updating sticky PR comments and optional SARIF output.
- **Docker (`Dockerfile`)**: Multi-stage slim non-root container image.

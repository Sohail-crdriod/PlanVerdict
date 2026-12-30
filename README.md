# PlanVerdict

> Paste a `terraform show -json` plan. Get a pre-merge review in seconds: what is risky, what is destructive, what it will cost, and what depends on it.

PlanVerdict is a stateless, explainable change-review engine for Terraform JSON plans. It ships as a **CLI**, **GitHub Action**, **Docker image**, and **FastAPI + Next.js web workspace** — all powered by a single pure Python package (`planverdict`).

- **No accounts, no database, no LLM calls, no cloud credentials.**
- **Sensitive values masked everywhere** (`before_sensitive` / `after_sensitive` → `"(sensitive)"`).
- **26 explainable rules** across security, IAM, destructive changes, cost, and operations.
- **Monthly AWS cost delta** from a dated static Price List snapshot (`us-east-1`, `eu-west-1`, `ap-south-1`), with unpriced resources explicitly disclosed.
- **Dependency blast radius** inferred from Terraform configuration references.

## Why This Exists (and Honest Alternatives)

Infrastructure reviews usually happen on raw text diffs, where a database replacement, wildcard IAM policy, or expensive NAT Gateway can hide in hundreds of lines of output. PlanVerdict reviews *the change* with risk, blast-radius, and cost context.

PlanVerdict does not claim to be the first or only tool in this space:

| Tool | Focus | How PlanVerdict compares |
|---|---|---|
| **Checkov / Trivy / KICS** | Broad IaC policy scanning (1,000+ rules) | They answer "is this misconfigured?". PlanVerdict focuses on change-level risk, forced replacements, blast radius, and cost delta. It complements rather than replaces them. |
| **Infracost** | Production-grade cloud cost estimation | PlanVerdict includes a lightweight, static cost-delta signal; it is not a full cost-estimation product. |
| **readtheplan / PreApply / pyrrho** | Small open-source Terraform plan reviewers | Similar CLI-first tools with risk scoring and deletion checks. PlanVerdict adds a hosted no-install web demo, IAM policy escalation checks, a static dollar cost delta with unpriced disclosure, and an itemized score breakdown. |

## Quickstart

### 1. Generate a plan JSON

```bash
terraform plan -out=tfplan
terraform show -json tfplan > plan.json
```

### 2. Review with the CLI

```bash
uv tool install .
planverdict review plan.json
planverdict review plan.json --format markdown > pr-comment.md
planverdict review plan.json --format sarif > results.sarif
planverdict review plan.json --format json --fail-on high
```

### 3. Run with Docker

```bash
docker build -t planverdict:local .
docker run --rm -v "$PWD:/work" planverdict:local review /work/plan.json
```

### 4. GitHub Action

```yaml
- uses: ./
  with:
    plan-json: plan.json
    fail-on: high
    comment: "true"
    sarif: "false"
```

## Architecture

```
Browser (Next.js App Router) ──► POST /api/review (stateless FastAPI)
                                          │
                                          ▼
         planverdict (pure Python: parser → cost + graph → rules → score → renderers)
                                          ▲
                     CLI  ·  Docker  ·  GitHub Action  ·  Web UI
```

Every output format (`json`, `markdown`, `sarif`, `terminal`) and every delivery surface imports the same pure `review(plan_json, config)` function.

## Risk Score Formula

```
score = clamp(0, 100,
    sum(severity_weight[f.severity], capped per severity)
  + destructive_bonus   # +25 if any stateful resource is deleted or replaced
  + cost_bonus          # +10 if monthly delta > $50 and (> +50% or from $0)
)
```

Weights: `Critical 35 (cap 70)` · `High 18 (cap 54)` · `Medium 7 (cap 21)` · `Low 2 (cap 8)` · `Info 0`.  
Bands: `0–24 Low` · `25–49 Moderate` · `50–74 High` · `75–100 Critical`.

## Cost Estimation & Limitations

- Uses a static snapshot (`src/planverdict/cost/data/pricing_snapshot.json`, dated inside the file) covering `us-east-1`, `eu-west-1`, and `ap-south-1`.
- Models **On-Demand, Linux, Shared tenancy, 730 h/month** rates for EC2, Launch Templates, RDS, EBS, NAT Gateways, ALB/NLB/GWLB, EKS control plane & node groups, ElastiCache, and public IPv4 / Elastic IPs.
- Usage-based costs (S3 storage/requests, Lambda invocations, data transfer, LCU usage, DynamoDB RCUs/WCUs, CloudWatch ingestion) are **never** silently reported as `$0`; they appear in `unpriced`.
- Refresh from the official AWS Price List Bulk API with `uv run python scripts/build_pricing.py`.

## Privacy & Security

See [SECURITY.md](SECURITY.md). The hosted API is stateless, caps payload size (4 MB) and resource count (5,000), never logs request bodies, and masks `*_sensitive` values. Because non-sensitive-marked attributes can still contain secrets, use the CLI, Docker image, or GitHub Action for private production plans.

## Development

```bash
# Python engine & API
uv sync --extra dev
uv run python scripts/generate_samples.py
uv run python scripts/generate_rule_docs.py
uv run ruff check .
uv run mypy src/
uv run pytest --cov=src/planverdict

# Web UI (Next.js)
npm install
npm run dev
```

See [docs/rules.md](docs/rules.md), [docs/architecture.md](docs/architecture.md), [docs/limitations.md](docs/limitations.md), and `docs/adr/`.

## License

MIT — see [LICENSE](LICENSE).

<div align="center">

# PlanVerdict

**Review Terraform plans for data loss, security risks, and AWS cost changes before deployment.**

**[Open live demo](https://planverdict.vercel.app/)** · [Try the database review](https://planverdict.vercel.app/review?sample=prod-db-replacement)

[Quick start](#quick-start) · [Review walkthrough](#review-walkthrough) · [Architecture](#architecture) · [Demo files](https://github.com/Sohail-crdriod/PlanVerdict/raw/refs/heads/master/public/demos/PlanVerdict.zip) · [One-page guide](https://github.com/Sohail-crdriod/PlanVerdict/raw/refs/heads/master/public/PlanVerdict-guide.docx)

</div>

![PlanVerdict home page with three sample plans](docs/screenshots/overview.png)

A database rename can look harmless in a pull request. The Terraform plan might tell a different story. In the [production database example](samples/prod-db-replacement.json), Terraform would destroy the old database before creating its replacement. PlanVerdict identifies the field responsible, traces **six dependent resources**, and estimates **$544.04 more per month** for the resources it can price.

PlanVerdict reads Terraform's JSON output. It never applies changes or needs AWS credentials. The web workspace, command line, Docker image, and GitHub Action all use the same Python review engine.

## Quick start

[Run the live demo](https://planverdict.vercel.app/) without installing anything. Choose **Try live demo** to inspect a database replacement, then open **Findings** or **Cost** to explore its impact. Use sample data on the public site and keep confidential plans local.

### Compare two plans in the terminal

With [uv](https://docs.astral.sh/uv/) and Python 3.12 or newer, run the bundled examples without setting up Terraform or an AWS account.

```bash
git clone https://github.com/Sohail-crdriod/PlanVerdict.git
cd PlanVerdict
uv sync --extra dev
uv run planverdict review public/demos/01-public-ssh.json --fail-on none
uv run planverdict review public/demos/02-private-ssh.json --fail-on none
```

The first plan allows SSH connections from any IPv4 address. The second limits access to a private subnet. The score drops from **35 to 0**. A zero means the configured checks found no issues. It cannot guarantee a safe deployment.

### Open the web workspace

From the cloned repository, start the API in one terminal.

```bash
uv run uvicorn api.index:app --host 127.0.0.1 --port 8000
```

In another terminal, use Node.js 22 to start the frontend.

```bash
npm ci
npm run dev
```

Open [localhost:3000](http://localhost:3000) and select **Try live demo**. To compare your own examples, unzip the [five demo plans](https://github.com/Sohail-crdriod/PlanVerdict/raw/refs/heads/master/public/demos/PlanVerdict.zip) and upload one JSON file at a time.

| Demo | What to look for | Risk score |
| --- | --- | ---: |
| [Database replacement](samples/prod-db-replacement.json) | A forced replacement with deletion protection disabled | 100 |
| [Public server](samples/open-bastion.json) | SSH and PostgreSQL ports open to the internet | 86 |
| [Public SSH](public/demos/01-public-ssh.json) | A single security group rule allowing access from anywhere | 35 |
| [Restricted SSH](public/demos/02-private-ssh.json) | The same rule limited to a private network | 0 |
| [Smaller instance](samples/clean-change.json) | An estimated monthly saving of $9.34 | 0 |

## Review walkthrough

### 1. Find the change that creates risk

In **Findings**, expand a warning to see the before and after values, why the change matters, and a suggested fix. Here the database identifier changes from `prod-orders-db` to `prod-orders-db-v2`. A reviewer can ask whether replacement is intentional and whether a recovery plan exists.

![Critical database replacement finding with score, remediation, and identifier change](docs/screenshots/review.png)

### 2. Trace what depends on the database

The **Impact map** opens with the database selected. Switch between **Architecture** and **Plan impact** to see how a change could spread. Red marks flagged resources, orange shows possible downstream effects, and green means no warning was found. Select a server to trace its own connections. The graph follows references in Terraform configuration. Connections that exist only at runtime may be missing.

![Dependency graph with the database selected and downstream resources highlighted](docs/screenshots/dependencies.png)

### 3. Check the monthly estimate

In **Cost**, the priced portion rises from **$412.82 to $956.86 per month**. The report flags one excluded resource so reviewers can investigate costs outside the estimate.

![AWS cost comparison with an increase of $544.04 per month and a partial coverage warning](docs/screenshots/cost.png)

## Architecture

```mermaid
flowchart LR
    Web[Next.js workspace] -->|Plan JSON| API[FastAPI]
    API --> Engine[Python review engine]
    Docker[Docker] --> CLI[Command line]
    Action[GitHub Action] --> CLI
    CLI --> Engine
    Engine --> Report[Structured review]
    Report --> UI[Interactive results]
    Report --> Files[Terminal, Markdown, JSON, SARIF]
```

1. The [parser](src/planverdict/parser.py) reads planned actions, before and after values, and fields marked sensitive.
2. The [graph builder](src/planverdict/graph.py) traces dependencies. The [cost engine](src/planverdict/cost/engine.py) compares recurring AWS charges using a bundled pricing snapshot.
3. The [review engine](src/planverdict/engine.py) runs [26 rules](docs/rules.md) covering destructive changes, security, access permissions, operations, and cost.
4. The [scoring function](src/planverdict/scoring.py) itemizes each contribution. The workspace and report formats use the same result.

<details>
<summary><strong>How the default score works</strong></summary>

| Finding severity | Points each | Maximum contribution |
| --- | ---: | ---: |
| Critical | 35 | 70 |
| High | 18 | 54 |
| Medium | 7 | 21 |
| Low | 2 | 8 |
| Informational | 0 | 0 |

Deleting or replacing a stateful resource adds 25 points once. A monthly increase over $50 adds 10 points if it also exceeds 50% or starts from zero. The total is capped at 100.

The bands are low (0–24), moderate (25–49), high (50–74), and critical (75–100). A single critical finding can therefore produce a moderate overall score. The CLI option `--fail-on high` checks **individual finding severity**.

</details>

## Review your own infrastructure

> [!IMPORTANT]
> Terraform plans can contain secrets. Keep plan files out of version control. The web workspace sends data to the API, which processes requests without a database and masks values Terraform marks sensitive. Unmarked secrets can remain visible. Use the local CLI for confidential plans.

In your Terraform project, export the plan and run the CLI installed from the cloned repository with `uv tool install /path/to/PlanVerdict`.

```bash
terraform plan -out=tfplan
terraform show -json tfplan > plan.json
planverdict review plan.json
planverdict review plan.json --format markdown --fail-on none > pr-comment.md
planverdict review plan.json --format sarif --fail-on none > results.sarif
planverdict review plan.json --format json --fail-on high
```

<details>
<summary><strong>Docker and GitHub Actions</strong></summary>

Build the image from the repository root and review a bundled sample.

```bash
docker build -t planverdict:local .
docker run --rm -v "$PWD/samples:/plans:ro" planverdict:local review /plans/clean-change.json
```

In a GitHub Actions job, add this step after generating `plan.json`. Pin the action to a reviewed commit SHA for production workflows.

```yaml
- name: Review Terraform plan
  uses: Sohail-crdriod/PlanVerdict@master
  with:
    plan-json: plan.json
    fail-on: high
    sarif: "true"
```

See the [action inputs and outputs](action.yml) and [example configuration](planverdict.example.yml).

</details>

## Scope and limitations

- **Pricing** uses a [dated snapshot](src/planverdict/cost/data/pricing_snapshot.json) for `us-east-1`, `eu-west-1`, and `ap-south-1`. Estimates assume 730 hours per month. Actual bills depend on usage, discounts, and services outside the model.
- **Coverage** focuses on AWS. Rules can only evaluate information available in the plan. Check [known limitations](docs/limitations.md) before using the results as a deployment gate.
- **Web uploads** are limited to 4 MB. See the [security policy](SECURITY.md) for data handling and reporting instructions.

## Development

```bash
uv sync --extra dev
uv run pytest --cov=src/planverdict
uv run ruff check .
uv run mypy src/
npm ci
npm run typecheck
npm run build
```

Refresh the sample plans with `uv run python scripts/generate_samples.py`, then rebuild the paired SSH plans and demo ZIP with `uv run python scripts/build_demos.py`.

[Architecture notes](docs/architecture.md) · [Design decisions](docs/adr/) · [Contributing](CONTRIBUTING.md) · [MIT license](LICENSE)

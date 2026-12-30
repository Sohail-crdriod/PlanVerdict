"""Command-line interface for PlanVerdict."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import typer

from planverdict.config import load_config
from planverdict.engine import TOOL_VERSION
from planverdict.engine import review as run_review
from planverdict.models import Severity
from planverdict.parser import PlanParseError
from planverdict.render import render_json, render_markdown, render_sarif, render_terminal
from planverdict.rules import get_all_rules

app = typer.Typer(
    name="planverdict",
    help="Explainable pre-merge review engine for Terraform JSON plans.",
    add_completion=False,
)


@app.command()
def version() -> None:
    """Print the PlanVerdict version."""
    typer.echo(f"planverdict {TOOL_VERSION}")


@app.command()
def rules(
    fmt: str = typer.Option("text", "--format", "-f", help="Output format: text or json."),
) -> None:
    """List all built-in PlanVerdict rules."""
    items = [r.to_metadata() for r in get_all_rules()]
    if fmt == "json":
        typer.echo(json.dumps(items, indent=2))
        return
    for item in items:
        typer.echo(f"{item['id']}  [{item['severity'].upper():8}]  {item['title']}")


@app.command()
def review(
    plan_file: Path = typer.Argument(
        ...,
        exists=True,
        readable=True,
        dir_okay=False,
        help="Path to `terraform show -json` plan file.",
    ),
    config: Path | None = typer.Option(
        None,
        "--config",
        "-c",
        help="Path to planverdict.yml configuration file.",
    ),
    fmt: str = typer.Option(
        "terminal",
        "--format",
        "-f",
        help="Output format: terminal, json, markdown, or sarif.",
    ),
    output: Path | None = typer.Option(
        None,
        "--output",
        "-o",
        help="Optional file path to write the rendered output.",
    ),
    region: str | None = typer.Option(
        None,
        "--region",
        help="Override AWS region for cost estimation.",
    ),
    fail_on: str | None = typer.Option(
        None,
        "--fail-on",
        help="Exit with code 1 when an active finding meets or exceeds this severity (critical|high|medium|low|info|none).",
    ),
) -> None:
    """Review a Terraform JSON plan file."""
    try:
        cfg = load_config(config)
    except Exception as exc:
        typer.echo(f"Error loading config: {exc}", err=True)
        raise typer.Exit(code=2) from exc

    if fail_on is not None:
        val = fail_on.strip().lower()
        if val in {"none", "off", ""}:
            cfg.fail_on = None
        else:
            try:
                cfg.fail_on = Severity(val)
            except ValueError as exc:
                typer.echo(f"Invalid --fail-on value '{fail_on}'.", err=True)
                raise typer.Exit(code=2) from exc

    try:
        raw = json.loads(plan_file.read_text(encoding="utf-8"))
    except Exception as exc:
        typer.echo(f"Invalid JSON in {plan_file}: {exc}", err=True)
        raise typer.Exit(code=2) from exc

    try:
        result = run_review(raw, cfg, region=region)
    except PlanParseError as exc:
        typer.echo(f"Plan parse error [{exc.code}]: {exc.message}", err=True)
        if exc.hint:
            typer.echo(f"Hint: {exc.hint}", err=True)
        raise typer.Exit(code=2) from exc

    fmt_l = fmt.strip().lower()
    if fmt_l == "json":
        rendered = render_json(result)
    elif fmt_l in {"markdown", "md"}:
        rendered = render_markdown(result)
    elif fmt_l == "sarif":
        rendered = render_sarif(result)
    elif fmt_l in {"terminal", "text"}:
        rendered = render_terminal(result)
    else:
        typer.echo(f"Unsupported format '{fmt}'. Use terminal, json, markdown, or sarif.", err=True)
        raise typer.Exit(code=2)

    if output is not None:
        output.write_text(rendered, encoding="utf-8")
        typer.echo(f"Wrote {fmt_l} report to {output}", err=True)
    else:
        sys.stdout.write(rendered)
        if not rendered.endswith("\n"):
            sys.stdout.write("\n")

    threshold = cfg.fail_on
    if threshold is not None and any(f.severity.rank >= threshold.rank for f in result.findings):
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()

"""Rich terminal renderer."""

from __future__ import annotations

from io import StringIO

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from planverdict.models import Review, RiskBand, Severity

_BAND_COLOR = {
    RiskBand.CRITICAL: "bold red",
    RiskBand.HIGH: "bold dark_orange",
    RiskBand.MODERATE: "bold yellow",
    RiskBand.LOW: "bold green",
}

_SEV_STYLE = {
    Severity.CRITICAL: "bold red",
    Severity.HIGH: "dark_orange",
    Severity.MEDIUM: "yellow",
    Severity.LOW: "cyan",
    Severity.INFO: "dim",
}


def render_terminal(review: Review, *, width: int = 100) -> str:
    buf = StringIO()
    console = Console(file=buf, force_terminal=True, width=width, color_system="truecolor")

    band_style = _BAND_COLOR[review.risk.band]
    s = review.summary
    c = review.cost
    delta_sign = "+" if c.delta > 0 else ""
    unpriced_note = f" ({len(c.unpriced)} unpriced)" if c.unpriced else ""

    header = (
        f"[{band_style}]Risk Score: {review.risk.score}/100 ({review.risk.band.value.upper()})[/{band_style}]\n"
        f"Changes: [green]+{s.create}[/green] create  [yellow]~{s.update}[/yellow] update  "
        f"[red]-{s.delete}[/red] delete  [magenta]±{s.replace}[/magenta] replace\n"
        f"Cost Delta: [bold]{delta_sign}${c.delta:,.2f}/mo[/bold] "
        f"(${c.monthly_before:,.2f} → ${c.monthly_after:,.2f}, {c.region}, snapshot {c.snapshot_date}){unpriced_note}"
    )
    console.print(Panel(header, title="PlanVerdict Review", border_style="cyan"))

    for w in review.warnings:
        console.print(f"[yellow]![/yellow] {w}")

    if not review.findings:
        console.print("[green]No active findings.[/green]")
    else:
        table = Table(title="Findings", show_header=True, header_style="bold")
        table.add_column("Severity", width=10)
        table.add_column("Rule", width=12)
        table.add_column("Resource", overflow="fold")
        table.add_column("Summary", overflow="fold")
        for f in review.findings:
            style = _SEV_STYLE[f.severity]
            table.add_row(
                f"[{style}]{f.severity.value.upper()}[/{style}]",
                f.rule_id,
                f.resource,
                f.title,
            )
        console.print(table)

    return buf.getvalue()

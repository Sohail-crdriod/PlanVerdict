#!/usr/bin/env python3
"""Generate docs/rules.md and public/data/rules.json from the live rule registry."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from planverdict.rules import get_all_rules

ROOT = Path(__file__).resolve().parent.parent
DOCS_OUT = ROOT / "docs" / "rules.md"
WEB_OUT = ROOT / "public" / "data" / "rules.json"


def main() -> None:
    specs = get_all_rules()
    metadata = [s.to_metadata() for s in specs]

    WEB_OUT.parent.mkdir(parents=True, exist_ok=True)
    WEB_OUT.write_text(json.dumps({"count": len(metadata), "rules": metadata}, indent=2) + "\n", encoding="utf-8")

    grouped: dict[str, list[dict[str, object]]] = defaultdict(list)
    for item in metadata:
        grouped[str(item["category"])].append(item)

    lines: list[str] = [
        "# PlanVerdict Rule Catalog",
        "",
        f"> Auto-generated from `src/planverdict/rules/` ({len(metadata)} rules). Do not edit manually; run `python scripts/generate_rule_docs.py`.",
        "",
    ]

    for cat in ("security", "iam", "destructive", "cost", "ops"):
        items = grouped.get(cat, [])
        if not items:
            continue
        lines.append(f"## {cat.upper()} ({len(items)})")
        lines.append("")
        lines.append("| ID | Title | Severity | Scope |")
        lines.append("|---|---|---|---|")
        for r in items:
            lines.append(
                f"| [{r['id']}](#{str(r['id']).lower()}) | {r['title']} | `{str(r['severity']).upper()}` | `{r['scope']}` |"
            )
        lines.append("")
        for r in items:
            lines.append(f"### {r['id']} — {r['title']}")
            lines.append("")
            lines.append(f"- **Category:** `{r['category']}`")
            lines.append(f"- **Default severity:** `{str(r['severity']).upper()}`")
            rtypes = r["resource_types"]
            if rtypes:
                lines.append(f"- **Resource types:** {', '.join(f'`{t}`' for t in rtypes)}")  # type: ignore[union-attr]
            lines.append(f"- **Why it matters:** {r['rationale']}")
            lines.append(f"- **Remediation:** {r['remediation']}")
            if r.get("false_positive_notes"):
                lines.append(f"- **Known false-positive notes:** {r['false_positive_notes']}")
            refs = r.get("references") or []
            if refs:
                lines.append(f"- **References:** {', '.join(str(u) for u in refs)}")  # type: ignore[union-attr]
            lines.append("")

    DOCS_OUT.parent.mkdir(parents=True, exist_ok=True)
    DOCS_OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"Generated {DOCS_OUT} and {WEB_OUT} ({len(metadata)} rules)")


if __name__ == "__main__":
    main()

"""CLI and config-loader tests."""

from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from planverdict.cli import app
from planverdict.config import load_config

runner = CliRunner()
ROOT = Path(__file__).resolve().parent.parent.parent
SAMPLES = ROOT / "samples"


def test_cli_version_and_rules() -> None:
    res = runner.invoke(app, ["version"])
    assert res.exit_code == 0
    assert "planverdict" in res.stdout

    res_rules = runner.invoke(app, ["rules", "--format", "json"])
    assert res_rules.exit_code == 0
    data = json.loads(res_rules.stdout)
    assert len(data) == 26

    res_text = runner.invoke(app, ["rules"])
    assert res_text.exit_code == 0
    assert "PV-SEC-001" in res_text.stdout


def test_cli_review_formats_and_exit_codes(tmp_path: Path) -> None:
    sample = str(SAMPLES / "prod-db-replacement.json")
    clean = str(SAMPLES / "clean-change.json")

    # High threshold triggers exit 1 on destructive sample
    r_fail = runner.invoke(app, ["review", sample, "--format", "terminal", "--fail-on", "high"])
    assert r_fail.exit_code == 1
    assert "CRITICAL" in r_fail.stdout

    # --fail-on none exits 0 and writes markdown & sarif
    md_out = tmp_path / "comment.md"
    r_md = runner.invoke(app, ["review", sample, "--format", "markdown", "--fail-on", "none", "--output", str(md_out)])
    assert r_md.exit_code == 0
    assert "<!-- planverdict-report -->" in md_out.read_text(encoding="utf-8")

    sarif_out = tmp_path / "out.sarif"
    r_sarif = runner.invoke(app, ["review", sample, "--format", "sarif", "--fail-on", "none", "--output", str(sarif_out)])
    assert r_sarif.exit_code == 0
    assert json.loads(sarif_out.read_text(encoding="utf-8"))["version"] == "2.1.0"

    r_json = runner.invoke(app, ["review", clean, "--format", "json"])
    assert r_json.exit_code == 0
    assert json.loads(r_json.stdout)["risk"]["score"] == 0

    r_bad_fmt = runner.invoke(app, ["review", clean, "--format", "xml"])
    assert r_bad_fmt.exit_code == 2

    cfg = load_config(ROOT / "planverdict.example.yml")
    assert cfg.region == "us-east-1"
    assert len(cfg.suppressions) == 1


def test_cli_handles_bad_json_and_unsupported_version(tmp_path: Path) -> None:
    bad = tmp_path / "bad.json"
    bad.write_text("{oops", encoding="utf-8")
    assert runner.invoke(app, ["review", str(bad)]).exit_code == 2

    old = tmp_path / "old.json"
    old.write_text(json.dumps({"format_version": "0.1", "resource_changes": []}), encoding="utf-8")
    assert runner.invoke(app, ["review", str(old)]).exit_code == 2

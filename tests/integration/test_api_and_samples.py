"""Integration tests for sample plans, sensitive masking, API, CLI, and performance."""

from __future__ import annotations

import json
import time
from pathlib import Path

from api.index import app
from fastapi.testclient import TestClient

from planverdict import review
from planverdict.render import render_json, render_markdown, render_sarif, render_terminal

ROOT = Path(__file__).resolve().parent.parent.parent
SAMPLES = ROOT / "samples"
client = TestClient(app)


def test_all_six_samples_parse_and_mask_secrets() -> None:
    manifest = json.loads((SAMPLES / "manifest.json").read_text(encoding="utf-8"))
    assert len(manifest) == 6
    secrets = ["OLD_REDACTED_PASSWORD", "NEW_REDACTED_PASSWORD", "OLD_SECRET_VALUE", "NEW_SECRET_VALUE", "REDACTED_SECRET_KEY"]

    for item in manifest:
        raw = json.loads((SAMPLES / f"{item['id']}.json").read_text(encoding="utf-8"))
        result = review(raw, region=item["region"])
        outputs = [
            render_json(result),
            render_markdown(result),
            render_sarif(result),
            render_terminal(result),
        ]
        for out in outputs:
            for secret in secrets:
                assert secret not in out, f"Secret leaked in {item['id']}"

        if item["id"] == "clean-change":
            assert len(result.findings) == 0
            assert result.risk.score == 0
            assert result.cost.delta < 0
        else:
            assert len(result.findings) > 0
            assert result.risk.score > 0


def test_api_health_rules_samples() -> None:
    h = client.get("/api/health")
    assert h.status_code == 200
    assert h.json()["rule_count"] == 26

    r = client.get("/api/rules")
    assert r.status_code == 200
    assert r.json()["count"] == 26

    s = client.get("/api/samples")
    assert s.status_code == 200
    assert len(s.json()["samples"]) == 6


def test_api_review_success_and_errors() -> None:
    raw = json.loads((SAMPLES / "prod-db-replacement.json").read_text(encoding="utf-8"))
    ok = client.post("/api/review", json={"plan": raw, "region": "us-east-1"})
    assert ok.status_code == 200
    assert ok.headers["cache-control"] == "no-store"
    body = ok.json()
    assert body["risk"]["band"] == "critical"
    assert len(body["graph"]["impact"]["aws_db_instance.main"]) >= 3

    bad_json = client.post("/api/review", content="{broken", headers={"Content-Type": "application/json"})
    assert bad_json.status_code == 422
    assert bad_json.json()["error"]["code"] == "invalid_json"

    bad_ver = client.post("/api/review", json={"plan": {"format_version": "2.1", "resource_changes": []}})
    assert bad_ver.status_code == 422
    assert bad_ver.json()["error"]["code"] == "unsupported_format_version"

    too_big = client.post("/api/review", content="x" * (4 * 1024 * 1024 + 10), headers={"Content-Type": "application/json"})
    assert too_big.status_code == 413
    assert too_big.json()["error"]["code"] == "payload_too_large"


def test_benchmark_500_resources_under_2s() -> None:
    changes = [
        {
            "address": f"aws_instance.node_{i}",
            "mode": "managed",
            "type": "aws_instance",
            "name": f"node_{i}",
            "change": {
                "actions": ["create"],
                "before": None,
                "after": {
                    "instance_type": "t3.medium",
                    "metadata_options": [{"http_tokens": "required"}],
                    "tags": {"Owner": "bench", "Environment": "test"},
                },
            },
        }
        for i in range(500)
    ]
    raw = {"format_version": "1.2", "terraform_version": "1.17.2", "resource_changes": changes}
    start = time.perf_counter()
    res = review(raw)
    elapsed = time.perf_counter() - start
    assert res.plan.resources_changed == 500
    assert elapsed < 2.0, f"500-resource review took {elapsed:.3f}s (budget: 2.0s)"

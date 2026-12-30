"""Stateless FastAPI backend for PlanVerdict (Vercel Python Function entrypoint)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, ValidationError

from planverdict.config import PlanVerdictConfig
from planverdict.cost.pricing import load_pricing_snapshot
from planverdict.engine import TOOL_VERSION
from planverdict.engine import review as run_review
from planverdict.parser import PlanParseError
from planverdict.rules import get_all_rules

# Stay safely under Vercel's 4.5 MB default serverless request body limit
MAX_BODY_BYTES = 4 * 1024 * 1024

app = FastAPI(
    title="PlanVerdict API",
    version=TOOL_VERSION,
    description="Stateless pre-merge review API for Terraform JSON plans. Never logs or stores request bodies.",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)

# Warm rule registry & pricing snapshot once per cold start
_RULES_CACHE = [r.to_metadata() for r in get_all_rules()]
_SNAPSHOT = load_pricing_snapshot()
_SAMPLES_DIR = Path(__file__).resolve().parent.parent / "samples"


class ReviewRequest(BaseModel):
    plan: dict[str, Any]
    config: dict[str, Any] | None = None
    region: str | None = Field(default=None, max_length=64)


def _error_response(status_code: int, code: str, message: str, hint: str = "") -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": code, "message": message, "hint": hint}},
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_req: Request, exc: RequestValidationError) -> JSONResponse:
    first = exc.errors()[0] if exc.errors() else {}
    loc = ".".join(str(x) for x in first.get("loc", []))
    msg = first.get("msg", "Invalid request payload.")
    return _error_response(
        422,
        "validation_error",
        f"Invalid request ({loc}): {msg}" if loc else msg,
        "Submit a JSON body with { \"plan\": <terraform show -json output> }.",
    )


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "version": TOOL_VERSION,
        "snapshot_date": _SNAPSHOT.generated_at,
        "rule_count": len(_RULES_CACHE),
        "regions": _SNAPSHOT.regions,
        "max_body_bytes": MAX_BODY_BYTES,
    }


@app.get("/api/rules")
def list_rules() -> dict[str, Any]:
    return {
        "count": len(_RULES_CACHE),
        "rules": _RULES_CACHE,
    }


@app.get("/api/samples")
def list_samples() -> dict[str, Any]:
    manifest_path = _SAMPLES_DIR / "manifest.json"
    if manifest_path.exists():
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        return {"samples": data}
    return {"samples": []}


@app.post("/api/review")
async def create_review(request: Request) -> JSONResponse:
    content_length = request.headers.get("content-length")
    if content_length is not None:
        try:
            if int(content_length) > MAX_BODY_BYTES:
                return _error_response(
                    413,
                    "payload_too_large",
                    f"Request exceeds maximum size of {MAX_BODY_BYTES // (1024 * 1024)} MB.",
                    "Enable 'Trim before sending' in the web workspace, or use the PlanVerdict CLI for large plans.",
                )
        except ValueError:
            pass

    raw_body = await request.body()
    if len(raw_body) > MAX_BODY_BYTES:
        return _error_response(
            413,
            "payload_too_large",
            f"Request exceeds maximum size of {MAX_BODY_BYTES // (1024 * 1024)} MB.",
            "Enable 'Trim before sending' in the web workspace, or use the PlanVerdict CLI for large plans.",
        )

    try:
        payload = json.loads(raw_body)
    except Exception:
        return _error_response(
            422,
            "invalid_json",
            "Request body is not valid JSON.",
            "Generate the plan with `terraform plan -out=tfplan && terraform show -json tfplan > plan.json`.",
        )

    # Support either { "plan": {...}, "region": "..." } or a raw plan JSON object directly
    if isinstance(payload, dict) and "plan" in payload and isinstance(payload["plan"], dict):
        plan_obj = payload["plan"]
        raw_cfg = payload.get("config")
        region = payload.get("region") if isinstance(payload.get("region"), str) else None
    elif isinstance(payload, dict) and "format_version" in payload:
        plan_obj = payload
        raw_cfg = None
        region = None
    else:
        return _error_response(
            422,
            "invalid_envelope",
            "Expected a JSON object with a 'plan' property or a raw Terraform JSON plan.",
            "Ensure the pasted JSON contains 'format_version' and 'resource_changes'.",
        )

    cfg = PlanVerdictConfig()
    if raw_cfg is not None:
        try:
            cfg = PlanVerdictConfig.model_validate(raw_cfg)
        except ValidationError as exc:
            return _error_response(
                422,
                "invalid_config",
                f"Invalid configuration object: {exc.errors()[0].get('msg', 'validation failed')}",
                "Check config keys against planverdict.example.yml.",
            )

    try:
        result = run_review(plan_obj, cfg, region=region, snapshot=_SNAPSHOT)
    except PlanParseError as exc:
        return _error_response(422, exc.code, exc.message, exc.hint)

    return JSONResponse(
        status_code=200,
        content=result.model_dump(mode="json"),
        headers={"Cache-Control": "no-store"},
    )

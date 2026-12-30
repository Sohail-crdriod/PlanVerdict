"""Configuration schema and YAML loader for PlanVerdict."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator

from planverdict.models import Severity


class CostConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    increase_abs_usd: float = Field(default=100.0, ge=0.0)
    increase_pct: float = Field(default=25.0, ge=0.0)


class RuleOverride(BaseModel):
    model_config = ConfigDict(extra="forbid")

    enabled: bool = True
    severity: Severity | None = None


class Suppression(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rule: str
    resource: str | None = None
    reason: str = Field(min_length=3)
    expires: date | None = None

    @field_validator("rule")
    @classmethod
    def _normalize_rule(cls, v: str) -> str:
        return v.strip().upper()

    @field_validator("reason")
    @classmethod
    def _check_reason(cls, v: str) -> str:
        stripped = v.strip()
        if len(stripped) < 3:
            raise ValueError("Suppression reason must be at least 3 characters.")
        return stripped


class ScoreWeights(BaseModel):
    model_config = ConfigDict(extra="forbid")

    critical: int = Field(default=35, ge=0)
    high: int = Field(default=18, ge=0)
    medium: int = Field(default=7, ge=0)
    low: int = Field(default=2, ge=0)
    info: int = Field(default=0, ge=0)


class ScoreCaps(BaseModel):
    model_config = ConfigDict(extra="forbid")

    critical: int = Field(default=70, ge=0)
    high: int = Field(default=54, ge=0)
    medium: int = Field(default=21, ge=0)
    low: int = Field(default=8, ge=0)
    info: int = Field(default=0, ge=0)


class ScoringConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    weights: ScoreWeights = Field(default_factory=ScoreWeights)
    caps: ScoreCaps = Field(default_factory=ScoreCaps)
    destructive_bonus: int = Field(default=25, ge=0)
    cost_bonus: int = Field(default=10, ge=0)
    cost_bonus_min_usd: float = Field(default=50.0, ge=0.0)
    cost_bonus_min_pct: float = Field(default=50.0, ge=0.0)


class PlanVerdictConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    region: str | None = None
    required_tags: list[str] = Field(default_factory=lambda: ["Owner", "Environment"])
    fail_on: Severity | None = Severity.HIGH
    cost: CostConfig = Field(default_factory=CostConfig)
    large_change_threshold: int = Field(default=25, ge=1)
    rules: dict[str, RuleOverride] = Field(default_factory=dict)
    suppressions: list[Suppression] = Field(default_factory=list)
    scoring: ScoringConfig = Field(default_factory=ScoringConfig)

    @field_validator("fail_on", mode="before")
    @classmethod
    def _parse_fail_on(cls, v: Any) -> Any:
        if isinstance(v, str) and v.strip().lower() in {"none", "off", ""}:
            return None
        return v

    def is_rule_enabled(self, rule_id: str) -> bool:
        override = self.rules.get(rule_id)
        return True if override is None else override.enabled

    def rule_severity(self, rule_id: str, default: Severity) -> Severity:
        override = self.rules.get(rule_id)
        if override is not None and override.severity is not None:
            return override.severity
        return default


def load_config(path: str | Path | None) -> PlanVerdictConfig:
    if path is None:
        return PlanVerdictConfig()
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Config file not found: {p}")
    raw_text = p.read_text(encoding="utf-8")
    data = yaml.safe_load(raw_text)
    if data is None:
        return PlanVerdictConfig()
    if not isinstance(data, dict):
        raise ValueError(f"Config file {p} must contain a YAML mapping at the root.")
    return PlanVerdictConfig.model_validate(data)

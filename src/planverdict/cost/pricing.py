"""Loader for the static AWS pricing snapshot JSON."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

DEFAULT_SNAPSHOT_PATH = Path(__file__).parent / "data" / "pricing_snapshot.json"


class PricingSnapshot(BaseModel):
    schema_version: str = "1"
    generated_at: str
    source: str
    regions: list[str] = Field(default_factory=list)
    ec2_hourly: dict[str, dict[str, float]] = Field(default_factory=dict)
    rds_hourly: dict[str, dict[str, float]] = Field(default_factory=dict)
    rds_storage_gb_month: dict[str, dict[str, float]] = Field(default_factory=dict)
    ebs_gb_month: dict[str, dict[str, float]] = Field(default_factory=dict)
    ebs_iops_month: dict[str, dict[str, float]] = Field(default_factory=dict)
    ebs_throughput_mbps_month: dict[str, dict[str, float]] = Field(default_factory=dict)
    nat_gateway_hourly: dict[str, float] = Field(default_factory=dict)
    lb_hourly: dict[str, dict[str, float]] = Field(default_factory=dict)
    eks_cluster_hourly: dict[str, float] = Field(default_factory=dict)
    elasticache_hourly: dict[str, dict[str, float]] = Field(default_factory=dict)
    public_ipv4_hourly: dict[str, float] = Field(default_factory=dict)

    def resolve_region(self, region: str) -> tuple[str, bool]:
        """Return (effective_region, exact_match). Falls back to us-east-1 if region not in snapshot."""
        if region in self.regions:
            return region, True
        fallback = "us-east-1" if "us-east-1" in self.regions else (self.regions[0] if self.regions else region)
        return fallback, False


@lru_cache(maxsize=4)
def _load_cached(path_str: str) -> PricingSnapshot:
    raw: dict[str, Any] = json.loads(Path(path_str).read_text(encoding="utf-8"))
    return PricingSnapshot.model_validate(raw)


def load_pricing_snapshot(path: str | Path | None = None) -> PricingSnapshot:
    target = Path(path) if path is not None else DEFAULT_SNAPSHOT_PATH
    return _load_cached(str(target.resolve()))

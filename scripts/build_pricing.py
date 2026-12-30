#!/usr/bin/env python3
"""Offline script to refresh src/planverdict/cost/data/pricing_snapshot.json from the AWS Price List Bulk API.

Usage:
    python scripts/build_pricing.py
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from datetime import date
from pathlib import Path
from typing import Any

TARGET_REGIONS = ("us-east-1", "eu-west-1", "ap-south-1")
DEFAULT_OUT = Path(__file__).resolve().parent.parent / "src" / "planverdict" / "cost" / "data" / "pricing_snapshot.json"
BASE_URL = "https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws"


def _fetch_json(url: str) -> dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": "planverdict-pricing-builder/0.1"})
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _first_ondemand_usd(terms: dict[str, Any], sku: str) -> float | None:
    sku_terms = terms.get("OnDemand", {}).get(sku)
    if not isinstance(sku_terms, dict):
        return None
    for offer in sku_terms.values():
        dims = offer.get("priceDimensions", {})
        for dim in dims.values():
            usd = dim.get("pricePerUnit", {}).get("USD")
            if usd is not None:
                try:
                    val = float(usd)
                    if val > 0:
                        return round(val, 6)
                except ValueError:
                    continue
    return None


def build_snapshot(regions: tuple[str, ...] = TARGET_REGIONS) -> dict[str, Any]:
    existing = json.loads(DEFAULT_OUT.read_text(encoding="utf-8")) if DEFAULT_OUT.exists() else {}
    snapshot: dict[str, Any] = {
        "schema_version": "1",
        "generated_at": date.today().isoformat(),
        "source": "AWS Price List Bulk API (On-Demand, Linux, Shared tenancy, 730 h/mo)",
        "regions": list(regions),
        "ec2_hourly": {},
        "rds_hourly": {},
        "rds_storage_gb_month": existing.get("rds_storage_gb_month", {}),
        "ebs_gb_month": existing.get("ebs_gb_month", {}),
        "ebs_iops_month": existing.get("ebs_iops_month", {}),
        "ebs_throughput_mbps_month": existing.get("ebs_throughput_mbps_month", {}),
        "nat_gateway_hourly": existing.get("nat_gateway_hourly", {}),
        "lb_hourly": existing.get("lb_hourly", {}),
        "eks_cluster_hourly": existing.get("eks_cluster_hourly", {}),
        "elasticache_hourly": existing.get("elasticache_hourly", {}),
        "public_ipv4_hourly": existing.get("public_ipv4_hourly", {}),
    }

    for region in regions:
        print(f"Fetching AmazonEC2 offer for {region}...", file=sys.stderr)
        ec2_data = _fetch_json(f"{BASE_URL}/AmazonEC2/current/{region}/index.json")
        ec2_rates: dict[str, float] = {}
        products = ec2_data.get("products", {})
        terms = ec2_data.get("terms", {})
        for sku, prod in products.items():
            attrs = prod.get("attributes", {})
            if (
                prod.get("productFamily") == "Compute Instance"
                and attrs.get("operatingSystem") == "Linux"
                and attrs.get("tenancy") == "Shared"
                and attrs.get("preInstalledSw") == "NA"
                and attrs.get("capacitystatus") == "Used"
            ):
                it = attrs.get("instanceType")
                price = _first_ondemand_usd(terms, sku)
                if it and price is not None:
                    ec2_rates[it] = price
        snapshot["ec2_hourly"][region] = dict(sorted(ec2_rates.items()))

        print(f"Fetching AmazonRDS offer for {region}...", file=sys.stderr)
        rds_data = _fetch_json(f"{BASE_URL}/AmazonRDS/current/{region}/index.json")
        rds_rates: dict[str, float] = {}
        r_products = rds_data.get("products", {})
        r_terms = rds_data.get("terms", {})
        for sku, prod in r_products.items():
            attrs = prod.get("attributes", {})
            if (
                prod.get("productFamily") == "Database Instance"
                and attrs.get("databaseEngine") == "PostgreSQL"
                and attrs.get("deploymentOption") == "Single-AZ"
            ):
                cls = attrs.get("instanceType")
                price = _first_ondemand_usd(r_terms, sku)
                if cls and price is not None:
                    rds_rates[cls] = price
        snapshot["rds_hourly"][region] = dict(sorted(rds_rates.items()))

    return snapshot


def main() -> None:
    parser = argparse.ArgumentParser(description="Build AWS pricing snapshot JSON.")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--regions", nargs="+", default=list(TARGET_REGIONS))
    args = parser.parse_args()

    snap = build_snapshot(tuple(args.regions))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(snap, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote pricing snapshot to {args.output}")


if __name__ == "__main__":
    main()

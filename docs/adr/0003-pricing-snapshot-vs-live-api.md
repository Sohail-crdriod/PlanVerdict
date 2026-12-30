# ADR 0003: Static Pricing Snapshot vs Live AWS API

- **Date:** 2026-12-21
- **Status:** Accepted

## Context

Verified AWS Price List Bulk API endpoints (`https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/index.json`) serve large multi-hundred-MB regional offer files (e.g., `AmazonEC2/current/{region}/index.json`). Public IPv4 / Elastic IP charges are `$0.005/hr` in standard regions.

## Decision

Commit a compact offline-generated JSON snapshot (`src/planverdict/cost/data/pricing_snapshot.json`) covering `us-east-1`, `eu-west-1`, and `ap-south-1`. Refresh monthly via `scripts/build_pricing.py` and `.github/workflows/pricing.yml`. Never call AWS from the hosted API.

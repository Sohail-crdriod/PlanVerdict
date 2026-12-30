# ADR 0005: Explainable Risk Score Formula

- **Date:** 2026-12-21
- **Status:** Accepted

## Decision

Use a deterministic, bounded 0–100 score with per-severity caps so repeated low-severity findings cannot drown out a single critical issue:

- Weights: Critical `35` (cap `70`), High `18` (cap `54`), Medium `7` (cap `21`), Low `2` (cap `8`), Info `0`.
- Destructive stateful bonus: `+25` if any stateful resource is deleted or replaced.
- Cost bonus: `+10` if estimated monthly delta > `$50` and either > `+50%` or from `$0`.
- Bands: `0–24 Low`, `25–49 Moderate`, `50–74 High`, `75–100 Critical`.

Every contribution is emitted in `risk.breakdown` and shown in the UI's "Why this score?" drawer.

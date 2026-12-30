# ADR 0004: Vercel Deployment Layout & Limits

- **Date:** 2026-12-21
- **Status:** Accepted

## Verification Notes (2026-12-21)

- Vercel defaults new Python runtime functions to **Python 3.12** and auto-detects FastAPI `app` in `api/index.py`.
- Default serverless request body limit is **4.5 MB** (20 MiB exists as a beta requiring `VERCEL_SUPPORT_LARGE_REQUEST_BODY=1` + 4 GB memory tier).

## Decision

Use a single Vercel project with Next.js at the repo root and the FastAPI function at `api/index.py`. Avoid `app/api/*` Next.js routes to prevent collisions. Use `excludeFiles` in `vercel.json` to keep the Python bundle lean and enforce a **4 MB** request cap in `api/index.py` (safely below the 4.5 MB platform default).

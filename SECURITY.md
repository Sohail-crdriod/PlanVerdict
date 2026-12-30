# Security Policy

## Privacy & Data Handling

The hosted PlanVerdict web demo and API are designed to be **stateless**:

- **No database, no accounts, no persistence.** Plans submitted to `POST /api/review` are processed strictly in memory and discarded immediately after the response is returned.
- **No request-body logging.** Application code never logs raw plan JSON, resource attributes, or finding payloads.
- **Automatic sensitive-value masking.** Any attribute marked sensitive in `before_sensitive` or `after_sensitive` is replaced with `"(sensitive)"` before rules, rendering, or API serialization occur.
- **Client-side trimming.** By default, the web workspace strips `prior_state`, `planned_values`, and `variables` in your browser before transmitting the plan to the API.
- **Strict size limits.** The API enforces payload size, resource count, and JSON nesting-depth caps to protect against denial-of-service.

> **Important:** Terraform plan JSON can still contain secrets in attributes that are *not* marked `sensitive` by their provider. For private, regulated, or production plans, use the **PlanVerdict CLI**, **Docker image**, or **GitHub Action** inside your own environment so plans never leave your infrastructure.

## Supported Versions

Only the latest tagged release (`0.1.x` / `main`) receives security fixes.

## Reporting a Vulnerability

If you discover a security issue (for example, a sensitive-value masking bypass, parser denial-of-service, or XSS in the web UI), please open a private security advisory on GitHub rather than a public issue. Include:

1. A minimal redacted reproduction (never share real cloud credentials or production state).
2. The affected version (`planverdict --version` or commit SHA).
3. Impact assessment and suggested remediation, if known.

# Limitations & Roadmap

## Current Limitations (v0.1.0)

- **AWS only:** Rules and pricing snapshot cover AWS resources. The normalized `ResourceChange` model is provider-agnostic so Azure/GCP rule packs can be added later.
- **Static On-Demand cost estimate:** Uses Linux, Shared tenancy, 730 h/month across `us-east-1`, `eu-west-1`, and `ap-south-1`. Usage-driven costs (requests, data transfer, LCUs, Lambda invocations, S3 storage volume, CloudWatch ingestion) are explicitly reported as `unpriced`, never silently as `$0`.
- **Inferred dependencies:** Blast radius edges come from `configuration` expression references and `depends_on`. Implicit provider-side dependencies are invisible.
- **Secrets not marked sensitive:** PlanVerdict masks every path listed in `before_sensitive` / `after_sensitive`, but providers occasionally leave secret values unmarked. Use the CLI, Docker image, or GitHub Action for private production plans.
- **Focused rule set:** 26 rules focused on change review; complements rather than replaces broad policy scanners like Checkov, Trivy, or KICS.
- **No HCL line numbers in SARIF:** Terraform JSON plans do not carry source file positions, so SARIF results use logical resource addresses.

## Roadmap

- Live-fetch pricing snapshot refresh workflow tested against AWS bulk offer files.
- Azure and GCP rule packs.
- Terraform dogfooding module under `infra/terraform/`.

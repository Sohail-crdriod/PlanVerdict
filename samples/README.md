# Sample Terraform Plans

These 6 sample files match the Terraform `show -json` (`format_version: "1.2"`) schema with realistic AWS resource structures, dependency expressions, drift notices, unknown values, and sensitive fields. No real account IDs or credentials are included.

| File | Scenario | Key Signals |
|---|---|---|
| `prod-db-replacement.json` | Production DB replacement | Destructive replace (`identifier`), dependent tier blast radius, cost delta, backup regression, sensitive masking |
| `open-bastion.json` | Open bastion & SSH exposure | `0.0.0.0/0` on ports 22 & 5432, IMDSv1 optional, unencrypted EBS volume |
| `iam-wildcards.json` | IAM wildcard escalation | `*:*`, `iam:PassRole` on `*`, `Principal: "*"` trust policy, `AdministratorAccess`, static access key |
| `eks-platform.json` | EKS platform rollout | 3 NAT Gateways, EKS control plane + node group, ElastiCache, public EKS endpoint (`eu-west-1`) |
| `s3-public-leak.json` | S3 public bucket leak | Public-read ACL, disabled public access block, anonymous bucket policy, unauth Lambda URL (`ap-south-1`) |
| `clean-change.json` | Clean right-sizing change | Zero findings, instance downsize saving monthly cost |

Regenerate with:

```bash
uv run python scripts/generate_samples.py
```

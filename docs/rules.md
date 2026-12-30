# PlanVerdict Rule Catalog

> Auto-generated from `src/planverdict/rules/` (26 rules). Do not edit manually; run `python scripts/generate_rule_docs.py`.

## SECURITY (10)

| ID | Title | Severity | Scope |
|---|---|---|---|
| [PV-SEC-001](#pv-sec-001) | Security group exposes a sensitive port to the internet | `CRITICAL` | `resource` |
| [PV-SEC-002](#pv-sec-002) | Security group allows all protocols or ports from the internet | `HIGH` | `resource` |
| [PV-SEC-003](#pv-sec-003) | S3 public access block disabled or public ACL configured | `HIGH` | `resource` |
| [PV-SEC-004](#pv-sec-004) | S3 bucket policy allows anonymous public principal | `HIGH` | `resource` |
| [PV-SEC-005](#pv-sec-005) | RDS instance is publicly accessible | `HIGH` | `resource` |
| [PV-SEC-006](#pv-sec-006) | Storage encryption at rest is disabled | `MEDIUM` | `resource` |
| [PV-SEC-007](#pv-sec-007) | EC2 instance or launch template does not require IMDSv2 | `MEDIUM` | `resource` |
| [PV-SEC-008](#pv-sec-008) | EKS cluster public endpoint is open to 0.0.0.0/0 | `MEDIUM` | `resource` |
| [PV-SEC-009](#pv-sec-009) | Lambda function URL has no authentication | `HIGH` | `resource` |
| [PV-SEC-010](#pv-sec-010) | KMS key automatic rotation is disabled | `LOW` | `resource` |

### PV-SEC-001 — Security group exposes a sensitive port to the internet

- **Category:** `security`
- **Default severity:** `CRITICAL`
- **Resource types:** `aws_security_group`, `aws_security_group_rule`, `aws_vpc_security_group_ingress_rule`
- **Why it matters:** Admin and database ports reachable from 0.0.0.0/0 or ::/0 are continuously scanned and attacked within minutes of exposure.
- **Remediation:** Restrict CIDR blocks to known corporate/VPN ranges, or replace direct SSH/RDP with AWS Systems Manager Session Manager.
- **Known false-positive notes:** Public bastion hosts protected by strict host auth or NACL rules may intentionally expose port 22; suppress with an expiring reason.
- **References:** https://docs.aws.amazon.com/vpc/latest/userguide/security-group-rules.html

### PV-SEC-002 — Security group allows all protocols or ports from the internet

- **Category:** `security`
- **Default severity:** `HIGH`
- **Resource types:** `aws_security_group`, `aws_security_group_rule`, `aws_vpc_security_group_ingress_rule`
- **Why it matters:** Wildcard ingress rules (protocol -1 or ports 0-65535) expose every listening service on attached workloads to the public internet.
- **Remediation:** Explicitly allow only required TCP/UDP ports and narrow source CIDRs to least-privilege ranges.
- **Known false-positive notes:** Rarely needed except on specialized network appliances behind strict upstream filtering.
- **References:** https://docs.aws.amazon.com/vpc/latest/userguide/vpc-security-groups.html

### PV-SEC-003 — S3 public access block disabled or public ACL configured

- **Category:** `security`
- **Default severity:** `HIGH`
- **Resource types:** `aws_s3_bucket_public_access_block`, `aws_s3_bucket_acl`
- **Why it matters:** Disabling S3 Block Public Access or applying a public-read/public-read-write ACL can expose private objects to anyone on the internet.
- **Remediation:** Keep all four public access block flags set to true and use private ACLs (or disable ACLs with BucketOwnerEnforced).
- **Known false-positive notes:** Intentionally public static asset buckets should still prefer CloudFront with OAC; suppress if direct public S3 hosting is required.
- **References:** https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-control-block-public-access.html

### PV-SEC-004 — S3 bucket policy allows anonymous public principal

- **Category:** `security`
- **Default severity:** `HIGH`
- **Resource types:** `aws_s3_bucket_policy`
- **Why it matters:** An Allow statement with Principal '*' and no restricting Condition grants public access to anyone who discovers the bucket name.
- **Remediation:** Scope Principal to specific AWS accounts/roles, or add a Condition such as aws:SourceVpce, aws:SourceIp, or CloudFront OAC.
- **Known false-positive notes:** Deny statements using Principal '*' (e.g., enforcing HTTPS) are safe and ignored by this rule.
- **References:** https://docs.aws.amazon.com/AmazonS3/latest/userguide/example-bucket-policies.html

### PV-SEC-005 — RDS instance is publicly accessible

- **Category:** `security`
- **Default severity:** `HIGH`
- **Resource types:** `aws_db_instance`
- **Why it matters:** Setting publicly_accessible = true assigns a public IP and DNS name to the database, increasing exposure to brute-force and exploit attempts.
- **Remediation:** Set publicly_accessible = false and place databases in private subnets accessed via application servers or a bastion/VPN.
- **References:** https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_VPC.WorkingWithRDSInstanceinaVPC.html

### PV-SEC-006 — Storage encryption at rest is disabled

- **Category:** `security`
- **Default severity:** `MEDIUM`
- **Resource types:** `aws_db_instance`, `aws_ebs_volume`, `aws_efs_file_system`
- **Why it matters:** Unencrypted disks, databases, and file systems risk data exposure if underlying storage or snapshots are misrouted or shared.
- **Remediation:** Enable encryption at rest (storage_encrypted = true for RDS, encrypted = true for EBS/EFS). Note: enabling encryption on existing RDS/EBS forces replacement.
- **References:** https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Overview.Encryption.html

### PV-SEC-007 — EC2 instance or launch template does not require IMDSv2

- **Category:** `security`
- **Default severity:** `MEDIUM`
- **Resource types:** `aws_instance`, `aws_launch_template`
- **Why it matters:** IMDSv1 is vulnerable to SSRF attacks that can steal temporary IAM role credentials from the instance metadata endpoint.
- **Remediation:** Set metadata_options.http_tokens = 'required' to enforce session-oriented IMDSv2.
- **Known false-positive notes:** Legacy software that does not support IMDSv2 headers may temporarily need 'optional'.
- **References:** https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/configuring-instance-metadata-service.html

### PV-SEC-008 — EKS cluster public endpoint is open to 0.0.0.0/0

- **Category:** `security`
- **Default severity:** `MEDIUM`
- **Resource types:** `aws_eks_cluster`
- **Why it matters:** Leaving the Kubernetes API server reachable from the entire internet broadens the attack surface against control-plane authentication.
- **Remediation:** Restrict public_access_cidrs to known CI/VPN ranges, or disable endpoint_public_access and reach the API via private endpoint/VPN.
- **References:** https://docs.aws.amazon.com/eks/latest/userguide/cluster-endpoint.html

### PV-SEC-009 — Lambda function URL has no authentication

- **Category:** `security`
- **Default severity:** `HIGH`
- **Resource types:** `aws_lambda_function_url`
- **Why it matters:** Setting authorization_type = 'NONE' exposes the Lambda invocation endpoint publicly to unauthenticated requests and potential cost spikes.
- **Remediation:** Use authorization_type = 'AWS_IAM', or front the function with API Gateway / CloudFront with WAF and authentication.
- **Known false-positive notes:** Webhook receivers that verify cryptographic signatures inside application code may intentionally use NONE.
- **References:** https://docs.aws.amazon.com/lambda/latest/dg/urls-auth.html

### PV-SEC-010 — KMS key automatic rotation is disabled

- **Category:** `security`
- **Default severity:** `LOW`
- **Resource types:** `aws_kms_key`
- **Why it matters:** Enabling annual key rotation reduces the blast radius of a compromised key without requiring applications to update aliases.
- **Remediation:** Set enable_key_rotation = true on symmetric encryption KMS keys.
- **Known false-positive notes:** Asymmetric keys and imported key material do not support automatic AWS KMS rotation.
- **References:** https://docs.aws.amazon.com/kms/latest/developerguide/rotate-keys.html

## IAM (6)

| ID | Title | Severity | Scope |
|---|---|---|---|
| [PV-IAM-001](#pv-iam-001) | IAM policy grants full wildcard (*:*) permissions | `CRITICAL` | `resource` |
| [PV-IAM-002](#pv-iam-002) | IAM policy grants service-wide wildcard on all resources | `HIGH` | `resource` |
| [PV-IAM-003](#pv-iam-003) | IAM policy permits privilege-escalation actions on * | `HIGH` | `resource` |
| [PV-IAM-004](#pv-iam-004) | IAM role trust policy allows any principal without condition | `CRITICAL` | `resource` |
| [PV-IAM-005](#pv-iam-005) | AdministratorAccess managed policy is attached | `HIGH` | `resource` |
| [PV-IAM-006](#pv-iam-006) | Long-lived IAM user access key created | `MEDIUM` | `resource` |

### PV-IAM-001 — IAM policy grants full wildcard (*:*) permissions

- **Category:** `iam`
- **Default severity:** `CRITICAL`
- **Resource types:** `aws_iam_policy`, `aws_iam_role_policy`, `aws_iam_user_policy`, `aws_iam_group_policy`
- **Why it matters:** Allowing Action '*' on Resource '*' grants unrestricted administrative control across every AWS service in the account.
- **Remediation:** Replace '*' with the exact actions and resource ARNs required by the workload.
- **References:** https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html#grant-least-privilege

### PV-IAM-002 — IAM policy grants service-wide wildcard on all resources

- **Category:** `iam`
- **Default severity:** `HIGH`
- **Resource types:** `aws_iam_policy`, `aws_iam_role_policy`, `aws_iam_user_policy`, `aws_iam_group_policy`
- **Why it matters:** Service wildcards like 's3:*' or 'iam:*' on Resource '*' grant destructive and administrative actions across every resource in that service.
- **Remediation:** Scope actions to the minimal read/write subset and bind Resource to specific ARNs or prefixes.
- **References:** https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html

### PV-IAM-003 — IAM policy permits privilege-escalation actions on *

- **Category:** `iam`
- **Default severity:** `HIGH`
- **Resource types:** `aws_iam_policy`, `aws_iam_role_policy`, `aws_iam_user_policy`, `aws_iam_group_policy`
- **Why it matters:** Actions such as iam:PassRole, iam:CreatePolicyVersion, and iam:AttachRolePolicy on '*' allow a principal to escalate to administrator privileges.
- **Remediation:** Restrict Resource to specific role/policy ARNs and add Condition keys such as iam:PassedToService or permissions boundaries.
- **Known false-positive notes:** CI/CD deployment roles may need scoped iam:PassRole; restrict it with iam:PassedToService.
- **References:** https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_iam-condition-keys.html

### PV-IAM-004 — IAM role trust policy allows any principal without condition

- **Category:** `iam`
- **Default severity:** `CRITICAL`
- **Resource types:** `aws_iam_role`
- **Why it matters:** An assume_role_policy allowing Principal '*' with no Condition allows any AWS account or external identity to assume the role.
- **Remediation:** Restrict Principal to explicit AWS account ARNs or service principals, and enforce aws:SourceAccount or sts:ExternalId conditions.
- **References:** https://docs.aws.amazon.com/IAM/latest/UserGuide/confused-deputy.html

### PV-IAM-005 — AdministratorAccess managed policy is attached

- **Category:** `iam`
- **Default severity:** `HIGH`
- **Resource types:** `aws_iam_role_policy_attachment`, `aws_iam_user_policy_attachment`, `aws_iam_group_policy_attachment`
- **Why it matters:** Attaching AWS's AdministratorAccess managed policy grants unrestricted full-account permissions to the target identity.
- **Remediation:** Replace AdministratorAccess with scoped job-function or custom least-privilege policies.
- **References:** https://docs.aws.amazon.com/aws-managed-policy/latest/reference/AdministratorAccess.html

### PV-IAM-006 — Long-lived IAM user access key created

- **Category:** `iam`
- **Default severity:** `MEDIUM`
- **Resource types:** `aws_iam_access_key`
- **Why it matters:** Static IAM access keys do not expire automatically and frequently leak through code commits, logs, or state files.
- **Remediation:** Prefer short-lived credentials via IAM roles, IAM Identity Center (SSO), or OIDC federation (e.g., GitHub Actions OIDC).
- **References:** https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html#use-roles-with-temporary-credentials

## DESTRUCTIVE (4)

| ID | Title | Severity | Scope |
|---|---|---|---|
| [PV-DST-001](#pv-dst-001) | Stateful resource will be deleted or replaced | `HIGH` | `resource` |
| [PV-DST-002](#pv-dst-002) | Data-safety protection regressed | `HIGH` | `resource` |
| [PV-DST-003](#pv-dst-003) | Resource replacement forced by attribute change | `INFO` | `resource` |
| [PV-DST-004](#pv-dst-004) | Large change set in a single plan | `MEDIUM` | `plan` |

### PV-DST-001 — Stateful resource will be deleted or replaced

- **Category:** `destructive`
- **Default severity:** `HIGH`
- **Resource types:** `aws_db_instance`, `aws_dynamodb_table`, `aws_ebs_volume`, `aws_efs_file_system`, `aws_eks_cluster`, `aws_elasticache_cluster`, `aws_elasticache_replication_group`, `aws_kms_key`, `aws_rds_cluster`, `aws_s3_bucket`
- **Why it matters:** Destroying or replacing a stateful resource risks permanent data loss and service downtime for every dependent workload.
- **Remediation:** Confirm snapshots/backups exist, verify whether an in-place change is possible, and consider lifecycle { prevent_destroy = true }.
- **References:** https://developer.hashicorp.com/terraform/language/meta-arguments/lifecycle

### PV-DST-002 — Data-safety protection regressed

- **Category:** `destructive`
- **Default severity:** `HIGH`
- **Resource types:** `aws_db_instance`, `aws_rds_cluster`, `aws_dynamodb_table`
- **Why it matters:** Disabling deletion protection, Multi-AZ failover, or backups removes safeguards that protect production data from accidental deletion or outages.
- **Remediation:** Keep deletion_protection = true, multi_az = true for production databases, non-zero backup retention, and skip_final_snapshot = false.

### PV-DST-003 — Resource replacement forced by attribute change

- **Category:** `destructive`
- **Default severity:** `INFO`
- **Resource types:** `*`
- **Why it matters:** Explains exactly which immutable attributes forced Terraform to destroy and recreate a resource instead of updating it in place.
- **Remediation:** If replacement is unintended, revert the listed attribute change or check provider documentation for in-place migration paths.

### PV-DST-004 — Large change set in a single plan

- **Category:** `destructive`
- **Default severity:** `MEDIUM`
- **Why it matters:** Large applies are harder to review thoroughly and increase the chance of cascading failures or partial-apply state drift.
- **Remediation:** Split unrelated changes into smaller, focused pull requests or separate Terraform state workspaces.
- **Known false-positive notes:** Initial environment bootstraps legitimately create many resources at once.

## COST (3)

| ID | Title | Severity | Scope |
|---|---|---|---|
| [PV-CST-001](#pv-cst-001) | Estimated monthly cost increase exceeds threshold | `MEDIUM` | `plan` |
| [PV-CST-002](#pv-cst-002) | NAT Gateway created (always-on hourly cost) | `LOW` | `resource` |
| [PV-CST-003](#pv-cst-003) | Plan contains unpriced resources (partial cost coverage) | `INFO` | `plan` |

### PV-CST-001 — Estimated monthly cost increase exceeds threshold

- **Category:** `cost`
- **Default severity:** `MEDIUM`
- **Why it matters:** Unexpected recurring spend can silently accumulate after merge unless surfaced during plan review.
- **Remediation:** Verify instance sizing, Multi-AZ settings, and NAT Gateway counts match expected load and budget.
- **Known false-positive notes:** Based on a static On-Demand snapshot (730 h/mo); Reserved Instances and Savings Plans are not reflected.

### PV-CST-002 — NAT Gateway created (always-on hourly cost)

- **Category:** `cost`
- **Default severity:** `LOW`
- **Resource types:** `aws_nat_gateway`
- **Why it matters:** Each NAT Gateway incurs a fixed hourly charge plus per-GB data processing fees, typically deployed one per Availability Zone.
- **Remediation:** Use VPC Gateway Endpoints for S3/DynamoDB to avoid data-processing charges, or consolidate to a single NAT Gateway in non-production environments.
- **References:** https://aws.amazon.com/vpc/pricing/

### PV-CST-003 — Plan contains unpriced resources (partial cost coverage)

- **Category:** `cost`
- **Default severity:** `INFO`
- **Why it matters:** Cost estimates must never masquerade as complete when usage-driven or unsupported resources are present in the change set.
- **Remediation:** Review the Cost tab's unpriced list for services billed by requests, storage volume, or data transfer.

## OPS (3)

| ID | Title | Severity | Scope |
|---|---|---|---|
| [PV-OPS-001](#pv-ops-001) | Taggable resource is missing required tags | `LOW` | `resource` |
| [PV-OPS-002](#pv-ops-002) | CloudWatch log group has no retention period | `LOW` | `resource` |
| [PV-OPS-003](#pv-ops-003) | DynamoDB table lacks point-in-time recovery | `LOW` | `resource` |

### PV-OPS-001 — Taggable resource is missing required tags

- **Category:** `ops`
- **Default severity:** `LOW`
- **Resource types:** `aws_instance`, `aws_db_instance`, `aws_rds_cluster`, `aws_s3_bucket`, `aws_ebs_volume`, `aws_vpc`, `aws_nat_gateway`, `aws_lb`, `aws_alb`, `aws_eks_cluster`, `aws_dynamodb_table`, `aws_efs_file_system`, `aws_elasticache_cluster`
- **Why it matters:** Consistent tagging enables cost allocation, incident ownership lookup, and automated lifecycle policies.
- **Remediation:** Add the missing tag keys (configured via required_tags in planverdict.yml) to the resource or provider default_tags.
- **Known false-positive notes:** Provider-level default_tags are usually merged into tags_all; this rule checks both tags and tags_all.

### PV-OPS-002 — CloudWatch log group has no retention period

- **Category:** `ops`
- **Default severity:** `LOW`
- **Resource types:** `aws_cloudwatch_log_group`
- **Why it matters:** Log groups without retention_in_days store logs indefinitely, causing quietly growing storage bills and compliance risk.
- **Remediation:** Set retention_in_days explicitly (for example, 30, 90, or 365 days depending on compliance requirements).
- **References:** https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/Working-with-log-groups-and-streams.html

### PV-OPS-003 — DynamoDB table lacks point-in-time recovery

- **Category:** `ops`
- **Default severity:** `LOW`
- **Resource types:** `aws_dynamodb_table`
- **Why it matters:** Point-in-time recovery (PITR) provides continuous backups for up to 35 days, guarding against accidental writes or deletes.
- **Remediation:** Enable point_in_time_recovery { enabled = true } on production DynamoDB tables.
- **References:** https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/PointInTimeRecovery.html

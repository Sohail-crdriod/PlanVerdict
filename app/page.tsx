import fs from "node:fs";
import path from "node:path";
import Link from "next/link";
import { ArrowRight, Database, DollarSign, GitBranch, ShieldCheck, Terminal } from "lucide-react";
import type { Review } from "@/lib/types";
import { LandingPreview } from "@/components/landing-preview";
import { CopyButton } from "@/components/copy-button";

const TF_COMMANDS = `terraform plan -out=tfplan
terraform show -json tfplan > plan.json`;

function loadPreviewReview(): Review {
  const filePath = path.join(process.cwd(), "public", "data", "preview-prod-db.json");
  return JSON.parse(fs.readFileSync(filePath, "utf-8")) as Review;
}

export default function HomePage() {
  const preview = loadPreviewReview();

  return (
    <div className="relative">
      {/* Hero */}
      <section className="bg-dev-grid relative border-b border-[var(--border)]">
        <div className="mx-auto max-w-7xl px-4 pb-16 pt-14 sm:px-6 sm:pb-20 sm:pt-20">
          <div className="max-w-3xl space-y-5">
            <div className="inline-flex items-center gap-2 rounded-full border border-[var(--border)] bg-[var(--surface)] px-3 py-1 text-xs text-[var(--text-muted)]">
              <ShieldCheck className="h-3.5 w-3.5 text-[var(--accent)]" aria-hidden="true" />
              <span>Stateless · No accounts · No cloud credentials · 26 explainable rules</span>
            </div>

            <h1 className="text-4xl font-semibold tracking-tight text-[var(--text)] sm:text-5xl lg:text-[56px] lg:leading-[1.06]">
              Review the change, not just the code.
            </h1>

            <p className="max-w-2xl text-base text-[var(--text-muted)] sm:text-lg leading-relaxed">
              Paste a <code className="font-mono text-[var(--text)]">terraform show -json</code> plan to surface destructive replacements, IAM & security risks, dependent blast radius, and AWS monthly cost deltas in seconds.
            </p>

            <div className="flex flex-wrap items-center gap-3 pt-2">
              <Link
                href="/review?sample=prod-db-replacement"
                className="inline-flex h-10 items-center gap-2 rounded-lg bg-[var(--accent)] px-5 text-sm font-semibold text-[var(--accent-fg)] transition-opacity hover:opacity-90"
              >
                Review a sample plan
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Link>
              <Link
                href="/review"
                className="inline-flex h-10 items-center rounded-lg border border-[var(--border)] bg-[var(--surface)] px-5 text-sm font-medium text-[var(--text)] transition-colors hover:bg-[var(--surface-2)]"
              >
                Paste your plan
              </Link>
            </div>
          </div>

          {/* Real Engine Preview */}
          <div className="mt-12">
            <LandingPreview review={preview} />
          </div>
        </div>
      </section>

      {/* Three value blocks */}
      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6">
        <div className="grid gap-4 md:grid-cols-3">
          <div className="rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-6 space-y-3">
            <div className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-[var(--critical)]/30 bg-[var(--critical)]/10 text-[var(--critical)]">
              <Database className="h-4 w-4" aria-hidden="true" />
            </div>
            <h2 className="text-base font-semibold text-[var(--text)]">Destructive changes</h2>
            <p className="text-sm leading-relaxed text-[var(--text-muted)]">
              Catches deletes and forced replacements of RDS, S3, EBS, DynamoDB, EKS, and KMS resources — pinpointing the exact <code className="font-mono text-xs text-[var(--text)]">replace_paths</code> attribute that triggered recreation.
            </p>
          </div>

          <div className="rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-6 space-y-3">
            <div className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-[var(--accent)]/30 bg-[var(--accent)]/10 text-[var(--accent)]">
              <GitBranch className="h-4 w-4" aria-hidden="true" />
            </div>
            <h2 className="text-base font-semibold text-[var(--text)]">Dependency blast radius</h2>
            <p className="text-sm leading-relaxed text-[var(--text-muted)]">
              Builds a directed graph from Terraform configuration references so you immediately see which downstream apps, parameters, and load balancers depend on a changing resource.
            </p>
          </div>

          <div className="rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-6 space-y-3">
            <div className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-[var(--high)]/30 bg-[var(--high)]/10 text-[var(--high)]">
              <DollarSign className="h-4 w-4" aria-hidden="true" />
            </div>
            <h2 className="text-base font-semibold text-[var(--text)]">Honest cost delta</h2>
            <p className="text-sm leading-relaxed text-[var(--text-muted)]">
              Estimates recurring AWS spend deltas from a dated static Price List snapshot across three regions — and explicitly lists every unpriced resource instead of hiding it as $0.
            </p>
          </div>
        </div>
      </section>

      {/* How it works 3 steps */}
      <section className="border-t border-[var(--border)] bg-[var(--surface)]/40">
        <div className="mx-auto max-w-7xl px-4 py-16 sm:px-6">
          <div className="max-w-2xl">
            <h2 className="text-2xl font-semibold tracking-tight text-[var(--text)]">
              How it works
            </h2>
            <p className="mt-2 text-sm text-[var(--text-muted)]">
              PlanVerdict evaluates resolved plan JSON rather than raw HCL — variables, modules, and concrete values are already evaluated.
            </p>
          </div>

          <div className="mt-8 grid gap-6 md:grid-cols-3">
            <div className="space-y-2">
              <span className="font-mono text-xs font-semibold text-[var(--accent)]">01</span>
              <h3 className="text-sm font-semibold text-[var(--text)]">Export your plan JSON</h3>
              <p className="text-xs leading-relaxed text-[var(--text-muted)]">
                Run your normal plan command and convert the binary plan to machine-readable JSON.
              </p>
            </div>
            <div className="space-y-2">
              <span className="font-mono text-xs font-semibold text-[var(--accent)]">02</span>
              <h3 className="text-sm font-semibold text-[var(--text)]">Inspect findings & graph</h3>
              <p className="text-xs leading-relaxed text-[var(--text-muted)]">
                Every finding includes before/after evidence, rationale, remediation, and a transparent 0–100 score contribution.
              </p>
            </div>
            <div className="space-y-2">
              <span className="font-mono text-xs font-semibold text-[var(--accent)]">03</span>
              <h3 className="text-sm font-semibold text-[var(--text)]">Ship in CI or PR comments</h3>
              <p className="text-xs leading-relaxed text-[var(--text-muted)]">
                Copy the Markdown PR comment, download SARIF 2.1.0, or run the exact same engine via CLI, Docker, or GitHub Action.
              </p>
            </div>
          </div>

          <div className="mt-8 overflow-hidden rounded-xl border border-[var(--border)] bg-[var(--bg)]">
            <div className="flex items-center justify-between border-b border-[var(--border)] bg-[var(--surface-2)]/60 px-4 py-2">
              <span className="inline-flex items-center gap-1.5 font-mono text-[11px] text-[var(--text-muted)]">
                <Terminal className="h-3.5 w-3.5" aria-hidden="true" />
                shell
              </span>
              <CopyButton text={TF_COMMANDS} label="Copy commands" size="xs" />
            </div>
            <pre className="overflow-x-auto p-4 font-mono text-xs leading-relaxed text-[var(--text)]">
              <code>{TF_COMMANDS}</code>
            </pre>
          </div>
        </div>
      </section>
    </div>
  );
}

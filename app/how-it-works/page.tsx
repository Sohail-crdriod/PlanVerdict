import type { Metadata } from "next";
import { Shield, Cpu, DollarSign, AlertTriangle, Lock } from "lucide-react";

export const metadata: Metadata = {
  title: "How it works",
  description:
    "Architecture, risk scoring formula, pricing snapshot assumptions, privacy model, and honest limitations of PlanVerdict.",
};

export default function HowItWorksPage() {
  return (
    <div className="mx-auto max-w-4xl space-y-10 px-4 py-10 sm:px-6">
      <div className="space-y-2">
        <h1 className="text-3xl font-semibold tracking-tight text-[var(--text)]">
          How PlanVerdict works
        </h1>
        <p className="text-sm leading-relaxed text-[var(--text-muted)]">
          Terraform lists the cloud changes it plans to make. PlanVerdict reads that list and shows what might break, who could gain access, and how costs could change. It never applies the plan.
        </p>
        <a href="/PlanVerdict-guide.docx" download className="inline-block pt-2 text-sm font-semibold text-accent hover:underline">Download the one-page guide (.docx)</a>
      </div>

      <section className="rounded-2xl border bg-surface p-6">
        <h2 className="text-lg font-semibold">Try the same plan before and after a fix</h2>
        <p className="mt-2 text-sm leading-relaxed text-text-muted">
          <a className="text-accent hover:underline" download href="/demos/PlanVerdict.zip">Download the demo files</a> and unzip them.
          In the <a className="text-accent hover:underline" href="/review">workspace</a>, upload <code>01-public-ssh.json</code>.
          The server allows login attempts from anywhere, scoring 35 out of 100.
          Choose <strong>New review</strong> and upload <code>02-private-ssh.json</code>.
          The plan now limits access to a private network. The warning clears, bringing the score to zero.
        </p>
      </section>

      {/* Architecture */}
      <section className="space-y-3">
        <h2 className="flex items-center gap-2 text-lg font-semibold text-[var(--text)]">
          <Cpu className="h-4 w-4 text-[var(--accent)]" aria-hidden="true" />
          Pipeline architecture
        </h2>
        <div className="overflow-x-auto rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5">
          <pre className="font-mono text-xs leading-relaxed text-[var(--text)]">
{`Browser (Next.js)
  └─ trims prior_state, planned_values, variables
  └─ POST /api/review  (stateless FastAPI, 4 MB cap)
        │
        ▼
planverdict (pure Python)
  ├─ parser.py      → format_version 1.x check, normalize, mask sensitive
  ├─ cost/engine.py → static AWS Price List snapshot (730 h/mo)
  ├─ graph.py       → networkx DAG from configuration references
  ├─ rules/*        → 26 @rule functions across 5 categories
  ├─ scoring.py     → deterministic 0–100 score + itemized breakdown
  └─ render/*       → JSON · Markdown · SARIF 2.1.0 · Rich terminal`}
          </pre>
        </div>
      </section>

      {/* Scoring Formula */}
      <section className="space-y-3">
        <h2 className="flex items-center gap-2 text-lg font-semibold text-[var(--text)]">
          <Shield className="h-4 w-4 text-[var(--accent)]" aria-hidden="true" />
          Risk score formula (0–100)
        </h2>
        <div className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5 space-y-4">
          <pre className="overflow-x-auto rounded-lg border border-[var(--border)] bg-[var(--bg)] p-3 font-mono text-xs text-[var(--accent)]">
{`score = clamp(0, 100,
    sum(severity_weight[f.severity], capped per severity)
  + destructive_bonus   # +25 if any stateful resource is deleted or replaced
  + cost_bonus          # +10 if delta > $50/mo and (> +50% or from $0)
)`}
          </pre>
          <div className="grid gap-3 sm:grid-cols-2 text-xs">
            <div className="rounded-lg border border-[var(--border)] bg-[var(--bg)] p-3">
              <p className="font-semibold text-[var(--text)]">Severity weights & caps</p>
              <ul className="mt-1.5 space-y-1 font-mono text-[var(--text-muted)]">
                <li>Critical: 35 pts (cap 70)</li>
                <li>High:     18 pts (cap 54)</li>
                <li>Medium:    7 pts (cap 21)</li>
                <li>Low:       2 pts (cap  8)</li>
                <li>Info:      0 pts (cap  0)</li>
              </ul>
            </div>
            <div className="rounded-lg border border-[var(--border)] bg-[var(--bg)] p-3">
              <p className="font-semibold text-[var(--text)]">Risk bands</p>
              <ul className="mt-1.5 space-y-1 font-mono text-[var(--text-muted)]">
                <li className="text-[var(--create)]">0–24   Low</li>
                <li className="text-[var(--medium)]">25–49  Moderate</li>
                <li className="text-[var(--high)]">50–74  High</li>
                <li className="text-[var(--critical)]">75–100 Critical</li>
              </ul>
            </div>
          </div>
          <p className="text-xs text-[var(--text-muted)]">
            Every score in the workspace exposes a &ldquo;Why this score?&rdquo; breakdown listing the exact contribution of each component. Weights and caps are configurable via <code className="font-mono text-[var(--text)]">planverdict.yml</code>.
          </p>
        </div>
      </section>

      {/* Cost snapshot */}
      <section className="space-y-3">
        <h2 className="flex items-center gap-2 text-lg font-semibold text-[var(--text)]">
          <DollarSign className="h-4 w-4 text-[var(--accent)]" aria-hidden="true" />
          Pricing snapshot & assumptions
        </h2>
        <div className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5 text-sm leading-relaxed text-[var(--text-muted)] space-y-2">
          <p>
            <strong className="text-[var(--text)]">Snapshot date:</strong>{" "}
            <code className="font-mono text-[var(--text)]">2026-12-21</code> ·{" "}
            <strong className="text-[var(--text)]">Regions:</strong>{" "}
            <code className="font-mono text-[var(--text)]">us-east-1, eu-west-1, ap-south-1</code>
          </p>
          <p>
            Modeled as On-Demand, Linux, Shared tenancy at <strong className="text-[var(--text)]">730 hours/month</strong>. Covers EC2, Launch Templates (base 1× rate), RDS (compute, Multi-AZ, storage), EBS (gp2/gp3/io1/io2 + extra IOPS/throughput), NAT Gateway (hourly base), ALB/NLB/GWLB (hourly base), EKS control plane &amp; node groups, ElastiCache, and public IPv4 / Elastic IPs.
          </p>
          <p>
            Usage-based costs (S3 storage/requests, data transfer, LCU usage, Lambda invocations, DynamoDB RCUs/WCUs, CloudWatch log ingestion) are never silently reported as $0 — they appear explicitly in the <code className="font-mono text-[var(--text)]">unpriced</code> disclosure list.
          </p>
        </div>
      </section>

      {/* Privacy */}
      <section className="space-y-3">
        <h2 className="flex items-center gap-2 text-lg font-semibold text-[var(--text)]">
          <Lock className="h-4 w-4 text-[var(--accent)]" aria-hidden="true" />
          Privacy & security model
        </h2>
        <div className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5 text-sm leading-relaxed text-[var(--text-muted)] space-y-2">
          <p>• The hosted API is completely stateless: no database, no accounts, no analytics of plan contents, and no request-body logging.</p>
          <p>• Values marked in <code className="font-mono text-[var(--text)]">before_sensitive</code> or <code className="font-mono text-[var(--text)]">after_sensitive</code> are masked as <code className="font-mono text-[var(--text)]">(sensitive)</code> before rendering or returning responses.</p>
          <p>• Client-side trimming strips <code className="font-mono text-[var(--text)]">prior_state</code>, <code className="font-mono text-[var(--text)]">planned_values</code>, and <code className="font-mono text-[var(--text)]">variables</code> before transmission.</p>
          <p>• Because providers do not always mark secret attributes as sensitive, always use the CLI, Docker image, or GitHub Action for private production plans.</p>
        </div>
      </section>

      {/* Honest limitations */}
      <section className="space-y-3">
        <h2 className="flex items-center gap-2 text-lg font-semibold text-[var(--text)]">
          <AlertTriangle className="h-4 w-4 text-[var(--medium)]" aria-hidden="true" />
          Known limitations
        </h2>
        <ul className="space-y-2 rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5 text-sm leading-relaxed text-[var(--text-muted)]">
          <li>• <strong className="text-[var(--text)]">AWS only in v1:</strong> the normalized Change model is provider-agnostic so Azure/GCP rule packs can be added later.</li>
          <li>• <strong className="text-[var(--text)]">Small focused rule set:</strong> complements — does not replace — broad scanners like Checkov, Trivy, or KICS.</li>
          <li>• <strong className="text-[var(--text)]">Inferred dependencies:</strong> edges come from <code className="font-mono text-[var(--text)]">configuration</code> references; implicit provider-side dependencies are invisible.</li>
          <li>• <strong className="text-[var(--text)]">No HCL line numbers in plans:</strong> SARIF reports logical resource addresses instead of source file line numbers.</li>
        </ul>
      </section>
    </div>
  );
}

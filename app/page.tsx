import Link from "next/link";
import { ArrowRight, FileUp, LockKeyhole, Play, Terminal } from "lucide-react";
import { PlanArt } from "@/components/plan-art";
import { LandingPreview } from "@/components/landing-preview";
import { CopyButton } from "@/components/copy-button";

const TF_COMMANDS = `terraform plan -out=tfplan
terraform show -json tfplan > plan.json`;

export default function HomePage() {
  return (
    <div>
      <section className="hero">
        <div className="mx-auto grid max-w-7xl items-center px-4 sm:px-6 lg:grid-cols-[1.1fr_1fr]">
          <div className="relative z-10 pt-12 lg:py-20">
            <div className="flex items-center gap-2.5 font-mono text-xs font-medium tracking-[.13em] text-accent">
              <span className="h-px w-7 bg-accent"/> TERRAFORM PLAN REVIEW
            </div>
            <h1 className="mt-6 text-[clamp(2.1rem,5vw,4.35rem)] leading-[1.055] font-semibold tracking-[-.058em]">
              Catch risky changes<br/><span>before you apply.</span>
            </h1>
            <p className="mt-6 max-w-[540px] text-base leading-relaxed text-text-muted sm:text-[19px]">
              PlanVerdict checks your Terraform plan for security risks, resources that could be deleted, and changes to your monthly AWS bill.
            </p>
            <div className="mt-8 flex flex-wrap gap-3 text-sm font-semibold sm:text-base">
              <Link href="/review?sample=prod-db-replacement" className="primary hero-link">
                <Play size={16} fill="currentColor"/> Try live demo
              </Link>
              <Link href="/review" className="hero-link border bg-surface hover:bg-surface-2">
                <FileUp size={18}/> Review a plan
              </Link>
            </div>
            <p className="mt-5 flex items-center gap-2 text-[13px] text-text-muted">
              <LockKeyhole size={14}/> No sign-up or AWS credentials required
            </p>
          </div>
          <PlanArt/>
        </div>
      </section>
      <LandingPreview/>
      {/* How it works 3 steps */}
      <section className="border-t border-[var(--border)] bg-[var(--surface)]/40">
        <div className="mx-auto max-w-7xl px-4 py-16 sm:px-6">
          <div className="max-w-2xl">
            <h2 className="text-2xl font-semibold tracking-tight text-[var(--text)]">
              How it works
            </h2>
            <p className="mt-2 text-sm text-[var(--text-muted)]">
              Terraform creates a list of proposed changes. PlanVerdict reviews that list without applying anything.
            </p>
          </div>

          <div className="mt-8 grid gap-6 md:grid-cols-3">
            <div className="space-y-2">
              <span className="font-mono text-xs font-semibold text-[var(--accent)]">01</span>
              <h3 className="text-sm font-semibold text-[var(--text)]">Export your plan JSON</h3>
              <p className="text-sm leading-relaxed text-[var(--text-muted)]">
                Run your normal plan command and convert the binary plan to machine-readable JSON.
              </p>
            </div>
            <div className="space-y-2">
              <span className="font-mono text-xs font-semibold text-[var(--accent)]">02</span>
              <h3 className="text-sm font-semibold text-[var(--text)]">Inspect findings & graph</h3>
              <p className="text-sm leading-relaxed text-[var(--text-muted)]">
                See why a change was flagged, what depends on it, and how you could fix it. Higher scores mean greater risk.
              </p>
            </div>
            <div className="space-y-2">
              <span className="font-mono text-xs font-semibold text-[var(--accent)]">03</span>
              <h3 className="text-sm font-semibold text-[var(--text)]">Share the review</h3>
              <p className="text-sm leading-relaxed text-[var(--text-muted)]">
                Copy the report into a pull request or run the same checks automatically with GitHub Actions.
              </p>
            </div>
          </div>

          <Link className="mt-6 inline-flex items-center gap-2 text-sm text-accent" href="/how-it-works">Explore the architecture <ArrowRight size={15}/></Link>
          <div className="mt-8 overflow-hidden rounded-xl border border-[var(--border)] bg-[var(--bg)]">
            <div className="flex items-center justify-between border-b border-[var(--border)] bg-[var(--surface-2)]/60 px-4 py-2">
              <span className="inline-flex items-center gap-1.5 font-mono text-[11px] text-[var(--text-muted)]">
                <Terminal className="h-3.5 w-3.5" aria-hidden="true" />
                shell
              </span>
              <CopyButton text={TF_COMMANDS} label="Copy commands" size="xs" />
            </div>
            <pre className="overflow-x-auto p-4 font-mono text-sm leading-relaxed text-[var(--text)]">
              <code>{TF_COMMANDS}</code>
            </pre>
          </div>
        </div>
      </section>
    </div>
  );
}

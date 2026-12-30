"use client";

import Link from "next/link";
import { useState } from "react";
import { ArrowRight, Database, GitBranch } from "lucide-react";
import type { Review } from "@/lib/types";
import { formatUsd } from "@/lib/utils";
import { ScoreRing } from "./score-ring";
import { SeverityBadge } from "./severity-badge";

export function LandingPreview({ review }: { review: Review }) {
  const [selectedIdx, setSelectedIdx] = useState(0);
  const topFindings = review.findings.slice(0, 4);
  const active = topFindings[selectedIdx] ?? topFindings[0];
  const rdsImpact = review.graph.impact["aws_db_instance.main"] ?? [];

  return (
    <div className="overflow-hidden rounded-2xl border border-[var(--border)] bg-[var(--surface)]">
      {/* Window chrome */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--border)] bg-[var(--surface-2)]/70 px-4 py-2.5 text-xs">
        <div className="flex items-center gap-2 font-mono text-[11px] text-[var(--text-muted)]">
          <span className="h-2.5 w-2.5 rounded-full bg-[var(--critical)]/70" />
          <span className="h-2.5 w-2.5 rounded-full bg-[var(--medium)]/70" />
          <span className="h-2.5 w-2.5 rounded-full bg-[var(--create)]/70" />
          <span className="ml-2">samples/prod-db-replacement.json</span>
        </div>
        <span className="font-mono text-[11px] text-[var(--text-muted)]">
          live engine output · {review.cost.region} · snapshot {review.cost.snapshot_date}
        </span>
      </div>

      {/* Header strip */}
      <div className="grid gap-4 border-b border-[var(--border)] p-5 md:grid-cols-12 md:items-center">
        <div className="flex items-center gap-4 md:col-span-5">
          <ScoreRing score={review.risk.score} band={review.risk.band} size={76} />
          <div>
            <p className="text-xs font-medium uppercase tracking-wider text-[var(--text-muted)]">
              Risk assessment
            </p>
            <p className="mt-0.5 text-sm font-semibold text-[var(--text)]">
              1 stateful resource replaced
            </p>
            <p className="mt-0.5 font-mono text-xs text-[var(--text-muted)]">
              +{review.summary.create} ~{review.summary.update} -{review.summary.delete} ±{review.summary.replace}
            </p>
          </div>
        </div>

        <div className="grid grid-cols-2 gap-3 md:col-span-7">
          <div className="rounded-lg border border-[var(--border)] bg-[var(--bg)] p-3">
            <p className="flex items-center gap-1.5 text-[11px] text-[var(--text-muted)]">
              <GitBranch className="h-3.5 w-3.5 text-[var(--accent)]" aria-hidden="true" />
              Blast radius
            </p>
            <p className="mt-1 font-mono text-lg font-semibold tabular-nums text-[var(--text)]">
              {rdsImpact.length} dependent{rdsImpact.length === 1 ? "" : "s"}
            </p>
          </div>
          <div className="rounded-lg border border-[var(--border)] bg-[var(--bg)] p-3">
            <p className="flex items-center gap-1.5 text-[11px] text-[var(--text-muted)]">
              <Database className="h-3.5 w-3.5 text-[var(--high)]" aria-hidden="true" />
              Cost delta
            </p>
            <p className="mt-1 font-mono text-lg font-semibold tabular-nums text-[var(--high)]">
              {formatUsd(review.cost.delta, true)}/mo
            </p>
          </div>
        </div>
      </div>

      {/* Interactive finding list + detail */}
      <div className="grid md:grid-cols-12">
        <div className="divide-y divide-[var(--border)] border-b border-[var(--border)] md:col-span-6 md:border-b-0 md:border-r">
          {topFindings.map((f, idx) => (
            <button
              key={`${f.rule_id}-${f.resource}`}
              type="button"
              onClick={() => setSelectedIdx(idx)}
              className={`flex w-full flex-col gap-1 px-4 py-3 text-left transition-colors ${
                selectedIdx === idx
                  ? "bg-[var(--accent)]/8"
                  : "hover:bg-[var(--surface-2)]/50"
              }`}
            >
              <div className="flex items-center gap-2">
                <SeverityBadge severity={f.severity} />
                <span className="font-mono text-[11px] text-[var(--text-muted)]">
                  {f.rule_id}
                </span>
              </div>
              <p className="text-xs font-medium text-[var(--text)]">{f.title}</p>
              <code className="font-mono text-[11px] text-[var(--text-muted)] truncate">
                {f.resource}
              </code>
            </button>
          ))}
        </div>

        <div className="flex flex-col justify-between gap-4 p-5 md:col-span-6">
          {active ? (
            <div className="space-y-3">
              <div className="flex items-center gap-2">
                <SeverityBadge severity={active.severity} />
                <span className="font-mono text-xs text-[var(--text-muted)]">
                  {active.rule_id}
                </span>
              </div>
              <p className="text-sm font-medium text-[var(--text)] leading-relaxed">
                {active.message}
              </p>
              <p className="text-xs text-[var(--text-muted)] leading-relaxed">
                <strong className="text-[var(--text)]">Why it matters:</strong>{" "}
                {active.why_it_matters}
              </p>
              {active.fix_snippet ? (
                <pre className="overflow-x-auto rounded-lg border border-[var(--border)] bg-[var(--bg)] p-3 font-mono text-[11px] text-[var(--accent)]">
                  <code>{active.fix_snippet}</code>
                </pre>
              ) : null}
            </div>
          ) : null}

          <div className="flex items-center justify-end">
            <Link
              href="/review?sample=prod-db-replacement"
              className="inline-flex items-center gap-1.5 text-xs font-semibold text-[var(--accent)] hover:underline"
            >
              Open full workspace with graph & cost chart
              <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}

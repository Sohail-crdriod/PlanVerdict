"use client";

import { useMemo, useState } from "react";
import { Search, ExternalLink } from "lucide-react";
import type { RuleMetadata, Severity } from "@/lib/types";
import { SeverityBadge } from "./severity-badge";
import { CopyButton } from "./copy-button";
import { cn } from "@/lib/utils";

const CATEGORIES = ["all", "security", "iam", "destructive", "cost", "ops"];
const SEVERITIES: (Severity | "all")[] = ["all", "critical", "high", "medium", "low", "info"];

export function RulesCatalog({ rules }: { rules: RuleMetadata[] }) {
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("all");
  const [severity, setSeverity] = useState<Severity | "all">("all");

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return rules.filter((r) => {
      if (category !== "all" && r.category !== category) return false;
      if (severity !== "all" && r.severity !== severity) return false;
      if (q) {
        return `${r.id} ${r.title} ${r.rationale} ${r.remediation} ${r.resource_types.join(" ")}`
          .toLowerCase()
          .includes(q);
      }
      return true;
    });
  }, [rules, query, category, severity]);

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-10 sm:px-6">
      <div className="space-y-2">
        <h1 className="text-3xl font-semibold tracking-tight text-[var(--text)]">
          Rule catalog
        </h1>
        <p className="max-w-2xl text-sm text-[var(--text-muted)]">
          Auto-generated directly from the Python rule registry ({rules.length} rules). Every rule ships with positive and negative test fixtures, rationale, remediation, and known false-positive notes.
        </p>
      </div>

      {/* Filters */}
      <div className="flex flex-col gap-3 rounded-xl border border-[var(--border)] bg-[var(--surface)] p-3.5 sm:flex-row sm:items-center">
        <div className="relative flex-1">
          <Search
            className="pointer-events-none absolute left-2.5 top-1/2 h-4 w-4 -translate-y-1/2 text-[var(--text-muted)]"
            aria-hidden="true"
          />
          <input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search rule ID, resource type, or keyword..."
            aria-label="Search rules"
            className="h-9 w-full rounded-lg border border-[var(--border)] bg-[var(--bg)] pl-9 pr-3 text-sm text-[var(--text)] placeholder:text-[var(--text-muted)] focus:border-[var(--accent)] focus:outline-none"
          />
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <select
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            aria-label="Filter by category"
            className="h-9 rounded-lg border border-[var(--border)] bg-[var(--bg)] px-3 text-xs font-medium text-[var(--text)] capitalize"
          >
            {CATEGORIES.map((c) => (
              <option key={c} value={c}>
                {c === "all" ? "All categories" : c}
              </option>
            ))}
          </select>
          <select
            value={severity}
            onChange={(e) => setSeverity(e.target.value as Severity | "all")}
            aria-label="Filter by severity"
            className="h-9 rounded-lg border border-[var(--border)] bg-[var(--bg)] px-3 text-xs font-medium text-[var(--text)] capitalize"
          >
            {SEVERITIES.map((s) => (
              <option key={s} value={s}>
                {s === "all" ? "All severities" : s}
              </option>
            ))}
          </select>
        </div>
      </div>

      <p className="text-xs text-[var(--text-muted)] tabular-nums">
        Showing {filtered.length} of {rules.length} rules
      </p>

      <div className="space-y-3">
        {filtered.map((r) => (
          <article
            key={r.id}
            id={r.id}
            className={cn(
              "scroll-mt-20 rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5 space-y-3",
            )}
          >
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div className="space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <a
                    href={`#${r.id}`}
                    className="font-mono text-xs font-semibold text-[var(--accent)] hover:underline"
                  >
                    {r.id}
                  </a>
                  <SeverityBadge severity={r.severity} />
                  <span className="rounded border border-[var(--border)] bg-[var(--surface-2)] px-1.5 py-0.5 text-[10px] font-medium uppercase tracking-wide text-[var(--text-muted)]">
                    {r.category}
                  </span>
                  <span className="text-[11px] text-[var(--text-muted)]">
                    scope: {r.scope}
                  </span>
                </div>
                <h2 className="text-base font-semibold text-[var(--text)]">{r.title}</h2>
              </div>
              <CopyButton text={r.id} label="Copy ID" size="xs" />
            </div>

            <div className="grid gap-3 md:grid-cols-2 text-xs">
              <div>
                <p className="font-semibold text-[var(--text)]">Why it matters</p>
                <p className="mt-1 leading-relaxed text-[var(--text-muted)]">{r.rationale}</p>
              </div>
              <div>
                <p className="font-semibold text-[var(--text)]">Remediation</p>
                <p className="mt-1 leading-relaxed text-[var(--text-muted)]">{r.remediation}</p>
              </div>
            </div>

            {r.false_positive_notes ? (
              <p className="rounded-lg border border-[var(--border)] bg-[var(--bg)] px-3 py-2 text-xs text-[var(--text-muted)]">
                <strong className="text-[var(--text)]">False-positive notes:</strong>{" "}
                {r.false_positive_notes}
              </p>
            ) : null}

            <div className="flex flex-wrap items-center justify-between gap-2 pt-1 text-[11px] text-[var(--text-muted)]">
              <div className="flex flex-wrap gap-1.5">
                {r.resource_types.map((t) => (
                  <code
                    key={t}
                    className="rounded bg-[var(--surface-2)] px-1.5 py-0.5 font-mono text-[10px] text-[var(--text)]"
                  >
                    {t}
                  </code>
                ))}
              </div>
              {r.references.map((url) => (
                <a
                  key={url}
                  href={url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 text-[var(--accent)] hover:underline"
                >
                  Docs <ExternalLink className="h-3 w-3" aria-hidden="true" />
                </a>
              ))}
            </div>
          </article>
        ))}
      </div>
    </div>
  );
}

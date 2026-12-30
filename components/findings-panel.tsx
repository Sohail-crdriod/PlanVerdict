"use client";

import { useMemo, useState } from "react";
import {
  ChevronDown,
  ChevronRight,
  ExternalLink,
  Search,
  CheckCircle2,
  Layers,
} from "lucide-react";
import type { Finding, Severity } from "@/lib/types";
import { cn, formatEvidenceValue } from "@/lib/utils";
import { SeverityBadge } from "./severity-badge";
import { CopyButton } from "./copy-button";

const SEVERITIES: Severity[] = ["critical", "high", "medium", "low", "info"];

export function FindingsPanel({
  findings,
  suppressedFindings,
  resourcesChanged,
  deltaUsd,
}: {
  findings: Finding[];
  suppressedFindings: Finding[];
  resourcesChanged: number;
  deltaUsd: number;
}) {
  const [query, setQuery] = useState("");
  const [selectedSeverities, setSelectedSeverities] = useState<Set<Severity>>(new Set());
  const [selectedCategory, setSelectedCategory] = useState<string>("all");
  const [groupByResource, setGroupByResource] = useState(false);
  const [showSuppressed, setShowSuppressed] = useState(false);
  const [expanded, setExpanded] = useState<Set<string>>(() => {
    const initial = new Set<string>();
    if (findings[0]) {
      initial.add(`${findings[0].rule_id}:${findings[0].resource}:0`);
    }
    return initial;
  });

  const categories = useMemo(() => {
    const set = new Set(findings.map((f) => f.category));
    return ["all", ...Array.from(set).sort()];
  }, [findings]);

  const toggleSeverity = (sev: Severity) => {
    setSelectedSeverities((prev) => {
      const next = new Set(prev);
      if (next.has(sev)) next.delete(sev);
      else next.add(sev);
      return next;
    });
  };

  const toggleExpand = (key: string) => {
    setExpanded((prev) => {
      const next = new Set(prev);
      if (next.has(key)) next.delete(key);
      else next.add(key);
      return next;
    });
  };

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return findings.filter((f) => {
      if (selectedSeverities.size > 0 && !selectedSeverities.has(f.severity)) return false;
      if (selectedCategory !== "all" && f.category !== selectedCategory) return false;
      if (q) {
        const hay = `${f.rule_id} ${f.title} ${f.resource} ${f.message} ${f.category}`.toLowerCase();
        return hay.includes(q);
      }
      return true;
    });
  }, [findings, query, selectedSeverities, selectedCategory]);

  const grouped = useMemo(() => {
    const map = new Map<string, { key: string; finding: Finding }[]>();
    filtered.forEach((f, idx) => {
      const key = `${f.rule_id}:${f.resource}:${idx}`;
      const list = map.get(f.resource) || [];
      list.push({ key, finding: f });
      map.set(f.resource, list);
    });
    return Array.from(map.entries());
  }, [filtered]);

  if (findings.length === 0 && suppressedFindings.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center rounded-xl border border-[var(--border)] bg-[var(--surface)] px-6 py-14 text-center">
        <div className="mb-3 inline-flex h-11 w-11 items-center justify-center rounded-full border border-[var(--create)]/30 bg-[var(--create)]/12 text-[var(--create)]">
          <CheckCircle2 className="h-5 w-5" aria-hidden="true" />
        </div>
        <h3 className="text-base font-semibold text-[var(--text)]">No active findings</h3>
        <p className="mt-1 max-w-md text-sm text-[var(--text-muted)]">
          {resourcesChanged} resource{resourcesChanged === 1 ? "" : "s"} change with{" "}
          <span className="font-mono tabular-nums">
            {deltaUsd >= 0 ? "+" : "-"}${Math.abs(deltaUsd).toFixed(2)}/mo
          </span>{" "}
          estimated delta. None of the built-in rules triggered.
        </p>
      </div>
    );
  }

  const renderFindingRow = (f: Finding, key: string) => {
    const isOpen = expanded.has(key);
    return (
      <div
        key={key}
        className={cn(
          "overflow-hidden rounded-xl border border-[var(--border)] bg-[var(--surface)] transition-colors",
          isOpen && "border-[var(--text-muted)]/35",
        )}
      >
        <button
          type="button"
          onClick={() => toggleExpand(key)}
          aria-expanded={isOpen}
          className="flex w-full items-start gap-3 px-4 py-3 text-left transition-colors hover:bg-[var(--surface-2)]/60"
        >
          <span className="mt-0.5 text-[var(--text-muted)]">
            {isOpen ? (
              <ChevronDown className="h-4 w-4" aria-hidden="true" />
            ) : (
              <ChevronRight className="h-4 w-4" aria-hidden="true" />
            )}
          </span>

          <div className="flex min-w-0 flex-1 flex-col gap-1.5 sm:flex-row sm:items-center sm:justify-between">
            <div className="min-w-0 flex-1">
              <div className="flex flex-wrap items-center gap-2">
                <SeverityBadge severity={f.severity} />
                <span className="font-mono text-xs font-medium text-[var(--text-muted)]">
                  {f.rule_id}
                </span>
                {f.pre_existing ? (
                  <span className="rounded border border-[var(--border)] bg-[var(--surface-2)] px-1.5 py-0.5 text-[10px] font-medium uppercase tracking-wide text-[var(--text-muted)]">
                    Pre-existing
                  </span>
                ) : null}
                {f.suppressed ? (
                  <span className="rounded border border-[var(--border)] bg-[var(--surface-2)] px-1.5 py-0.5 text-[10px] font-medium uppercase tracking-wide text-[var(--text-muted)]">
                    Suppressed
                  </span>
                ) : null}
              </div>
              <p className="mt-1 text-sm font-medium text-[var(--text)]">{f.title}</p>
            </div>

            <div className="flex shrink-0 items-center gap-1.5 sm:pl-4">
              <code className="max-w-[260px] truncate rounded bg-[var(--surface-2)] px-2 py-0.5 font-mono text-[11px] text-[var(--text-muted)]">
                {f.resource}
              </code>
            </div>
          </div>
        </button>

        {isOpen ? (
          <div className="border-t border-[var(--border)] bg-[var(--bg)]/50 px-4 py-4 sm:pl-11 space-y-4 text-sm">
            <div className="flex flex-wrap items-start justify-between gap-2">
              <p className="text-[var(--text)] leading-relaxed">{f.message}</p>
              <CopyButton text={f.resource} label="Copy address" size="xs" />
            </div>

            <div className="grid gap-3 md:grid-cols-2">
              <div className="rounded-lg border border-[var(--border)] bg-[var(--surface)] p-3">
                <p className="text-[11px] font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                  Why it matters
                </p>
                <p className="mt-1 text-xs leading-relaxed text-[var(--text)]">
                  {f.why_it_matters}
                </p>
              </div>
              <div className="rounded-lg border border-[var(--border)] bg-[var(--surface)] p-3">
                <p className="text-[11px] font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                  Remediation
                </p>
                <p className="mt-1 text-xs leading-relaxed text-[var(--text)]">
                  {f.remediation}
                </p>
              </div>
            </div>

            {f.evidence.length > 0 ? (
              <div className="rounded-lg border border-[var(--border)] bg-[var(--surface)] overflow-hidden">
                <div className="border-b border-[var(--border)] bg-[var(--surface-2)]/60 px-3 py-1.5 text-[11px] font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                  Evidence diff
                </div>
                <div className="divide-y divide-[var(--border)] font-mono text-xs">
                  {f.evidence.map((ev, i) => (
                    <div key={`${ev.path}-${i}`} className="grid gap-1 px-3 py-2 sm:grid-cols-12 sm:items-baseline">
                      <span className="font-medium text-[var(--text-muted)] sm:col-span-3 truncate">
                        {ev.path}
                      </span>
                      <div className="flex flex-wrap items-baseline gap-2 sm:col-span-9 break-all">
                        <span className="rounded bg-[var(--delete)]/10 px-1.5 py-0.5 text-[var(--delete)] line-through decoration-[var(--delete)]/50">
                          {formatEvidenceValue(ev.before)}
                        </span>
                        <span className="text-[var(--text-muted)]" aria-hidden="true">→</span>
                        <span className="rounded bg-[var(--create)]/10 px-1.5 py-0.5 text-[var(--create)]">
                          {formatEvidenceValue(ev.after)}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ) : null}

            {f.fix_snippet ? (
              <div className="overflow-hidden rounded-lg border border-[var(--border)] bg-[var(--surface)]">
                <div className="flex items-center justify-between border-b border-[var(--border)] bg-[var(--surface-2)]/60 px-3 py-1.5">
                  <span className="text-[11px] font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                    Suggested fix (HCL)
                  </span>
                  <CopyButton text={f.fix_snippet} label="Copy snippet" size="xs" />
                </div>
                <pre className="overflow-x-auto p-3 font-mono text-xs leading-relaxed text-[var(--accent)]">
                  <code>{f.fix_snippet}</code>
                </pre>
              </div>
            ) : null}

            {f.references.length > 0 ? (
              <div className="flex flex-wrap items-center gap-3 text-xs text-[var(--text-muted)]">
                <span className="font-medium">References:</span>
                {f.references.map((url) => (
                  <a
                    key={url}
                    href={url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 text-[var(--accent)] hover:underline"
                  >
                    <span className="truncate max-w-[320px]">{new URL(url).hostname}</span>
                    <ExternalLink className="h-3 w-3" aria-hidden="true" />
                  </a>
                ))}
              </div>
            ) : null}
          </div>
        ) : null}
      </div>
    );
  };

  return (
    <div className="space-y-4">
      {/* Filter Toolbar */}
      <div className="flex flex-col gap-3 rounded-xl border border-[var(--border)] bg-[var(--surface)] p-3">
        <div className="flex flex-wrap items-center gap-2">
          <div className="relative min-w-[200px] flex-1">
            <Search
              className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[var(--text-muted)]"
              aria-hidden="true"
            />
            <input
              type="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Filter by rule id, resource, or text..."
              aria-label="Filter findings"
              className="h-8 w-full rounded-md border border-[var(--border)] bg-[var(--bg)] pl-8 pr-3 text-xs text-[var(--text)] placeholder:text-[var(--text-muted)] focus:border-[var(--accent)] focus:outline-none"
            />
          </div>

          <select
            value={selectedCategory}
            onChange={(e) => setSelectedCategory(e.target.value)}
            aria-label="Filter by category"
            className="h-8 rounded-md border border-[var(--border)] bg-[var(--bg)] px-2.5 text-xs text-[var(--text)] focus:border-[var(--accent)] focus:outline-none"
          >
            {categories.map((cat) => (
              <option key={cat} value={cat}>
                {cat === "all" ? "All categories" : cat.toUpperCase()}
              </option>
            ))}
          </select>

          <button
            type="button"
            onClick={() => setGroupByResource((v) => !v)}
            className={cn(
              "inline-flex h-8 items-center gap-1.5 rounded-md border px-2.5 text-xs font-medium transition-colors",
              groupByResource
                ? "border-[var(--accent)]/40 bg-[var(--accent)]/12 text-[var(--accent)]"
                : "border-[var(--border)] bg-[var(--bg)] text-[var(--text-muted)] hover:text-[var(--text)]",
            )}
          >
            <Layers className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Group by resource</span>
          </button>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-1.5">
            {SEVERITIES.map((sev) => {
              const count = findings.filter((f) => f.severity === sev).length;
              const active = selectedSeverities.has(sev);
              return (
                <button
                  key={sev}
                  type="button"
                  onClick={() => toggleSeverity(sev)}
                  className={cn(
                    "inline-flex items-center gap-1.5 rounded-md border px-2 py-1 text-[11px] font-medium capitalize transition-colors",
                    active
                      ? "border-[var(--accent)]/50 bg-[var(--accent)]/15 text-[var(--text)]"
                      : "border-[var(--border)] bg-[var(--bg)] text-[var(--text-muted)] hover:text-[var(--text)]",
                  )}
                >
                  <span>{sev}</span>
                  <span className="font-mono tabular-nums opacity-75">{count}</span>
                </button>
              );
            })}
          </div>

          {suppressedFindings.length > 0 ? (
            <button
              type="button"
              onClick={() => setShowSuppressed((v) => !v)}
              className="text-xs text-[var(--text-muted)] hover:text-[var(--text)] underline-offset-2 hover:underline"
            >
              {showSuppressed ? "Hide" : "Show"} suppressed ({suppressedFindings.length})
            </button>
          ) : null}
        </div>
      </div>

      {/* Results */}
      {filtered.length === 0 ? (
        <div className="rounded-xl border border-[var(--border)] bg-[var(--surface)] px-4 py-8 text-center text-sm text-[var(--text-muted)]">
          No findings match your current filters.
        </div>
      ) : groupByResource ? (
        <div className="space-y-4">
          {grouped.map(([resource, items]) => (
            <div key={resource} className="space-y-2">
              <div className="flex items-center justify-between px-1">
                <code className="font-mono text-xs font-semibold text-[var(--text)]">
                  {resource}
                </code>
                <span className="text-[11px] text-[var(--text-muted)] tabular-nums">
                  {items.length} finding{items.length === 1 ? "" : "s"}
                </span>
              </div>
              <div className="space-y-2">
                {items.map(({ key, finding }) => renderFindingRow(finding, key))}
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="space-y-2">
          {filtered.map((f, idx) =>
            renderFindingRow(f, `${f.rule_id}:${f.resource}:${idx}`),
          )}
        </div>
      )}

      {showSuppressed && suppressedFindings.length > 0 ? (
        <div className="space-y-2 pt-2">
          <h4 className="px-1 text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
            Suppressed findings
          </h4>
          {suppressedFindings.map((f, idx) =>
            renderFindingRow(f, `sup:${f.rule_id}:${f.resource}:${idx}`),
          )}
        </div>
      ) : null}
    </div>
  );
}

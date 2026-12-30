"use client";

import { useMemo, useState } from "react";
import { ArrowUpDown, Database, Search } from "lucide-react";
import type { ChangeEntry, ChangeKind } from "@/lib/types";
import { ActionGlyph } from "./action-glyph";
import { CopyButton } from "./copy-button";

type SortKey = "address" | "kind" | "dependent_count";

export function ChangesTable({ changes }: { changes: ChangeEntry[] }) {
  const [query, setQuery] = useState("");
  const [actionFilter, setActionFilter] = useState<ChangeKind | "all">("all");
  const [sortKey, setSortKey] = useState<SortKey>("address");
  const [sortDir, setSortDir] = useState<"asc" | "desc">("asc");

  const toggleSort = (key: SortKey) => {
    if (sortKey === key) setSortDir((d) => (d === "asc" ? "desc" : "asc"));
    else {
      setSortKey(key);
      setSortDir(key === "dependent_count" ? "desc" : "asc");
    }
  };

  const rows = useMemo(() => {
    const q = query.trim().toLowerCase();
    return changes
      .filter((c) => {
        if (actionFilter !== "all" && c.kind !== actionFilter) return false;
        if (q) {
          return `${c.address} ${c.type} ${c.module_address} ${c.replace_paths.join(" ")}`
            .toLowerCase()
            .includes(q);
        }
        return true;
      })
      .sort((a, b) => {
        let cmp = 0;
        if (sortKey === "dependent_count") cmp = a.dependent_count - b.dependent_count;
        else cmp = a[sortKey].localeCompare(b[sortKey]);
        return sortDir === "asc" ? cmp : -cmp;
      });
  }, [changes, query, actionFilter, sortKey, sortDir]);

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-2 rounded-xl border border-[var(--border)] bg-[var(--surface)] p-3">
        <div className="relative min-w-[200px] flex-1">
          <Search
            className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[var(--text-muted)]"
            aria-hidden="true"
          />
          <input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search resource address, type, or module..."
            aria-label="Search changes"
            className="h-8 w-full rounded-md border border-[var(--border)] bg-[var(--bg)] pl-8 pr-3 text-xs text-[var(--text)] placeholder:text-[var(--text-muted)] focus:border-[var(--accent)] focus:outline-none"
          />
        </div>
        <select
          value={actionFilter}
          onChange={(e) => setActionFilter(e.target.value as ChangeKind | "all")}
          aria-label="Filter by action"
          className="h-8 rounded-md border border-[var(--border)] bg-[var(--bg)] px-2.5 text-xs text-[var(--text)]"
        >
          <option value="all">All actions ({changes.length})</option>
          <option value="create">+ Create</option>
          <option value="update">~ Update</option>
          <option value="delete">- Delete</option>
          <option value="replace">-/+ Replace</option>
        </select>
      </div>

      <div className="overflow-x-auto rounded-xl border border-[var(--border)] bg-[var(--surface)]">
        <table className="w-full min-w-[680px] border-collapse text-left text-xs">
          <thead>
            <tr className="border-b border-[var(--border)] bg-[var(--surface-2)]/60 text-[11px] font-semibold uppercase tracking-wider text-[var(--text-muted)]">
              <th className="px-4 py-2.5">
                <button
                  type="button"
                  onClick={() => toggleSort("kind")}
                  className="inline-flex items-center gap-1 hover:text-[var(--text)]"
                >
                  Action <ArrowUpDown className="h-3 w-3" aria-hidden="true" />
                </button>
              </th>
              <th className="px-4 py-2.5">
                <button
                  type="button"
                  onClick={() => toggleSort("address")}
                  className="inline-flex items-center gap-1 hover:text-[var(--text)]"
                >
                  Resource <ArrowUpDown className="h-3 w-3" aria-hidden="true" />
                </button>
              </th>
              <th className="px-4 py-2.5">Forced by / Notes</th>
              <th className="px-4 py-2.5 text-right">
                <button
                  type="button"
                  onClick={() => toggleSort("dependent_count")}
                  className="inline-flex items-center gap-1 hover:text-[var(--text)]"
                >
                  Dependents <ArrowUpDown className="h-3 w-3" aria-hidden="true" />
                </button>
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[var(--border)]">
            {rows.length === 0 ? (
              <tr>
                <td colSpan={4} className="px-4 py-8 text-center text-[var(--text-muted)]">
                  No resource changes match your filter.
                </td>
              </tr>
            ) : (
              rows.map((c) => (
                <tr
                  key={c.address}
                  className="transition-colors hover:bg-[var(--surface-2)]/40"
                >
                  <td className="px-4 py-2.5 align-middle">
                    <ActionGlyph kind={c.kind} />
                  </td>
                  <td className="px-4 py-2.5 align-middle">
                    <div className="flex items-center gap-2">
                      <code className="font-mono text-xs text-[var(--text)]">
                        {c.address}
                      </code>
                      {c.is_stateful ? (
                        <span
                          title="Stateful resource"
                          className="inline-flex items-center gap-1 rounded border border-[var(--high)]/30 bg-[var(--high)]/10 px-1.5 py-0.5 text-[10px] font-medium text-[var(--high)]"
                        >
                          <Database className="h-2.5 w-2.5" aria-hidden="true" />
                          stateful
                        </span>
                      ) : null}
                      <CopyButton text={c.address} size="xs" className="ml-auto opacity-60 hover:opacity-100" />
                    </div>
                    {c.module_address ? (
                      <p className="mt-0.5 font-mono text-[10px] text-[var(--text-muted)]">
                        module: {c.module_address}
                      </p>
                    ) : null}
                  </td>
                  <td className="px-4 py-2.5 align-middle font-mono text-[11px] text-[var(--text-muted)]">
                    {c.replace_paths.length > 0 ? (
                      <span className="rounded bg-[var(--replace)]/12 px-1.5 py-0.5 text-[var(--replace)]">
                        {c.replace_paths.join(", ")}
                      </span>
                    ) : c.kind === "replace" ? (
                      <span>{c.action_reason || "immutable change"}</span>
                    ) : (
                      <span>—</span>
                    )}
                    {c.create_before_destroy ? (
                      <span className="ml-1.5 text-[10px] text-[var(--text-muted)]">
                        (create-before-destroy)
                      </span>
                    ) : null}
                  </td>
                  <td className="px-4 py-2.5 text-right align-middle font-mono tabular-nums text-[var(--text)]">
                    {c.dependent_count > 0 ? c.dependent_count : "—"}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}

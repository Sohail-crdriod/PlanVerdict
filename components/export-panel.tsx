"use client";

import { useMemo } from "react";
import { Download, FileJson, FileCode2, MessageSquareText } from "lucide-react";
import type { Review } from "@/lib/types";
import { buildMarkdownComment, buildSarif, downloadTextFile } from "@/lib/utils";
import { CopyButton } from "./copy-button";

export function ExportPanel({ review }: { review: Review }) {
  const markdown = useMemo(() => buildMarkdownComment(review), [review]);
  const jsonText = useMemo(() => JSON.stringify(review, null, 2), [review]);
  const sarifText = useMemo(() => buildSarif(review), [review]);

  return (
    <div className="space-y-4">
      <div className="grid gap-3 md:grid-cols-3">
        <div className="flex flex-col justify-between gap-4 rounded-xl border border-[var(--border)] bg-[var(--surface)] p-4">
          <div>
            <div className="flex items-center gap-2 text-sm font-semibold text-[var(--text)]">
              <MessageSquareText className="h-4 w-4 text-[var(--accent)]" aria-hidden="true" />
              <span>PR Comment (Markdown)</span>
            </div>
            <p className="mt-1 text-xs text-[var(--text-muted)]">
              Sticky-ready summary with risk badge, findings table, collapsible evidence, and cost delta.
            </p>
          </div>
          <div className="flex items-center gap-2">
            <CopyButton text={markdown} label="Copy PR comment" />
            <button
              type="button"
              onClick={() => downloadTextFile("planverdict-review.md", markdown, "text/markdown")}
              className="inline-flex items-center gap-1.5 rounded-md border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-xs font-medium text-[var(--text-muted)] hover:text-[var(--text)]"
            >
              <Download className="h-3.5 w-3.5" aria-hidden="true" />
              .md
            </button>
          </div>
        </div>

        <div className="flex flex-col justify-between gap-4 rounded-xl border border-[var(--border)] bg-[var(--surface)] p-4">
          <div>
            <div className="flex items-center gap-2 text-sm font-semibold text-[var(--text)]">
              <FileJson className="h-4 w-4 text-[var(--accent)]" aria-hidden="true" />
              <span>Review JSON</span>
            </div>
            <p className="mt-1 text-xs text-[var(--text-muted)]">
              Normalized schema v{review.schema_version} output with masked values, cost lines, and dependency edges.
            </p>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => downloadTextFile("planverdict-review.json", jsonText, "application/json")}
              className="inline-flex items-center gap-1.5 rounded-md bg-[var(--accent)] px-3 py-1.5 text-xs font-semibold text-[var(--accent-fg)] hover:opacity-90"
            >
              <Download className="h-3.5 w-3.5" aria-hidden="true" />
              Download JSON
            </button>
            <CopyButton text={jsonText} label="Copy" />
          </div>
        </div>

        <div className="flex flex-col justify-between gap-4 rounded-xl border border-[var(--border)] bg-[var(--surface)] p-4">
          <div>
            <div className="flex items-center gap-2 text-sm font-semibold text-[var(--text)]">
              <FileCode2 className="h-4 w-4 text-[var(--accent)]" aria-hidden="true" />
              <span>SARIF 2.1.0</span>
            </div>
            <p className="mt-1 text-xs text-[var(--text-muted)]">
              Upload to GitHub Code Scanning. Uses logical resource locations because plans omit HCL line numbers.
            </p>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() =>
                downloadTextFile("planverdict.sarif", sarifText, "application/sarif+json")
              }
              className="inline-flex items-center gap-1.5 rounded-md border border-[var(--border)] bg-[var(--bg)] px-3 py-1.5 text-xs font-medium text-[var(--text)] hover:bg-[var(--surface-2)]"
            >
              <Download className="h-3.5 w-3.5" aria-hidden="true" />
              Download SARIF
            </button>
          </div>
        </div>
      </div>

      <div className="overflow-hidden rounded-xl border border-[var(--border)] bg-[var(--surface)]">
        <div className="flex items-center justify-between border-b border-[var(--border)] bg-[var(--surface-2)]/60 px-4 py-2">
          <span className="text-[11px] font-semibold uppercase tracking-wider text-[var(--text-muted)]">
            Markdown PR comment preview
          </span>
          <CopyButton text={markdown} label="Copy" size="xs" />
        </div>
        <pre className="max-h-[420px] overflow-auto p-4 font-mono text-xs leading-relaxed text-[var(--text)]">
          <code>{markdown}</code>
        </pre>
      </div>
    </div>
  );
}

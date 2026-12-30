import type { ChangeKind } from "@/lib/types";
import { cn } from "@/lib/utils";

const MAP: Record<ChangeKind, { glyph: string; label: string; color: string }> = {
  create: { glyph: "+", label: "Create", color: "text-[var(--create)] border-[var(--create)]/30 bg-[var(--create)]/10" },
  update: { glyph: "~", label: "Update", color: "text-[var(--update)] border-[var(--update)]/30 bg-[var(--update)]/10" },
  delete: { glyph: "-", label: "Delete", color: "text-[var(--delete)] border-[var(--delete)]/30 bg-[var(--delete)]/10" },
  replace: { glyph: "-/+", label: "Replace", color: "text-[var(--replace)] border-[var(--replace)]/30 bg-[var(--replace)]/10" },
  "no-op": { glyph: "·", label: "No-op", color: "text-[var(--text-muted)] border-[var(--border)] bg-[var(--surface-2)]" },
  read: { glyph: "←", label: "Read", color: "text-[var(--text-muted)] border-[var(--border)] bg-[var(--surface-2)]" },
  unknown: { glyph: "?", label: "Unknown", color: "text-[var(--text-muted)] border-[var(--border)] bg-[var(--surface-2)]" },
};

export function ActionGlyph({
  kind,
  showLabel = true,
  className,
}: {
  kind: ChangeKind;
  showLabel?: boolean;
  className?: string;
}) {
  const m = MAP[kind];
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-md border px-2 py-0.5 font-mono text-[11px] font-medium whitespace-nowrap",
        m.color,
        className,
      )}
    >
      <span className="font-bold">{m.glyph}</span>
      {showLabel ? <span className="font-sans uppercase tracking-wide text-[10px]">{m.label}</span> : null}
    </span>
  );
}

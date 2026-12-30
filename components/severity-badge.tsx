import {
  AlertCircle,
  AlertTriangle,
  Info,
  OctagonAlert,
  ShieldAlert,
} from "lucide-react";
import type { Severity } from "@/lib/types";
import { cn } from "@/lib/utils";

const META: Record<
  Severity,
  {
    label: string;
    icon: typeof Info;
    className: string;
  }
> = {
  critical: {
    label: "Critical",
    icon: OctagonAlert,
    className:
      "border-[var(--critical)]/35 bg-[var(--critical)]/12 text-[var(--critical)]",
  },
  high: {
    label: "High",
    icon: ShieldAlert,
    className:
      "border-[var(--high)]/35 bg-[var(--high)]/12 text-[var(--high)]",
  },
  medium: {
    label: "Medium",
    icon: AlertTriangle,
    className:
      "border-[var(--medium)]/35 bg-[var(--medium)]/12 text-[var(--medium)]",
  },
  low: {
    label: "Low",
    icon: AlertCircle,
    className:
      "border-[var(--low)]/35 bg-[var(--low)]/12 text-[var(--low)]",
  },
  info: {
    label: "Info",
    icon: Info,
    className:
      "border-[var(--border)] bg-[var(--surface-2)] text-[var(--text-muted)]",
  },
};

export function SeverityBadge({
  severity,
  className,
}: {
  severity: Severity;
  className?: string;
}) {
  const m = META[severity];
  const Icon = m.icon;
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-md border px-2 py-0.5 text-[11px] font-medium tracking-wide uppercase whitespace-nowrap",
        m.className,
        className,
      )}
    >
      <Icon className="h-3 w-3 shrink-0" aria-hidden="true" />
      <span>{m.label}</span>
    </span>
  );
}

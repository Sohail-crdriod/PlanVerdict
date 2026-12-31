import Link from "next/link";

import { Database, Download, ShieldAlert, TrendingDown, ChevronRight } from "lucide-react";

const examples = [
  {
    id: "prod-db-replacement",
    title: "Database replacement",
    Icon: Database,
    color: "var(--accent)",
    detail: "Trace a database replacement to six dependent resources.",
  },
  {
    id: "open-bastion",
    title: "Public server access",
    Icon: ShieldAlert,
    color: "var(--high)",
    detail: "Find the firewall rule that opens two ports to the internet.",
  },
  {
    id: "clean-change",
    title: "Cost savings",
    Icon: TrendingDown,
    color: "var(--create)",
    detail: "Compare monthly costs before and after downsizing a server.",
  },
];

export function LandingPreview() {
  return (
    <section className="mx-auto max-w-7xl px-4 pt-9 pb-14 sm:px-6">
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-2xl font-semibold tracking-tight sm:text-[30px]">Explore sample plans</h2>
        <a
          className="inline-flex items-center gap-2 text-sm font-medium text-accent hover:underline"
          download
          href="/demos/PlanVerdict.zip"
        >
          <Download size={16} /> Download demo files
        </a>
      </div>
      <div className="grid gap-3 lg:grid-cols-3">
        {examples.map(({ id, title, Icon, color, detail }) => (
          <Link
            key={title}
            href={`/review?sample=${id}`}
            className="flex items-center gap-3 rounded-xl border bg-surface p-4 text-left transition hover:-translate-y-0.5 hover:border-accent/60"
          >
            <span
              className="rounded-lg p-2.5"
              style={{ color, backgroundColor: `color-mix(in srgb, ${color} 12%, transparent)` }}
            >
              <Icon size={22} />
            </span>
            <span className="min-w-0 flex-1">
              <span className="block text-[15px] font-semibold">{title}</span>
              <span className="mt-1 block text-sm leading-relaxed text-text-muted">{detail}</span>
            </span>
            <ChevronRight size={17} className="shrink-0 text-text-muted" />
          </Link>
        ))}
      </div>
    </section>
  );
}

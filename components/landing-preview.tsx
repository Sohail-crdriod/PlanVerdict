"use client";

import Link from "next/link";
import { useState } from "react";
import { ArrowRight, Database, Download, ShieldAlert, TrendingDown, ChevronRight, Layers, ScanSearch, DollarSign } from "lucide-react";
import previews from "@/lib/previews.json";
import type { RiskBand } from "@/lib/types";
import { formatUsd } from "@/lib/utils";
import { ScoreRing } from "./score-ring";

const examples = [
  { title: "Database replacement", Icon: Database, color: "var(--accent)",
    detail: "Changing the database identifier would recreate the production database. Check backups and dependent services first." },
  { title: "Public server access", Icon: ShieldAlert, color: "var(--high)",
    detail: "Anyone on the internet could reach the SSH and PostgreSQL ports. Limit access to trusted networks." },
  { title: "Cost savings", Icon: TrendingDown, color: "var(--create)",
    detail: "Switching to a smaller instance lowers the estimated bill. No rules were triggered. Check performance before downsizing." },
];

export function LandingPreview() {
  const [selected, select] = useState(0);
  const report = previews[selected];
  return (
    <section className="mx-auto max-w-7xl px-4 pt-9 pb-14 sm:px-6">
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-2xl font-semibold tracking-tight sm:text-[30px]">Explore sample plans</h2>
        <a className="inline-flex items-center gap-2 text-sm font-medium text-accent hover:underline" download href="/demos/PlanVerdict.zip">
          <Download size={16}/> Download demo files
        </a>
      </div>
      <div className="grid gap-3 lg:grid-cols-3">
        {examples.map(({title,Icon,color},i) => (
          <button key={title} aria-pressed={selected===i} onClick={()=>select(i)}
            className="flex items-center gap-3 rounded-xl border bg-surface p-4 text-left transition hover:-translate-y-0.5 hover:border-accent/60 aria-pressed:border-accent aria-pressed:bg-accent/10">
            <span className="rounded-lg p-2.5" style={{color, backgroundColor:`color-mix(in srgb, ${color} 12%, transparent)`}}><Icon size={22}/></span>
            <span className="min-w-0 flex-1">
              <span className="block text-[15px] font-semibold">{title}</span>
              <span className="font-mono text-xs break-words text-text-muted">{previews[i].id}.json</span>
            </span>
            <ChevronRight size={17} className={selected===i?"text-accent":"text-text-muted"}/>
          </button>
        ))}
      </div>
      <div aria-live="polite" className="mt-4 rounded-2xl border bg-surface">
        <div className="grid grid-cols-2 items-center gap-5 p-5 sm:p-7 md:grid-cols-4">
          <div className="flex flex-wrap items-center gap-3 text-sm text-text-muted">
            <ScoreRing score={report.score} band={report.band as RiskBand} size={78}/> Risk score
          </div>
          {([
            [Layers,"Resources changed",report.changes],
            [ScanSearch,"Findings",report.findings],
            [DollarSign,"Est. monthly change",formatUsd(report.delta,true)],
          ] as const).map(([Icon,label,value])=>(
            <div key={label} className="md:border-l md:pl-7">
              <p className="flex items-center gap-1.5 text-sm text-text-muted"><Icon size={16}/>{label}</p>
              <p className="mt-1 text-2xl font-semibold tabular-nums">{value}</p>
              {Icon===DollarSign && report.unpriced>0 && <p className="text-xs text-text-muted">{report.unpriced} resource excluded</p>}
            </div>
          ))}
        </div>
        <div className="flex flex-wrap items-center justify-between gap-4 border-t p-5 sm:px-7">
          <p className="max-w-3xl text-sm leading-relaxed text-text-muted">{examples[selected].detail}</p>
          <Link className="flex items-center gap-2 text-sm font-semibold text-accent hover:underline" href={`/review?sample=${report.id}`}>Open full review <ArrowRight size={16}/></Link>
        </div>
      </div>
    </section>
  );
}

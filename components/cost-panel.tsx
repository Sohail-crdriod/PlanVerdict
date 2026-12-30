"use client";

import { useMemo } from "react";
import {
  Bar,
  BarChart,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { AlertTriangle, Info } from "lucide-react";
import type { Review } from "@/lib/types";
import { cn, formatUsd } from "@/lib/utils";
import { ActionGlyph } from "./action-glyph";

const CONF_STYLE = {
  priced: "border-[var(--create)]/30 bg-[var(--create)]/10 text-[var(--create)]",
  partial: "border-[var(--medium)]/30 bg-[var(--medium)]/10 text-[var(--medium)]",
  unpriced: "border-[var(--border)] bg-[var(--surface-2)] text-[var(--text-muted)]",
};

export function CostPanel({ review }: { review: Review }) {
  const { cost } = review;

  const chartData = useMemo(() => {
    return cost.lines
      .filter((l) => typeof l.delta === "number" && l.delta !== 0)
      .slice(0, 8)
      .map((l) => ({
        name: l.address.length > 26 ? `…${l.address.slice(-24)}` : l.address,
        fullAddress: l.address,
        delta: l.delta as number,
      }));
  }, [cost.lines]);

  return (
    <div className="space-y-4">
      {cost.unpriced.length > 0 ? (
        <div className="flex items-start gap-2.5 rounded-xl border border-[var(--medium)]/35 bg-[var(--medium)]/8 px-4 py-3 text-xs text-[var(--text)]">
          <AlertTriangle
            className="mt-0.5 h-4 w-4 shrink-0 text-[var(--medium)]"
            aria-hidden="true"
          />
          <div>
            <p className="font-semibold">
              Partial cost coverage — {cost.unpriced.length} changed resource
              {cost.unpriced.length === 1 ? "" : "s"} excluded
            </p>
            <p className="mt-0.5 text-[var(--text-muted)]">
              Usage-driven or unsupported services are never silently treated as $0. Review the unpriced list below.
            </p>
          </div>
        </div>
      ) : null}

      {/* Summary metrics */}
      <div className="grid gap-3 sm:grid-cols-3">
        <div className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-4">
          <p className="text-[11px] font-medium uppercase tracking-wider text-[var(--text-muted)]">
            Monthly before
          </p>
          <p className="mt-1 font-mono text-2xl font-semibold tabular-nums text-[var(--text)]">
            {formatUsd(cost.monthly_before)}
          </p>
        </div>
        <div className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-4">
          <p className="text-[11px] font-medium uppercase tracking-wider text-[var(--text-muted)]">
            Monthly after
          </p>
          <p className="mt-1 font-mono text-2xl font-semibold tabular-nums text-[var(--text)]">
            {formatUsd(cost.monthly_after)}
          </p>
        </div>
        <div className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-4">
          <p className="text-[11px] font-medium uppercase tracking-wider text-[var(--text-muted)]">
            Estimated delta
          </p>
          <p
            className={cn(
              "mt-1 font-mono text-2xl font-semibold tabular-nums",
              cost.delta > 0
                ? "text-[var(--high)]"
                : cost.delta < 0
                  ? "text-[var(--create)]"
                  : "text-[var(--text)]",
            )}
          >
            {formatUsd(cost.delta, true)}/mo
          </p>
          {typeof cost.delta_pct === "number" ? (
            <p className="mt-0.5 font-mono text-[11px] text-[var(--text-muted)] tabular-nums">
              {cost.delta_pct > 0 ? "+" : ""}
              {cost.delta_pct.toFixed(1)}% vs prior
            </p>
          ) : null}
        </div>
      </div>

      {/* Single Bar Chart */}
      {chartData.length > 0 ? (
        <div className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-4">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
              Top monthly delta contributors (USD)
            </h3>
            <span className="font-mono text-[11px] text-[var(--text-muted)]">
              {cost.region} · {cost.snapshot_date}
            </span>
          </div>
          <div className="h-[240px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={chartData}
                layout="vertical"
                margin={{ top: 4, right: 24, left: 16, bottom: 4 }}
              >
                <XAxis
                  type="number"
                  tick={{ fill: "var(--text-muted)", fontSize: 11 }}
                  axisLine={{ stroke: "var(--border)" }}
                  tickLine={{ stroke: "var(--border)" }}
                  tickFormatter={(v) => `$${v}`}
                />
                <YAxis
                  type="category"
                  dataKey="name"
                  width={175}
                  tick={{ fill: "var(--text-muted)", fontSize: 11, fontFamily: "var(--font-mono)" }}
                  axisLine={false}
                  tickLine={false}
                />
                <Tooltip
                  cursor={{ fill: "var(--surface-2)" }}
                  contentStyle={{
                    backgroundColor: "var(--surface)",
                    border: "1px solid var(--border)",
                    borderRadius: 8,
                    fontSize: 12,
                    color: "var(--text)",
                  }}
                  formatter={(value: number) => [`${formatUsd(value, true)}/mo`, "Delta"]}
                  labelFormatter={(_label, payload) =>
                    payload?.[0]?.payload?.fullAddress || String(_label)
                  }
                />
                <Bar dataKey="delta" radius={[0, 6, 6, 0]} maxBarSize={24}>
                  {chartData.map((entry, idx) => (
                    <Cell
                      key={idx}
                      fill={entry.delta >= 0 ? "var(--high)" : "var(--create)"}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      ) : null}

      {/* Line items table */}
      <div className="overflow-x-auto rounded-xl border border-[var(--border)] bg-[var(--surface)]">
        <table className="w-full min-w-[680px] border-collapse text-left text-xs">
          <thead>
            <tr className="border-b border-[var(--border)] bg-[var(--surface-2)]/60 text-[11px] font-semibold uppercase tracking-wider text-[var(--text-muted)]">
              <th className="px-4 py-2.5">Action</th>
              <th className="px-4 py-2.5">Resource</th>
              <th className="px-4 py-2.5">Details</th>
              <th className="px-4 py-2.5">Confidence</th>
              <th className="px-4 py-2.5 text-right">Delta / mo</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[var(--border)]">
            {cost.lines.length === 0 ? (
              <tr>
                <td colSpan={5} className="px-4 py-8 text-center text-[var(--text-muted)]">
                  No priced resource changes in this plan.
                </td>
              </tr>
            ) : (
              cost.lines.map((line) => (
                <tr key={line.address} className="hover:bg-[var(--surface-2)]/40">
                  <td className="px-4 py-2.5">
                    <ActionGlyph kind={line.action} showLabel={false} />
                  </td>
                  <td className="px-4 py-2.5 font-mono text-[var(--text)]">
                    {line.address}
                  </td>
                  <td className="px-4 py-2.5 text-[var(--text-muted)]">{line.details}</td>
                  <td className="px-4 py-2.5">
                    <span
                      className={cn(
                        "inline-flex rounded border px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wide",
                        CONF_STYLE[line.confidence],
                      )}
                    >
                      {line.confidence}
                    </span>
                  </td>
                  <td
                    className={cn(
                      "px-4 py-2.5 text-right font-mono font-medium tabular-nums",
                      line.delta == null
                        ? "text-[var(--text-muted)]"
                        : line.delta > 0
                          ? "text-[var(--high)]"
                          : line.delta < 0
                            ? "text-[var(--create)]"
                            : "text-[var(--text)]",
                    )}
                  >
                    {line.delta == null ? "unpriced" : formatUsd(line.delta, true)}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {/* Unpriced resources + Assumptions */}
      <div className="grid gap-4 md:grid-cols-2">
        <div className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-4">
          <h4 className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
            Unpriced resources ({cost.unpriced.length})
          </h4>
          {cost.unpriced.length === 0 ? (
            <p className="mt-2 text-xs text-[var(--text-muted)]">
              Every changed billable resource in this plan matched the snapshot.
            </p>
          ) : (
            <ul className="mt-2 space-y-2 text-xs">
              {cost.unpriced.map((u) => (
                <li
                  key={u.address}
                  className="rounded-lg border border-[var(--border)] bg-[var(--bg)] p-2.5"
                >
                  <code className="font-mono font-medium text-[var(--text)]">{u.address}</code>
                  <p className="mt-0.5 text-[11px] text-[var(--text-muted)]">{u.reason}</p>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-4">
          <h4 className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
            <Info className="h-3.5 w-3.5" aria-hidden="true" />
            Assumptions & snapshot
          </h4>
          <ul className="mt-2 space-y-1.5 text-xs text-[var(--text-muted)]">
            {cost.assumptions.map((a, i) => (
              <li key={i}>• {a}</li>
            ))}
            <li>• Snapshot date: <code className="font-mono text-[var(--text)]">{cost.snapshot_date}</code></li>
            <li>• Source: {cost.pricing_source}</li>
          </ul>
        </div>
      </div>
    </div>
  );
}

"use client";

import { useEffect, useState } from "react";
import type { RiskBand } from "@/lib/types";
import { cn } from "@/lib/utils";

const BAND_COLOR: Record<RiskBand, string> = {
  critical: "var(--critical)",
  high: "var(--high)",
  moderate: "var(--medium)",
  low: "var(--create)",
};

export function ScoreRing({
  score,
  band,
  size = 84,
  strokeWidth = 7,
  className,
}: {
  score: number;
  band: RiskBand;
  size?: number;
  strokeWidth?: number;
  className?: string;
}) {
  const [animated, setAnimated] = useState(0);
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;

  useEffect(() => {
    const id = requestAnimationFrame(() => setAnimated(score));
    return () => cancelAnimationFrame(id);
  }, [score]);

  const offset = circumference - (Math.max(0, Math.min(100, animated)) / 100) * circumference;
  const color = BAND_COLOR[band];

  return (
    <div
      className={cn("relative inline-flex items-center justify-center shrink-0", className)}
      style={{ width: size, height: size }}
      role="img"
      aria-label={`Risk score ${score} out of 100, ${band} band`}
    >
      <svg width={size} height={size} className="-rotate-90">
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="var(--border)"
          strokeWidth={strokeWidth}
        />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={color}
          strokeWidth={strokeWidth}
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          style={{
            transition: "stroke-dashoffset 450ms cubic-bezier(0.22, 1, 0.36, 1)",
          }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center leading-none">
        <span className="font-mono text-xl font-semibold tabular-nums text-[var(--text)]">
          {score}
        </span>
        <span
          className="mt-0.5 text-[9px] font-semibold uppercase tracking-wider"
          style={{ color }}
        >
          {band}
        </span>
      </div>
    </div>
  );
}

"use client";

import dynamic from "next/dynamic";
import { useCallback, useEffect, useRef, useState } from "react";
import { useSearchParams } from "next/navigation";
import {
  AlertOctagon,
  ChevronDown,
  ChevronUp,
  Database,
  FileUp,
  GitBranch,
  Layers,
  ListChecks,
  PanelLeftClose,
  PanelLeftOpen,
  Play,
  Share2,
  ShieldAlert,
  DollarSign,
} from "lucide-react";
import {
  ReviewSchema,
  type Review,
  type SampleManifestItem,
} from "@/lib/types";
import { cn, formatUsd, trimPlanForUpload } from "@/lib/utils";
import { ScoreRing } from "./score-ring";
import { FindingsPanel } from "./findings-panel";
import { ChangesTable } from "./changes-table";
import { ExportPanel } from "./export-panel";

const BlastRadiusGraph = dynamic(
  () => import("./blast-radius-graph").then((m) => m.BlastRadiusGraph),
  {
    ssr: false,
    loading: () => (
      <div className="h-[460px] animate-pulse rounded-xl border border-[var(--border)] bg-[var(--surface)]" />
    ),
  },
);

const CostPanel = dynamic(
  () => import("./cost-panel").then((m) => m.CostPanel),
  {
    ssr: false,
    loading: () => (
      <div className="h-[360px] animate-pulse rounded-xl border border-[var(--border)] bg-[var(--surface)]" />
    ),
  },
);

type TabId = "findings" | "changes" | "graph" | "cost" | "export";

const REGIONS = ["us-east-1", "eu-west-1", "ap-south-1"];

interface ApiErrorState {
  code: string;
  message: string;
  hint?: string;
}

export function ReviewWorkspace() {
  const searchParams = useSearchParams();
  const initialSample = searchParams.get("sample");

  const [samples, setSamples] = useState<SampleManifestItem[]>([]);
  const [selectedSampleId, setSelectedSampleId] = useState<string | null>(null);
  const [rawInput, setRawInput] = useState("");
  const [region, setRegion] = useState("us-east-1");
  const [trimBeforeSend, setTrimBeforeSend] = useState(true);
  const [inputCollapsed, setInputCollapsed] = useState(false);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<ApiErrorState | null>(null);
  const [review, setReview] = useState<Review | null>(null);
  const [activeTab, setActiveTab] = useState<TabId>("findings");
  const [showScoreBreakdown, setShowScoreBreakdown] = useState(false);
  const [dragOver, setDragOver] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const autoLoadedRef = useRef(false);

  useEffect(() => {
    fetch("/samples/manifest.json")
      .then((r) => (r.ok ? r.json() : []))
      .then((data: SampleManifestItem[]) => setSamples(data))
      .catch(() => {});
  }, []);

  const runAnalysis = useCallback(
    async (text: string, regionOverride?: string, collapseOnSuccess = true) => {
      setError(null);
      setReview(null);
      if (!text.trim()) {
        setError({
          code: "empty_input",
          message: "No plan JSON provided.",
          hint: "Select a sample plan, drop a JSON file, or paste `terraform show -json` output.",
        });
        return;
      }

      let parsed: unknown;
      try {
        parsed = JSON.parse(text);
      } catch (e) {
        setError({
          code: "invalid_json",
          message: `Could not parse JSON: ${e instanceof Error ? e.message : "syntax error"}`,
          hint: "Make sure you pasted the complete output of `terraform show -json tfplan`.",
        });
        return;
      }

      if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
        setError({
          code: "invalid_root",
          message: "Plan JSON root must be an object.",
          hint: "Generate it with `terraform plan -out=tfplan && terraform show -json tfplan > plan.json`.",
        });
        return;
      }

      const payloadPlan = trimBeforeSend
        ? trimPlanForUpload(parsed as Record<string, unknown>)
        : (parsed as Record<string, unknown>);

      setLoading(true);
      try {
        const res = await fetch("/api/review", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            plan: payloadPlan,
            region: regionOverride || region,
          }),
        });
        const body = await res.json().catch(() => null);

        if (!res.ok) {
          const errObj = body?.error;
          setError({
            code: errObj?.code || `http_${res.status}`,
            message: errObj?.message || `API returned status ${res.status}.`,
            hint:
              errObj?.hint ||
              "Verify the FastAPI backend is running on `/api/review` and try again.",
          });
          setReview(null);
          return;
        }

        const validated = ReviewSchema.safeParse(body);
        if (!validated.success) {
          setError({
            code: "schema_mismatch",
            message: "API response did not match the expected Review schema.",
            hint: "Check browser console or regenerate the API server.",
          });
          return;
        }

        setReview(validated.data);
        setActiveTab("findings");
        if (collapseOnSuccess) setInputCollapsed(true);
      } catch {
        setError({
          code: "network_error",
          message: "Could not reach /api/review.",
          hint: "Make sure the PlanVerdict API server is running (e.g., `uvicorn api.index:app --port 8000`) and retry.",
        });
      } finally {
        setLoading(false);
      }
    },
    [region, trimBeforeSend],
  );

  const loadSample = useCallback(
    async (sampleId: string, sampleRegion?: string) => {
      setError(null);
      setSelectedSampleId(sampleId);
      setLoading(true);
      try {
        const res = await fetch(`/samples/${sampleId}.json`);
        if (!res.ok) throw new Error("Failed to fetch sample");
        const text = await res.text();
        setRawInput(text);
        const effRegion = sampleRegion || region;
        if (sampleRegion) setRegion(sampleRegion);
        await runAnalysis(text, effRegion, true);
      } catch {
        setLoading(false);
        setError({
          code: "sample_error",
          message: `Failed to load sample '${sampleId}'.`,
          hint: "Refresh the page or pick another sample scenario.",
        });
      }
    },
    [region, runAnalysis],
  );

  useEffect(() => {
    if (initialSample && !autoLoadedRef.current && samples.length > 0) {
      const match = samples.find((s) => s.id === initialSample);
      if (match) {
        autoLoadedRef.current = true;
        void loadSample(match.id, match.region);
      }
    }
  }, [initialSample, samples, loadSample]);

  const handleFile = async (file: File) => {
    try {
      const text = await file.text();
      setSelectedSampleId(null);
      setRawInput(text);
      await runAnalysis(text, region, true);
    } catch {
      setError({
        code: "file_read_error",
        message: "Could not read the selected file.",
      });
    }
  };

  const statefulDestructive =
    review?.changes.filter(
      (c) => c.is_stateful && (c.kind === "delete" || c.kind === "replace"),
    ) ?? [];

  const tabs: { id: TabId; label: string; icon: typeof ListChecks; badge?: number }[] = [
    { id: "findings", label: "Findings", icon: ShieldAlert, badge: review?.findings.length },
    { id: "changes", label: "Changes", icon: Layers, badge: review?.changes.length },
    { id: "graph", label: "Dependencies", icon: GitBranch, badge: review?.graph.nodes.length },
    { id: "cost", label: "Cost", icon: DollarSign },
    { id: "export", label: "Export", icon: Share2 },
  ];

  return (
    <div className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">
            {review ? samples.find(s => s.id === selectedSampleId)?.title ?? "Plan review" : "Review workspace"}
          </h1>
          <p className="mt-1 text-sm text-text-muted">
            {review ? "Higher scores mean greater risk. Open a finding to see the evidence and suggested fix." : "Upload a Terraform JSON plan or select a sample to run the checks."}
          </p>
        </div>
        {review && <button className="primary rounded-lg px-4 py-2 text-sm font-semibold" disabled={loading}
          onClick={() => {
            setReview(null);
            setRawInput("");
            setSelectedSampleId(null);
            setInputCollapsed(false);
            setError(null);
            setShowScoreBreakdown(false);
            setRegion("us-east-1");
            if (fileInputRef.current) fileInputRef.current.value = "";
            window.history.replaceState(null, "", "/review");
          }}>New review</button>}
      </div>
      <div className="flex flex-col gap-5 lg:flex-row lg:items-start">
        {/* Left Input Panel */}
        <aside
          className={cn(
            "shrink-0 transition-all duration-200",
            inputCollapsed ? "lg:w-14" : "lg:w-[340px]",
          )}
        >
          {inputCollapsed ? (
            <div className="flex items-center justify-between gap-2 rounded-xl border border-[var(--border)] bg-[var(--surface)] p-2.5 lg:flex-col lg:py-3">
              <button
                type="button"
                onClick={() => setInputCollapsed(false)}
                title="Expand input panel"
                aria-label="Expand input panel"
                className="inline-flex h-8 w-8 items-center justify-center rounded-md border border-[var(--border)] bg-[var(--bg)] text-[var(--text-muted)] hover:text-[var(--text)]"
              >
                <PanelLeftOpen className="h-4 w-4" aria-hidden="true" />
              </button>
              <span className="text-xs font-medium text-[var(--text-muted)] lg:hidden">
                Input collapsed {selectedSampleId ? `(${selectedSampleId})` : ""}
              </span>
              <span className="hidden text-[10px] font-medium uppercase tracking-widest text-[var(--text-muted)] lg:block [writing-mode:vertical-rl] rotate-180 py-2">
                Plan Input
              </span>
            </div>
          ) : (
            <div className="space-y-4 rounded-xl border border-[var(--border)] bg-[var(--surface)] p-4">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-semibold text-[var(--text)]">Plan input</h2>
                {review ? (
                  <button
                    type="button"
                    onClick={() => setInputCollapsed(true)}
                    title="Collapse input panel"
                    aria-label="Collapse input panel"
                    className="inline-flex h-7 w-7 items-center justify-center rounded-md text-[var(--text-muted)] hover:bg-[var(--surface-2)] hover:text-[var(--text)]"
                  >
                    <PanelLeftClose className="h-4 w-4" aria-hidden="true" />
                  </button>
                ) : null}
              </div>

              {/* Drop zone */}
              <div
                onDragOver={(e) => {
                  e.preventDefault();
                  setDragOver(true);
                }}
                onDragLeave={() => setDragOver(false)}
                onDrop={(e) => {
                  e.preventDefault();
                  setDragOver(false);
                  const file = e.dataTransfer.files?.[0];
                  if (file) void handleFile(file);
                }}
                onClick={() => fileInputRef.current?.click()}
                role="button"
                tabIndex={0}
                onKeyDown={(e) => {
                  if (e.key === "Enter" || e.key === " ") {
                    e.preventDefault();
                    fileInputRef.current?.click();
                  }
                }}
                className={cn(
                  "flex cursor-pointer flex-col items-center justify-center rounded-lg border border-dashed px-3 py-7 text-center transition-colors",
                  dragOver
                    ? "border-[var(--accent)] bg-[var(--accent)]/10"
                    : "border-[var(--border)] bg-[var(--bg)] hover:border-[var(--text-muted)]/50",
                )}
              >
                <FileUp className="mb-1.5 h-6 w-6 text-accent" aria-hidden="true" />
                <span className="text-xs font-medium text-[var(--text)]">
                  Drop plan.json or click to browse
                </span>
                <span className="mt-0.5 text-[10px] text-[var(--text-muted)]">
                  Runs automatically on upload · 4 MB limit
                </span>
                <input
                  ref={fileInputRef}
                  type="file"
                  accept=".json,application/json"
                  className="hidden"
                  onChange={(e) => {
                    const file = e.target.files?.[0];
                    if (file) void handleFile(file);
                  }}
                />
              </div>

              <p className="text-xs leading-relaxed text-text-muted">
                Uploading sends your plan to the review server. Use synthetic data here and the local CLI for sensitive plans.
              </p>

              {/* Paste textarea */}
              <div className="space-y-1.5">
                <label
                  htmlFor="plan-json-input"
                  className="text-[11px] font-semibold uppercase tracking-wider text-[var(--text-muted)]"
                >
                  Or paste JSON
                </label>
                <textarea
                  id="plan-json-input"
                  value={rawInput}
                  onChange={(e) => {
                    setSelectedSampleId(null);
                    setRawInput(e.target.value);
                  }}
                  placeholder='{ "format_version": "1.2", "resource_changes": [...] }'
                  rows={5}
                  className="w-full resize-y rounded-lg border border-[var(--border)] bg-[var(--bg)] p-2.5 font-mono text-[11px] text-[var(--text)] placeholder:text-[var(--text-muted)] focus:border-[var(--accent)] focus:outline-none"
                />
              </div>

              {/* Region + trim options */}
              <div className="space-y-2.5 border-t border-[var(--border)] pt-3">
                <div className="flex items-center justify-between gap-2">
                  <label htmlFor="region-select" className="text-xs text-[var(--text-muted)]">
                    Pricing region
                  </label>
                  <select
                    id="region-select"
                    value={region}
                    onChange={(e) => setRegion(e.target.value)}
                    className="h-7 rounded-md border border-[var(--border)] bg-[var(--bg)] px-2 font-mono text-xs text-[var(--text)]"
                  >
                    {REGIONS.map((r) => (
                      <option key={r} value={r}>
                        {r}
                      </option>
                    ))}
                  </select>
                </div>

                <label className="flex items-start gap-2 text-xs text-[var(--text-muted)] cursor-pointer">
                  <input
                    type="checkbox"
                    checked={trimBeforeSend}
                    onChange={(e) => setTrimBeforeSend(e.target.checked)}
                    className="mt-0.5 accent-[var(--accent)]"
                  />
                  <span>
                    <strong className="font-medium text-[var(--text)]">Trim before sending</strong>{" "}
                    — strips prior_state, planned_values & variables in-browser.
                  </span>
                </label>
              </div>

              <button
                type="button"
                disabled={loading}
                onClick={() => void runAnalysis(rawInput)}
                className="inline-flex h-9 w-full items-center justify-center gap-2 rounded-lg bg-[var(--accent)] text-xs font-semibold text-[var(--accent-fg)] transition-opacity hover:opacity-90 disabled:opacity-50"
              >
                <Play className="h-3.5 w-3.5 fill-current" aria-hidden="true" />
                {loading ? "Analyzing plan..." : "Analyze plan"}
              </button>

              <label className="block border-t pt-4 text-sm font-medium">
                Or try a sample
                <select className="mt-2 block w-full rounded-lg border bg-bg p-2 text-xs"
                  value={selectedSampleId ?? ""} disabled={loading}
                  onChange={e => {
                    const sample = samples.find(s => s.id === e.target.value);
                    if (sample) void loadSample(sample.id, sample.region);
                  }}>
                  <option value="" disabled>Choose a scenario</option>
                  {samples.map(s => <option key={s.id} value={s.id}>{s.title}</option>)}
                </select>
              </label>
            </div>
          )}
        </aside>

        {/* Right Results Area */}
        <section className="min-w-0 flex-1 space-y-4">
          {error ? (
            <div
              role="alert"
              className="rounded-xl border border-[var(--critical)]/40 bg-[var(--critical)]/8 p-4"
            >
              <div className="flex items-start gap-3">
                <AlertOctagon
                  className="mt-0.5 h-5 w-5 shrink-0 text-[var(--critical)]"
                  aria-hidden="true"
                />
                <div className="space-y-1 text-sm">
                  <p className="font-semibold text-[var(--text)]">
                    {error.message}{" "}
                    <span className="font-mono text-xs text-[var(--text-muted)]">
                      [{error.code}]
                    </span>
                  </p>
                  {error.hint ? (
                    <p className="text-xs text-[var(--text-muted)]">{error.hint}</p>
                  ) : null}
                </div>
              </div>
            </div>
          ) : null}

          {loading ? (
            <div className="space-y-4" aria-busy="true" aria-label="Loading review">
              <div className="h-32 animate-pulse rounded-xl border border-[var(--border)] bg-[var(--surface)]" />
              <div className="h-10 w-full max-w-md animate-pulse rounded-lg border border-[var(--border)] bg-[var(--surface)]" />
              <div className="space-y-2">
                <div className="h-20 animate-pulse rounded-xl border border-[var(--border)] bg-[var(--surface)]" />
                <div className="h-20 animate-pulse rounded-xl border border-[var(--border)] bg-[var(--surface)]" />
                <div className="h-20 animate-pulse rounded-xl border border-[var(--border)] bg-[var(--surface)]" />
              </div>
            </div>
          ) : null}

          {!loading && !review ? (
            <div className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-6 sm:p-8">
              <h2 className="text-lg font-semibold tracking-tight text-[var(--text)]">
                Try a sample plan
              </h2>
              <p className="mt-1 max-w-2xl text-sm text-[var(--text-muted)]">
                Start with Production DB Replacement, then compare it with Clean Right-Sizing Change.
              </p>

              <div className="mt-6 grid gap-3 sm:grid-cols-2">
                {samples.map((s) => (
                  <button
                    key={s.id}
                    type="button"
                    onClick={() => void loadSample(s.id, s.region)}
                    className="group flex flex-col justify-between rounded-xl border border-[var(--border)] bg-[var(--bg)] p-4 text-left transition-colors hover:border-[var(--accent)]/50"
                  >
                    <div>
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-sm font-semibold text-[var(--text)] group-hover:text-[var(--accent)]">
                          {s.title}
                        </span>
                        <span className="font-mono text-[10px] text-[var(--text-muted)]">
                          {s.region}
                        </span>
                      </div>
                      <p className="mt-1 text-xs text-[var(--text-muted)] leading-relaxed">
                        {s.subtitle}
                      </p>
                    </div>
                    <div className="mt-3 flex flex-wrap gap-1.5">
                      {s.highlights.map((h) => (
                        <span
                          key={h}
                          className="rounded border border-[var(--border)] bg-[var(--surface)] px-1.5 py-0.5 font-mono text-[10px] text-[var(--text-muted)]"
                        >
                          {h}
                        </span>
                      ))}
                    </div>
                  </button>
                ))}
              </div>
            </div>
          ) : null}

          {!loading && review ? (
            <>
              {/* Destructive Alert Banner */}
              {statefulDestructive.length > 0 ? (
                <div className="flex items-start gap-2.5 rounded-xl border border-[var(--critical)]/40 bg-[var(--critical)]/10 px-4 py-3 text-xs">
                  <Database
                    className="mt-0.5 h-4 w-4 shrink-0 text-[var(--critical)]"
                    aria-hidden="true"
                  />
                  <div>
                    <p className="font-semibold text-[var(--text)]">
                      {statefulDestructive.length} stateful resource
                      {statefulDestructive.length === 1 ? " will" : "s will"} be deleted or recreated
                    </p>
                    <p className="mt-0.5 text-[var(--text-muted)]">
                      {statefulDestructive.map((c) => {
                        const forced = c.replace_paths.length
                          ? ` (forced by ${c.replace_paths.join(", ")})`
                          : "";
                        return `${c.address}${forced}`;
                      }).join(" · ")}
                    </p>
                  </div>
                </div>
              ) : null}

              {/* Drift / Warning Banner */}
              {review.warnings.length > 0 ? (
                <div className="rounded-xl border border-[var(--medium)]/30 bg-[var(--medium)]/8 px-4 py-2.5 text-xs text-[var(--text)]">
                  {review.warnings.join(" · ")}
                </div>
              ) : null}

              {/* Results Header Strip */}
              <div className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-4 sm:p-5">
                <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
                  <div className="flex items-center gap-4">
                    <ScoreRing score={review.risk.score} band={review.risk.band} />
                    <div className="space-y-1.5">
                      <div className="flex flex-wrap items-center gap-2 text-xs">
                        <span className="font-mono text-[var(--text-muted)]">
                          TF {review.plan.terraform_version}
                        </span>
                        <span className="text-[var(--border)]">·</span>
                        <span className="font-mono text-[var(--text-muted)]">
                          {review.plan.region}
                        </span>
                        <span className="text-[var(--border)]">·</span>
                        <span className="font-mono text-[var(--text-muted)]">
                          snapshot {review.cost.snapshot_date}
                        </span>
                      </div>

                      <div className="flex flex-wrap items-center gap-3 font-mono text-xs tabular-nums">
                        <span className="text-[var(--create)]">{review.summary.create} added</span>
                        <span className="text-[var(--update)]">{review.summary.update} updated</span>
                        <span className="text-[var(--delete)]">{review.summary.delete} deleted</span>
                        <span className="text-[var(--replace)]">{review.summary.replace} replaced</span>
                        <span className="text-[var(--border)]">|</span>
                        <span className="text-[var(--critical)]">
                          {review.severity_counts.critical} critical
                        </span>
                        <span className="text-[var(--high)]">
                          {review.severity_counts.high} high
                        </span>
                        <span className="text-[var(--medium)]">
                          {review.severity_counts.medium} medium
                        </span>
                        <span className="text-[var(--low)]">
                          {review.severity_counts.low} low
                        </span>
                      </div>

                      <button
                        type="button"
                        onClick={() => setShowScoreBreakdown((v) => !v)}
                        className="inline-flex items-center gap-1 text-xs font-medium text-[var(--accent)] hover:underline"
                      >
                        <span>Why this score?</span>
                        {showScoreBreakdown ? (
                          <ChevronUp className="h-3.5 w-3.5" aria-hidden="true" />
                        ) : (
                          <ChevronDown className="h-3.5 w-3.5" aria-hidden="true" />
                        )}
                      </button>
                    </div>
                  </div>

                  <div className="flex flex-col items-start md:items-end border-t border-[var(--border)] pt-3 md:border-t-0 md:pt-0">
                    <span className="text-[11px] font-medium uppercase tracking-wider text-[var(--text-muted)]">
                      Est. monthly change
                    </span>
                    <span
                      className={cn(
                        "font-mono text-2xl font-semibold tabular-nums",
                        review.cost.delta > 0
                          ? "text-[var(--high)]"
                          : review.cost.delta < 0
                            ? "text-[var(--create)]"
                            : "text-[var(--text)]",
                      )}
                    >
                      {formatUsd(review.cost.delta, true)}/mo
                    </span>
                    <span className="text-[11px] text-[var(--text-muted)]">
                      {review.cost.unpriced.length > 0
                        ? `${review.cost.unpriced.length} unpriced resource(s)`
                        : "All billable changes priced"}
                    </span>
                  </div>
                </div>

                {showScoreBreakdown ? (
                  <div className="mt-4 border-t border-[var(--border)] pt-3">
                    {review.risk.breakdown.length === 0 ? (
                      <p className="text-xs text-[var(--text-muted)]">
                        Score is 0 — no weighted findings, destructive stateful changes, or significant cost increases.
                      </p>
                    ) : (
                      <div className="grid gap-2 sm:grid-cols-2">
                        {review.risk.breakdown.map((b, i) => (
                          <div
                            key={i}
                            className="flex items-center justify-between rounded-lg border border-[var(--border)] bg-[var(--bg)] px-3 py-2 text-xs"
                          >
                            <div className="min-w-0 pr-2">
                              <p className="font-medium text-[var(--text)]">{b.label}</p>
                              <p className="truncate text-[11px] text-[var(--text-muted)]">
                                {b.reason}
                              </p>
                            </div>
                            <span className="shrink-0 font-mono font-semibold tabular-nums text-[var(--text)]">
                              +{b.points}
                            </span>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                ) : null}
              </div>

              {/* Tabs */}
              <div
                role="tablist"
                aria-label="Review sections"
                className="flex items-center gap-1 overflow-x-auto rounded-xl border border-[var(--border)] bg-[var(--surface)] p-1"
              >
                {tabs.map((tab) => {
                  const Icon = tab.icon;
                  const active = activeTab === tab.id;
                  return (
                    <button
                      key={tab.id}
                      role="tab"
                      type="button"
                      aria-selected={active}
                      onClick={() => setActiveTab(tab.id)}
                      className={cn(
                        "inline-flex items-center gap-1.5 whitespace-nowrap rounded-lg px-3 py-2 text-xs font-medium transition-colors",
                        active
                          ? "bg-[var(--surface-2)] text-[var(--text)]"
                          : "text-[var(--text-muted)] hover:text-[var(--text)]",
                      )}
                    >
                      <Icon className="h-3.5 w-3.5" aria-hidden="true" />
                      <span>{tab.label}</span>
                      {typeof tab.badge === "number" ? (
                        <span className="rounded bg-[var(--bg)] px-1.5 py-0.5 font-mono text-[10px] tabular-nums text-[var(--text-muted)]">
                          {tab.badge}
                        </span>
                      ) : null}
                    </button>
                  );
                })}
              </div>

              {/* Tab Content */}
              <div>
                {activeTab === "findings" ? (
                  <FindingsPanel
                    findings={review.findings}
                    suppressedFindings={review.suppressed_findings}
                    resourcesChanged={review.plan.resources_changed}
                    deltaUsd={review.cost.delta}
                  />
                ) : null}
                {activeTab === "changes" ? <ChangesTable changes={review.changes} /> : null}
                {activeTab === "graph" ? <BlastRadiusGraph review={review} /> : null}
                {activeTab === "cost" ? <CostPanel review={review} /> : null}
                {activeTab === "export" ? <ExportPanel review={review} /> : null}
              </div>
            </>
          ) : null}
        </section>
      </div>
    </div>
  );
}

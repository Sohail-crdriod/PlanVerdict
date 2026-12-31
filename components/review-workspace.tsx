"use client";

import dynamic from "next/dynamic";
import { useCallback, useEffect, useRef, useState } from "react";
import { useSearchParams } from "next/navigation";
import {
  AlertOctagon,
  ChevronDown,
  ChevronUp,
  FileUp,
  GitBranch,
  Layers,
  ListChecks,
  PanelLeftClose,
  Play,
  Share2,
  ShieldAlert,
  DollarSign,
} from "lucide-react";
import { ReviewSchema, type Review, type SampleManifestItem } from "@/lib/types";
import { cn, formatUsd, trimPlanForUpload } from "@/lib/utils";
import { ScoreRing } from "./score-ring";
import { FindingsPanel } from "./findings-panel";
import { ChangesTable } from "./changes-table";
import { ExportPanel } from "./export-panel";

const BlastRadiusGraph = dynamic(() => import("./blast-radius-graph").then((m) => m.BlastRadiusGraph), {
  ssr: false,
  loading: () => (
    <div className="h-[460px] animate-pulse rounded-xl border border-[var(--border)] bg-[var(--surface)]" />
  ),
});

const CostPanel = dynamic(() => import("./cost-panel").then((m) => m.CostPanel), {
  ssr: false,
  loading: () => (
    <div className="h-[360px] animate-pulse rounded-xl border border-[var(--border)] bg-[var(--surface)]" />
  ),
});

type TabId = "findings" | "changes" | "graph" | "cost" | "export";

const REGIONS = ["us-east-1", "eu-west-1", "ap-south-1"];

interface ApiErrorState {
  code: string;
  message: string;
  hint?: string;
}

function reviewHeadline({ summary, changes, findings }: Review) {
  const { replace, delete: removed } = summary;
  if (!replace && !removed) return findings[0]?.title ?? "No findings in this plan";
  if (replace === 1 && !removed && changes.some(c => c.kind === "replace" && c.type === "aws_db_instance")) {
    return "Database will be replaced";
  }
  return [
    replace && `${replace} replacement${replace === 1 ? "" : "s"}`,
    removed && `${removed} deletion${removed === 1 ? "" : "s"}`,
  ].filter(Boolean).join(" · ");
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
  const [activeTab, setActiveTab] = useState<TabId>("graph");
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
              errObj?.hint || "Verify the FastAPI backend is running on `/api/review` and try again.",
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
        setActiveTab("graph");
        setShowScoreBreakdown(false);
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

  const tabs: { id: TabId; label: string; icon: typeof ListChecks; badge?: number }[] = [
    { id: "graph", label: "Impact map", icon: GitBranch },
    { id: "findings", label: "Findings", icon: ShieldAlert, badge: review?.findings.length },
    { id: "changes", label: "Changes", icon: Layers, badge: review?.changes.length },
    { id: "cost", label: "Cost", icon: DollarSign },
    { id: "export", label: "Export", icon: Share2 },
  ];

  return (
    <div className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">
            {review
              ? (samples.find((s) => s.id === selectedSampleId)?.title ?? "Plan review")
              : "Review workspace"}
          </h1>
          {!review && (
            <p className="mt-1 text-sm text-text-muted">Upload your plan or try an example.</p>
          )}
        </div>
        {review && (
          <div className="flex items-center gap-3">
            {inputCollapsed && (
              <button
                className="text-sm text-text-muted hover:text-accent"
                onClick={() => setInputCollapsed(false)}
              >
                Edit input
              </button>
            )}
            <button
              className="primary rounded-lg px-4 py-2 text-sm font-semibold"
              disabled={loading}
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
              }}
            >
              New review
            </button>
          </div>
        )}
      </div>
      <div className="flex flex-col gap-5 lg:flex-row lg:items-start">
        {/* Left Input Panel */}
        <aside className={inputCollapsed ? "hidden" : "shrink-0 lg:w-[340px]"}>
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
              Uploading sends your plan to the review server. Use synthetic data here and the local CLI
              for sensitive plans.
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
                  <strong className="font-medium text-[var(--text)]">Trim before sending</strong> —
                  strips prior_state, planned_values & variables in-browser.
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
          </div>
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
                    <span className="font-mono text-xs text-[var(--text-muted)]">[{error.code}]</span>
                  </p>
                  {error.hint ? <p className="text-xs text-[var(--text-muted)]">{error.hint}</p> : null}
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
                Select a plan to see what changes.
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
                  </button>
                ))}
              </div>
            </div>
          ) : null}

          {!loading && review ? (
            <>
              <div className="rounded-2xl border bg-surface px-4 py-4 sm:px-6">
                <div className="flex flex-wrap items-center justify-between gap-4">
                  <div className="flex min-w-0 flex-1 basis-80 items-center gap-4">
                    <ScoreRing score={review.risk.score} band={review.risk.band} size={76} />
                    <div>
                      <h2 className="font-semibold tracking-tight sm:text-lg">
                        {reviewHeadline(review)}
                      </h2>
                      <button
                        type="button"
                        aria-expanded={showScoreBreakdown}
                        onClick={() => setShowScoreBreakdown((v) => !v)}
                        className="mt-1 inline-flex items-center gap-1 text-sm text-accent"
                      >
                        Why this score?{" "}
                        {showScoreBreakdown ? <ChevronUp size={15} /> : <ChevronDown size={15} />}
                      </button>
                    </div>
                  </div>
                  <button
                    className="flex items-center gap-4 text-left hover:text-accent"
                    onClick={() => setActiveTab("cost")}
                  >
                    <span className="text-sm text-text-muted">
                      Est. monthly change
                      {review.cost.unpriced.length > 0 && (
                        <span className="block text-xs">{review.cost.unpriced.length} unpriced</span>
                      )}
                    </span>
                    <span
                      className={cn(
                        "text-xl font-semibold tabular-nums",
                        review.cost.delta > 0
                          ? "text-high"
                          : review.cost.delta < 0 && "text-[var(--create)]",
                      )}
                    >
                      {formatUsd(review.cost.delta, true)}/mo
                    </span>
                  </button>
                </div>
                {review.warnings.length > 0 && (
                  <p className="mt-2 text-xs text-medium">
                    {review.warnings.map((w) => w.replace("1 resource(s)", "1 resource")).join(" · ")}
                  </p>
                )}
                {showScoreBreakdown ? (
                  <div className="mt-4 border-t border-[var(--border)] pt-3">
                    <p className="mb-3 text-xs text-text-muted">
                      Terraform {review.plan.terraform_version} · {review.plan.region} · Prices as of{" "}
                      {review.cost.snapshot_date}
                    </p>
                    {review.risk.breakdown.length === 0 ? (
                      <p className="text-xs text-[var(--text-muted)]">
                        Score is 0 — no weighted findings, destructive stateful changes, or significant
                        cost increases.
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
                              <p className="truncate text-[11px] text-[var(--text-muted)]">{b.reason}</p>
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
                className="flex flex-wrap items-center gap-1 border-b pb-3"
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
                        "inline-flex items-center gap-1.5 whitespace-nowrap rounded-lg px-3 py-2 text-sm font-medium transition-colors",
                        active
                          ? "bg-accent/15 text-accent"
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
                {activeTab === "graph" ? (
                  <BlastRadiusGraph review={review} onFindings={() => setActiveTab("findings")} />
                ) : null}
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

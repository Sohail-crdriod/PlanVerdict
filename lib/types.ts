import { z } from "zod";

export const SeveritySchema = z.enum(["critical", "high", "medium", "low", "info"]);
export type Severity = z.infer<typeof SeveritySchema>;

export const ChangeKindSchema = z.enum([
  "create",
  "update",
  "delete",
  "replace",
  "no-op",
  "read",
  "unknown",
]);
export type ChangeKind = z.infer<typeof ChangeKindSchema>;

export const RiskBandSchema = z.enum(["low", "moderate", "high", "critical"]);
export type RiskBand = z.infer<typeof RiskBandSchema>;

export const EvidenceItemSchema = z.object({
  path: z.string(),
  before: z.unknown().nullable().optional(),
  after: z.unknown().nullable().optional(),
});
export type EvidenceItem = z.infer<typeof EvidenceItemSchema>;

export const FindingSchema = z.object({
  rule_id: z.string(),
  category: z.string(),
  severity: SeveritySchema,
  resource: z.string(),
  title: z.string(),
  message: z.string(),
  why_it_matters: z.string(),
  remediation: z.string(),
  evidence: z.array(EvidenceItemSchema).default([]),
  references: z.array(z.string()).default([]),
  fix_snippet: z.string().nullable().optional(),
  pre_existing: z.boolean().default(false),
  suppressed: z.boolean().default(false),
  suppression_reason: z.string().nullable().optional(),
  suppression_expires: z.string().nullable().optional(),
});
export type Finding = z.infer<typeof FindingSchema>;

export const ScoreContributionSchema = z.object({
  label: z.string(),
  reason: z.string(),
  points: z.number(),
  raw_points: z.number().nullable().optional(),
  capped: z.boolean().default(false),
});

export const CostLineItemSchema = z.object({
  address: z.string(),
  type: z.string(),
  action: ChangeKindSchema,
  monthly_before: z.number().nullable().optional(),
  monthly_after: z.number().nullable().optional(),
  delta: z.number().nullable().optional(),
  confidence: z.enum(["priced", "partial", "unpriced"]),
  details: z.string().default(""),
  region: z.string().default("us-east-1"),
});
export type CostLineItem = z.infer<typeof CostLineItemSchema>;

export const UnpricedItemSchema = z.object({
  address: z.string(),
  type: z.string(),
  reason: z.string(),
});

export const GraphNodeSchema = z.object({
  id: z.string(),
  label: z.string(),
  type: z.string(),
  module_address: z.string().default(""),
  action: ChangeKindSchema,
  mode: z.string().default("managed"),
  is_stateful: z.boolean().default(false),
  dependent_count: z.number().default(0),
});
export type GraphNodeData = z.infer<typeof GraphNodeSchema>;

export const GraphEdgeSchema = z.object({
  source: z.string(),
  target: z.string(),
});

export const ChangeEntrySchema = z.object({
  address: z.string(),
  module_address: z.string().default(""),
  type: z.string(),
  name: z.string(),
  kind: ChangeKindSchema,
  create_before_destroy: z.boolean().default(false),
  action_reason: z.string().nullable().optional(),
  replace_paths: z.array(z.string()).default([]),
  dependent_count: z.number().default(0),
  is_stateful: z.boolean().default(false),
});
export type ChangeEntry = z.infer<typeof ChangeEntrySchema>;

export const ReviewSchema = z.object({
  schema_version: z.string(),
  tool_version: z.string(),
  plan: z.object({
    terraform_version: z.string(),
    format_version: z.string(),
    region: z.string(),
    resources_total: z.number(),
    resources_changed: z.number(),
    errored: z.boolean().default(false),
    drift_count: z.number().default(0),
  }),
  summary: z.object({
    create: z.number(),
    update: z.number(),
    delete: z.number(),
    replace: z.number(),
    no_op: z.number(),
    read: z.number(),
    unknown: z.number(),
  }),
  severity_counts: z.object({
    critical: z.number(),
    high: z.number(),
    medium: z.number(),
    low: z.number(),
    info: z.number(),
  }),
  risk: z.object({
    score: z.number(),
    band: RiskBandSchema,
    breakdown: z.array(ScoreContributionSchema),
  }),
  findings: z.array(FindingSchema),
  suppressed_findings: z.array(FindingSchema).default([]),
  expired_suppressions: z.array(z.unknown()).default([]),
  changes: z.array(ChangeEntrySchema),
  drift: z.array(z.object({ address: z.string(), type: z.string(), name: z.string(), actions: z.array(z.string()) })).default([]),
  cost: z.object({
    currency: z.string().default("USD"),
    region: z.string(),
    hours_per_month: z.number(),
    monthly_before: z.number(),
    monthly_after: z.number(),
    delta: z.number(),
    delta_pct: z.number().nullable().optional(),
    snapshot_date: z.string(),
    pricing_source: z.string(),
    assumptions: z.array(z.string()),
    lines: z.array(CostLineItemSchema),
    unpriced: z.array(UnpricedItemSchema),
  }),
  graph: z.object({
    nodes: z.array(GraphNodeSchema),
    edges: z.array(GraphEdgeSchema),
    impact: z.record(z.string(), z.array(z.string())),
    collapsed_hint: z.boolean().default(false),
  }),
  warnings: z.array(z.string()).default([]),
});

export type Review = z.infer<typeof ReviewSchema>;

export interface RuleMetadata {
  id: string;
  category: string;
  title: string;
  severity: Severity;
  resource_types: string[];
  rationale: string;
  remediation: string;
  false_positive_notes: string;
  references: string[];
  scope: "resource" | "plan";
}

export interface SampleManifestItem {
  id: string;
  title: string;
  subtitle: string;
  description: string;
  region: string;
  highlights: string[];
}

"use client";

import { useMemo, useState } from "react";
import {
  Background,
  Controls,
  MarkerType,
  Position,
  ReactFlow,
  type Edge,
  type Node,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import dagre from "dagre";
import {
  Activity,
  ArrowRight,
  Box,
  Cloud,
  Database,
  FileText,
  KeyRound,
  Network,
  RotateCcw,
  Server,
  Shield,
  TriangleAlert,
  CircleCheck,
  GitBranch,
} from "lucide-react";
import type { GraphNodeData, Review } from "@/lib/types";

const services: Record<string, [string, typeof Server]> = {
  aws_db_instance: ["Database", Database],
  aws_instance: ["Server", Server],
  aws_security_group: ["Firewall", Shield],
  aws_vpc: ["Network", Cloud],
  aws_lb: ["Load balancer", Network],
  aws_cloudwatch_log_group: ["Logs", FileText],
  aws_ssm_parameter: ["Parameter", KeyRound],
  aws_ebs_volume: ["Disk", Database],
  aws_eks_cluster: ["Cluster", Network],
  aws_s3_bucket: ["Bucket", Database],
};

function describe(n: GraphNodeData) {
  const [service, Icon] = services[n.type] ?? [n.type.replace(/^aws_/, "").replaceAll("_", " "), Box];
  const name = n.label.replace(n.type + ".", "").replaceAll("_", " ");
  return { Icon, service, name };
}

const width = 208;
const height = 70;

function layout(nodes: GraphNodeData[], edges: Review["graph"]["edges"]) {
  const g = new dagre.graphlib.Graph();
  g.setGraph({ rankdir: "LR", nodesep: 32, ranksep: 58 });
  g.setDefaultEdgeLabel(() => ({}));
  nodes.forEach((n) => g.setNode(n.id, { width, height }));
  edges.forEach((e) => g.setEdge(e.target, e.source));
  dagre.layout(g);
  return nodes.map((n) => {
    const { x, y } = g.node(n.id);
    return { x: x - width / 2, y: y - height / 2 };
  });
}

// Terraform points from a consumer to its dependency. Follow the reverse
// direction to find each consumer's shortest distance from the selection.
function trace(root: string, edges: Review["graph"]["edges"]) {
  const consumers = new Map<string, string[]>();
  for (const { source, target } of edges) {
    if (!consumers.has(target)) consumers.set(target, []);
    consumers.get(target)!.push(source);
  }
  const depth = new Map([[root, 0]]);
  const queue = [root];
  for (const id of queue) {
    for (const next of consumers.get(id) ?? []) {
      if (depth.has(next)) continue;
      depth.set(next, depth.get(id)! + 1);
      queue.push(next);
    }
  }
  return depth;
}

function destructive(n: GraphNodeData) {
  return n.action === "delete" || n.action === "replace";
}

export function BlastRadiusGraph({ review, onFindings }: { review: Review; onFindings: () => void }) {
  const { nodes, edges } = review.graph;
  const issues = useMemo(() => {
    const byId = new Map<string, Review["findings"][number]>();
    for (const finding of review.findings) {
      if (finding.severity !== "info" && !byId.has(finding.resource))
        byId.set(finding.resource, finding);
    }
    return byId;
  }, [review]);
  const initial =
    nodes.find((n) => destructive(n) && n.is_stateful) ??
    nodes.find(destructive) ??
    nodes.find((n) => issues.get(n.id)?.severity === "critical") ??
    nodes.find((n) => issues.has(n.id)) ??
    nodes.find((n) => n.dependent_count > 0) ??
    nodes[0];
  const [selected, select] = useState(initial?.id);
  const [showRisk, setShowRisk] = useState(true);
  const [replay, setReplay] = useState(0);
  const current = nodes.find((n) => n.id === selected);
  const depth = useMemo(() => trace(selected, edges), [selected, edges]);
  const count = depth.size - 1;
  const issue = issues.get(selected);
  const positions = useMemo(
    () => (nodes.length > 150 || edges.length > 1000 ? [] : layout(nodes, edges)),
    [nodes, edges],
  );

  if (!current) return <p className="p-6 text-text-muted">No resources to map in this plan.</p>;
  const risky = destructive(current) || !!issue;
  const resource = describe(current);
  const change = review.changes.find((c) => c.address === selected);
  const reason = change?.replace_paths.join(", ");
  const summary = destructive(current)
    ? `Terraform would ${current.action} this ${resource.service.toLowerCase()}${reason ? " because the " + reason + " changed" : ""}.`
    : (issue?.title ?? "No active warnings on this resource.");
  const colors = {
    flagged: "var(--critical)",
    dependent: "var(--high)",
    clear: "var(--create)",
    neutral: "var(--accent)",
  };
  function status(n: GraphNodeData) {
    if (!showRisk) return "neutral";
    if (issues.has(n.id) || destructive(n)) return "flagged";
    if (risky && depth.has(n.id)) return "dependent";
    return "clear";
  }
  const flowNodes: Node[] = positions.map((position, i) => {
    const n = nodes[i];
    const state = status(n);
    const color = colors[state];
    const { Icon, name, service } = describe(n);
    const Badge = state === "flagged" ? TriangleAlert : state === "dependent" ? GitBranch : CircleCheck;
    const active = selected === n.id;
    return {
      id: n.id,
      position,
      sourcePosition: Position.Right,
      targetPosition: Position.Left,
      ariaLabel: `${n.id}, ${n.action}, ${state}`,
      style: {
        width,
        height,
        background: "var(--surface)",
        borderRadius: 14,
        padding: 0,
        border: `${active ? 2 : 1}px solid color-mix(in srgb, ${color} ${active ? 100 : 52}%, var(--border))`,
        boxShadow: active ? `0 0 25px color-mix(in srgb, ${color} 25%, transparent)` : "none",
      },
      data: {
        label: (
          <div
            key={`${selected}-${replay}-${showRisk}`}
            title={n.id}
            className={`map-node ${showRisk && depth.has(n.id) ? "map-wave" : ""}`}
            style={{ color, animationDelay: `${Math.min(depth.get(n.id) ?? 0, 8) * 0.48}s` }}
          >
            <span
              className="rounded-xl p-2"
              style={{ background: `color-mix(in srgb, ${color} 13%, transparent)` }}
            >
              <Icon size={22} />
            </span>
            <span className="min-w-0 flex-1">
              <strong className="block truncate text-sm font-semibold text-text">{service}</strong>
              <span className="block truncate text-xs capitalize text-text-muted">{name}</span>
            </span>
            {showRisk && <Badge size={15} className="shrink-0" />}
          </div>
        ),
      },
    };
  });
  const flowEdges: Edge[] = (positions.length ? edges : []).map(({ source, target }) => {
    const active = depth.has(target) && depth.has(source);
    const color = active ? (showRisk && risky ? colors.dependent : colors.neutral) : "var(--text-muted)";
    return {
      id: `${target}->${source}`,
      source: target,
      target: source,
      animated: active,
      markerEnd: { type: MarkerType.ArrowClosed, color, width: 11, height: 11 },
      style: { stroke: color, strokeWidth: active ? 2.5 : 1.6, opacity: active ? 1 : 0.55 },
    };
  });

  function choose(id: string) {
    select(id);
    setReplay((v) => v + 1);
  }
  return (
    <section className="overflow-hidden rounded-2xl border bg-surface">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b px-4 py-3">
        <div className="flex gap-1 rounded-xl border bg-bg p-1 text-sm">
          {["Architecture", "Plan impact"].map((name, i) => (
            <button
              key={name}
              aria-pressed={showRisk === !!i}
              onClick={() => setShowRisk(!!i)}
              className="flex items-center gap-2 rounded-lg px-3 py-2 text-text-muted aria-pressed:bg-accent/15 aria-pressed:text-accent"
            >
              {i ? <Activity size={16} /> : <Network size={16} />}
              {name}
            </button>
          ))}
        </div>
        {showRisk && (
          <div className="flex flex-wrap items-center gap-4 text-xs">
            <span className="inline-flex items-center gap-1.5">
              <TriangleAlert size={15} className="text-critical" />
              Flagged
            </span>
            <span className="inline-flex items-center gap-1.5">
              <GitBranch size={15} className="text-high" />
              Could be affected
            </span>
            <span className="inline-flex items-center gap-1.5">
              <CircleCheck size={15} className="text-[var(--create)]" />
              No warning
            </span>
          </div>
        )}
      </div>
      <div className="map-canvas">
        {positions.length > 0 && (
          <div className="hidden h-[410px] md:block">
            <ReactFlow
              nodes={flowNodes}
              edges={flowEdges}
              onNodeClick={(_, n) => choose(n.id)}
              fitView
              fitViewOptions={{ padding: 0.08, maxZoom: 1.15 }}
              minZoom={0.05}
              nodesDraggable={false}
              nodesConnectable={false}
              edgesFocusable={false}
              zoomOnScroll={false}
            >
              <Background color="var(--border)" gap={19} size={1.25} />
              <Controls showInteractive={false} />
            </ReactFlow>
          </div>
        )}
        <div
          className={`grid max-h-80 gap-2 overflow-auto p-3 ${positions.length ? "md:hidden" : "md:grid-cols-3"}`}
        >
          {nodes
            .slice()
            .sort((a, b) => (depth.get(a.id) ?? Infinity) - (depth.get(b.id) ?? Infinity))
            .map((n) => {
              const level = depth.get(n.id);
              const { Icon, service, name } = describe(n);
              return (
                <button
                  key={n.id}
                  aria-pressed={selected === n.id}
                  onClick={(e) => {
                    choose(n.id);
                    e.currentTarget.parentElement?.scrollTo(0, 0);
                  }}
                  className="flex w-full min-w-0 items-center gap-2 rounded-xl border bg-surface p-3 text-left text-sm aria-pressed:border-accent"
                >
                  <span
                    key={`${selected}-${replay}-${showRisk}`}
                    className={`flex shrink-0 items-center gap-1 rounded-lg p-1 ${showRisk && level !== undefined ? "map-wave" : ""}`}
                    style={{
                      color: colors[status(n)],
                      marginLeft: Math.min(level ?? 0, 3) * 10,
                      animationDelay: `${Math.min(level ?? 0, 8) * 0.48}s`,
                    }}
                  >
                    {level ? <ArrowRight size={14} /> : null}
                    <Icon size={18} />
                  </span>
                  <span className="flex-1 truncate">
                    {service} · {name}
                  </span>
                  <span className="text-xs" style={{ color: colors[status(n)] }}>
                    {showRisk
                      ? { flagged: "Flagged", dependent: "At risk", clear: "No warning", neutral: "" }[
                          status(n)
                        ]
                      : n.action}
                  </span>
                </button>
              );
            })}
        </div>
      </div>
      <div className="flex flex-wrap items-center justify-between gap-4 border-t p-5">
        <div className="min-w-0 flex-1 basis-80" aria-live="polite">
          <div className="flex flex-wrap items-center gap-3">
            <select
              aria-label="Inspect resource"
              value={selected}
              onChange={(e) => choose(e.target.value)}
              className="max-w-full truncate bg-surface font-mono text-sm font-semibold"
            >
              {nodes.map((n) => (
                <option key={n.id}>{n.id}</option>
              ))}
            </select>
            <span className="text-xs capitalize text-text-muted">
              {current.action === "no-op" ? "Unchanged" : current.action}
            </span>
          </div>
          <p className="mt-2 break-words text-sm text-text-muted">
            {showRisk ? summary : "Select a resource to trace its connections."}{" "}
            {count
              ? `${count} resource${count === 1 ? " depends" : "s depend"} on it.`
              : "No downstream references in this map."}
          </p>
        </div>
        <div className="flex items-center gap-4 text-sm font-medium">
          {positions.length > 0 && showRisk && (
            <button
              className="flex items-center gap-2 text-text-muted hover:text-text"
              onClick={() => choose(selected)}
            >
              <RotateCcw size={15} />
              Replay
            </button>
          )}
          {review.findings.length > 0 && (
            <button className="inline-flex items-center gap-2 text-accent" onClick={onFindings}>
              See findings <ArrowRight size={15} />
            </button>
          )}
        </div>
      </div>
    </section>
  );
}

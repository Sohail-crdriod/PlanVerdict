"use client";

import { useMemo, useState } from "react";
import {
  ReactFlow,
  Background,
  Controls,
  MarkerType,
  Position,
  type Edge,
  type Node,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import dagre from "dagre";
import { Info, Database } from "lucide-react";
import type { ChangeKind, Review } from "@/lib/types";
import { ActionGlyph } from "./action-glyph";
import { SeverityBadge } from "./severity-badge";

const ACTION_COLOR: Record<ChangeKind, string> = {
  create: "var(--create)",
  update: "var(--update)",
  delete: "var(--delete)",
  replace: "var(--replace)",
  "no-op": "var(--border)",
  read: "var(--border)",
  unknown: "var(--border)",
};

const NODE_WIDTH = 220;
const NODE_HEIGHT = 60;

function layoutGraph(nodes: Node[], edges: Edge[]) {
  const g = new dagre.graphlib.Graph();
  g.setDefaultEdgeLabel(() => ({}));
  g.setGraph({ rankdir: "LR", nodesep: 38, ranksep: 72 });

  nodes.forEach((n) => g.setNode(n.id, { width: NODE_WIDTH, height: NODE_HEIGHT }));
  edges.forEach((e) => g.setEdge(e.source, e.target));

  dagre.layout(g);
  return nodes.map((n) => {
    const pos = g.node(n.id);
    return {
      ...n,
      position: {
        x: (pos?.x ?? 0) - NODE_WIDTH / 2,
        y: (pos?.y ?? 0) - NODE_HEIGHT / 2,
      },
      sourcePosition: Position.Right,
      targetPosition: Position.Left,
    };
  });
}

export function BlastRadiusGraph({ review }: { review: Review }) {
  const defaultSelected = useMemo(() => {
    const impactKeys = Object.keys(review.graph.impact);
    if (impactKeys.length > 0) {
      return impactKeys.sort(
        (a, b) => (review.graph.impact[b]?.length ?? 0) - (review.graph.impact[a]?.length ?? 0),
      )[0];
    }
    return review.graph.nodes[0]?.id ?? null;
  }, [review]);

  const [selectedId, setSelectedId] = useState<string | null>(defaultSelected);

  const selectedNode = useMemo(
    () => review.graph.nodes.find((n) => n.id === selectedId) ?? null,
    [review.graph.nodes, selectedId],
  );

  const dependentsOfSelected = useMemo(() => {
    if (!selectedId) return new Set<string>();
    const directOrIndirect = review.graph.impact[selectedId];
    if (directOrIndirect && directOrIndirect.length > 0) {
      return new Set(directOrIndirect);
    }
    // Traverse reverse edges (edge A -> B means A depends on B)
    const rev = new Map<string, string[]>();
    for (const e of review.graph.edges) {
      const list = rev.get(e.target) || [];
      list.push(e.source);
      rev.set(e.target, list);
    }
    const visited = new Set<string>();
    const stack = [...(rev.get(selectedId) || [])];
    while (stack.length > 0) {
      const cur = stack.pop()!;
      if (visited.has(cur) || cur === selectedId) continue;
      visited.add(cur);
      for (const nxt of rev.get(cur) || []) stack.push(nxt);
    }
    return visited;
  }, [review.graph, selectedId]);

  const findingsForSelected = useMemo(
    () => review.findings.filter((f) => f.resource === selectedId),
    [review.findings, selectedId],
  );

  const { flowNodes, flowEdges } = useMemo(() => {
    const rawEdges: Edge[] = review.graph.edges.map((e) => {
      const touchesHighlight =
        selectedId !== null &&
        (e.target === selectedId ||
          dependentsOfSelected.has(e.target) && dependentsOfSelected.has(e.source));
      return {
        id: `${e.source}->${e.target}`,
        source: e.target, // draw flow from dependency -> dependent left-to-right
        target: e.source,
        animated: touchesHighlight,
        markerEnd: {
          type: MarkerType.ArrowClosed,
          color: touchesHighlight ? "var(--accent)" : "var(--text-muted)",
          width: 14,
          height: 14,
        },
        style: {
          stroke: touchesHighlight ? "var(--accent)" : "var(--border)",
          strokeWidth: touchesHighlight ? 2 : 1.25,
          opacity: selectedId && !touchesHighlight ? 0.35 : 0.9,
        },
      };
    });

    const rawNodes: Node[] = review.graph.nodes.map((n) => {
      const isSelected = n.id === selectedId;
      const isDependent = dependentsOfSelected.has(n.id);
      const borderColor = isSelected
        ? "var(--accent)"
        : isDependent
          ? "var(--high)"
          : ACTION_COLOR[n.action];

      return {
        id: n.id,
        data: {
          label: (
            <div className="flex h-full w-full flex-col justify-center gap-0.5 text-left">
              <div className="flex items-center justify-between gap-1.5">
                <span className="truncate font-mono text-[11px] font-semibold text-[var(--text)]">
                  {n.label}
                </span>
                {n.is_stateful ? (
                  <Database className="h-3 w-3 shrink-0 text-[var(--high)]" aria-hidden="true" />
                ) : null}
              </div>
              <div className="flex items-center justify-between text-[10px] text-[var(--text-muted)]">
                <span className="uppercase tracking-wider">{n.action}</span>
                {n.dependent_count > 0 ? (
                  <span className="font-mono text-[var(--high)] tabular-nums">
                    {n.dependent_count} dep{n.dependent_count === 1 ? "" : "s"}
                  </span>
                ) : null}
              </div>
            </div>
          ),
        },
        position: { x: 0, y: 0 },
        style: {
          width: NODE_WIDTH,
          height: NODE_HEIGHT,
          background: "var(--surface)",
          border: `${isSelected ? 2 : 1.5}px solid ${borderColor}`,
          borderRadius: 10,
          padding: "8px 12px",
          opacity: selectedId && !isSelected && !isDependent ? 0.45 : 1,
          boxShadow: isSelected ? "0 0 0 3px color-mix(in srgb, var(--accent) 22%, transparent)" : "none",
          cursor: "pointer",
        },
      };
    });

    return {
      flowNodes: layoutGraph(rawNodes, rawEdges),
      flowEdges: rawEdges,
    };
  }, [review.graph, selectedId, dependentsOfSelected]);

  if (review.graph.nodes.length === 0) {
    return (
      <div className="rounded-xl border border-[var(--border)] bg-[var(--surface)] px-6 py-12 text-center text-sm text-[var(--text-muted)]">
        No dependency graph nodes found in this plan.
      </div>
    );
  }

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[var(--border)] bg-[var(--surface)] px-4 py-2.5 text-xs">
        <div className="flex flex-wrap items-center gap-4 text-[var(--text-muted)]">
          {(["create", "update", "delete", "replace"] as ChangeKind[]).map((k) => (
            <span key={k} className="inline-flex items-center gap-1.5 capitalize">
              <span
                className="h-2.5 w-2.5 rounded-full"
                style={{ backgroundColor: ACTION_COLOR[k] }}
              />
              {k}
            </span>
          ))}
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full border border-[var(--border)] bg-[var(--surface)]" />
            Unchanged
          </span>
        </div>
        <p className="inline-flex items-center gap-1.5 text-[11px] text-[var(--text-muted)]">
          <Info className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
          Dependencies are inferred from configuration references; implicit provider-side dependencies are not visible.
        </p>
      </div>

      <div className="grid gap-4 lg:grid-cols-12">
        <div className="h-[460px] overflow-hidden rounded-xl border border-[var(--border)] bg-[var(--surface)] lg:col-span-8">
          <ReactFlow
            nodes={flowNodes}
            edges={flowEdges}
            onNodeClick={(_e, node) => setSelectedId(node.id)}
            fitView
            fitViewOptions={{ padding: 0.22 }}
            proOptions={{ hideAttribution: true }}
            nodesDraggable={false}
          >
            <Background color="var(--border)" gap={20} size={1} />
            <Controls showInteractive={false} />
          </ReactFlow>
        </div>

        <div className="flex flex-col gap-3 rounded-xl border border-[var(--border)] bg-[var(--surface)] p-4 lg:col-span-4">
          {selectedNode ? (
            <>
              <div className="space-y-2 border-b border-[var(--border)] pb-3">
                <div className="flex items-center justify-between gap-2">
                  <ActionGlyph kind={selectedNode.action} />
                  {selectedNode.is_stateful ? (
                    <span className="inline-flex items-center gap-1 rounded border border-[var(--high)]/30 bg-[var(--high)]/10 px-1.5 py-0.5 text-[10px] font-medium text-[var(--high)]">
                      <Database className="h-2.5 w-2.5" aria-hidden="true" />
                      Stateful
                    </span>
                  ) : null}
                </div>
                <code className="block break-all font-mono text-xs font-semibold text-[var(--text)]">
                  {selectedNode.id}
                </code>
                <p className="text-[11px] text-[var(--text-muted)]">
                  Click any node in the graph to highlight downstream resources that depend on it.
                </p>
              </div>

              <div>
                <p className="text-[11px] font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                  Dependent resources ({dependentsOfSelected.size})
                </p>
                {dependentsOfSelected.size === 0 ? (
                  <p className="mt-1.5 text-xs text-[var(--text-muted)]">
                    No downstream resources reference this resource.
                  </p>
                ) : (
                  <ul className="mt-2 space-y-1.5 max-h-[160px] overflow-y-auto pr-1">
                    {Array.from(dependentsOfSelected).map((dep) => (
                      <li key={dep}>
                        <button
                          type="button"
                          onClick={() => setSelectedId(dep)}
                          className="w-full truncate rounded-md border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-left font-mono text-[11px] text-[var(--text)] transition-colors hover:border-[var(--accent)]/50"
                        >
                          {dep}
                        </button>
                      </li>
                    ))}
                  </ul>
                )}
              </div>

              <div className="border-t border-[var(--border)] pt-3">
                <p className="text-[11px] font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                  Findings on node ({findingsForSelected.length})
                </p>
                {findingsForSelected.length === 0 ? (
                  <p className="mt-1.5 text-xs text-[var(--text-muted)]">None.</p>
                ) : (
                  <ul className="mt-2 space-y-2 max-h-[160px] overflow-y-auto pr-1">
                    {findingsForSelected.map((f, i) => (
                      <li
                        key={`${f.rule_id}-${i}`}
                        className="rounded-lg border border-[var(--border)] bg-[var(--bg)] p-2.5 space-y-1"
                      >
                        <div className="flex items-center gap-2">
                          <SeverityBadge severity={f.severity} />
                          <span className="font-mono text-[10px] text-[var(--text-muted)]">
                            {f.rule_id}
                          </span>
                        </div>
                        <p className="text-xs text-[var(--text)]">{f.title}</p>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </>
          ) : (
            <p className="text-xs text-[var(--text-muted)]">
              Select a node to inspect its blast radius and findings.
            </p>
          )}
        </div>
      </div>
    </div>
  );
}

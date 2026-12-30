"""Dependency graph construction and blast-radius analysis."""

from __future__ import annotations

import re

import networkx as nx

from planverdict.models import (
    ChangeKind,
    GraphEdge,
    GraphNode,
    ParsedPlan,
    PlanGraph,
    ResourceChange,
)

STATEFUL_RESOURCE_TYPES: frozenset[str] = frozenset(
    {
        "aws_db_instance",
        "aws_rds_cluster",
        "aws_s3_bucket",
        "aws_ebs_volume",
        "aws_dynamodb_table",
        "aws_efs_file_system",
        "aws_kms_key",
        "aws_eks_cluster",
        "aws_elasticache_cluster",
        "aws_elasticache_replication_group",
    }
)

SHARED_INFRA_TYPES: frozenset[str] = frozenset(
    {
        "aws_vpc",
        "aws_subnet",
        "aws_security_group",
        "aws_iam_role",
        "aws_kms_key",
        "aws_route_table",
        "aws_internet_gateway",
        "aws_nat_gateway",
    }
)

_INDEX_SUFFIX_RE = re.compile(r"\[[^\]]+\]$")


def base_address(address: str) -> str:
    return _INDEX_SUFFIX_RE.sub("", address)


def build_plan_graph(plan: ParsedPlan) -> PlanGraph:
    """Build a directed dependency graph: edge A -> B means A depends on B."""
    g: nx.DiGraph[str] = nx.DiGraph()

    by_address: dict[str, ResourceChange] = {}
    base_to_instances: dict[str, list[str]] = {}
    for ch in plan.changes:
        by_address[ch.address] = ch
        base_to_instances.setdefault(base_address(ch.address), []).append(ch.address)

    # Add all known nodes (managed changes first, plus data sources referenced in edges)
    for ch in plan.changes:
        if ch.kind == ChangeKind.NOOP and ch.mode == "data":
            continue
        short_label = ch.address.split(".")[-1]
        if ch.module_address:
            short_label = f"{ch.type}.{ch.name}" if ch.index is None else f"{ch.type}.{ch.name}[{ch.index}]"
        else:
            short_label = f"{ch.type}.{ch.name}" if ch.index is None else f"{ch.type}.{ch.name}[{ch.index}]"
        g.add_node(
            ch.address,
            label=short_label,
            type=ch.type,
            module_address=ch.module_address,
            action=ch.kind,
            mode=ch.mode,
            is_stateful=ch.type in STATEFUL_RESOURCE_TYPES,
        )

    # Add directed edges: dependent -> dependency
    edges: list[GraphEdge] = []
    seen_edges: set[tuple[str, str]] = set()
    for src_base, targets in plan.dependencies.items():
        src_instances = base_to_instances.get(src_base, [])
        for tgt_base in targets:
            tgt_instances = base_to_instances.get(tgt_base, [])
            for src_addr in src_instances:
                for tgt_addr in tgt_instances:
                    if src_addr == tgt_addr:
                        continue
                    if src_addr not in g or tgt_addr not in g:
                        continue
                    pair = (src_addr, tgt_addr)
                    if pair not in seen_edges:
                        seen_edges.add(pair)
                        g.add_edge(src_addr, tgt_addr)
                        edges.append(GraphEdge(source=src_addr, target=tgt_addr))

    # For impact analysis: ancestors in (dependent -> dependency) are the resources that depend on node
    impact: dict[str, list[str]] = {}
    for ch in plan.changes:
        if ch.address not in g:
            continue
        should_compute = ch.kind in {ChangeKind.DELETE, ChangeKind.REPLACE} or (
            ch.kind == ChangeKind.UPDATE and ch.type in SHARED_INFRA_TYPES
        )
        if not should_compute:
            continue
        try:
            dependents = sorted(nx.ancestors(g, ch.address))
        except nx.NetworkXError:
            dependents = []
        if dependents:
            impact[ch.address] = dependents

    # Only include nodes that are actionable OR connected to an actionable node
    actionable_set = {ch.address for ch in plan.changes if ch.is_actionable}
    keep_nodes: set[str] = set(actionable_set)
    for src, tgt in seen_edges:
        if src in actionable_set or tgt in actionable_set:
            keep_nodes.add(src)
            keep_nodes.add(tgt)

    nodes: list[GraphNode] = []
    for node_id in sorted(keep_nodes):
        if node_id not in g:
            continue
        data = g.nodes[node_id]
        nodes.append(
            GraphNode(
                id=node_id,
                label=str(data.get("label", node_id)),
                type=str(data.get("type", "")),
                module_address=str(data.get("module_address", "")),
                action=data.get("action", ChangeKind.NOOP),
                mode=str(data.get("mode", "managed")),
                is_stateful=bool(data.get("is_stateful", False)),
                dependent_count=len(impact.get(node_id, [])),
            )
        )

    filtered_edges = [e for e in edges if e.source in keep_nodes and e.target in keep_nodes]

    return PlanGraph(
        nodes=nodes,
        edges=filtered_edges,
        impact=impact,
        collapsed_hint=len(nodes) > 150,
    )

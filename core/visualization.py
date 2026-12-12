"""Visualization module for Expression Trees and NFA State Diagrams.

Uses NetworkX and Matplotlib (headless Agg backend) to render publication-quality
Expression Tree and NFA diagrams with layered layouts, curved edges, double-circle
accepting states, start arrow, and PNG export.
"""

from __future__ import annotations

import io
import math
from collections import defaultdict, deque

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import Circle, FancyArrowPatch
import networkx as nx

from core.expression_tree import ExprNode
from core.nfa import NFA


def _compute_tree_positions(
    node: ExprNode,
) -> tuple[dict[int, tuple[float, float]], list[tuple[int, int]], dict[int, ExprNode]]:
    """Compute clean hierarchical (x, y) positions for an Expression Tree."""
    positions: dict[int, tuple[float, float]] = {}
    edges: list[tuple[int, int]] = []
    nodes_by_id: dict[int, ExprNode] = {}

    leaf_counter = 0

    def assign(n: ExprNode, depth: int) -> float:
        nonlocal leaf_counter
        nodes_by_id[n.node_id] = n
        children = [c for c in (n.left, n.right) if c is not None]

        if not children:
            x = float(leaf_counter) * 1.6
            leaf_counter += 1
            positions[n.node_id] = (x, -depth * 1.6)
            return x

        child_xs: list[float] = []
        for c in children:
            edges.append((n.node_id, c.node_id))
            child_xs.append(assign(c, depth + 1))

        x = sum(child_xs) / len(child_xs)
        positions[n.node_id] = (x, -depth * 1.6)
        return x

    assign(node, 0)
    return positions, edges, nodes_by_id


def render_expression_tree_png(root: ExprNode) -> bytes:
    """Render the Expression Tree as a crisp PNG image and return bytes."""
    positions, edges, nodes_by_id = _compute_tree_positions(root)

    xs = [p[0] for p in positions.values()]
    ys = [p[1] for p in positions.values()]
    span_x = max(xs) - min(xs) if xs else 1.0
    span_y = max(ys) - min(ys) if ys else 1.0

    fig_w = max(5.5, min(18.0, span_x * 0.9 + 2.5))
    fig_h = max(4.0, min(14.0, span_y * 0.9 + 2.2))

    fig, ax = plt.subplots(figsize=(fig_w, fig_h), dpi=160)
    ax.set_aspect("equal")
    ax.axis("off")

    # Draw edges first
    for parent_id, child_id in edges:
        x1, y1 = positions[parent_id]
        x2, y2 = positions[child_id]
        arrow = FancyArrowPatch(
            (x1, y1),
            (x2, y2),
            arrowstyle="-|>",
            mutation_scale=13,
            linewidth=1.6,
            color="#64748B",
            shrinkA=16,
            shrinkB=16,
            zorder=1,
        )
        ax.add_patch(arrow)

    # Draw nodes
    for nid, (x, y) in positions.items():
        node = nodes_by_id[nid]
        is_leaf = node.is_leaf
        fill_color = "#0D9488" if is_leaf else "#4F46E5"
        edge_color = "#115E59" if is_leaf else "#312E81"
        radius = 0.42 if len(node.label) <= 3 else 0.52

        circle = Circle(
            (x, y),
            radius=radius,
            facecolor=fill_color,
            edgecolor=edge_color,
            linewidth=2.0,
            zorder=3,
        )
        ax.add_patch(circle)

        font_size = 11 if len(node.label) <= 3 else 8.5
        ax.text(
            x,
            y,
            node.label,
            ha="center",
            va="center",
            color="white",
            fontsize=font_size,
            fontweight="bold",
            zorder=4,
        )

    # Legend
    op_patch = mpatches.Patch(color="#4F46E5", label="Operator (Internal)")
    leaf_patch = mpatches.Patch(color="#0D9488", label="Symbol / Range (Leaf)")
    ax.legend(handles=[op_patch, leaf_patch], loc="upper right", frameon=True, fontsize=8.5)

    pad = 1.2
    ax.set_xlim(min(xs) - pad, max(xs) + pad)
    ax.set_ylim(min(ys) - pad, max(ys) + pad)
    ax.set_title("Expression Tree", fontsize=13, fontweight="bold", pad=10, color="#1E293B")

    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", facecolor="white", dpi=160)
    plt.close(fig)
    buf.seek(0)
    return buf.getvalue()


def _compute_nfa_layout(nfa: NFA) -> tuple[dict[str, tuple[float, float]], dict[str, int]]:
    """Compute a readable left-to-right layered layout for the NFA using NetworkX + BFS."""
    graph = nx.DiGraph()
    for s in nfa.states:
        graph.add_node(s)
    for src, sym_map in nfa.transitions.items():
        for sym, dsts in sym_map.items():
            for dst in dsts:
                graph.add_edge(src, dst)

    # BFS layers from start_state
    layers: dict[str, int] = {nfa.start_state: 0}
    parents: dict[str, list[str]] = defaultdict(list)
    queue: deque[str] = deque([nfa.start_state])

    while queue:
        u = queue.popleft()
        for v in graph.successors(u):
            if v not in layers:
                layers[v] = layers[u] + 1
                parents[v].append(u)
                queue.append(v)
            elif layers[v] > layers[u]:
                parents[v].append(u)

    for s in nfa.states:
        layers.setdefault(s, 0)

    by_layer: dict[int, list[str]] = defaultdict(list)
    for s in nfa.states:
        by_layer[layers[s]].append(s)

    # Assign y-coordinates layer by layer using parent barycenter to reduce edge crossings
    y_pos: dict[str, float] = {}
    dx = 2.7
    dy = 2.1

    max_layer = max(by_layer.keys()) if by_layer else 0
    for layer_idx in range(max_layer + 1):
        nodes = by_layer.get(layer_idx, [])
        if layer_idx > 0:
            def barycenter(node: str) -> tuple[float, str]:
                ps = [y_pos[p] for p in parents.get(node, []) if p in y_pos]
                return (sum(ps) / len(ps) if ps else 0.0, node)

            nodes.sort(key=barycenter)

        count = len(nodes)
        for idx, node in enumerate(nodes):
            y_pos[node] = (count - 1) / 2.0 * dy - idx * dy

    positions = {s: (layers[s] * dx, y_pos.get(s, 0.0)) for s in nfa.states}
    return positions, layers


def _quadratic_bezier_midpoint(
    p0: tuple[float, float],
    p1: tuple[float, float],
    rad: float,
) -> tuple[float, float]:
    """Approximate the midpoint of Matplotlib's arc3(rad=...) quadratic Bezier curve."""
    x0, y0 = p0
    x1, y1 = p1
    mx, my = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    dx, dy = x1 - x0, y1 - y0
    # Matplotlib arc3 places control point at midpoint + rad * (dy, -dx)
    cx = mx + rad * dy
    cy = my - rad * dx
    # Midpoint of quadratic Bezier at t=0.5 is 0.25*p0 + 0.5*c + 0.25*p1
    return (0.25 * x0 + 0.5 * cx + 0.25 * x1, 0.25 * y0 + 0.5 * cy + 0.25 * y1)


def render_nfa_png(nfa: NFA) -> bytes:
    """Render the NFA state diagram as a high-resolution PNG and return bytes."""
    positions, layers = _compute_nfa_layout(nfa)

    xs = [p[0] for p in positions.values()]
    ys = [p[1] for p in positions.values()]
    min_x, max_x = (min(xs), max(xs)) if xs else (0.0, 1.0)
    min_y, max_y = (min(ys), max(ys)) if ys else (0.0, 1.0)

    fig_w = max(7.5, min(24.0, (max_x - min_x) * 0.85 + 4.0))
    fig_h = max(4.8, min(16.0, (max_y - min_y) * 0.9 + 4.0))

    fig, ax = plt.subplots(figsize=(fig_w, fig_h), dpi=170)
    ax.set_aspect("equal")
    ax.axis("off")

    node_radius = 0.45

    # Group parallel edges (same src, dst) into a single labeled arrow
    grouped_edges: dict[tuple[str, str], list[str]] = defaultdict(list)
    for src, sym_map in nfa.transitions.items():
        for sym, dsts in sym_map.items():
            for dst in dsts:
                grouped_edges[(src, dst)].append(sym)

    # Draw edges
    for (src, dst), syms in grouped_edges.items():
        label = ", ".join(syms)
        p0 = positions[src]
        p1 = positions[dst]

        if src == dst:
            # Self-loop above the node
            cx, cy = p0
            loop = FancyArrowPatch(
                (cx - 0.22, cy + node_radius * 0.85),
                (cx + 0.22, cy + node_radius * 0.85),
                connectionstyle="arc3,rad=-1.8",
                arrowstyle="-|>",
                mutation_scale=14,
                linewidth=1.5,
                color="#334155",
                zorder=2,
            )
            ax.add_patch(loop)
            ax.text(
                cx,
                cy + node_radius + 0.65,
                label,
                ha="center",
                va="center",
                fontsize=9.5,
                fontweight="bold",
                color="#0F172A",
                bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="#CBD5E1", lw=0.8),
                zorder=5,
            )
            continue

        layer_diff = layers[dst] - layers[src]
        has_reverse = (dst, src) in grouped_edges

        if layer_diff < 0:
            # Back-edge loop: curve cleanly below or above
            rad = 0.42 if p0[1] <= p1[1] else -0.42
        elif layer_diff == 0:
            # Same-layer vertical edge
            rad = 0.25 if has_reverse else 0.15
        elif layer_diff > 1:
            # Skip-layer edge (e.g. optional/star bypass)
            rad = -0.32 if p0[1] >= 0 else 0.32
        elif has_reverse:
            rad = 0.22
        else:
            rad = 0.0

        arrow = FancyArrowPatch(
            p0,
            p1,
            connectionstyle=f"arc3,rad={rad}",
            arrowstyle="-|>",
            mutation_scale=15,
            linewidth=1.5,
            color="#334155",
            shrinkA=20,
            shrinkB=20,
            zorder=2,
        )
        ax.add_patch(arrow)

        lx, ly = _quadratic_bezier_midpoint(p0, p1, rad)
        ax.text(
            lx,
            ly,
            label,
            ha="center",
            va="center",
            fontsize=9.5,
            fontweight="bold",
            color="#0F172A",
            bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="#CBD5E1", lw=0.8),
            zorder=5,
        )

    # Draw incoming "start" arrow to initial state
    sx, sy = positions[nfa.start_state]
    start_arrow = FancyArrowPatch(
        (sx - 1.35, sy),
        (sx - node_radius - 0.04, sy),
        arrowstyle="-|>",
        mutation_scale=17,
        linewidth=2.2,
        color="#DC2626",
        zorder=4,
    )
    ax.add_patch(start_arrow)
    ax.text(
        sx - 1.45,
        sy,
        "start",
        ha="right",
        va="center",
        fontsize=10,
        fontweight="bold",
        color="#DC2626",
        zorder=5,
    )

    # Draw state nodes
    for state in nfa.states:
        x, y = positions[state]
        is_start = state == nfa.start_state
        is_accept = state in nfa.accept_states

        if is_start:
            face = "#EF4444"   # Red
            edge = "#991B1B"
        elif is_accept:
            face = "#22C55E"   # Green
            edge = "#166534"
        else:
            face = "#3B82F6"   # Blue
            edge = "#1D4ED8"

        outer = Circle(
            (x, y),
            radius=node_radius,
            facecolor=face,
            edgecolor=edge,
            linewidth=2.2,
            zorder=3,
        )
        ax.add_patch(outer)

        if is_accept:
            inner = Circle(
                (x, y),
                radius=node_radius * 0.80,
                facecolor="none",
                edgecolor="white",
                linewidth=1.8,
                zorder=4,
            )
            ax.add_patch(inner)

        font_size = 10.5 if len(state) <= 3 else 8.5
        ax.text(
            x,
            y,
            state,
            ha="center",
            va="center",
            color="white",
            fontsize=font_size,
            fontweight="bold",
            zorder=5,
        )

    # Legend
    legend_handles = [
        mpatches.Patch(color="#EF4444", label="Initial State"),
        mpatches.Patch(color="#22C55E", label="Accepting State (Double Circle)"),
        mpatches.Patch(color="#3B82F6", label="Normal State"),
    ]
    ax.legend(handles=legend_handles, loc="upper right", frameon=True, fontsize=8.5)

    pad_x = 1.9
    pad_y = 1.5
    ax.set_xlim(min_x - pad_x - 0.5, max_x + pad_x)
    ax.set_ylim(min_y - pad_y, max_y + pad_y)
    ax.set_title("NFA State Diagram", fontsize=14, fontweight="bold", pad=10, color="#1E293B")

    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", facecolor="white", dpi=170)
    plt.close(fig)
    buf.seek(0)
    return buf.getvalue()

"""Matplotlib-based network topology and packet movement renderer."""

from __future__ import annotations

import matplotlib.patches as mpatches
from matplotlib.figure import Figure
from matplotlib.lines import Line2D

from network.manager import NetworkManager


def compute_packet_coordinates(
    manager: NetworkManager,
    path: list[str],
    hop_index: int,
    sub_progress: float = 0.0,
) -> tuple[float, float] | None:
    """Return (x, y) coordinates for a packet along path at hop_index + sub_progress."""
    if not path:
        return None
    clamped_idx = max(0, min(hop_index, len(path) - 1))
    if clamped_idx == len(path) - 1 or sub_progress <= 0.0:
        return manager.devices[path[clamped_idx]].position

    x1, y1 = manager.devices[path[clamped_idx]].position
    x2, y2 = manager.devices[path[clamped_idx + 1]].position
    t = max(0.0, min(1.0, sub_progress))
    return (x1 + (x2 - x1) * t, y1 + (y2 - y1) * t)


def render_network_diagram(
    manager: NetworkManager,
    source: str | None = None,
    destination: str | None = None,
    highlighted_path: list[str] | None = None,
    packet_coords: tuple[float, float] | None = None,
    route_failed: bool = False,
    title: str | None = None,
) -> Figure:
    """Render the current network graph, link failures, BFS route, and optional packet marker."""
    fig = Figure(figsize=(9.5, 5.6), dpi=130, facecolor="#ffffff")
    ax = fig.add_subplot(111)
    ax.set_facecolor("#f8fafc")

    path_edges: set[tuple[str, str]] = set()
    path_nodes: set[str] = set()
    if highlighted_path and len(highlighted_path) >= 1:
        path_nodes.update(highlighted_path)
        for u, v in zip(highlighted_path, highlighted_path[1:]):
            path_edges.add(manager.canonical_key(u, v))

    # 1. Draw all links (active, backbone, disabled, and highlighted BFS route)
    for link in manager.get_all_links():
        pos_u = manager.devices[link.source].position
        pos_v = manager.devices[link.target].position
        xs = [pos_u[0], pos_v[0]]
        ys = [pos_u[1], pos_v[1]]

        is_route_edge = link.key in path_edges

        if not link.enabled:
            ax.plot(
                xs,
                ys,
                color="#ef4444",
                linestyle="--",
                linewidth=2.2,
                alpha=0.9,
                zorder=2,
            )
            mid_x = (pos_u[0] + pos_v[0]) / 2.0
            mid_y = (pos_u[1] + pos_v[1]) / 2.0
            ax.scatter(
                [mid_x],
                [mid_y],
                marker="X",
                s=110,
                color="#dc2626",
                edgecolors="#ffffff",
                linewidths=0.8,
                zorder=5,
            )
        elif is_route_edge:
            # Glow + solid highlight for BFS route
            ax.plot(xs, ys, color="#bbf7d0", linewidth=9.0, alpha=0.85, zorder=2)
            ax.plot(xs, ys, color="#10b981", linewidth=3.4, zorder=3)
        elif link.link_type == "backbone":
            ax.plot(xs, ys, color="#1e293b", linewidth=4.8, solid_capstyle="round", zorder=1)
        elif link.link_type == "drop":
            ax.plot(xs, ys, color="#64748b", linewidth=2.0, zorder=1)
        else:
            ax.plot(xs, ys, color="#94a3b8", linewidth=1.9, zorder=1)

        # Annotate link latency subtly when not overly dense
        if len(manager.links) <= 20 and link.link_type != "backbone":
            mid_x = (pos_u[0] + pos_v[0]) / 2.0
            mid_y = (pos_u[1] + pos_v[1]) / 2.0
            ax.text(
                mid_x,
                mid_y + 0.04,
                f"{link.latency_ms:.0f}ms" if link.enabled else "DOWN",
                fontsize=7.5,
                color="#b91c1c" if not link.enabled else "#475569",
                ha="center",
                va="bottom",
                bbox=dict(boxstyle="round,pad=0.15", facecolor="#ffffff", edgecolor="none", alpha=0.75),
                zorder=4,
            )

    # Draw directional arrows along the BFS highlighted path
    if highlighted_path and len(highlighted_path) >= 2:
        for u, v in zip(highlighted_path, highlighted_path[1:]):
            x1, y1 = manager.devices[u].position
            x2, y2 = manager.devices[v].position
            ax.annotate(
                "",
                xy=(x1 + 0.72 * (x2 - x1), y1 + 0.72 * (y2 - y1)),
                xytext=(x1 + 0.28 * (x2 - x1), y1 + 0.28 * (y2 - y1)),
                arrowprops=dict(arrowstyle="-|>", color="#047857", lw=2.0, mutation_scale=14),
                zorder=4,
            )

    # 2. Draw devices by type
    for device_id, device in manager.devices.items():
        x, y = device.position
        is_src = device_id == source
        is_dst = device_id == destination
        in_path = device_id in path_nodes

        if device.device_type == "terminator":
            ax.scatter([x], [y], marker="|", s=380, color="#0f172a", linewidths=4.0, zorder=6)
            ax.text(x, y - 0.14, device_id, fontsize=7.5, fontweight="bold", color="#334155", ha="center", va="top")
            continue

        if device.device_type == "tap":
            tap_color = "#10b981" if in_path else "#334155"
            ax.scatter(
                [x],
                [y],
                marker="o",
                s=130,
                color=tap_color,
                edgecolors="#ffffff",
                linewidths=1.5,
                zorder=6,
            )
            label_y = y - 0.12 if y == 0 else y
            ax.text(x, label_y, device_id, fontsize=7.0, color="#475569", ha="center", va="top", zorder=7)
            continue

        if device.device_type == "switch":
            sw_color = "#10b981" if in_path else "#0284c7"
            if not device.enabled:
                sw_color = "#94a3b8"
            ax.scatter(
                [x],
                [y],
                marker="s",
                s=760,
                color=sw_color,
                edgecolors="#0f172a",
                linewidths=1.8,
                zorder=6,
            )
            ax.text(x, y, device_id, fontsize=9.5, fontweight="bold", color="#ffffff", ha="center", va="center", zorder=7)
            continue

        # Standard PC node
        if not device.enabled:
            face_color = "#94a3b8"
            edge_color = "#475569"
        elif is_src:
            face_color = "#059669"
            edge_color = "#064e3b"
        elif is_dst:
            face_color = "#7c3aed"
            edge_color = "#4c1d95"
        elif in_path:
            face_color = "#f59e0b"
            edge_color = "#92400e"
        else:
            face_color = "#2563eb"
            edge_color = "#1e3a8a"

        ax.scatter(
            [x],
            [y],
            marker="o",
            s=720,
            color=face_color,
            edgecolors=edge_color,
            linewidths=2.0,
            zorder=6,
        )
        ax.text(x, y, device_id, fontsize=9.0, fontweight="bold", color="#ffffff", ha="center", va="center", zorder=7)

        # Role / IP subtitle
        role_tags = []
        if is_src:
            role_tags.append("SRC")
        if is_dst:
            role_tags.append("DST")
        subtitle = f"{device.ip_address}" if device.ip_address else ""
        if role_tags:
            subtitle = f"[{'/'.join(role_tags)}] {subtitle}".strip()

        if subtitle:
            offset_y = 0.17 if (manager.topology_type == "Bus" and y > 0) else -0.18
            va_align = "bottom" if offset_y > 0 else "top"
            ax.text(
                x,
                y + offset_y,
                subtitle,
                fontsize=7.5,
                fontweight="semibold" if role_tags else "normal",
                color="#0f172a" if role_tags else "#475569",
                ha="center",
                va=va_align,
                zorder=7,
            )

    # 3. Draw moving packet marker if active
    if packet_coords is not None:
        px, py = packet_coords
        ax.scatter([px], [py], marker="o", s=460, color="#fed7aa", alpha=0.9, zorder=8)
        ax.scatter(
            [px],
            [py],
            marker="D",
            s=220,
            color="#f97316",
            edgecolors="#7c2d12",
            linewidths=1.8,
            zorder=9,
        )
        ax.text(
            px,
            py + 0.13,
            "PKT",
            fontsize=8.0,
            fontweight="bold",
            color="#ffffff",
            ha="center",
            va="bottom",
            bbox=dict(boxstyle="round,pad=0.2", facecolor="#ea580c", edgecolor="#7c2d12", lw=0.8),
            zorder=10,
        )

    # 4. Status banner when route discovery failed
    if route_failed:
        ax.text(
            0.5,
            0.96,
            "TRANSMISSION FAILED: NO ACTIVE ROUTE AVAILABLE",
            transform=ax.transAxes,
            fontsize=10,
            fontweight="bold",
            color="#ffffff",
            ha="center",
            va="top",
            bbox=dict(boxstyle="round,pad=0.35", facecolor="#dc2626", edgecolor="#991b1b"),
            zorder=11,
        )

    # Bounds & framing
    xs_all = [d.position[0] for d in manager.devices.values()]
    ys_all = [d.position[1] for d in manager.devices.values()]
    if xs_all and ys_all:
        pad_x = 0.42
        pad_y = 0.42
        ax.set_xlim(min(xs_all) - pad_x, max(xs_all) + pad_x)
        ax.set_ylim(min(ys_all) - pad_y, max(ys_all) + pad_y)

    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")

    chart_title = title or f"{manager.topology_type} Topology ({len(manager.get_endpoint_ids())} PCs)"
    ax.set_title(chart_title, fontsize=12.5, fontweight="bold", color="#0f172a", pad=10)

    legend_handles = [
        Line2D([0], [0], marker="o", color="w", label="PC", markerfacecolor="#2563eb", markersize=8),
        Line2D([0], [0], marker="o", color="w", label="Source", markerfacecolor="#059669", markersize=8),
        Line2D([0], [0], marker="o", color="w", label="Destination", markerfacecolor="#7c3aed", markersize=8),
        Line2D([0], [0], color="#10b981", lw=3, label="BFS Route"),
        Line2D([0], [0], color="#ef4444", lw=2, linestyle="--", label="Disabled Link"),
    ]
    if manager.topology_type == "Star":
        legend_handles.insert(
            3,
            Line2D([0], [0], marker="s", color="w", label="Switch", markerfacecolor="#0284c7", markersize=8),
        )
    elif manager.topology_type == "Bus":
        legend_handles.insert(
            3,
            Line2D([0], [0], color="#1e293b", lw=4, label="Shared Backbone"),
        )
    if packet_coords is not None:
        legend_handles.append(
            mpatches.Patch(facecolor="#f97316", edgecolor="#7c2d12", label="Packet")
        )

    ax.legend(
        handles=legend_handles,
        loc="lower center",
        bbox_to_anchor=(0.5, -0.06),
        ncol=min(len(legend_handles), 6),
        frameon=True,
        facecolor="#ffffff",
        edgecolor="#cbd5e1",
        fontsize=8.2,
    )

    fig.tight_layout()
    return fig

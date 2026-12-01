"""Matplotlib performance analysis charts generated from actual simulation history."""

from __future__ import annotations

from matplotlib.figure import Figure

from network.models import PacketRecord


def render_performance_charts(history: list[PacketRecord]) -> Figure:
    """Create a two-panel performance figure showing delivery outcomes and per-packet metrics."""
    fig = Figure(figsize=(9.5, 3.6), dpi=120, facecolor="#ffffff")

    ax_left = fig.add_subplot(121)
    ax_right = fig.add_subplot(122)

    if not history:
        for ax, heading in (
            (ax_left, "Delivery Outcomes"),
            (ax_right, "Latency & Hop Count per Packet"),
        ):
            ax.text(
                0.5,
                0.5,
                "Send packets to populate live charts",
                ha="center",
                va="center",
                fontsize=9.5,
                color="#64748b",
            )
            ax.set_title(heading, fontsize=10.5, fontweight="bold", color="#0f172a")
            ax.set_xticks([])
            ax.set_yticks([])
            ax.set_facecolor("#f8fafc")
        fig.tight_layout()
        return fig

    # Left panel: Delivered vs Failed counts
    delivered_count = sum(1 for r in history if r.delivered)
    failed_count = len(history) - delivered_count

    categories = ["Delivered", "Failed"]
    counts = [delivered_count, failed_count]
    colors = ["#10b981", "#ef4444"]

    bars = ax_left.bar(categories, counts, color=colors, width=0.5, edgecolor="#0f172a", linewidth=0.7)
    ax_left.set_title("Packet Delivery Outcomes", fontsize=10.5, fontweight="bold", color="#0f172a")
    ax_left.set_ylabel("Packet Count", fontsize=9, color="#334155")
    ax_left.set_ylim(0, max(counts) + max(1, int(max(counts) * 0.25)))
    ax_left.grid(axis="y", linestyle=":", alpha=0.5)
    ax_left.set_facecolor("#f8fafc")

    for bar, count in zip(bars, counts):
        ax_left.text(
            bar.get_x() + bar.get_width() / 2.0,
            bar.get_height() + 0.08,
            f"{count}",
            ha="center",
            va="bottom",
            fontsize=9.5,
            fontweight="bold",
            color="#0f172a",
        )

    # Right panel: Latency (ms) and Hop Count per packet
    packet_ids = [f"P{r.packet_id}" for r in history]
    latencies = [r.simulated_latency_ms for r in history]
    hops = [r.hop_count for r in history]

    x_positions = list(range(len(packet_ids)))
    line_lat = ax_right.plot(
        x_positions,
        latencies,
        marker="o",
        color="#2563eb",
        linewidth=2.0,
        label="Latency (ms)",
    )
    ax_right.set_title("Latency & Hop Count by Packet", fontsize=10.5, fontweight="bold", color="#0f172a")
    ax_right.set_ylabel("Latency (ms)", fontsize=9, color="#2563eb")
    ax_right.set_xticks(x_positions)
    ax_right.set_xticklabels(packet_ids, fontsize=8, rotation=25 if len(packet_ids) > 8 else 0)
    ax_right.grid(axis="y", linestyle=":", alpha=0.5)
    ax_right.set_facecolor("#f8fafc")

    ax_hops = ax_right.twinx()
    line_hops = ax_hops.plot(
        x_positions,
        hops,
        marker="s",
        linestyle="--",
        color="#f59e0b",
        linewidth=1.8,
        label="Hop Count",
    )
    ax_hops.set_ylabel("Hop Count", fontsize=9, color="#d97706")
    ax_hops.set_ylim(0, max(hops, default=1) + 1.5)

    combined_lines = line_lat + line_hops
    labels = [ln.get_label() for ln in combined_lines]
    ax_right.legend(combined_lines, labels, loc="upper left", fontsize=8, frameon=True)

    fig.tight_layout()
    return fig

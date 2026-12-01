"""Packet transmission simulation and real-time performance statistics engine."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from network.manager import NetworkManager
from network.models import BFSResult, PacketRecord
from network.routing import find_route_bfs


@dataclass
class SimulationMetrics:
    """Aggregate performance statistics derived strictly from simulation history."""

    total_packets: int
    successful_deliveries: int
    failed_deliveries: int
    delivery_ratio_pct: float
    avg_hop_count: float
    avg_latency_ms: float


class PacketSimulator:
    """Executes packet transmissions over a NetworkManager and tracks delivery metrics."""

    def __init__(self) -> None:
        self.history: list[PacketRecord] = []
        self._next_packet_id: int = 1
        self.last_bfs_result: BFSResult | None = None

    def send_packet(
        self,
        manager: NetworkManager,
        source: str,
        destination: str,
        packet_size_bytes: int = 512,
    ) -> tuple[PacketRecord, BFSResult]:
        """Run BFS route discovery and simulate packet transmission between source and destination."""
        bfs_result = find_route_bfs(manager, source, destination)
        self.last_bfs_result = bfs_result

        disabled_snapshot = [lk.display_name for lk in manager.get_disabled_links()]

        if bfs_result.found:
            hop_count = max(0, len(bfs_result.path) - 1)
            total_latency = 0.0
            for u, v in zip(bfs_result.path, bfs_result.path[1:]):
                link = manager.get_link(u, v)
                total_latency += link.latency_ms
            total_latency = round(total_latency, 2)

            record = PacketRecord(
                packet_id=self._next_packet_id,
                timestamp=PacketRecord.create_timestamp(),
                topology=manager.topology_type,
                source=source,
                destination=destination,
                delivered=True,
                path=list(bfs_result.path),
                hop_count=hop_count,
                simulated_latency_ms=total_latency,
                packet_size_bytes=packet_size_bytes,
                disabled_links_snapshot=disabled_snapshot,
                failure_reason="",
            )
        else:
            record = PacketRecord(
                packet_id=self._next_packet_id,
                timestamp=PacketRecord.create_timestamp(),
                topology=manager.topology_type,
                source=source,
                destination=destination,
                delivered=False,
                path=[],
                hop_count=0,
                simulated_latency_ms=0.0,
                packet_size_bytes=packet_size_bytes,
                disabled_links_snapshot=disabled_snapshot,
                failure_reason=bfs_result.reason,
            )

        self._next_packet_id += 1
        self.history.append(record)
        return record, bfs_result

    def get_metrics(self) -> SimulationMetrics:
        """Compute aggregate statistics from actual simulated packet records."""
        total = len(self.history)
        if total == 0:
            return SimulationMetrics(
                total_packets=0,
                successful_deliveries=0,
                failed_deliveries=0,
                delivery_ratio_pct=0.0,
                avg_hop_count=0.0,
                avg_latency_ms=0.0,
            )

        delivered_records = [rec for rec in self.history if rec.delivered]
        success_count = len(delivered_records)
        fail_count = total - success_count
        delivery_ratio = round((success_count / total) * 100.0, 2)

        if success_count > 0:
            avg_hops = round(sum(r.hop_count for r in delivered_records) / success_count, 2)
            avg_latency = round(sum(r.simulated_latency_ms for r in delivered_records) / success_count, 2)
        else:
            avg_hops = 0.0
            avg_latency = 0.0

        return SimulationMetrics(
            total_packets=total,
            successful_deliveries=success_count,
            failed_deliveries=fail_count,
            delivery_ratio_pct=delivery_ratio,
            avg_hop_count=avg_hops,
            avg_latency_ms=avg_latency,
        )

    def to_dataframe(self) -> pd.DataFrame:
        """Convert simulation history to a Pandas DataFrame for display and analysis."""
        columns = [
            "Packet #",
            "Time",
            "Topology",
            "Source",
            "Destination",
            "Status",
            "Route",
            "Hop Count",
            "Latency (ms)",
            "Size (B)",
            "Disabled Links",
            "Details",
        ]
        if not self.history:
            return pd.DataFrame(columns=columns)

        rows = []
        for rec in self.history:
            rows.append(
                {
                    "Packet #": rec.packet_id,
                    "Time": rec.timestamp,
                    "Topology": rec.topology,
                    "Source": rec.source,
                    "Destination": rec.destination,
                    "Status": "Delivered" if rec.delivered else "Failed",
                    "Route": " → ".join(rec.path) if rec.path else "No Route",
                    "Hop Count": rec.hop_count,
                    "Latency (ms)": rec.simulated_latency_ms,
                    "Size (B)": rec.packet_size_bytes,
                    "Disabled Links": ", ".join(rec.disabled_links_snapshot) if rec.disabled_links_snapshot else "None",
                    "Details": "Success" if rec.delivered else rec.failure_reason,
                }
            )
        return pd.DataFrame(rows, columns=columns)

    def clear_history(self) -> None:
        """Reset simulation history and packet counter."""
        self.history.clear()
        self._next_packet_id = 1
        self.last_bfs_result = None

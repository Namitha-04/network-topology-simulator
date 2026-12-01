"""Core data models for the Visual Network Topology and Packet Routing Simulator."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal

DeviceType = Literal["pc", "switch", "tap", "terminator"]
TopologyType = Literal["Star", "Ring", "Bus", "Mesh"]
LinkType = Literal["access", "ring", "backbone", "drop", "mesh"]


@dataclass
class Device:
    """Represents a virtual network device or passive bus component."""

    device_id: str
    label: str
    device_type: DeviceType
    ip_address: str | None = None
    enabled: bool = True
    position: tuple[float, float] = (0.0, 0.0)

    @property
    def is_endpoint(self) -> bool:
        """Return True if this device can act as packet source or destination."""
        return self.device_type == "pc"


@dataclass
class Link:
    """Represents a bidirectional communication link between two devices."""

    source: str
    target: str
    link_type: LinkType = "mesh"
    latency_ms: float = 5.0
    bandwidth_mbps: int = 100
    enabled: bool = True

    @property
    def key(self) -> tuple[str, str]:
        """Return canonical undirected edge key."""
        return (self.source, self.target) if self.source <= self.target else (self.target, self.source)

    @property
    def display_name(self) -> str:
        """Return human-readable link identifier."""
        return f"{self.source} ↔ {self.target}"


@dataclass
class BFSResult:
    """Captures the complete outcome and traversal trace of a BFS route search."""

    source: str
    destination: str
    found: bool
    path: list[str] = field(default_factory=list)
    visited_order: list[str] = field(default_factory=list)
    parent_map: dict[str, str | None] = field(default_factory=dict)
    levels: dict[str, int] = field(default_factory=dict)
    reason: str = ""


@dataclass
class PacketRecord:
    """Immutable log record of a single simulated packet transmission."""

    packet_id: int
    timestamp: str
    topology: str
    source: str
    destination: str
    delivered: bool
    path: list[str]
    hop_count: int
    simulated_latency_ms: float
    packet_size_bytes: int
    disabled_links_snapshot: list[str]
    failure_reason: str = ""

    @classmethod
    def create_timestamp(cls) -> str:
        """Return formatted local timestamp string."""
        return datetime.now().strftime("%H:%M:%S")

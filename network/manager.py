"""Device and link state manager backed by a NetworkX graph."""

from __future__ import annotations

import networkx as nx

from network.models import Device, Link, TopologyType
from network.topology import build_topology


class NetworkManager:
    """Manages virtual network devices, links, failure toggles, and the NetworkX graph."""

    def __init__(
        self,
        topology_type: TopologyType = "Mesh",
        num_pcs: int = 6,
        default_latency_ms: float = 5.0,
    ) -> None:
        self.topology_type: TopologyType = topology_type
        self.num_pcs: int = num_pcs
        self.default_latency_ms: float = default_latency_ms
        self.graph: nx.Graph = nx.Graph()
        self.devices: dict[str, Device] = {}
        self.links: dict[tuple[str, str], Link] = {}
        self.load_topology(topology_type, num_pcs, default_latency_ms)

    def load_topology(
        self,
        topology_type: TopologyType,
        num_pcs: int = 6,
        default_latency_ms: float = 5.0,
    ) -> None:
        """Rebuild the managed NetworkX graph for the given topology."""
        self.topology_type = topology_type
        self.num_pcs = num_pcs
        self.default_latency_ms = default_latency_ms

        devices, links = build_topology(
            topology_type=topology_type,
            num_pcs=num_pcs,
            link_latency_ms=default_latency_ms,
        )

        self.graph = nx.Graph()
        self.devices = {}
        self.links = {}

        for device in devices:
            self.devices[device.device_id] = device
            self.graph.add_node(
                device.device_id,
                label=device.label,
                device_type=device.device_type,
                ip_address=device.ip_address,
                enabled=device.enabled,
                position=device.position,
            )

        for link in links:
            key = link.key
            self.links[key] = link
            self.graph.add_edge(
                link.source,
                link.target,
                link_type=link.link_type,
                latency_ms=link.latency_ms,
                bandwidth_mbps=link.bandwidth_mbps,
                enabled=link.enabled,
            )

    @staticmethod
    def canonical_key(u: str, v: str) -> tuple[str, str]:
        """Return canonical sorted undirected link key."""
        return (u, v) if u <= v else (v, u)

    def get_link(self, u: str, v: str) -> Link:
        """Return the Link object connecting u and v."""
        key = self.canonical_key(u, v)
        if key not in self.links:
            raise KeyError(f"No link exists between {u} and {v}.")
        return self.links[key]

    def set_link_enabled(self, u: str, v: str, enabled: bool) -> None:
        """Enable or disable a communication link and sync the NetworkX edge attribute."""
        link = self.get_link(u, v)
        link.enabled = enabled
        self.graph[link.source][link.target]["enabled"] = enabled

    def set_link_latency(self, u: str, v: str, latency_ms: float) -> None:
        """Update simulated propagation delay for a link."""
        if latency_ms < 0:
            raise ValueError("Link latency must be non-negative.")
        link = self.get_link(u, v)
        link.latency_ms = float(latency_ms)
        self.graph[link.source][link.target]["latency_ms"] = float(latency_ms)

    def set_device_enabled(self, device_id: str, enabled: bool) -> None:
        """Enable or disable a network device."""
        if device_id not in self.devices:
            raise KeyError(f"Unknown device: {device_id}")
        self.devices[device_id].enabled = enabled
        self.graph.nodes[device_id]["enabled"] = enabled

    def reset_all_links(self) -> None:
        """Re-enable every device and communication link in the current topology."""
        for device_id, device in self.devices.items():
            device.enabled = True
            self.graph.nodes[device_id]["enabled"] = True
        for link in self.links.values():
            link.enabled = True
            self.graph[link.source][link.target]["enabled"] = True

    def get_endpoint_ids(self) -> list[str]:
        """Return sorted list of PC device IDs available as source/destination."""
        pcs = [d.device_id for d in self.devices.values() if d.is_endpoint]
        return sorted(pcs, key=lambda name: (len(name), name))

    def get_all_links(self) -> list[Link]:
        """Return links sorted deterministically for UI and inspection."""
        return sorted(self.links.values(), key=lambda lk: lk.key)

    def get_disabled_links(self) -> list[Link]:
        """Return currently disabled links."""
        return [lk for lk in self.get_all_links() if not lk.enabled]

    def get_active_graph(self) -> nx.Graph:
        """Return a NetworkX subgraph containing only enabled devices and enabled links."""
        active = nx.Graph()
        for node_id, device in self.devices.items():
            if device.enabled:
                active.add_node(node_id, **self.graph.nodes[node_id])
        for link in self.links.values():
            if (
                link.enabled
                and link.source in active
                and link.target in active
            ):
                active.add_edge(link.source, link.target, **self.graph[link.source][link.target])
        return active

    def get_active_neighbors(self, node_id: str) -> list[str]:
        """Return sorted active neighbor IDs reachable over enabled links from node_id."""
        if node_id not in self.devices or not self.devices[node_id].enabled:
            return []
        neighbors: list[str] = []
        for nbr in self.graph.neighbors(node_id):
            if self.devices[nbr].enabled and self.graph[node_id][nbr].get("enabled", True):
                neighbors.append(nbr)
        return sorted(neighbors, key=lambda name: (len(name), name))

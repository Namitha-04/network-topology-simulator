"""Network topology generators for Star, Ring, Bus (shared backbone), and Mesh."""

from __future__ import annotations

import math

from network.models import Device, Link, TopologyType


def _pc_id(index: int) -> str:
    return f"PC{index}"


def _pc_ip(index: int) -> str:
    return f"192.168.1.{index}"


def generate_star_topology(num_pcs: int = 6, link_latency_ms: float = 5.0) -> tuple[list[Device], list[Link]]:
    """Generate a Star topology with a central switch SW1 connected to all PCs."""
    if num_pcs < 2:
        raise ValueError("Star topology requires at least 2 PCs.")

    devices: list[Device] = [
        Device(
            device_id="SW1",
            label="Switch SW1",
            device_type="switch",
            ip_address=None,
            position=(0.0, 0.0),
        )
    ]
    links: list[Link] = []

    radius = 1.0
    for idx in range(1, num_pcs + 1):
        angle = (2 * math.pi * (idx - 1) / num_pcs) + (math.pi / 2)
        x = round(radius * math.cos(angle), 4)
        y = round(radius * math.sin(angle), 4)
        pc_id = _pc_id(idx)
        devices.append(
            Device(
                device_id=pc_id,
                label=pc_id,
                device_type="pc",
                ip_address=_pc_ip(idx),
                position=(x, y),
            )
        )
        links.append(
            Link(
                source=pc_id,
                target="SW1",
                link_type="access",
                latency_ms=link_latency_ms,
                bandwidth_mbps=1000,
            )
        )

    return devices, links


def generate_ring_topology(num_pcs: int = 6, link_latency_ms: float = 8.0) -> tuple[list[Device], list[Link]]:
    """Generate a Ring topology where each PC connects to two neighbours in a closed loop."""
    if num_pcs < 3:
        raise ValueError("Ring topology requires at least 3 PCs.")

    devices: list[Device] = []
    links: list[Link] = []

    radius = 1.0
    for idx in range(1, num_pcs + 1):
        angle = (2 * math.pi * (idx - 1) / num_pcs) + (math.pi / 2)
        x = round(radius * math.cos(angle), 4)
        y = round(radius * math.sin(angle), 4)
        pc_id = _pc_id(idx)
        devices.append(
            Device(
                device_id=pc_id,
                label=pc_id,
                device_type="pc",
                ip_address=_pc_ip(idx),
                position=(x, y),
            )
        )

    for idx in range(1, num_pcs + 1):
        nxt = (idx % num_pcs) + 1
        links.append(
            Link(
                source=_pc_id(idx),
                target=_pc_id(nxt),
                link_type="ring",
                latency_ms=link_latency_ms,
                bandwidth_mbps=100,
            )
        )

    return devices, links


def generate_bus_topology(
    num_pcs: int = 6,
    backbone_latency_ms: float = 2.0,
    drop_latency_ms: float = 3.0,
) -> tuple[list[Device], list[Link]]:
    """Generate a true shared-backbone Bus topology with terminators, taps, and drop cables.

    Structure:
        TERM-L --- TAP-1 --- TAP-2 --- ... --- TAP-n --- TERM-R   (shared backbone)
                     |         |                 |
                    PC1       PC2               PCn               (drop cables)
    """
    if num_pcs < 2:
        raise ValueError("Bus topology requires at least 2 PCs.")

    devices: list[Device] = []
    links: list[Link] = []

    span = 1.8
    start_x = -span / 2
    step = span / max(num_pcs - 1, 1)

    devices.append(
        Device(
            device_id="TERM-L",
            label="Terminator L",
            device_type="terminator",
            position=(round(start_x - 0.35, 4), 0.0),
        )
    )

    tap_ids: list[str] = []
    for idx in range(1, num_pcs + 1):
        x = round(start_x + (idx - 1) * step, 4)
        tap_id = f"TAP-{idx}"
        tap_ids.append(tap_id)
        devices.append(
            Device(
                device_id=tap_id,
                label=f"Tap {idx}",
                device_type="tap",
                position=(x, 0.0),
            )
        )

        pc_id = _pc_id(idx)
        y_offset = 0.65 if idx % 2 == 1 else -0.65
        devices.append(
            Device(
                device_id=pc_id,
                label=pc_id,
                device_type="pc",
                ip_address=_pc_ip(idx),
                position=(x, y_offset),
            )
        )
        links.append(
            Link(
                source=pc_id,
                target=tap_id,
                link_type="drop",
                latency_ms=drop_latency_ms,
                bandwidth_mbps=100,
            )
        )

    devices.append(
        Device(
            device_id="TERM-R",
            label="Terminator R",
            device_type="terminator",
            position=(round(start_x + (num_pcs - 1) * step + 0.35, 4), 0.0),
        )
    )

    backbone_chain = ["TERM-L", *tap_ids, "TERM-R"]
    for left, right in zip(backbone_chain, backbone_chain[1:]):
        links.append(
            Link(
                source=left,
                target=right,
                link_type="backbone",
                latency_ms=backbone_latency_ms,
                bandwidth_mbps=1000,
            )
        )

    return devices, links


def generate_mesh_topology(num_pcs: int = 6, link_latency_ms: float = 5.0) -> tuple[list[Device], list[Link]]:
    """Generate a full Mesh topology interconnecting every pair of PCs."""
    if num_pcs < 3:
        raise ValueError("Mesh topology requires at least 3 PCs.")

    devices: list[Device] = []
    links: list[Link] = []

    radius = 1.0
    for idx in range(1, num_pcs + 1):
        angle = (2 * math.pi * (idx - 1) / num_pcs) + (math.pi / 2)
        x = round(radius * math.cos(angle), 4)
        y = round(radius * math.sin(angle), 4)
        pc_id = _pc_id(idx)
        devices.append(
            Device(
                device_id=pc_id,
                label=pc_id,
                device_type="pc",
                ip_address=_pc_ip(idx),
                position=(x, y),
            )
        )

    for i in range(1, num_pcs + 1):
        for j in range(i + 1, num_pcs + 1):
            links.append(
                Link(
                    source=_pc_id(i),
                    target=_pc_id(j),
                    link_type="mesh",
                    latency_ms=link_latency_ms,
                    bandwidth_mbps=1000,
                )
            )

    return devices, links


def build_topology(
    topology_type: TopologyType,
    num_pcs: int = 6,
    link_latency_ms: float = 5.0,
) -> tuple[list[Device], list[Link]]:
    """Factory function returning devices and links for the requested topology."""
    if topology_type == "Star":
        return generate_star_topology(num_pcs=num_pcs, link_latency_ms=link_latency_ms)
    if topology_type == "Ring":
        return generate_ring_topology(num_pcs=num_pcs, link_latency_ms=link_latency_ms)
    if topology_type == "Bus":
        return generate_bus_topology(
            num_pcs=num_pcs,
            backbone_latency_ms=max(1.0, round(link_latency_ms * 0.4, 2)),
            drop_latency_ms=max(1.0, round(link_latency_ms * 0.6, 2)),
        )
    if topology_type == "Mesh":
        return generate_mesh_topology(num_pcs=num_pcs, link_latency_ms=link_latency_ms)
    raise ValueError(f"Unsupported topology type: {topology_type}")

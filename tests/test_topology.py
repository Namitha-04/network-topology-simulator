"""Tests for Star, Ring, shared-backbone Bus, and Mesh topology generators."""

import pytest

from network.manager import NetworkManager
from network.topology import build_topology


def test_star_topology_structure():
    mgr = NetworkManager("Star", num_pcs=5)
    assert "SW1" in mgr.devices
    assert mgr.devices["SW1"].device_type == "switch"
    assert mgr.get_endpoint_ids() == ["PC1", "PC2", "PC3", "PC4", "PC5"]
    assert len(mgr.links) == 5
    for pc in mgr.get_endpoint_ids():
        assert mgr.graph.degree(pc) == 1
        assert list(mgr.graph.neighbors(pc)) == ["SW1"]
    assert mgr.graph.degree("SW1") == 5


def test_ring_topology_structure():
    mgr = NetworkManager("Ring", num_pcs=6)
    assert mgr.get_endpoint_ids() == ["PC1", "PC2", "PC3", "PC4", "PC5", "PC6"]
    assert len(mgr.links) == 6
    for pc in mgr.get_endpoint_ids():
        assert mgr.graph.degree(pc) == 2
    assert mgr.graph.has_edge("PC6", "PC1")


def test_bus_topology_represents_true_shared_backbone():
    mgr = NetworkManager("Bus", num_pcs=5)
    pcs = mgr.get_endpoint_ids()
    assert pcs == ["PC1", "PC2", "PC3", "PC4", "PC5"]

    # Explicit shared backbone terminators and taps exist
    assert "TERM-L" in mgr.devices and mgr.devices["TERM-L"].device_type == "terminator"
    assert "TERM-R" in mgr.devices and mgr.devices["TERM-R"].device_type == "terminator"
    for i in range(1, 6):
        tap = f"TAP-{i}"
        assert tap in mgr.devices
        assert mgr.devices[tap].device_type == "tap"
        assert mgr.devices[tap].position[1] == 0.0

    # PCs are NOT directly chained to each other; each PC taps into the shared backbone
    for i in range(1, 6):
        pc = f"PC{i}"
        neighbors = list(mgr.graph.neighbors(pc))
        assert neighbors == [f"TAP-{i}"]
        assert mgr.devices[pc].position[1] != 0.0
        assert mgr.get_link(pc, f"TAP-{i}").link_type == "drop"

    # Backbone forms a continuous horizontal bus chain
    backbone_nodes = ["TERM-L", "TAP-1", "TAP-2", "TAP-3", "TAP-4", "TAP-5", "TERM-R"]
    for u, v in zip(backbone_nodes, backbone_nodes[1:]):
        assert mgr.get_link(u, v).link_type == "backbone"


def test_mesh_topology_structure():
    mgr = NetworkManager("Mesh", num_pcs=6)
    assert len(mgr.get_endpoint_ids()) == 6
    # Full mesh for 6 PCs has 6*5/2 = 15 links
    assert len(mgr.links) == 15
    for pc in mgr.get_endpoint_ids():
        assert mgr.graph.degree(pc) == 5


@pytest.mark.parametrize(
    "topology,bad_n",
    [("Star", 1), ("Bus", 1), ("Ring", 2), ("Mesh", 2)],
)
def test_invalid_pc_counts_raise(topology, bad_n):
    with pytest.raises(ValueError):
        build_topology(topology, num_pcs=bad_n)

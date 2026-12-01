"""Tests for packet transmission simulation, metrics accuracy, and Section 17 demo scenario."""

from network.manager import NetworkManager
from network.simulator import PacketSimulator


def test_section_17_mesh_demonstration_scenario():
    """Verify the full 40-mark CCN demonstration flow end-to-end."""
    mgr = NetworkManager("Mesh", num_pcs=6, default_latency_ms=5.0)
    sim = PacketSimulator()

    # Step 1: Direct route PC1 -> PC5
    rec1, bfs1 = sim.send_packet(mgr, "PC1", "PC5")
    assert rec1.delivered is True
    assert rec1.path == ["PC1", "PC5"]
    assert rec1.hop_count == 1
    assert rec1.simulated_latency_ms == 5.0
    assert bfs1.found is True

    # Step 2: Disable direct link PC1 <-> PC5; BFS finds alternative 2-hop route
    mgr.set_link_enabled("PC1", "PC5", False)
    rec2, _ = sim.send_packet(mgr, "PC1", "PC5")
    assert rec2.delivered is True
    assert rec2.hop_count == 2
    assert len(rec2.path) == 3
    assert rec2.path[0] == "PC1" and rec2.path[-1] == "PC5"
    assert rec2.simulated_latency_ms == 10.0

    # Step 3: Disable all remaining links incident to PC5
    for peer in ["PC2", "PC3", "PC4", "PC6"]:
        mgr.set_link_enabled(peer, "PC5", False)

    rec3, bfs3 = sim.send_packet(mgr, "PC1", "PC5")
    assert rec3.delivered is False
    assert rec3.path == []
    assert rec3.hop_count == 0
    assert rec3.simulated_latency_ms == 0.0
    assert bfs3.found is False

    # Step 4: Verify aggregate metrics reflect actual simulation results
    metrics = sim.get_metrics()
    assert metrics.total_packets == 3
    assert metrics.successful_deliveries == 2
    assert metrics.failed_deliveries == 1
    assert metrics.delivery_ratio_pct == 66.67
    assert metrics.avg_hop_count == 1.5
    assert metrics.avg_latency_ms == 7.5


def test_custom_link_latency_updates_simulated_latency():
    mgr = NetworkManager("Star", num_pcs=3, default_latency_ms=5.0)
    mgr.set_link_latency("PC1", "SW1", 12.5)
    mgr.set_link_latency("PC3", "SW1", 7.5)
    sim = PacketSimulator()

    rec, _ = sim.send_packet(mgr, "PC1", "PC3")
    assert rec.delivered is True
    assert rec.hop_count == 2
    assert rec.simulated_latency_ms == 20.0


def test_dataframe_and_clear_history():
    mgr = NetworkManager("Ring", num_pcs=4)
    sim = PacketSimulator()
    assert sim.to_dataframe().empty

    sim.send_packet(mgr, "PC1", "PC2")
    df = sim.to_dataframe()
    assert len(df) == 1
    assert df.iloc[0]["Status"] == "Delivered"
    assert df.iloc[0]["Route"] == "PC1 → PC2"

    sim.clear_history()
    assert sim.get_metrics().total_packets == 0
    assert sim.to_dataframe().empty

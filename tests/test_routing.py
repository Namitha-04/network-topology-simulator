"""Tests for genuine BFS routing and link-failure reactivity."""

from network.manager import NetworkManager
from network.routing import find_route_bfs


def test_star_routing_and_isolation():
    mgr = NetworkManager("Star", num_pcs=4)
    res = find_route_bfs(mgr, "PC1", "PC3")
    assert res.found is True
    assert res.path == ["PC1", "SW1", "PC3"]

    # Disabling PC1 drop link isolates only PC1
    mgr.set_link_enabled("PC1", "SW1", False)
    res_fail = find_route_bfs(mgr, "PC1", "PC3")
    assert res_fail.found is False
    assert res_fail.path == []

    # PC2 -> PC4 still routes through SW1
    res_ok = find_route_bfs(mgr, "PC2", "PC4")
    assert res_ok.found is True
    assert res_ok.path == ["PC2", "SW1", "PC4"]


def test_ring_routing_shortest_arc_and_reroute():
    mgr = NetworkManager("Ring", num_pcs=6)
    res = find_route_bfs(mgr, "PC1", "PC2")
    assert res.found is True
    assert res.path == ["PC1", "PC2"]

    # Disable direct link PC1-PC2; BFS must find the 5-hop reverse loop
    mgr.set_link_enabled("PC1", "PC2", False)
    rerouted = find_route_bfs(mgr, "PC1", "PC2")
    assert rerouted.found is True
    assert rerouted.path == ["PC1", "PC6", "PC5", "PC4", "PC3", "PC2"]

    # Disable a second link PC1-PC6 to disconnect PC1 completely
    mgr.set_link_enabled("PC1", "PC6", False)
    disconnected = find_route_bfs(mgr, "PC1", "PC2")
    assert disconnected.found is False


def test_bus_routing_drop_vs_backbone_failure():
    mgr = NetworkManager("Bus", num_pcs=5)
    res = find_route_bfs(mgr, "PC1", "PC4")
    assert res.found is True
    assert res.path == ["PC1", "TAP-1", "TAP-2", "TAP-3", "TAP-4", "PC4"]

    # Cut PC2 drop cable: PC1 -> PC4 must still work via TAP-2 on the shared backbone
    mgr.set_link_enabled("PC2", "TAP-2", False)
    assert find_route_bfs(mgr, "PC1", "PC4").found is True
    assert find_route_bfs(mgr, "PC1", "PC2").found is False

    # Cut shared backbone segment TAP-2 <-> TAP-3: partitions left side from right side
    mgr.set_link_enabled("TAP-2", "TAP-3", False)
    assert find_route_bfs(mgr, "PC1", "PC4").found is False
    assert find_route_bfs(mgr, "PC3", "PC5").found is True


def test_bfs_same_source_and_destination_and_invalid_nodes():
    mgr = NetworkManager("Mesh", num_pcs=4)
    same = find_route_bfs(mgr, "PC1", "PC1")
    assert same.found is True
    assert same.path == ["PC1"]

    bad_src = find_route_bfs(mgr, "PC99", "PC1")
    assert bad_src.found is False

    bad_dst = find_route_bfs(mgr, "PC1", "PC99")
    assert bad_dst.found is False


def test_bfs_records_levels_and_parents():
    mgr = NetworkManager("Ring", num_pcs=4)
    res = find_route_bfs(mgr, "PC1", "PC3")
    assert res.found is True
    assert len(res.path) == 3  # 2 hops around a 4-node ring
    assert res.levels["PC1"] == 0
    assert res.levels["PC3"] == 2
    assert res.parent_map["PC1"] is None

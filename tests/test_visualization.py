"""Tests for Matplotlib diagram/chart rendering and Streamlit app smoke test."""

import matplotlib

matplotlib.use("Agg")

from network.manager import NetworkManager
from network.simulator import PacketSimulator
from visualization.charts import render_performance_charts
from visualization.diagram import compute_packet_coordinates, render_network_diagram


def test_render_diagrams_for_all_topologies():
    for topo in ("Star", "Ring", "Bus", "Mesh"):
        mgr = NetworkManager(topo, num_pcs=5)
        sim = PacketSimulator()
        rec, _ = sim.send_packet(mgr, "PC1", "PC4")
        coords = compute_packet_coordinates(mgr, rec.path, 1, 0.5)
        fig = render_network_diagram(
            mgr,
            source="PC1",
            destination="PC4",
            highlighted_path=rec.path,
            packet_coords=coords,
            route_failed=False,
        )
        assert len(fig.axes) == 1


def test_render_diagram_with_disabled_link_and_failure():
    mgr = NetworkManager("Star", num_pcs=3)
    mgr.set_link_enabled("PC1", "SW1", False)
    fig = render_network_diagram(
        mgr,
        source="PC1",
        destination="PC3",
        highlighted_path=None,
        packet_coords=None,
        route_failed=True,
    )
    assert len(fig.axes) == 1


def test_render_performance_charts_empty_and_populated():
    fig_empty = render_performance_charts([])
    assert len(fig_empty.axes) == 2

    mgr = NetworkManager("Mesh", num_pcs=4)
    sim = PacketSimulator()
    sim.send_packet(mgr, "PC1", "PC4")
    mgr.set_link_enabled("PC1", "PC4", False)
    mgr.set_link_enabled("PC2", "PC4", False)
    mgr.set_link_enabled("PC3", "PC4", False)
    sim.send_packet(mgr, "PC1", "PC4")

    fig_pop = render_performance_charts(sim.history)
    assert len(fig_pop.axes) >= 2


def test_streamlit_app_smoke():
    from pathlib import Path
    from streamlit.testing.v1 import AppTest

    app_path = Path(__file__).resolve().parent.parent / "app.py"
    at = AppTest.from_file(app_path, default_timeout=15)
    at.run()
    assert not at.exception

    # Click "Send Packet" primary button and verify no exceptions and real metrics update
    send_buttons = [btn for btn in at.button if btn.label == "Send Packet"]
    assert len(send_buttons) == 1
    send_buttons[0].click().run()
    assert not at.exception
    assert at.metric[0].value == "1"
    assert at.metric[1].value == "1"

    # Disable direct link PC1 ↔ PC5 via sidebar multiselect and send another packet
    at.multiselect[0].select("PC1 ↔ PC5").run()
    assert not at.exception
    send_buttons = [btn for btn in at.button if btn.label == "Send Packet"]
    send_buttons[0].click().run()
    assert not at.exception
    assert at.metric[0].value == "2"
    assert at.metric[1].value == "2"
    assert at.metric[4].value == "1.50"

    # Disable remaining links to PC5 so transmission fails
    for link_name in ("PC2 ↔ PC5", "PC3 ↔ PC5", "PC4 ↔ PC5", "PC5 ↔ PC6"):
        at.multiselect[0].select(link_name)
    at.multiselect[0].run()
    send_buttons = [btn for btn in at.button if btn.label == "Send Packet"]
    send_buttons[0].click().run()
    assert not at.exception
    assert at.metric[0].value == "3"
    assert at.metric[1].value == "2"
    assert at.metric[2].value == "1"
    assert at.metric[3].value == "66.7%"

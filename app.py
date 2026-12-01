"""Visual Network Topology and Packet Routing Simulator - Streamlit Application."""

from __future__ import annotations

import time

import pandas as pd
import streamlit as st

from network import NetworkManager, PacketSimulator, TopologyType
from visualization import (
    compute_packet_coordinates,
    render_network_diagram,
    render_performance_charts,
)

st.set_page_config(
    page_title="Visual Network Topology & Packet Routing Simulator",
    page_icon="🌐",
    layout="wide",
)


def _init_session_state() -> None:
    """Initialize persistent NetworkManager and PacketSimulator in Streamlit session_state."""
    if "topology_type" not in st.session_state:
        st.session_state.topology_type = "Mesh"
    if "num_pcs" not in st.session_state:
        st.session_state.num_pcs = 6
    if "default_latency_ms" not in st.session_state:
        st.session_state.default_latency_ms = 5.0
    if "manager" not in st.session_state:
        st.session_state.manager = NetworkManager(
            topology_type=st.session_state.topology_type,
            num_pcs=st.session_state.num_pcs,
            default_latency_ms=st.session_state.default_latency_ms,
        )
    if "simulator" not in st.session_state:
        st.session_state.simulator = PacketSimulator()
    if "last_record" not in st.session_state:
        st.session_state.last_record = None
    if "last_bfs" not in st.session_state:
        st.session_state.last_bfs = None
    if "disabled_links_widget" not in st.session_state:
        st.session_state.disabled_links_widget = []


def _rebuild_network(topology_type: TopologyType, num_pcs: int, default_latency_ms: float) -> None:
    """Rebuild the topology graph and reset transient route state."""
    st.session_state.topology_type = topology_type
    st.session_state.num_pcs = num_pcs
    st.session_state.default_latency_ms = default_latency_ms
    st.session_state.manager.load_topology(
        topology_type=topology_type,
        num_pcs=num_pcs,
        default_latency_ms=default_latency_ms,
    )
    st.session_state.last_record = None
    st.session_state.last_bfs = None
    st.session_state.disabled_links_widget = []


def main() -> None:
    _init_session_state()
    manager: NetworkManager = st.session_state.manager
    simulator: PacketSimulator = st.session_state.simulator

    st.title("Visual Network Topology & Packet Routing Simulator")
    st.caption(
        "Interactive CCN simulation demonstrating Star, Ring, shared-backbone Bus, and Mesh topologies, "
        "BFS minimum-hop path discovery, link failure rerouting, and live transmission statistics."
    )

    # --- Sidebar Controls ---
    with st.sidebar:
        st.header("1. Topology Configuration")
        topo_options: list[TopologyType] = ["Mesh", "Star", "Ring", "Bus"]
        selected_topo: TopologyType = st.selectbox(
            "Network Topology",
            options=topo_options,
            index=topo_options.index(st.session_state.topology_type),
        )

        min_pcs = 3 if selected_topo in ("Ring", "Mesh") else 2
        current_pcs = max(min_pcs, st.session_state.num_pcs)
        selected_pcs = st.slider("Number of PCs", min_value=min_pcs, max_value=10, value=current_pcs)
        selected_latency = st.slider(
            "Default Link Latency (ms)",
            min_value=1.0,
            max_value=50.0,
            value=float(st.session_state.default_latency_ms),
            step=1.0,
        )

        if (
            selected_topo != manager.topology_type
            or selected_pcs != manager.num_pcs
            or selected_latency != manager.default_latency_ms
        ):
            _rebuild_network(selected_topo, selected_pcs, selected_latency)
            st.rerun()

        if st.button("Reset Topology & Enable All Links", use_container_width=True):
            manager.reset_all_links()
            st.session_state.disabled_links_widget = []
            st.session_state.last_record = None
            st.session_state.last_bfs = None
            st.rerun()

        st.divider()
        st.header("2. Packet Transmission")
        endpoints = manager.get_endpoint_ids()
        default_src_idx = 0
        default_dst_idx = endpoints.index("PC5") if "PC5" in endpoints else min(1, len(endpoints) - 1)

        source_pc = st.selectbox("Source Device", options=endpoints, index=default_src_idx)
        destination_pc = st.selectbox("Destination Device", options=endpoints, index=default_dst_idx)
        packet_size = st.select_slider("Packet Size (bytes)", options=[64, 128, 256, 512, 1024, 1500], value=512)

        animate_packet = st.checkbox("Animate packet movement", value=True)
        step_delay = st.slider(
            "Animation step delay (sec)",
            min_value=0.10,
            max_value=0.80,
            value=0.25,
            step=0.05,
            disabled=not animate_packet,
        )

        send_clicked = st.button("Send Packet", type="primary", use_container_width=True)

        st.divider()
        st.header("3. Link Failure Simulation")
        all_links = manager.get_all_links()
        link_labels = {lk.display_name: lk for lk in all_links}
        disabled_selected = st.multiselect(
            "Disable Communication Links",
            options=list(link_labels.keys()),
            key="disabled_links_widget",
            help="Select one or more links to simulate cable cuts or port failures.",
        )

        # Sync multiselect choices into NetworkManager
        disabled_set = set(disabled_selected)
        for label, link in link_labels.items():
            should_enable = label not in disabled_set
            if link.enabled != should_enable:
                manager.set_link_enabled(link.source, link.target, should_enable)

        with st.expander("Customize Individual Link Latencies"):
            target_link_label = st.selectbox("Select Link", options=list(link_labels.keys()))
            target_link = link_labels[target_link_label]
            new_lat = st.number_input(
                "Latency (ms)",
                min_value=0.5,
                max_value=500.0,
                value=float(target_link.latency_ms),
                step=0.5,
            )
            if st.button("Apply Link Latency", use_container_width=True):
                manager.set_link_latency(target_link.source, target_link.target, new_lat)
                st.success(f"Updated {target_link.display_name} latency to {new_lat:.1f} ms")

    # Execute packet transmission immediately before rendering KPIs/charts so all metrics stay in sync.
    current_record = None
    if send_clicked:
        current_record, bfs_result = simulator.send_packet(
            manager=manager,
            source=source_pc,
            destination=destination_pc,
            packet_size_bytes=packet_size,
        )
        st.session_state.last_record = current_record
        st.session_state.last_bfs = bfs_result

    # --- Top KPI Dashboard (strictly from real simulation history) ---
    metrics = simulator.get_metrics()
    kpi_cols = st.columns(6)
    kpi_cols[0].metric("Total Packets Sent", metrics.total_packets)
    kpi_cols[1].metric("Successful Deliveries", metrics.successful_deliveries)
    kpi_cols[2].metric("Failed Deliveries", metrics.failed_deliveries)
    kpi_cols[3].metric("Delivery Ratio", f"{metrics.delivery_ratio_pct:.1f}%")
    kpi_cols[4].metric("Avg Hop Count", f"{metrics.avg_hop_count:.2f}")
    kpi_cols[5].metric("Avg Latency", f"{metrics.avg_latency_ms:.2f} ms")

    # --- Visualization & Packet Execution ---
    status_placeholder = st.empty()
    diagram_placeholder = st.empty()

    if send_clicked and current_record is not None:
        record = current_record

        if record.delivered and animate_packet and len(record.path) >= 1:
            for hop_idx in range(len(record.path)):
                sub_steps = [0.0, 0.5] if hop_idx < len(record.path) - 1 else [0.0]
                for sub_p in sub_steps:
                    coords = compute_packet_coordinates(manager, record.path, hop_idx, sub_p)
                    current_node = record.path[hop_idx]
                    if sub_p == 0.0:
                        msg = (
                            f"Packet #{record.packet_id}: `{source_pc}` → `{destination_pc}` | "
                            f"At **{current_node}** (Hop {hop_idx}/{record.hop_count})"
                        )
                    else:
                        next_node = record.path[hop_idx + 1]
                        msg = (
                            f"Packet #{record.packet_id}: `{source_pc}` → `{destination_pc}` | "
                            f"In transit **{current_node} → {next_node}**"
                        )
                    status_placeholder.info(msg)
                    fig = render_network_diagram(
                        manager=manager,
                        source=source_pc,
                        destination=destination_pc,
                        highlighted_path=record.path,
                        packet_coords=coords,
                        route_failed=False,
                    )
                    diagram_placeholder.pyplot(fig)
                    time.sleep(step_delay)

            status_placeholder.success(
                f"Packet #{record.packet_id} **Delivered** via `{' → '.join(record.path)}` "
                f"| Hop Count: **{record.hop_count}** | Simulated Latency: **{record.simulated_latency_ms:.2f} ms**"
            )
        elif record.delivered:
            coords = compute_packet_coordinates(manager, record.path, len(record.path) - 1, 0.0)
            fig = render_network_diagram(
                manager=manager,
                source=source_pc,
                destination=destination_pc,
                highlighted_path=record.path,
                packet_coords=coords,
                route_failed=False,
            )
            diagram_placeholder.pyplot(fig)
            status_placeholder.success(
                f"Packet #{record.packet_id} **Delivered** via `{' → '.join(record.path)}` "
                f"| Hop Count: **{record.hop_count}** | Simulated Latency: **{record.simulated_latency_ms:.2f} ms**"
            )
        else:
            fig = render_network_diagram(
                manager=manager,
                source=source_pc,
                destination=destination_pc,
                highlighted_path=None,
                packet_coords=None,
                route_failed=True,
            )
            diagram_placeholder.pyplot(fig)
            status_placeholder.error(
                f"Packet #{record.packet_id} **Failed**: {record.failure_reason}"
            )
    else:
        last_rec = st.session_state.last_record
        if last_rec is not None and last_rec.topology == manager.topology_type:
            if last_rec.delivered:
                # Provide interactive step replay slider for the latest packet
                coords = compute_packet_coordinates(manager, last_rec.path, len(last_rec.path) - 1, 0.0)
                if len(last_rec.path) > 1:
                    step_idx = st.slider(
                        "Inspect Latest Packet Hop-by-Hop",
                        min_value=0,
                        max_value=len(last_rec.path) - 1,
                        value=len(last_rec.path) - 1,
                        format="Hop %d",
                    )
                    coords = compute_packet_coordinates(manager, last_rec.path, step_idx, 0.0)
                status_placeholder.success(
                    f"Last Packet #{last_rec.packet_id} **Delivered** via `{' → '.join(last_rec.path)}` "
                    f"| Hops: **{last_rec.hop_count}** | Latency: **{last_rec.simulated_latency_ms:.2f} ms**"
                )
                fig = render_network_diagram(
                    manager=manager,
                    source=last_rec.source,
                    destination=last_rec.destination,
                    highlighted_path=last_rec.path,
                    packet_coords=coords,
                    route_failed=False,
                )
            else:
                status_placeholder.error(
                    f"Last Packet #{last_rec.packet_id} **Failed**: {last_rec.failure_reason}"
                )
                fig = render_network_diagram(
                    manager=manager,
                    source=last_rec.source,
                    destination=last_rec.destination,
                    highlighted_path=None,
                    packet_coords=None,
                    route_failed=True,
                )
        else:
            status_placeholder.info(
                f"Topology ready: **{manager.topology_type}** with **{len(endpoints)} PCs** "
                f"and **{len(manager.links)} links**. Select Source & Destination and click **Send Packet**."
            )
            fig = render_network_diagram(
                manager=manager,
                source=source_pc,
                destination=destination_pc,
            )
        diagram_placeholder.pyplot(fig)

    # --- BFS Route Discovery Trace ---
    last_bfs = st.session_state.last_bfs
    if last_bfs is not None:
        with st.expander("Inspect BFS Routing Algorithm Trace (O(V + E))", expanded=False):
            c1, c2 = st.columns(2)
            with c1:
                st.write("**BFS Discovery Order (Queue Visited Sequence):**")
                st.code(" → ".join(last_bfs.visited_order) if last_bfs.visited_order else "None")
                st.write("**Selected Shortest-Hop Path:**")
                st.code(" → ".join(last_bfs.path) if last_bfs.path else "No Path Found")
            with c2:
                trace_rows = [
                    {
                        "Node": node,
                        "Level (Hops from Source)": last_bfs.levels.get(node, "-"),
                        "Parent": last_bfs.parent_map.get(node) or "ROOT",
                    }
                    for node in last_bfs.visited_order
                ]
                st.write("**BFS Parent & Distance Table:**")
                st.dataframe(pd.DataFrame(trace_rows), use_container_width=True, hide_index=True)

    # --- Lower Analysis Tabs ---
    tab_perf, tab_topo, tab_demo = st.tabs(
        ["Performance Charts & Packet Log", "Devices & Links State", "CCN Evaluation Demo Guide"]
    )

    with tab_perf:
        perf_fig = render_performance_charts(simulator.history)
        st.pyplot(perf_fig)

        col_log_hdr, col_csv, col_clear = st.columns([6, 2, 2])
        with col_log_hdr:
            st.subheader("Transmission Log")
        df_log = simulator.to_dataframe()
        with col_csv:
            st.download_button(
                "Export CSV",
                data=df_log.to_csv(index=False).encode("utf-8"),
                file_name="simulation_log.csv",
                mime="text/csv",
                use_container_width=True,
                disabled=df_log.empty,
            )
        with col_clear:
            if st.button("Clear Log", use_container_width=True, disabled=df_log.empty):
                simulator.clear_history()
                st.session_state.last_record = None
                st.session_state.last_bfs = None
                st.rerun()

        st.dataframe(df_log, use_container_width=True, hide_index=True)

    with tab_topo:
        col_dev, col_lnk = st.columns(2)
        with col_dev:
            st.subheader("Virtual Devices")
            dev_rows = [
                {
                    "Device ID": d.device_id,
                    "Type": d.device_type.upper(),
                    "IP Address": d.ip_address or "N/A",
                    "Status": "Active" if d.enabled else "Disabled",
                }
                for d in manager.devices.values()
            ]
            st.dataframe(pd.DataFrame(dev_rows), use_container_width=True, hide_index=True)
        with col_lnk:
            st.subheader("Communication Links")
            lnk_rows = [
                {
                    "Link": lk.display_name,
                    "Type": lk.link_type.capitalize(),
                    "Latency (ms)": lk.latency_ms,
                    "Bandwidth (Mbps)": lk.bandwidth_mbps,
                    "Status": "Active" if lk.enabled else "DOWN",
                }
                for lk in manager.get_all_links()
            ]
            st.dataframe(pd.DataFrame(lnk_rows), use_container_width=True, hide_index=True)

    with tab_demo:
        st.markdown(
            """
            ### Recommended Demonstration Sequence (40-Mark CCN Evaluation)
            1. Select **Mesh** topology (6 PCs) and set Source = `PC1`, Destination = `PC5`.
            2. Click **Send Packet** — observe the direct 1-hop route (`PC1 → PC5`), hop count (`1`), and latency (`5.0 ms`).
            3. Under **Link Failure Simulation**, disable `PC1 ↔ PC5`.
            4. Click **Send Packet** again — observe BFS discovering an alternative 2-hop route (e.g., `PC1 → PC2 → PC5`), updated hop count (`2`), and higher latency (`10.0 ms`).
            5. Disable all remaining links connected to `PC5` (`PC2 ↔ PC5`, `PC3 ↔ PC5`, `PC4 ↔ PC5`, `PC5 ↔ PC6`).
            6. Click **Send Packet** — observe transmission failure, red `NO ROUTE AVAILABLE` banner, and real-time updates to Failed Deliveries and Delivery Ratio (%).
            7. Switch to **Bus** topology and disable a backbone segment (`TAP-2 ↔ TAP-3`) to demonstrate how a shared-backbone break partitions the network, unlike a single drop-cable failure (`PC2 ↔ TAP-2`).
            """
        )


if __name__ == "__main__":
    main()

# Visual Network Topology and Packet Routing Simulator

**Course:** Computer Communication Networks (CCN) — Experiential Learning Project  
**Project Type:** Individual Software Simulation  
**Technology Stack:** Python, Streamlit, NetworkX, Matplotlib, Pandas

---

## 1. Abstract

Computer networks form the foundation of modern communication systems, enabling devices to exchange information through interconnected communication links. Understanding how network topologies, routing mechanisms, and packet transmission work is an essential part of Computer Communication Networks. Learning these concepts through static theoretical diagrams alone makes it difficult to visualize how data travels through intermediate devices and how link failures affect connectivity.

The **Visual Network Topology and Packet Routing Simulator** is an interactive Python-based application that allows users to construct and visualize four standard network topologies (**Star**, **Ring**, **Bus**, and **Mesh**), simulate packet transmission between selected source and destination devices, and analyze the effects of communication link failures. A **Breadth-First Search (BFS)** routing engine computes minimum-hop routes on the active network graph (excluding disabled links) and animates packet movement hop by hop. Performance metrics—total packets sent, successful deliveries, failed deliveries, delivery ratio, hop count, and simulated latency—are computed from actual simulation runs and displayed in an interactive dashboard.

---

## 2. Introduction

A computer network consists of interconnected computing devices that exchange data across physical or logical links. The arrangement of these devices and links is known as the **network topology**, which directly impacts fault tolerance, scalability, cabling cost, and latency.

When data is transmitted, messages are divided into packets that traverse intermediate nodes (such as switches or shared-medium taps) along routes determined by a path-discovery mechanism. By providing an interactive environment to build topologies, disable links, and inspect BFS path discovery and packet traversal step by step, this simulator bridges the gap between theoretical CCN concepts and practical observation.

---

## 3. Problem Statement

Traditional CCN instruction relies heavily on static textbook diagrams that do not interactively demonstrate:
- How different topologies structurally connect devices (e.g., central switch in Star vs. shared backbone in Bus vs. redundant links in Mesh).
- How a graph traversal algorithm such as BFS discovers a minimum-hop path between source and destination.
- How disabling a single link forces rerouting in redundant topologies (Ring, Mesh) or causes immediate partitioning in non-redundant topologies (Star drop links, Bus backbone segments).
- How hop count, delivery ratio, and latency respond dynamically to topology changes and failures.

---

## 4. Objectives

1. Design and implement an interactive web-based network simulator using Python and Streamlit.
2. Accurately model **Star**, **Ring**, **Bus (shared backbone)**, and **Mesh** topologies in NetworkX.
3. Implement an explicit **Breadth-First Search (BFS)** routing engine (`find_route_bfs`) operating strictly on active links.
4. Visualize packet traversal step by step along the discovered route.
5. Support dynamic link failure simulation and custom link latency configuration.
6. Compute and display live network performance metrics and exportable logs from actual simulation results.

---

## 5. System Architecture & Module Breakdown

| Module / File | Responsibility |
| --- | --- |
| `app.py` | Streamlit GUI, sidebar controls, animated transmission loop, hop-by-hop replay slider, KPI metrics, and tabbed analysis views. |
| `network/models.py` | Core data structures: `Device`, `Link`, `BFSResult`, and `PacketRecord`. |
| `network/topology.py` | Topology generators (`generate_star_topology`, `generate_ring_topology`, `generate_bus_topology`, `generate_mesh_topology`). |
| `network/manager.py` | `NetworkManager` maintaining the `networkx.Graph`, device/link states, link failure toggles, and `get_active_graph()`. |
| `network/routing.py` | Explicit `O(V + E)` BFS implementation (`find_route_bfs`) returning the shortest-hop path, visited order, parent map, and hop levels. |
| `network/simulator.py` | `PacketSimulator` executing transmissions, summing active link latencies, logging `PacketRecord` history, and computing `SimulationMetrics`. |
| `visualization/diagram.py` | Matplotlib topology renderer (`render_network_diagram`) showing devices, shared bus backbone, disabled links (`✕`), BFS routes, and moving `PKT` markers. |
| `visualization/charts.py` | Matplotlib performance dashboard charts (`render_performance_charts`) for delivery outcomes and per-packet latency/hop count. |

---

## 6. Topology Modeling Details

### 6.1 Star Topology
- Central switch `SW1` placed at `(0, 0)` with `N` PCs arranged radially.
- Each PC has one `access` link to `SW1`.
- Communication between any two distinct PCs always takes 2 hops (`PCa -> SW1 -> PCb`).

### 6.2 Ring Topology
- `N` PCs arranged in a circle; each PC connects to two neighbours (`PCi <-> PC(i+1)` and `PCn <-> PC1`).
- A single link failure leaves an open arc so BFS automatically discovers the longer path around the opposite side of the ring. Two non-adjacent link failures partition the ring.

### 6.3 Bus Topology (True Shared Backbone)
- Explicitly models a horizontal shared communication medium rather than a plain chain of computers:
  - Terminators `TERM-L` and `TERM-R` at both ends of the backbone.
  - Backbone tap junctions `TAP-1 .. TAP-N` linked sequentially (`backbone` links).
  - Each PC connects vertically via its own `drop` cable (`PCi <-> TAP-i`).
- **Failure realism:** Disabling a drop cable (`PC2 <-> TAP-2`) isolates only `PC2`, whereas disabling a backbone segment (`TAP-2 <-> TAP-3`) splits the shared bus into two disconnected halves.

### 6.4 Mesh Topology
- Full interconnection of `N` PCs (`N * (N - 1) / 2` bidirectional `mesh` links).
- Provides direct 1-hop communication under normal operation and multiple alternative multi-hop paths when individual links fail.

---

## 7. Routing Algorithm: Breadth-First Search (BFS)

`find_route_bfs(manager, source, destination)` in `network/routing.py` implements BFS using `collections.deque`:

1. Validate that `source` and `destination` exist and are enabled.
2. Initialize `queue = deque([source])`, `visited = {source}`, `parent_map = {source: None}`, and `levels = {source: 0}`.
3. Pop `current` from the left of `queue`; if `current == destination`, stop.
4. Iterate over `manager.get_active_neighbors(current)` (which filters out disabled links and disabled nodes).
5. For each unvisited neighbor, mark visited, record `parent_map[neighbor] = current` and `levels[neighbor] = levels[current] + 1`, and append to `queue`.
6. Reconstruct the minimum-hop path by walking `parent_map` backwards from `destination` to `source`.

**Time Complexity:** $O(V + E)$, where $V$ is the number of active devices/taps and $E$ is the number of active communication links.

---

## 8. Performance Metrics & Simulation Integrity

All KPIs in `SimulationMetrics` are derived exclusively from `PacketSimulator.history`:
- **Total Packets Sent:** Count of all transmission attempts.
- **Successful Deliveries:** Count of packets for which BFS found an active path.
- **Failed Deliveries:** Count of packets where no active path existed.
- **Delivery Ratio (%):** `(Successful Deliveries / Total Packets Sent) * 100`.
- **Average Hop Count:** Mean `len(path) - 1` across delivered packets.
- **Average Simulated Latency (ms):** Mean sum of `link.latency_ms` across traversed edges for delivered packets.

---

## 9. Scope & Limitations

- **Software Simulation Only:** This application models graph-based path discovery and simulated packet forwarding; it does not send real OS/socket packets over physical interfaces.
- **Unweighted Shortest-Hop Routing:** BFS optimizes minimum hop count over active links rather than minimum weighted latency (Dijkstra's algorithm) or dynamic distance-vector/link-state protocols (RIP/OSPF).
- **Idealized Link Model:** Simulated latency represents configured propagation delay without queuing congestion, packet corruption, or TCP retransmission timers.

---

## 10. Future Enhancements

- Weighted shortest-path routing using **Dijkstra's algorithm** based on per-link latency.
- Congestion and packet-drop probability modeling under concurrent traffic flows.
- Custom drag-and-drop hybrid topology builder and router/subnet simulation.

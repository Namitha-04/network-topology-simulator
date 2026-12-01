# Visual Network Topology and Packet Routing Simulator

An interactive Python + Streamlit application for designing virtual computer networks, simulating packet transmission using Breadth-First Search (BFS), testing link failures, and analyzing network performance metrics.

## Features

- **Four Network Topologies**:
  - **Star**: All PCs connected through a central switch (`SW1`).
  - **Ring**: Each PC connected to two neighbours in a closed communication loop.
  - **Bus (Shared Backbone)**: Explicit horizontal shared backbone (`TERM-L — TAP-1 — ... — TAP-n — TERM-R`) with individual PC drop cables (`PCi — TAP-i`).
  - **Mesh**: Full interconnection providing redundant multi-hop paths.
- **Genuine BFS Routing Engine (`O(V + E)`)**:
  - Hand-written Breadth-First Search using `collections.deque`, visited tracking, level distances, and parent-pointer path reconstruction over active links only.
- **Link Failure & Latency Simulation**:
  - Disable/re-enable individual links and customize per-link simulated delays to observe rerouting or destination unreachability.
- **Animated Packet Traversal & Real Simulation Statistics**:
  - Step-by-step packet visualization, hop-by-hop replay inspector, live KPI metrics, Matplotlib performance charts, and CSV exportable logs.

## Project Structure

```text
network-topology-simulator/
├── app.py                  # Main Streamlit application
├── network/                # Topology, device/link manager, BFS routing, and packet simulator
├── visualization/          # Matplotlib topology diagram and performance charts
├── tests/                  # Automated pytest suite
├── docs/                   # Academic project report, viva Q&A, and user guide
├── requirements.txt        # Python dependencies
└── README.md               # Setup and execution instructions
```

## Setup & Execution

1. Create and activate a virtual environment (recommended):
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .venv\Scripts\Activate.ps1
   # macOS/Linux:
   source .venv/bin/activate
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Run the Streamlit application:
   ```bash
   streamlit run app.py
   ```

4. Run the automated test suite:
   ```bash
   pytest -v
   ```

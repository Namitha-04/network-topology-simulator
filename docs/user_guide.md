# User Guide & 40-Mark Evaluation Demonstration Script

## 1. Launching the Application

From inside the `network-topology-simulator` directory:

```bash
pip install -r requirements.txt
streamlit run app.py
```

Open the local URL printed by Streamlit (typically `http://localhost:8501`) in your browser.

---

## 2. Interface Overview

- **Sidebar — 1. Topology Configuration:** Choose `Mesh`, `Star`, `Ring`, or `Bus`, adjust the number of PCs (`2–10` or `3–10`), and set default link latency (`ms`).
- **Sidebar — 2. Packet Transmission:** Choose `Source Device`, `Destination Device`, `Packet Size`, toggle live packet animation, and click **Send Packet**.
- **Sidebar — 3. Link Failure Simulation:** Use **Disable Communication Links** to cut one or more links, or expand **Customize Individual Link Latencies** to vary delays on specific edges.
- **Main Workspace:**
  - **KPI Strip:** Live counts and averages computed from all sent packets.
  - **Topology Canvas:** Visualizes active links, thick shared bus backbone (in Bus mode), dashed red `✕` disabled links, highlighted green BFS route, and moving `PKT` badge.
  - **Hop-by-Hop Replay Slider:** Lets you pause and inspect each intermediate node after transmission.
  - **Inspect BFS Routing Algorithm Trace:** Shows BFS discovery order, hop levels, and parent pointers.
  - **Tabs:** Performance charts & CSV-exportable packet log, live device/link tables, and built-in demo checklist.

---

## 3. Step-by-Step Faculty Demonstration Script (Section 17)

Follow this exact sequence during evaluation (~3–4 minutes):

1. **Initial Mesh Transmission:**
   - Ensure **Mesh** topology with `6` PCs (`5.0 ms` default latency) is active.
   - Select Source = `PC1`, Destination = `PC5`.
   - Click **Send Packet**.
   - Point out: Direct route `PC1 → PC5`, Hop Count = `1`, Simulated Latency = `5.00 ms`.
2. **Single Link Failure & BFS Rerouting:**
   - Under **Disable Communication Links**, select `PC1 ↔ PC5`.
   - Click **Send Packet** again (`PC1` → `PC5`).
   - Point out: `PC1 ↔ PC5` shows a red dashed line with `✕`, and BFS automatically discovers an alternative 2-hop path (e.g., `PC1 → PC2 → PC5`) with Hop Count = `2` and Latency = `10.00 ms`.
   - Open **Inspect BFS Routing Algorithm Trace** briefly to show the queue discovery order and parent map.
3. **Complete Isolation & Failure Handling:**
   - Disable the remaining links connected to `PC5`: `PC2 ↔ PC5`, `PC3 ↔ PC5`, `PC4 ↔ PC5`, `PC5 ↔ PC6`.
   - Click **Send Packet**.
   - Point out: The red `TRANSMISSION FAILED: NO ACTIVE ROUTE AVAILABLE` banner, failed packet log entry, and live drop in **Delivery Ratio** from `100.0%` to `66.7%`.
4. **Shared-Backbone Bus Bonus Demo (Optional, High Impact):**
   - Switch topology to **Bus** (`6` PCs).
   - Disable `PC2 ↔ TAP-2` and send `PC1` → `PC4` (succeeds over the shared backbone!).
   - Re-enable `PC2 ↔ TAP-2` and instead disable backbone segment `TAP-2 ↔ TAP-3`; send `PC1` → `PC4` (fails because the shared bus cable itself is broken!).

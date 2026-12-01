# Viva Voce Questions & Answers (CCN 40-Mark Evaluation)

## 1. Topology & Architecture Questions

**Q1. Why did you model the Bus topology with `TERM-L`, `TAP-1..TAP-N`, and `TERM-R` instead of connecting `PC1—PC2—PC3` directly?**  
**A:** Connecting `PC1—PC2—PC3` directly creates a linear/daisy-chain topology where each PC acts as a relay for others. In a real Ethernet coaxial **Bus** topology, all computers tap into a single shared communication backbone terminated at both ends (`TERM-L`, `TERM-R`) to prevent signal reflection. Modeling explicit `TAP` nodes and `drop` links ensures that:
- Cutting a drop cable (`PC2 ↔ TAP-2`) disconnects only `PC2` while other PCs still communicate over the backbone.
- Cutting a backbone segment (`TAP-2 ↔ TAP-3`) partitions the network into two disconnected halves.

**Q2. How does a Star topology behave if the central switch fails vs. if a single PC link fails?**  
**A:** If one access link (`PC1 ↔ SW1`) fails, only `PC1` loses connectivity while all other PCs continue communicating through `SW1`. If the central switch `SW1` fails (a single point of failure), no PC can reach any other PC.

**Q3. Why is Mesh topology the most fault-tolerant among the four?**  
**A:** In a full mesh of $N$ PCs, there are $\frac{N(N-1)}{2}$ links and every node has degree $N - 1$. Even if direct links fail, multiple alternative 2-hop or multi-hop paths exist until all $N - 1$ links connected to a node are disabled.

---

## 2. Routing & Algorithm Questions

**Q4. Does your simulator implement real TCP/IP or OSPF/RIP routing?**  
**A:** No—and it is important to state that distinction clearly. A topology is not a routing protocol. Our simulator implements **graph-based minimum-hop path discovery using Breadth-First Search (BFS)** and simulated packet forwarding over an unweighted active network graph.

**Q5. Why did you choose BFS over DFS (Depth-First Search)?**  
**A:** Because BFS explores nodes level by level from the source using a FIFO queue (`collections.deque`), the first time BFS reaches the destination, it is guaranteed to have found a path with the **minimum number of hops** in an unweighted graph. DFS could return a much longer, suboptimal path.

**Q6. What is the time and space complexity of your BFS implementation?**  
**A:** Time complexity is $O(V + E)$ because each active node is enqueued at most once and each active edge is examined at most twice. Space complexity is $O(V)$ for the `visited` set, `queue`, `parent_map`, and `levels` dictionary.

**Q7. How does BFS respond when a link is disabled?**  
**A:** When a link is disabled via `NetworkManager.set_link_enabled(..., False)`, `get_active_neighbors()` excludes that edge during traversal. Running `find_route_bfs()` again immediately recomputes routes over only the remaining active links—discovering an alternative path in Ring/Mesh or reporting `unreachable` if the graph is partitioned.

**Q8. When would BFS NOT give the lowest-latency path?**  
**A:** When individual links have unequal latencies! For example, if a 1-hop direct link has `40 ms` latency while a 2-hop path has `5 ms + 5 ms = 10 ms`, BFS still picks the 1-hop path because it minimizes hop count. Optimizing weighted latency would require **Dijkstra's algorithm**.

---

## 3. Simulation & Implementation Questions

**Q9. How are hop count and simulated latency calculated?**  
**A:** Once BFS returns `path = [n0, n1, ..., nk]`, `hop_count = len(path) - 1`. `simulated_latency_ms` is the exact sum of `link.latency_ms` across each active edge `(ni, n(i+1))` along `path`. If no path is found, the transmission is logged as `Failed` (`delivered=False`).

**Q10. Are the dashboard statistics hardcoded or dynamically computed?**  
**A:** Every metric (`Total Packets Sent`, `Successful Deliveries`, `Failed Deliveries`, `Delivery Ratio %`, `Avg Hop Count`, and `Avg Latency`) and every chart in `visualization/charts.py` is computed directly from `PacketSimulator.history` in `network/simulator.py`.

"""Breadth-First Search (BFS) routing engine operating on active network links."""

from __future__ import annotations

from collections import deque

from network.manager import NetworkManager
from network.models import BFSResult


def find_route_bfs(manager: NetworkManager, source: str, destination: str) -> BFSResult:
    """Discover a minimum-hop communication path using Breadth-First Search (BFS).

    Time Complexity: O(V + E) over the active network graph (excluding disabled links/devices).
    """
    if source not in manager.devices:
        return BFSResult(
            source=source,
            destination=destination,
            found=False,
            reason=f"Source device '{source}' does not exist in the current topology.",
        )
    if destination not in manager.devices:
        return BFSResult(
            source=source,
            destination=destination,
            found=False,
            reason=f"Destination device '{destination}' does not exist in the current topology.",
        )
    if not manager.devices[source].enabled:
        return BFSResult(
            source=source,
            destination=destination,
            found=False,
            reason=f"Source device '{source}' is currently disabled.",
        )
    if not manager.devices[destination].enabled:
        return BFSResult(
            source=source,
            destination=destination,
            found=False,
            reason=f"Destination device '{destination}' is currently disabled.",
        )
    if source == destination:
        return BFSResult(
            source=source,
            destination=destination,
            found=True,
            path=[source],
            visited_order=[source],
            parent_map={source: None},
            levels={source: 0},
            reason="Source and destination are the same device (0 hops).",
        )

    queue: deque[str] = deque([source])
    visited: set[str] = {source}
    visited_order: list[str] = [source]
    parent_map: dict[str, str | None] = {source: None}
    levels: dict[str, int] = {source: 0}

    found = False
    while queue:
        current = queue.popleft()
        if current == destination:
            found = True
            break

        for neighbor in manager.get_active_neighbors(current):
            if neighbor not in visited:
                visited.add(neighbor)
                visited_order.append(neighbor)
                parent_map[neighbor] = current
                levels[neighbor] = levels[current] + 1
                queue.append(neighbor)

    if not found:
        return BFSResult(
            source=source,
            destination=destination,
            found=False,
            visited_order=visited_order,
            parent_map=parent_map,
            levels=levels,
            reason=f"Destination '{destination}' is unreachable from '{source}' over active links.",
        )

    # Reconstruct path from destination back to source using parent pointers.
    path: list[str] = []
    cursor: str | None = destination
    while cursor is not None:
        path.append(cursor)
        cursor = parent_map.get(cursor)
    path.reverse()

    return BFSResult(
        source=source,
        destination=destination,
        found=True,
        path=path,
        visited_order=visited_order,
        parent_map=parent_map,
        levels=levels,
        reason=f"Minimum-hop route discovered via BFS ({len(path) - 1} hop(s)).",
    )

import heapq
from src.models.graph import Graph
from src.models.zone import Zone


class PathFinder:
    """Finds shortest paths in a Graph using Dijkstra."""

    def __init__(self, graph: Graph) -> None:
        """Store the graph to search."""
        self.graph = graph

    def shortest_path(self, start: Zone, end: Zone) -> list[Zone] | None:
        """Return the cheapest path from start to end, or None."""
        dist: dict[str, int] = {start.name: 0}
        previous: dict[str, Zone] = {}
        heap: list[tuple[int, str]] = [(0, start.name)]

        while heap:
            cost, name = heapq.heappop(heap)
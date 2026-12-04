import heapq
from src.models.graph import Graph
from src.models.zone import Zone, ZoneType


class PathFinder:
    """Finds shortest paths in a Graph using Dijkstra."""

    def __init__(self, graph: Graph) -> None:
        """Store the graph to search."""
        self.graph = graph

    def shortest_path(self, start: Zone, end: Zone) -> list[Zone] | None:
        """Return the cheapest path from start to end, or None.

        Cost is (turns, bonus): fewer turns first, and among equal
        turns the path through more priority zones wins.
        """
        dist: dict[str, tuple[int, int]] = {start.name: (0, 0)}
        previous: dict[str, Zone] = {}
        heap: list[tuple[int, int, str]] = [(0, 0, start.name)]

        while heap:
            turns, bonus, name = heapq.heappop(heap)
            current = self.graph.zones[name]

            if (turns, bonus) > dist[name]:
                continue
            if current is end:
                break

            for neighbor in self.graph.neighbors(current):
                step_bonus = 0

                if neighbor.zone_type == ZoneType.PRIORITY:
                    step_bonus = -1

                new_cost = (turns + neighbor.move_cost, bonus + step_bonus)

                if (neighbor.name not in dist
                        or new_cost < dist[neighbor.name]):
                    dist[neighbor.name] = new_cost
                    previous[neighbor.name] = current
                    heapq.heappush(
                        heap, (new_cost[0], new_cost[1], neighbor.name)
                    )

        if end.name not in dist:
            return None

        path: list[Zone] = [end]

        while path[-1] is not start:
            path.append(previous[path[-1].name])

        path.reverse()
        return path

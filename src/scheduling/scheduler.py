import heapq
import sys
from dataclasses import dataclass
from src.models.graph import Graph
from src.models.zone import Zone, ZoneType
from src.pathfinding.pathfinder import PathFinder
from src.scheduling.reservation import ReservationTable


@dataclass(frozen=True)
class Move:
    """What one drone shows in the output at a given turn."""

    turn: int
    label: str


class Scheduler:
    """Plans drones one at a time, respecting earlier reservations."""

    def __init__(self, graph: Graph) -> None:
        """Store the graph to schedule on."""
        self.graph = graph

    def plan_all(self) -> list[list[Move]] | None:
        """Return one list of moves per drone, or None if unsolvable."""
        start: Zone | None = self.graph.start
        end: Zone | None = self.graph.end
        assert start is not None and end is not None

        pathfinder: PathFinder = PathFinder(self.graph)
        path: list[Zone] | None = pathfinder.shortest_path(start, end)
        if path is None:
            return None

        path_cost: int = 0
        for zone in path[1:]:
            path_cost += zone.move_cost

        table: ReservationTable = ReservationTable()
        last_finish: int = 0
        plans: list[list[Move]] = []

        for _ in range(self.graph.nb_drones):
            limit_turn: int = last_finish + path_cost
            states: list[tuple[str, int]] = self._plan_drone(table, limit_turn)
            self._reserve(table, states)
            plans.append(self._to_moves(states))
            last_finish = max(last_finish, states[-1][1])
        return plans

    def _plan_drone(
        self, table: ReservationTable, limit_turn: int
    ) -> list[tuple[str, int]]:
        """Earliest-arrival search over (zone name, turn) states."""
        start: Zone | None = self.graph.start
        end: Zone | None = self.graph.end
        assert start is not None and end is not None

        first: tuple[str, int] = (start.name, 0)
        heap: list[tuple[int, str]] = [(0, start.name)]
        previous: dict[tuple[str, int], tuple[str, int]] = {}

        while heap:
            turn, name = heapq.heappop(heap)
            state: tuple[str, int] = (name, turn)
            zone: Zone = self.graph.zones[name]

            if zone is end:
                states: list[tuple[str, int]] = [state]
                while states[-1] != first:
                    states.append(previous[states[-1]])

                states.reverse()
                return states

            if turn + 1 <= limit_turn and table.zone_free(zone, turn + 1):
                self._push(heap, previous, state, (name, turn + 1))

            for conn in self.graph.connections_of(zone):
                neighbor: Zone = conn.other(zone)
                if neighbor.is_blocked:
                    continue
                arrive: int = turn + 1
                if neighbor.zone_type == ZoneType.RESTRICTED:
                    arrive = turn + 2
                if arrive > limit_turn:
                    continue
                if not table.link_free(conn, turn + 1):
                    continue
                if not table.zone_free(neighbor, arrive):
                    continue
                self._push(heap, previous, state, (neighbor.name, arrive))

        raise RuntimeError("no schedule found within the limit_turn")

    def _push(
        self,
        heap: list[tuple[int, str]],
        previous: dict[tuple[str, int], tuple[str, int]],
        old: tuple[str, int],
        new: tuple[str, int],
    ) -> None:
        """Queue a state the first time it is reached, remembering why."""
        if new in previous:
            return

        previous[new] = old
        heapq.heappush(heap, (new[1], new[0]))

    def _reserve(
        self, table: ReservationTable, states: list[tuple[str, int]]
    ) -> None:
        """Reserve every zone and link used by a planned path."""
        before: tuple[str, int]
        after: tuple[str, int]

        for before, after in zip(states, states[1:]):
            zone_after: Zone = self.graph.zones[after[0]]
            if before[0] == after[0]:
                table.reserve_zone(zone_after, after[1])
                continue

            zone_before: Zone = self.graph.zones[before[0]]
            conn = self.graph.get_connection(zone_before, zone_after)
            assert conn is not None

            table.reserve_link(conn, before[1] + 1)
            table.reserve_zone(zone_after, after[1])

    def _to_moves(self, states: list[tuple[str, int]]) -> list[Move]:
        """Convert a path of states into the moves to be printed."""
        moves: list[Move] = []
        before: tuple[str, int]
        after: tuple[str, int]

        for before, after in zip(states, states[1:]):
            if before[0] == after[0]:
                continue

            if after[1] - before[1] == 2:
                zone_before: Zone = self.graph.zones[before[0]]
                zone_after: Zone = self.graph.zones[after[0]]
                conn = self.graph.get_connection(zone_before, zone_after)

                assert conn is not None
                moves.append(Move(before[1] + 1, conn.name_from(zone_before)))

            moves.append(Move(after[1], after[0]))
        return moves

    def show_capacity(self, plans: list[list[Move]]) -> None:
        """Show zone and connection usage for each turn."""
        graph = self.graph
        start = graph.start
        assert start is not None

        positions: dict[int, str | None] = {}

        for drone_id in range(len(plans)):
            positions[drone_id] = start.name

        transit: dict[int, frozenset[str]] = {}

        turns = 0

        for plan in plans:
            for move in plan:
                if move.turn > turns:
                    turns = move.turn

        for turn in range(1, turns + 1):
            links_used: dict[frozenset[str], int] = {}
            movements: list[
                tuple[int, str, str, frozenset[str]]
            ] = []
            delivered = 0

            for drone_id, plan in enumerate(plans):
                for move in plan:
                    if move.turn != turn:
                        continue

                    label = move.label

                    if label in graph.zones:
                        zone_name = label

                        if drone_id in transit:
                            link = transit.pop(drone_id)
                        else:
                            previous = positions[drone_id]
                            assert previous is not None
                            link = frozenset((previous, zone_name))
                            links_used[link] = links_used.get(link, 0) + 1

                        if graph.zones[zone_name].is_end:
                            positions[drone_id] = None
                            delivered += 1
                        else:
                            positions[drone_id] = zone_name

                    else:
                        origin, destination = label.split("-", 1)
                        zone_name = destination
                        link = frozenset((origin, destination))

                        transit[drone_id] = link
                        positions[drone_id] = None
                        links_used[link] = links_used.get(link, 0) + 1

                    movements.append(
                        (drone_id, label, zone_name, link)
                    )

            print(f"Turn {turn}:", file=sys.stderr)

            for drone_id, label, zone_name, link in movements:
                zone = graph.zones[zone_name]
                conn = graph.connections[link]

                occupied = 0

                for position in positions.values():
                    if position == zone_name:
                        occupied += 1

                if zone.is_end:
                    occupied = delivered

                capacity = zone.capacity

                if capacity is None:
                    limit = "unlimited"
                else:
                    limit = str(capacity)

                used = links_used.get(link, 0)

                print(
                    f"D{drone_id + 1}-{label} | "
                    f"Zone {zone_name}: {occupied}/{limit} drones, "
                    f"Connection {conn.name_from(conn.zone_a)}: "
                    f"{used}/{conn.max_link_capacity} capacity used",
                    file=sys.stderr,
                )

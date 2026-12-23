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
            horizon: int = last_finish + path_cost
            states: list[tuple[str, int]] = self._plan_drone(table, horizon)
            self._reserve(table, states)
            plans.append(self._to_moves(states))
            last_finish = max(last_finish, states[-1][1])
        return plans

    def _plan_drone(
        self, table: ReservationTable, horizon: int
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

            if turn + 1 <= horizon and table.zone_free(zone, turn + 1):
                self._push(heap, previous, state, (name, turn + 1))

            for conn in self.graph.connections_of(zone):
                neighbor: Zone = conn.other(zone)
                if neighbor.is_blocked:
                    continue
                arrive: int = turn + 1
                if neighbor.zone_type == ZoneType.RESTRICTED:
                    arrive = turn + 2
                if arrive > horizon:
                    continue
                if not table.link_free(conn, turn + 1):
                    continue
                if not table.zone_free(neighbor, arrive):
                    continue
                self._push(heap, previous, state, (neighbor.name, arrive))

        raise RuntimeError("no schedule found within the horizon")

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
        """Show capacity usage for each drone movement."""
        graph = self.graph
        start = graph.start
        assert start is not None

        positions: dict[int, str | None] = {
            i: start.name for i in range(len(plans))
        }

        transit: dict[int, tuple[str, str]] = {}

        turns = max(
            (move.turn for plan in plans for move in plan),
            default=0,
        )

        for turn in range(1, turns + 1):
            movements: list[
                tuple[int, str, frozenset[str] | None]
            ] = []
            links_used: dict[frozenset[str], int] = {}
            delivered: dict[str, int] = {}

            for drone_id, plan in enumerate(plans):
                for move in plan:
                    if move.turn != turn:
                        continue

                    target = move.label
                    link = None

                    if target in graph.zones:
                        previous = positions[drone_id]

                        if drone_id in transit:
                            link = frozenset(transit.pop(drone_id))
                        elif previous is not None:
                            link = frozenset((previous, target))

                        if graph.zones[target].is_end:
                            positions[drone_id] = None
                            delivered[target] = delivered.get(target, 0) + 1
                        else:
                            positions[drone_id] = target

                    else:
                        origin, destination = target.split("-", 1)
                        transit[drone_id] = (origin, destination)
                        positions[drone_id] = None
                        link = frozenset((origin, destination))
                        target = destination

                    # A restricted arrival frees the link.
                    if link is not None and drone_id not in transit:
                        if move.label in graph.zones:
                            if graph.zones[move.label].move_cost == 2:
                                movements.append((drone_id, target, link))
                                continue

                    if link is not None:
                        links_used[link] = links_used.get(link, 0) + 1

                    movements.append((drone_id, target, link))

            print(f"Turn {turn}:", file=sys.stderr)

            for drone_id, target, link in movements:
                zone = graph.zones[target]
                occupied = list(positions.values()).count(target)
                occupied += delivered.get(target, 0)

                limit = (
                    "unlimited" if zone.capacity is None
                    else str(zone.capacity)
                )

                message = (
                    f"D{drone_id + 1}-{target} | "
                    f"Zone {target}: {occupied}/{limit} drones"
                )

                if link is not None and link in graph.connections:
                    conn = graph.connections[link]
                    used = links_used.get(link, 0)
                    message += (
                        f", Connection {conn.name_from(conn.zone_a)}: "
                        f"{used}/{conn.max_link_capacity} capacity used"
                    )

                print(message, file=sys.stderr)

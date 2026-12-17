from src.models.connection import Connection
from src.models.zone import Zone


class Graph:
    """The network of zones and connections."""

    def __init__(self, nb_drones: int = 0) -> None:
        """Create an empty graph.

        Args:
            nb_drones: Number of drones in the simulation.
        """
        self.nb_drones = nb_drones
        self.zones: dict[str, Zone] = {}
        self.connections: dict[frozenset[str], Connection] = {}
        self.start: Zone | None = None
        self.end: Zone | None = None
        self._adjacency: dict[str, list[Connection]] = {}

    def add_zone(self, zone: Zone) -> None:
        """Add a zone to the graph.

        Raises:
            ValueError: If the name already exists or a second
                start/end zone is added.
        """
        if zone.name in self.zones:
            raise ValueError(f"duplicate zone name '{zone.name}'")
        if zone.is_start and self.start is not None:
            raise ValueError("more than one start_hub")
        if zone.is_end and self.end is not None:
            raise ValueError("more than one end_hub")
        self.zones[zone.name] = zone
        self._adjacency[zone.name] = []
        if zone.is_start:
            self.start = zone
        if zone.is_end:
            self.end = zone

    def add_connection(self, conn: Connection) -> None:
        """Add a connection between two existing zones.

        Raises:
            ValueError: If a zone is unknown, the connection links a
                zone to itself, or it is a duplicate (a-b == b-a).
        """
        for zone in (conn.zone_a, conn.zone_b):
            if self.zones.get(zone.name) is not zone:
                raise ValueError(f"unknown zone '{zone.name}'")
        if conn.zone_a is conn.zone_b:
            raise ValueError(f"zone '{conn.zone_a.name}' linked to itself")
        if conn.key in self.connections:
            raise ValueError(f"duplicate connection "
                             f"'{conn.name_from(conn.zone_a)}'")

        self.connections[conn.key] = conn
        self._adjacency[conn.zone_a.name].append(conn)
        self._adjacency[conn.zone_b.name].append(conn)

    def connections_of(self, zone: Zone) -> list[Connection]:
        """Return all connections touching the zone."""
        return self._adjacency[zone.name]

    def neighbors(self, zone: Zone) -> list[Zone]:
        """Return reachable neighbours (blocked zones are excluded)."""
        result = []
        for conn in self._adjacency[zone.name]:
            other = conn.other(zone)
            if not other.is_blocked:
                result.append(other)
        return result

    def get_connection(self, a: Zone, b: Zone) -> Connection | None:
        """Return the connection between two zones, if any."""
        return self.connections.get(frozenset((a.name, b.name)))

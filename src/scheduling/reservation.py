from src.models.connection import Connection
from src.models.zone import Zone


class ReservationTable:
    """Tracks how many drones use each zone and link, turn by turn."""

    def __init__(self) -> None:
        """Create an empty table."""
        self._zones: dict[tuple[str, int], int] = {}
        self._links: dict[tuple[frozenset[str], int], int] = {}

    def zone_free(self, zone: Zone, turn: int) -> bool:
        """Return True if one more drone fits in the zone at this turn."""
        if zone.capacity is None:
            return True

        used: int = self._zones.get((zone.name, turn), 0)
        return used < zone.capacity

    def link_free(self, conn: Connection, turn: int) -> bool:
        """Return True if one more drone can use the link at this turn."""
        used: int = self._links.get((conn.key, turn), 0)
        return used < conn.max_link_capacity

    def reserve_zone(self, zone: Zone, turn: int) -> None:
        """Register one drone in the zone at this turn."""
        key: tuple[str, int] = (zone.name, turn)
        self._zones[key] = self._zones.get(key, 0) + 1

    def reserve_link(self, conn: Connection, turn: int) -> None:
        """Register one drone using the link at this turn."""
        key: tuple[frozenset[str], int] = (conn.key, turn)
        self._links[key] = self._links.get(key, 0) + 1

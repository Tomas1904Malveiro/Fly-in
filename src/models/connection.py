from src.models.zone import Zone


class Connection:
    """A bidirectional connection (edge) between two zones."""

    def __init__(
        self,
        zone_a: Zone,
        zone_b: Zone,
        max_link_capacity: int = 1,
    ) -> None:
        """Create a connection.

        Args:
            zone_a: One end of the connection.
            zone_b: The other end of the connection.
            max_link_capacity: Max drones traversing it simultaneously.
        """
        self.zone_a = zone_a
        self.zone_b = zone_b
        self.max_link_capacity = max_link_capacity

    @property
    def key(self) -> frozenset[str]:
        """Direction-independent identifier, used to detect duplicates."""
        return frozenset((self.zone_a.name, self.zone_b.name))

    def other(self, zone: Zone) -> Zone:
        """Return the zone at the opposite end of the connection.

        Raises:
            ValueError: If the zone is not an end of this connection.
        """
        if zone is self.zone_a:
            return self.zone_b
        if zone is self.zone_b:
            return self.zone_a
        raise ValueError(f"{zone.name} is not part of this connection")

    def name_from(self, origin: Zone) -> str:
        """Return the connection name as '<origin>-<destination>'."""
        return f"{origin.name}-{self.other(origin).name}"

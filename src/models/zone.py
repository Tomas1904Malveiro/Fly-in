from enum import Enum


class ZoneType(Enum):
    """Types of zones and their meaning in the simulation."""

    NORMAL = "normal"
    BLOCKED = "blocked"
    RESTRICTED = "restricted"
    PRIORITY = "priority"


class Zone:
    """A zone (node) of the drone network."""

    def __init__(
        self,
        name: str,
        x: int,
        y: int,
        zone_type: ZoneType = ZoneType.NORMAL,
        color: str | None = None,
        max_drones: int = 1,
        is_start: bool = False,
        is_end: bool = False,
    ) -> None:
        """Create a zone.

        Args:
            name: Unique zone name.
            x: Integer x coordinate.
            y: Integer y coordinate.
            zone_type: Type of the zone.
            color: Optional color used for display.
            max_drones: Max drones allowed at the same time.
            is_start: Whether this is the start hub.
            is_end: Whether this is the end hub.
        """
        self.name = name
        self.x = x
        self.y = y
        self.zone_type = zone_type
        self.color = color
        self.max_drones = max_drones
        self.is_start = is_start
        self.is_end = is_end

    @property
    def move_cost(self) -> int:
        """Turns needed to enter this zone."""
        if self.zone_type == ZoneType.RESTRICTED:
            return 2
        return 1

    @property
    def is_blocked(self) -> bool:
        """Whether drones are forbidden from entering this zone."""
        return self.zone_type == ZoneType.BLOCKED

    @property
    def capacity(self) -> int | None:
        """Max simultaneous drones, or None if unlimited (start/end)."""
        if self.is_start or self.is_end:
            return None
        return self.max_drones

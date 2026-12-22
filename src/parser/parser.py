from src.models.connection import Connection
from src.models.graph import Graph
from src.models.zone import Zone, ZoneType
from src.parser.errors import ParseError


class MapParser:
    """Parses a map file into a Graph."""

    def parse_file(self, path: str) -> Graph:
        """Read a map file and build the corresponding graph.

        Raises:
            ParseError: If the file cannot be read or is invalid.
        """
        lines: list[str]
        try:
            with open(path, "r", encoding="utf-8") as file:
                lines = file.readlines()
        except (OSError, UnicodeDecodeError) as e:
            raise ParseError(f"cannot read '{path}': {e}") from e

        graph: Graph | None = None
        line_num: int
        string: str
        for line_num, string in enumerate(lines, start=1):
            line: str = self._clean(string)
            if not line:
                continue
            if graph is None:
                graph = Graph(self._parse_nb_drones(line, line_num))
            else:
                self._parse_line(line, line_num, graph)

        if graph is None:
            raise ParseError("file is empty")
        if graph.start is None:
            raise ParseError("missing start_hub")
        if graph.end is None:
            raise ParseError("missing end_hub")

        return graph

    def _clean(self, string: str) -> str:
        """Remove the comment and surrounding whitespace from a line."""
        return string.split("#", 1)[0].strip()

    def _parse_nb_drones(self, line: str, line_num: int) -> int:
        """Parse the 'nb_drones: <positive integer>' line."""
        key: str
        sep: str
        value: str
        key, sep, value = line.partition(":")
        if not sep or key.strip() != "nb_drones":
            raise ParseError("first line must be 'nb_drones: <n>'", line_num)

        nb_drones: int
        try:
            nb_drones = int(value.strip())
        except ValueError as e:
            raise ParseError(
                f"invalid drone count '{value.strip()}'", line_num
            ) from e
        if nb_drones <= 0:
            raise ParseError("nb_drones must be a positive integer", line_num)
        return nb_drones

    def _parse_line(self, line: str, line_num: int, graph: Graph) -> None:
        """Parse one non-empty line and add its content to the graph."""
        prefix: str
        sep: str
        rest: str
        prefix, sep, rest = line.partition(":")
        prefix, rest = prefix.strip(), rest.strip()

        if not sep:
            raise ParseError(f"invalid line '{line}'", line_num)

        try:
            if prefix in ("hub", "start_hub", "end_hub"):
                graph.add_zone(self._parse_zone(prefix, rest, line_num))
            elif prefix == "connection":
                graph.add_connection(
                    self._parse_connection(rest, line_num, graph)
                )
            else:
                raise ParseError(f"unknown line type '{prefix}'", line_num)
        except ValueError as e:
            raise ParseError(str(e), line_num) from e

    def _parse_metadata(
        self, text: str, allowed_keys: set[str], line_num: int
            ) -> dict[str, str]:
        """Parse an optional '[key=value ...]' block."""
        if not text:
            return {}

        if not (text.startswith("[") and text.endswith("]")):
            raise ParseError(f"invalid metadata '{text}'", line_num)

        content: str = text[1:-1]

        if "[" in content or "]" in content:
            raise ParseError(f"invalid metadata '{text}'", line_num)

        result: dict[str, str] = {}

        for item in content.split():
            key, sep, value = item.partition("=")

            if not sep or not key or not value or "=" in value:
                raise ParseError(
                    f"invalid metadata item '{item}'", line_num
                )

            if key not in allowed_keys:
                raise ParseError(
                    f"unknown metadata key '{key}'", line_num
                )

            if key in result:
                raise ParseError(
                    f"duplicate metadata key '{key}'", line_num
                )

            result[key] = value

        return result

    def _parse_positive_int(
        self, value: str, what: str, line_num: int
    ) -> int:
        """Parse a strictly positive integer."""
        number: int
        try:
            number = int(value)
        except ValueError as e:
            raise ParseError(f"invalid {what} '{value}'", line_num) from e
        if number <= 0:
            raise ParseError(f"{what} must be positive", line_num)

        return number

    def _parse_zone(self, prefix: str, rest: str, line_num: int) -> Zone:
        """Parse '<name> <x> <y> [metadata]' into a Zone."""
        head: str
        bracket: str
        tail: str

        head, bracket, tail = rest.partition("[")
        meta_text: str = (bracket + tail).strip()
        parts: list[str] = head.split()

        if len(parts) != 3:
            raise ParseError("expected '<name> <x> <y>'", line_num)

        name: str
        x_text: str
        y_text: str

        name, x_text, y_text = parts
        if "-" in name:
            raise ParseError(
                f"zone name '{name}' cannot contain '-'", line_num
            )

        x: int
        y: int
        try:
            x = int(x_text)
            y = int(y_text)
        except ValueError as e:
            raise ParseError(
                f"coordinates must be integers, got '{x_text}' '{y_text}'",
                line_num,
            ) from e

        meta: dict[str, str] = self._parse_metadata(
            meta_text, {"zone", "color", "max_drones"}, line_num
        )

        zone_type: ZoneType
        try:
            zone_type = ZoneType(meta.get("zone", "normal"))
        except ValueError as e:
            raise ParseError(
                f"invalid zone type '{meta['zone']}'", line_num
            ) from e

        max_drones: int = 1
        if prefix == "hub" and "max_drones" in meta:
            max_drones = self._parse_positive_int(
                meta["max_drones"], "max_drones", line_num
            )
        color: str | None = meta.get("color")

        return Zone(
            name, x, y, zone_type, color, max_drones,
            is_start=prefix == "start_hub",
            is_end=prefix == "end_hub",
        )

    def _parse_connection(
        self, rest: str, line_num: int, graph: Graph
    ) -> Connection:
        """Parse '<a>-<b> [metadata]' into a Connection."""
        head: str
        bracket: str
        tail: str

        head, bracket, tail = rest.partition("[")
        meta_text: str = (bracket + tail).strip()
        names: list[str] = head.strip().split("-")

        if len(names) != 2 or not names[0] or not names[1]:
            raise ParseError("expected '<zone1>-<zone2>'", line_num)
        name_a: str = names[0]
        name_b: str = names[1]

        if name_a not in graph.zones:
            raise ParseError(f"unknown zone '{name_a}'", line_num)
        if name_b not in graph.zones:
            raise ParseError(f"unknown zone '{name_b}'", line_num)
        zone_a: Zone = graph.zones[name_a]
        zone_b: Zone = graph.zones[name_b]

        meta: dict[str, str] = self._parse_metadata(
            meta_text, {"max_link_capacity"}, line_num
        )
        capacity: int = 1
        if "max_link_capacity" in meta:
            capacity = self._parse_positive_int(
                meta["max_link_capacity"], "max_link_capacity", line_num
            )

        return Connection(zone_a, zone_b, capacity)

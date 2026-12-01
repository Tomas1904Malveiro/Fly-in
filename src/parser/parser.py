from src.models.graph import Graph
from src.parser.errors import ParseError


class MapParser:
    """Parses a map file into a Graph."""

    def parse_file(self, path: str) -> Graph:
        """Read a map file and build the corresponding graph.

        Raises:
            ParseError: If the file cannot be read or is invalid.
        """
        try:
            with open(path, "r") as file:
                lines = file.readlines()
        except (OSError, UnicodeDecodeError) as e:
            raise ParseError(f"cannot read '{path}': {e}") from e

        graph: Graph | None = None
        for line_num, raw in enumerate(lines, start=1):
            line = self._clean(raw)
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


    def _clean(self, raw: str) -> str:
        """Remove the comment and surrounding whitespace from a line."""
        return raw.split("#", 1)[0].strip()

    def _parse_nb_drones(self, line: str, line_num: int) -> int:
        """Parse the 'nb_drones: <positive integer>' line."""
        key, sep, value = line.partition(":")
        if not sep or key.strip() != "nb_drones":
            raise ParseError("first line must be 'nb_drones: <n>'", line_num)
        try:
            nb_drones = int(value.strip())
        except ValueError as e:
            raise ParseError(f"invalid drone count '{value.strip()}'", line_num) from e
        if nb_drones <= 0:
            raise ParseError("nb_drones must be a positive integer", line_num)
        return nb_drones


    def _parse_line(self, line: str, line_num: int, graph: Graph) -> None:
        """Parse one non-empty line and add its content to the graph."""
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
        result: dict[str, str] = {}
        for item in text[1:-1].split():
            key, sep, value = item.partition("=")
            if not sep or not key or not value:
                raise ParseError(f"invalid metadata item '{item}'", line_num)
            if key not in allowed_keys:
                raise ParseError(f"unknown metadata key '{key}'", line_num)
            if key in result:
                raise ParseError(f"duplicate metadata key '{key}'", line_num)
            result[key] = value
        return result

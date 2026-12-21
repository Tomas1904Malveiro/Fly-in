from src.models.graph import Graph
import sys


class TerminalRenderer:
    """Formats simulation output with ANSI colors."""

    COLORS: dict[str, tuple[int, int, int]] = {
        "black": (0, 0, 0),
        "red": (255, 0, 0),
        "green": (0, 128, 0),
        "yellow": (255, 255, 0),
        "blue": (70, 130, 255),
        "magenta": (255, 0, 255),
        "cyan": (0, 255, 255),
        "lime": (0, 255, 0),
        "orange": (255, 165, 0),
        "purple": (160, 80, 220),
        "crimson": (220, 20, 60),
        "darked": (80, 80, 80),
        "gold": (255, 215, 0),
        "maroon": (128, 0, 0),
        "violet": (238, 130, 238),
        "darkred": (139, 0, 0),
        "brown": (165, 90, 45)
    }

    RAINBOW: list[tuple[int, int, int]] = [
        (255, 0, 0),
        (255, 127, 0),
        (255, 255, 0),
        (0, 255, 0),
        (0, 100, 255),
        (75, 0, 130),
        (148, 0, 211),
    ]

    def __init__(self, graph: Graph) -> None:
        """Store the graph to look up zone colors."""
        self.graph = graph

    def _paint(
        self, text: str, color: tuple[int, int, int]
    ) -> str:
        """Apply an RGB color to text."""
        red, green, blue = color
        return f"\033[38;2;{red};{green};{blue}m{text}\033[0m"

    def _rainbow(self, text: str) -> str:
        """Color each character with a rainbow color."""
        result: list[str] = []

        for index, character in enumerate(text):
            color = self.RAINBOW[index % len(self.RAINBOW)]
            result.append(self._paint(character, color))

        return "".join(result)

    def colorize(self, line: str) -> str:
        """Color each movement using its destination zone."""
        if not sys.stdout.isatty():
            return line

        tokens: list[str] = []

        for token in line.split():
            _, separator, label = token.partition("-")
            if not separator:
                tokens.append(token)
                continue

            zone = self.graph.zones.get(label)

            if zone is None:
                _, _, destination = label.partition("-")
                zone = self.graph.zones.get(destination)

            if zone is None or zone.color is None:
                tokens.append(token)
                continue

            name: str = zone.color.lower()

            if name == "rainbow":
                tokens.append(self._rainbow(token))
                continue

            color = self.COLORS.get(name)

            if color is None:
                tokens.append(token)
            else:
                tokens.append(self._paint(token, color))

        return " ".join(tokens)

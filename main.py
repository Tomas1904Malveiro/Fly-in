from src.models.graph import Graph
from src.parser.errors import ParseError
from src.parser.parser import MapParser
from src.scheduling.scheduler import Move, Scheduler
from src.simulation.simulation import Simulation
import sys


class FlyIn:
    """Entry point for the graphical drone simulation."""

    def run(self, argv: list[str]) -> int:
        """Run the program and return the exit code."""
        if len(argv) != 2:
            print("Usage: python main.py <map_file>", file=sys.stderr)
            return 2

        try:
            graph: Graph = MapParser().parse_file(argv[1])
        except ParseError as error:
            print(f"Error: {error}", file=sys.stderr)
            return 1

        try:
            plans: list[list[Move]] | None = Scheduler(graph).plan_all()
        except RuntimeError as error:
            print(f"Error: {error}", file=sys.stderr)
            return 1

        if plans is None:
            print("Error: no path from start to end", file=sys.stderr)
            return 1

        for line in Simulation(plans).lines():
            print(line)

        from src.assets.gui import GraphicalRenderer

        GraphicalRenderer(graph, plans).run()
        return 0


if __name__ == "__main__":
    sys.exit(FlyIn().run(sys.argv))

from src.models.graph import Graph
from src.parser.errors import ParseError
from src.parser.parser import MapParser
from src.scheduling.scheduler import Move, Scheduler
from src.simulation.simulation import Simulation
import sys


class FlyIn:
    """Command-line entry point of the project."""

    def run(self, argv: list[str]) -> int:
        """Run the program and return the exit code."""
        if len(argv) != 2:
            print("Usage: python main.py <map_file>", file=sys.stderr)
            return 2

        graph: Graph
        try:
            graph = MapParser().parse_file(argv[1])
        except ParseError as e:
            print(f"Error: {e}", file=sys.stderr)
            return 1

        plans: list[list[Move]] | None
        try:
            plans = Scheduler(graph).plan_all()
        except RuntimeError as e:
            print(f"Error: {e}", file=sys.stderr)
            return 1
        if plans is None:
            print("Error: no path from start to end", file=sys.stderr)
            return 1

        for line in Simulation(plans).lines():
            print(line)
        return 0


if __name__ == "__main__":
    sys.exit(FlyIn().run(sys.argv))

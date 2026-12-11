from src.parser.parser import MapParser
from src.parser.errors import ParseError
from src.scheduling.scheduler import Scheduler
from src.simulation.simulation import Simulation
from src.models.graph import Graph
import sys


class FlyIn:
    def run(self, argv: list[str]) -> int:
        if len(argv) != 2:
            sys.stderr.write("Must be 2 parameters")
            return 2

        try:
            MapParser.parse_file(sys.argv[1])
        except ParseError as e:
            sys.stderr.write(f"Error: {e}")
            return 1

        plans = Scheduler(Graph).plan_all()
        if plans is None:
            sys.stderr.write("no path from start to end")
            return 1

        print(Simulation(plans).lines())
        return 0


if __name__ == "__main__":
    sys.exit(FlyIn().run(sys.argv))

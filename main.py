from src.parser.parser import MapParser
from src.pathfinding.pathfinder import PathFinder

graph = MapParser().parse_file("maps/hard/01_maze_nightmare.txt")
assert graph.start is not None and graph.end is not None
path = PathFinder(graph).shortest_path(graph.start, graph.end)
print(" -> ".join(z.name for z in path or []))
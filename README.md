*This project has been created as part of the 42 curriculum by tochaves.*

# Fly-in

## Description

Fly-in is a drone routing simulation developed in Python.

The goal is to move a fleet of drones from a starting zone to a
destination zone in as few simulation turns as possible.

The network is represented as a graph containing zones and connections.
Each zone can have different movement costs and capacity constraints.

The project includes:

- A map parser with input validation.
- A graph representation implemented using Python classes.
- Pathfinding algorithms.
- A scheduler that manages drone movements and reservations.
- A turn-based simulation.
- Colored terminal output.

## Instructions

### Requirements

- Python 3.10 or later
- Make
- pip
- Python venv

### Installation

Clone the repository and enter the project directory.

Install the dependencies with

```bash
make install
```

This command creates a virtual environment and installs the
dependencies listed in `requirements.txt`.

### Run the simulation

Run the default map with

```bash
make run
```

To select another map, use

```bash
make run MAP=maps/medium/01_dead_end_trap.txt
```

You can also run the program directly using the virtual environment

```bash
. venv/bin/activate && python3 main.py maps/easy/01_linear_path.txt
```

### Debug

Run the program with Python's built-in debugger

```bash
make debug
```

To debug a specific map

```bash
make debug MAP=maps/hard/01_maze_nightmare.txt
```

### Code quality

Run the mandatory static checks

```bash
make lint
```

This runs Flake8 and mypy on the project source code.

For stricter type checking

```bash
make lint-strict
```

### Clean

Remove Python cache files and the mypy cache

```bash
make clean
```

## Map Format

Maps are text files containing the number of drones, zone definitions,
and connections.

Example

```text
nb_drones: 2

start_hub: start 0 0 [color=green]
hub: waypoint1 1 0 [color=blue]
hub: waypoint2 2 0 [color=blue]
end_hub: goal 3 0 [color=red]

connection: start-waypoint1
connection: waypoint1-waypoint2
connection: waypoint2-goal
```

### Zone types

| Type | Description |
|------|-------------|
| `normal` | A standard zone. Entering it takes one turn. |
| `blocked` | An inaccessible zone. |
| `restricted` | Entering it takes two turns. |
| `priority` | A preferred zone with a movement cost of one turn. |

### Optional metadata

| Metadata | Description |
|----------|-------------|
| `zone` | Defines the zone type. |
| `color` | Defines the visual color of the zone. |
| `max_drones` | Defines the maximum number of drones in a zone. |
| `max_link_capacity` | Defines the capacity of a connection. |

Comments start with `#`.

## Algorithm and Implementation

### Map parsing

The parser reads the map file line by line.

It validates the drone count, zone definitions, coordinates,
metadata, and connections.

The parsed information is stored in a Graph object.

### Graph representation

The graph contains Zone and Connection objects.

Connections are bidirectional. An adjacency structure provides
access to the connections associated with each zone.

Blocked zones are excluded from reachable neighbors.

### Pathfinding

The project uses Dijkstra's algorithm to find a path between the
start and end zones.

The algorithm considers movement costs when comparing paths.

Restricted zones cost two turns. Normal and priority zones cost
one turn.

When paths have the same movement cost, the pathfinder favors
paths containing more priority zones.

A priority queue is used to explore lower cost paths first.

### Drone scheduling

The scheduler plans drone movements using time and zone information.

For each drone, it searches through states containing a zone
name and a simulation turn.

A reservation table records the zones and connections already
reserved by earlier drones.

The scheduler checks these reservations before allowing a move.

When a movement cannot be performed immediately, a drone may
wait for a later turn.

Planning drones sequentially allows the scheduler to consider
previously reserved movements.

This approach aims to reduce the total number of turns while
respecting movement and capacity constraints.

The resulting schedule is not guaranteed to be globally optimal.

### Simulation

The simulation converts the planned movements into output lines.

Each line represents one turn.

Movements are formatted as

```text
D<ID>-<zone>
```

For drones traveling toward a restricted zone, the connection
name can appear in the output.

Drones that do not move during a turn are omitted.

The simulation ends when all drones have reached the goal.

## Visual Representation

The project uses colored terminal output.

Colors are based on the `color` metadata provided in the map.

ANSI escape sequences are used to display colored movements
in supported terminals.

This makes it easier to follow the zones that drones are entering.

The terminal renderer is kept in a separate module so that
output formatting remains independent of the scheduling logic.

When output is redirected to a file, colors are disabled by
the terminal renderer.

## Example

Run

```bash
make run MAP=maps/easy/01_linear_path.txt
```

Example simulation output

```text
D1-waypoint1
D1-waypoint2 D2-waypoint1
D1-goal D2-waypoint2
D2-goal
```

In this example, both drones reach the goal in four turns.

The program can also display the total number of turns separately
from the simulation output.

## Project Structure

```text
Fly-in/
├── main.py
├── Makefile
├── requirements.txt
├── README.md
├── maps/
│   ├── easy/
│   ├── medium/
│   ├── hard/
│   └── challenger/
└── src/
    ├── models/
    ├── parser/
    ├── pathfinding/
    ├── scheduling/
    └── simulation/
```

## Resources

### Documentation

- [Python heapq documentation](https://docs.python.org/3/library/heapq.html)
- [Python heapq practice](https://www.w3schools.com/python/ref_module_heapq.asp)
- [Python property documentation](https://www.geeksforgeeks.org/python/python-property-decorator-property/)
- [Python enum documentation](https://docs.python.org/3/library/enum.html)
- [Python frozenset documentation](https://www.w3schools.com/python/python_frozenset.aspl)
- [Python dataclasses documentation](https://docs.python.org/3/library/dataclasses.html)
- [Python virtual environments](https://docs.python.org/3/library/venv.html)
- [Terminal color escape sequences](https://www.rapidtables.com/web/color/RGB_Color.html)


### AI Usage

AI assistance was used during development to help with

- Understanding the project requirements.
- Discussing pathfinding and scheduling concepts.
- Reviewing code structure and type annotations.
- Understanding Flake8 and mypy errors.
- Developing the terminal color renderer.
- Preparing this README.

AI suggestions were reviewed and adapted during development.
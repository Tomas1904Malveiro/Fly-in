from src.scheduling.scheduler import Move


class Simulation:
    def __init__(self, plans: list[list[Move]]) -> None:
        self.plans = plans

    @property
    def total_turns(self) -> int:
        for plan in self.plans:
            for move in plan:
                count = Move.turn

        return count

    def turn_tokens(self) -> list[list[str]]:
        count_turns : int = self.total_turns

        for drone in count_turns:
            id = Move.turn
            label = Move.label
            count_turns.append(drone[id][label])

    def lines(self) -> list[str]:
        for line in self.turn_tokens:
            lines_list = " ".join(line, self.turn_tokens)
        return lines_list

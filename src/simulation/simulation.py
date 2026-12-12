from src.scheduling.scheduler import Move


class Simulation:
    """Turns the drone plans into the turn-by-turn output."""

    def __init__(self, plans: list[list[Move]]) -> None:
        """Store the plans (plans[0] is drone D1, plans[1] is D2...)."""
        self.plans = plans

    @property
    def total_turns(self) -> int:
        """Number of turns needed to deliver every drone."""
        total: int = 0

        for plan in self.plans:
            for move in plan:
                if move.turn > total:
                    total = move.turn
        return total

    def turn_tokens(self) -> list[list[str]]:
        """For each turn, the movements as 'D1-roof1' strings."""
        tokens: list[list[str]] = []

        for _ in range(self.total_turns):
            tokens.append([])

        drone_id: int = 0

        for plan in self.plans:
            drone_id += 1
            for move in plan:
                tokens[move.turn - 1].append(f"D{drone_id}-{move.label}")
        return tokens

    def lines(self) -> list[str]:
        """The output lines, one per turn, as the subject requires."""
        result: list[str] = []

        for tokens in self.turn_tokens():
            result.append(" ".join(tokens))
        return result

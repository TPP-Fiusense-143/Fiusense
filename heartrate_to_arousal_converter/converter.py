class Converter:
    def __init__(self):
        self.table: list[tuple[float, float, float]] = [
            (float('-inf'), 60, -4),
            (61, 64, -3),
            (65, 69, -2),
            (70, 74, -1),
            (75, 84, 0),
            (85, 90, 1),
            (91, 95, 2),
            (96, 100, 3),
            (101, float('inf'), 4)
        ]
        

    def convert(self, heart_rate: float) -> float | None:
        for lower, upper, arousal in self.table:
            if lower < heart_rate <= upper:
                return arousal/4
        return None
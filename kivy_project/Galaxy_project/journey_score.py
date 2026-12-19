"""Versioned arcade scoring, independent from Kivy and save files."""
from dataclasses import dataclass

SCORE_VERSION = "distance-turns-v1"
POINTS_PER_UNIT = 10
TURN_BONUS = 20
TOP_COUNT = 5


@dataclass(frozen=True)
class RunResult:
    distance_points: int
    turns: int
    duration_ms: int

    @property
    def score(self):
        return self.distance_points + self.turns * TURN_BONUS

    @property
    def distance(self):
        return self.distance_points / POINTS_PER_UNIT

    @property
    def turn_points(self):
        return self.turns * TURN_BONUS

    @property
    def duration(self):
        return self.duration_ms / 1000


class RunScore:
    """Only accepted simulation steps count; each completed turn counts once."""

    def __init__(self):
        self.distance = 0.0
        self.elapsed = 0.0
        self.turns = 0

    def advance(self, distance, elapsed, completed_turns):
        self.distance = distance
        self.elapsed = elapsed
        self.turns += completed_turns

    @property
    def result(self):
        return RunResult(int(self.distance * POINTS_PER_UNIT), self.turns,
                         round(self.elapsed * 1000))

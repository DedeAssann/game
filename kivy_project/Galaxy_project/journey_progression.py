"""Distance-based route stages. Generation depends on each row's own distance."""
from bisect import bisect_right

STAGE_DISTANCES = (0, 120, 300, 600, 1000)
STAGE_COUNT = len(STAGE_DISTANCES)
STAGE_FRACTIONS = (0.0, .25, .50, .75, 1.0)
TURN_LIMITS = {"Beginner": .60, "Intermediate": .75, "Advanced": .87, "Expert": .95}


def stage_at(distance):
    return max(1, bisect_right(STAGE_DISTANCES, distance))


def turn_probability(base, difficulty, distance):
    """Increase turn density without changing tile width or consecutive-turn rule."""
    limit = max(base, TURN_LIMITS[difficulty])
    return base + (limit - base) * STAGE_FRACTIONS[stage_at(distance) - 1]

"""Lifetime statistics observed from this update onwards (not inferred from top-five records)."""
from journey_score import POINTS_PER_UNIT

FIELDS = ("flights", "distance_points", "turns", "duration_ms", "best_score", "longest_distance_points")


def clean_profile(raw):
    raw = raw if isinstance(raw, dict) else {}
    return {key: raw[key] if type(raw.get(key)) is int and raw[key] >= 0 else 0
            for key in FIELDS}


def add_run(profile, result):
    profile["flights"] += 1
    profile["distance_points"] += result.distance_points
    profile["turns"] += result.turns
    profile["duration_ms"] += result.duration_ms
    profile["best_score"] = max(profile["best_score"], result.score)
    profile["longest_distance_points"] = max(profile["longest_distance_points"], result.distance_points)


def achievements(profile):
    """Progress, targets and names; derived from the same persistent totals."""
    return (
        ("First Flight", profile["flights"], 1, "Complete a flight"),
        ("Pathfinder", profile["turns"], 500, "Complete 500 turns"),
        ("Deep Space", profile["longest_distance_points"], 1000*POINTS_PER_UNIT, "Travel 1,000 u in one flight"),
        ("Voyager", profile["distance_points"], 10000*POINTS_PER_UNIT, "Travel 10,000 u in total"),
    )

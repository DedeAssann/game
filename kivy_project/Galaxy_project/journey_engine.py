"""Deterministic, resolution-independent simulation for Galaxy Journey."""
from dataclasses import dataclass
from enum import Enum
import math
import random

from journey_score import RunScore
from journey_progression import stage_at, turn_probability
from journey_motion import FLIGHT_PROFILES, forward_speed, lateral_speed_limit, lateral_step


@dataclass(frozen=True)
class Sector:
    name: str
    description: str
    accent: tuple
    sky: tuple
    planet: tuple
    speed: float
    width: float
    bend: float


SECTORS = (
    Sector("Joven", "Planetary system", (.34, .84, 1), (.025, .055, .13), (.23, .42, .72), 1.0, 1.0, .9),
    Sector("Galaxy", "Dying world", (1, .48, .3), (.12, .025, .045), (.65, .21, .16), 1.12, .95, 1.1),
    Sector("Pebble", "Debris field", (.98, .78, .43), (.075, .05, .06), (.50, .37, .25), .96, .88, 1.15),
    Sector("Network", "Digital universe", (.33, 1, .67), (.015, .09, .09), (.13, .44, .36), 1.08, .96, 1.25),
    Sector("White Dwarf", "Stellar system", (.76, .86, 1), (.055, .06, .16), (.56, .64, .83), 1.18, .98, .85),
    Sector("E-Fire", "Stellar cloud", (1, .37, .70), (.12, .026, .10), (.51, .16, .40), 1.13, .89, 1.18),
    Sector("Triangulo-P", "Abstract world", (.72, .53, 1), (.07, .035, .15), (.41, .26, .67), 1.05, .85, 1.27),
)
DIFFICULTIES = {"Beginner": (.83, 1.20), "Intermediate": (1.0, 1.0),
                "Advanced": (1.16, .88), "Expert": (1.32, .78)}
STEP = 1 / 120
CELL_WIDTH = 1.2
CELL_DEPTH = 6.0
MAX_LANE = 3
LOOKAHEAD = 65.0


class State(Enum):
    READY = "ready"
    RUNNING = "running"
    PAUSED = "paused"
    OVER = "over"


@dataclass(frozen=True)
class TileRow:
    """One row of the global grid; a turn occupies both adjacent lanes."""
    index: int
    entry: int
    exit: int

    @property
    def columns(self):
        # Exactly one cell in a straight row, two only for a one-lane turn.
        return range(min(self.entry, self.exit), max(self.entry, self.exit) + 1)


def cell_left(column):
    return (column - .5) * CELL_WIDTH


def cell_world_bounds(column, row):
    """The renderer and collision model share these exact grid coordinates."""
    return (cell_left(column), row * CELL_DEPTH,
            cell_left(column + 1), (row + 1) * CELL_DEPTH)


class Journey:
    """Seeded 4-connected route of whole grid cells, fixed-step simulation.

    A turn includes the previous lane and next lane in the same row, so the
    route never has diagonal-only connections. The width is one cell on every
    difficulty, including Beginner. Steering is continuous.
    """
    def __init__(self, sector=SECTORS[0], difficulty="Intermediate", seed=None):
        self.sector = sector
        self.difficulty = difficulty
        self.seed = seed
        self.reset()

    @property
    def corridor_tiles(self):
        return 1

    def lane_center(self, lane):
        return cell_left(lane) + self.half_width

    def reset(self):
        self.rng = random.Random(self.seed)
        self.state = State.READY
        self.distance = 0.0
        self.x = self.lane_center(0)
        self.steering = 0.0
        self.lateral_velocity = 0.0
        self.elapsed = 0.0
        self.accumulator = 0.0
        self.run_score = RunScore()
        self._rows = [TileRow(i, 0, 0) for i in range(3)]
        self._extend(LOOKAHEAD)

    @property
    def score(self):
        return self.result.score

    @property
    def result(self):
        return self.run_score.result

    @property
    def initial_speed(self):
        scale, _ = DIFFICULTIES[self.difficulty]
        return 5.2 * scale * self.sector.speed

    @property
    def cruise_speed(self):
        return FLIGHT_PROFILES[self.difficulty].cruise_speed * (.5 + .5 * self.sector.speed)

    @property
    def speed(self):
        return forward_speed(self.elapsed, self.initial_speed, self.cruise_speed,
                             FLIGHT_PROFILES[self.difficulty].ramp_seconds)

    @property
    def lateral_limit(self):
        return lateral_speed_limit(self.speed)

    @property
    def bank(self):
        """Normalized visual bank follows actual sideways motion, not key presses."""
        return max(-1., min(1., self.lateral_velocity / self.lateral_limit))

    @property
    def half_width(self):
        return .5 * CELL_WIDTH * self.corridor_tiles

    @property
    def stage(self):
        return stage_at(self.distance)

    @property
    def turn_chance(self):
        return self.turn_chance_at(self.distance)

    def turn_chance_at(self, distance):
        _, width_factor = DIFFICULTIES[self.difficulty]
        base = min(.85, .42 * self.sector.bend / (width_factor * self.sector.width))
        return turn_probability(base, self.difficulty, distance)

    def _extend(self, end):
        target = math.floor(max(0., end) / CELL_DEPTH)
        while self._rows[-1].index < target:
            prev = self._rows[-1]
            lane = prev.exit
            choices = [d for d in (-1, 1)
                       if -MAX_LANE <= lane + d <= MAX_LANE]
            # Avoid consecutive turns: the following row is a stable target.
            # Use the generated row's world distance, not player time or renderer
            # lookahead, so the same seed always produces the same route.
            chance = self.turn_chance_at((prev.index + 1) * CELL_DEPTH)
            delta = (self.rng.choice(choices) if choices and prev.entry == prev.exit
                     and self.rng.random() < chance else 0)
            self._rows.append(TileRow(prev.index + 1, lane, lane + delta))

    def row_at(self, z):
        index = math.floor(max(0., z) / CELL_DEPTH)
        self._extend(z)
        if index < self._rows[0].index:
            raise ValueError("Requested route row has already passed")
        return self._rows[index - self._rows[0].index]

    def visible_rows(self, distance=None, lookahead=LOOKAHEAD):
        if distance is None:
            distance = self.distance
        first = self.row_at(distance).index
        last = self.row_at(distance + lookahead).index
        offset = self._rows[0].index
        return tuple(self._rows[first-offset:last-offset+1])

    def path_x(self, z):
        """Center guide for tests/autopilot; not a curved rendered corridor."""
        row = self.row_at(z)
        t = min(1., max(0., (z - row.index * CELL_DEPTH) / CELL_DEPTH))
        return self.lane_center(row.entry) + (row.exit - row.entry) * CELL_WIDTH * t

    def on_track(self, x, z):
        row = self.row_at(z)
        lo = cell_left(min(row.columns))
        hi = cell_left(max(row.columns) + 1)
        return lo <= x <= hi

    def start(self):
        self.reset()
        self.state = State.RUNNING

    def pause(self):
        if self.state is State.RUNNING:
            self.state = State.PAUSED
            self.accumulator = 0.0
            self.steering = 0.0

    def resume(self):
        if self.state is State.PAUSED:
            self.state = State.RUNNING

    def advance(self, dt, steering=0.0):
        """Advance at 120 Hz regardless of rendering FPS; discard huge stalls."""
        if self.state is not State.RUNNING:
            return
        if not math.isfinite(dt) or dt <= 0:
            return
        steering = float(steering)
        self.steering = max(-1., min(1., steering)) if math.isfinite(steering) else 0.
        self.accumulator += min(dt, .25)
        while self.accumulator + 1e-10 >= STEP and self.state is State.RUNNING:
            self.accumulator = max(0., self.accumulator - STEP)
            previous_row = int(self.distance / CELL_DEPTH)
            previous_speed = self.speed
            self.elapsed += STEP
            speed = self.speed
            self.distance += (previous_speed + speed) * .5 * STEP
            previous_lateral = self.lateral_velocity
            self.lateral_velocity = lateral_step(previous_lateral, self.steering, speed, STEP)
            self.x += (previous_lateral + self.lateral_velocity) * .5 * STEP
            self._extend(self.distance + LOOKAHEAD)
            while len(self._rows) > 2 and self._rows[1].index * CELL_DEPTH < self.distance - CELL_DEPTH:
                self._rows.pop(0)
            if not self.on_track(self.x, self.distance):
                self.state = State.OVER
                self.steering = 0.0
                self.lateral_velocity = 0.0
                self.accumulator = 0.0
            else:
                # A turn is only awarded when the following row is safely entered.
                turns = 0
                next_row = int(self.distance / CELL_DEPTH)
                for index in range(previous_row, next_row):
                    row = self.row_at(index * CELL_DEPTH)
                    turns += row.entry != row.exit
                self.run_score.advance(self.distance, self.elapsed, turns)

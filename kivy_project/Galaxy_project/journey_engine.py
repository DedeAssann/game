"""Deterministic, resolution-independent simulation for Galaxy Journey."""
from dataclasses import dataclass
from enum import Enum
from bisect import bisect_right
import math
import random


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
SEGMENT = 8.0
LOOKAHEAD = 65.0


class State(Enum):
    READY = "ready"
    RUNNING = "running"
    PAUSED = "paused"
    OVER = "over"


class Journey:
    """A continuous corridor with seeded bends and a fixed simulation step.

    The ship position and the corridor are expressed in world units, not pixels.
    The path is sampled ahead of the ship to render the upcoming route.
    """
    def __init__(self, sector=SECTORS[0], difficulty="Intermediate", seed=None):
        self.sector = sector
        self.difficulty = difficulty
        self.seed = seed
        self.reset()

    def reset(self):
        self.rng = random.Random(self.seed)
        self.state = State.READY
        self.distance = 0.0
        self.x = 0.0
        self.steering = 0.0
        self.elapsed = 0.0
        self.accumulator = 0.0
        self._nodes = [(0.0, 0.0), (SEGMENT, 0.0), (2 * SEGMENT, 0.0)]
        self._extend(LOOKAHEAD)

    @property
    def score(self):
        return int(self.distance * 10)

    @property
    def speed(self):
        scale, _ = DIFFICULTIES[self.difficulty]
        return min(15.0, 5.2 * scale * self.sector.speed + self.distance * .022)

    @property
    def half_width(self):
        _, width = DIFFICULTIES[self.difficulty]
        return 0.66 * width * self.sector.width

    def _extend(self, end):
        while self._nodes[-1][0] < end + SEGMENT:
            z, x = self._nodes[-1]
            # Bounded slope/position leaves a traversable route.
            dx = self.rng.uniform(-1.25, 1.25) * self.sector.bend
            self._nodes.append((z + SEGMENT, max(-2.2, min(2.2, x + dx))))

    def path_x(self, z):
        self._extend(z)
        i = max(0, min(len(self._nodes) - 2,
                       bisect_right(self._nodes, (z, math.inf)) - 1))
        z0, x0 = self._nodes[i]
        z1, x1 = self._nodes[i + 1]
        t = max(0., min(1., (z - z0) / (z1 - z0)))
        return x0 + (x1 - x0) * t * t * (3 - 2 * t)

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
        self.steering = max(-1., min(1., float(steering)))
        self.accumulator += min(dt, .25)
        while self.accumulator + 1e-10 >= STEP and self.state is State.RUNNING:
            self.accumulator = max(0., self.accumulator - STEP)
            self.distance += self.speed * STEP
            self.elapsed += STEP
            self.x += self.steering * 3.8 * STEP
            self._extend(self.distance + LOOKAHEAD)
            while len(self._nodes) > 2 and self._nodes[1][0] < self.distance - SEGMENT:
                self._nodes.pop(0)
            if abs(self.x - self.path_x(self.distance)) > self.half_width:
                self.state = State.OVER
                self.steering = 0.0
                self.accumulator = 0.0

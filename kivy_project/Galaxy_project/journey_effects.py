"""Presentation-only effects; seeded independently of the procedural route."""
from dataclasses import dataclass
import math
import random

CRASH_DURATION = .90
STAGE_DURATION = 2.0
TURN_DURATION = .75
MAX_FLOW = 24
MAX_SPARKS = 28


@dataclass(frozen=True)
class Streak:
    x: float
    y: float
    dx: float
    dy: float
    alpha: float


@dataclass(frozen=True)
class Spark:
    x: float
    y: float
    size: float
    alpha: float


def _seeds(count, seed):
    rng = random.Random(seed)
    return tuple(tuple(rng.random() for _ in range(5)) for _ in range(count))


_FLOW = _seeds(MAX_FLOW, 371)
_EXHAUST = _seeds(18, 477)
_CRASH = _seeds(MAX_SPARKS, 617)


def speed_ratio(speed, cruise_speed):
    return min(1., max(0., speed / cruise_speed)) if cruise_speed > 0 else 0.


def flow_streaks(distance, intensity):
    """Normalized viewport streaks, outside the central flight corridor."""
    for i, (a,b,c,d,e) in enumerate(_FLOW):
        t = (a + distance * (.012 + .011*b)) % 1.
        fade = math.sin(math.pi*t)
        side = -1 if i % 2 else 1
        x = .5 + side*(.24 + .26*t)
        y = .53 + (c-.5)*(.24+.68*t)
        span = (.012+.032*t)*(.45+.55*intensity)
        yield Streak(x,y,side*span,(c-.5)*span*1.3,fade*(.07+.22*intensity))


def exhaust_sparks(elapsed, intensity, bank):
    """Ship-relative coordinates in ship-size units; no mutable particle pool."""
    for i,(a,b,c,d,e) in enumerate(_EXHAUST):
        t = (elapsed * (2.4+.8*a) + i/len(_EXHAUST)) % 1.
        x = (b-.5)*(.24+.60*t) - bank*t*.32
        y = -.38 - t*(.65+.95*intensity)
        yield Spark(x,y,.10+.16*(1-t)*c, (1-t)*(.30+.55*intensity))


def crash_sparks(age):
    t = min(1.,max(0.,age/CRASH_DURATION))
    for a,b,c,d,e in _CRASH:
        angle = math.tau*a
        radius = (1.0+3.1*b)*(.32+.68*(1-math.exp(-5*t)))
        yield Spark(math.cos(angle)*radius,math.sin(angle)*radius,
                    (.09+.17*c)*(1-.65*t), (1-t)**.8)


class FlightEffects:
    def __init__(self):
        self.reset()

    def reset(self):
        self.last_stage = 1
        self.last_turns = 0
        self.last_elapsed = 0.
        self.stage_at = None
        self.turn_at = None
        self.turn_delta = 0
        self.crash_age = None

    def observe(self, stage, turns, elapsed):
        """Return at most one audible cue per observation; stage has priority."""
        self.last_elapsed = elapsed
        cue = None
        if turns > self.last_turns:
            self.turn_delta = turns-self.last_turns
            self.turn_at = elapsed
            cue = "turn"
        if stage > self.last_stage:
            self.stage_at = elapsed
            cue = "stage"
        self.last_stage, self.last_turns = stage, turns
        return cue

    def stage_opacity(self):
        if self.stage_at is None:
            return 0.
        return min(1., max(0., (STAGE_DURATION-(self.last_elapsed-self.stage_at))/.35))

    def turn_opacity(self):
        if self.turn_at is None:
            return 0.
        return max(0.,1-(self.last_elapsed-self.turn_at)/TURN_DURATION)

    def start_crash(self):
        self.crash_age = 0.

    def advance_crash(self, dt):
        if self.crash_age is None or self.crash_age >= CRASH_DURATION:
            return False
        self.crash_age = min(CRASH_DURATION,self.crash_age+min(.1,max(0.,dt)))
        return True

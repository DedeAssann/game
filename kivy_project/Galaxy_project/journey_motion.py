"""Tunable arcade flight dynamics in world units and seconds."""
from dataclasses import dataclass
import math


@dataclass(frozen=True)
class FlightProfile:
    cruise_speed: float
    ramp_seconds: float


FLIGHT_PROFILES = {
    "Beginner": FlightProfile(10.5, 32.0),
    "Intermediate": FlightProfile(13.5, 28.0),
    "Advanced": FlightProfile(15.5, 25.0),
    "Expert": FlightProfile(17.5, 22.0),
}

LATERAL_ACCELERATION = 44.0
LATERAL_BRAKING = 68.0
LATERAL_REVERSAL = 58.0


def forward_speed(elapsed, initial_speed, cruise_speed, ramp_seconds):
    """Continuous exponential approach to the cruise limit."""
    return cruise_speed - (cruise_speed - initial_speed) * math.exp(
        -elapsed / ramp_seconds)


def lateral_speed_limit(speed):
    """Keep enough lateral authority as the forward speed grows."""
    return 3.0 + .17 * speed


def lateral_step(velocity, steering, speed, dt):
    """Accelerate towards the requested velocity, brake when released."""
    target = steering * lateral_speed_limit(speed)
    if velocity * target < 0:
        rate = LATERAL_REVERSAL
    elif abs(target) < abs(velocity):
        rate = LATERAL_BRAKING
    else:
        rate = LATERAL_ACCELERATION
    delta = target - velocity
    return velocity + max(-rate * dt, min(rate * dt, delta))

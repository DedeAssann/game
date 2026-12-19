"""Presentation-only launch/resume countdown; consumes no simulation time."""
import math


class Countdown:
    def __init__(self):
        self.remaining = 0.
        self.go_remaining = 0.

    def start(self):
        self.remaining = 3.
        self.go_remaining = 0.

    @property
    def waiting(self):
        return self.remaining > 0.

    @property
    def text(self):
        return str(math.ceil(self.remaining)) if self.waiting else "GO" if self.go_remaining > 0 else ""

    def update(self, dt):
        """Return True when the countdown ends; discard the frame's excess time."""
        if not math.isfinite(dt) or dt <= 0:
            return False
        dt = min(dt, .25)
        if self.waiting:
            self.remaining = max(0., self.remaining-dt)
            if self.remaining == 0:
                self.go_remaining = .55
                return True
        else:
            self.go_remaining = max(0.,self.go_remaining-dt)
        return False

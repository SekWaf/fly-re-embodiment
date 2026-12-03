"""Locomotor-command memory for a short crosswind return after odor loss."""

import math
from collections import deque


class PlumeReturn:
    """Estimate which side of the fly's recent track still has odor."""

    track_s = 0.5
    loss_until_s = 0.0  # older checkpoints have no pending loss

    def __init__(self):
        self.recent = deque()
        self.time_s = 0.0
        self.smelled_odor = False
        self.side = 0
        self.deadline_s = 0.0

    def step(self, dt, heading, upwind, wind_strength, odor_gate, walking_drive):
        self.time_s += dt
        velocity = walking_drive * complex(math.cos(heading), math.sin(heading))
        self.recent.append((self.time_s, velocity * dt))
        while len(self.recent) > 1 and self.recent[0][0] <= self.time_s - self.track_s + 1e-9:
            self.recent.popleft()

        if odor_gate >= 0.5:
            self.smelled_odor = True
            self.side = 0
            self.loss_until_s = 0.0
        elif odor_gate <= 0.1 and self.smelled_odor:
            self.smelled_odor = False
            self.loss_until_s = self.time_s + self.track_s
        # Keep trying while the recent track still contains pre-loss motion.
        if self.time_s < self.loss_until_s and wind_strength > 0.05:
            recent_displacement = sum(displacement for _, displacement in self.recent)
            crosswind = (recent_displacement * complex(math.cos(upwind), -math.sin(upwind))).imag
            if abs(crosswind) >= 0.01:
                self.side = -1 if crosswind > 0 else 1
                self.deadline_s = self.time_s + 2.0
                self.loss_until_s = 0.0

        if self.time_s >= self.deadline_s:
            self.side = 0
        if self.side and wind_strength > 0.05:
            return upwind + self.side * math.pi / 2
        return None

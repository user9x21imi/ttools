"""Small, terminal-native animation primitives shared by TTools TUIs."""

from __future__ import annotations

import time


class Animation:
    """A reversible, monotonic-time animation with no frame-rate assumptions."""

    def __init__(self, duration=0.3, value=0.0, now=None):
        self.duration = max(0.001, float(duration))
        self.value = max(0.0, min(1.0, float(value)))
        self._clock = now or time.monotonic
        self._started = self._clock()
        self._origin = self.value
        self._target = self.value

    @property
    def active(self):
        return self._origin != self._target

    def to(self, target, now=None):
        now = self._clock() if now is None else now
        self.value_at(now)
        self._origin = self.value
        self._target = max(0.0, min(1.0, float(target)))
        self._started = now
        return self

    def value_at(self, now=None):
        now = self._clock() if now is None else now
        if not self.active:
            return self.value
        p = max(0.0, min(1.0, (now - self._started) / self.duration))
        # Smoothstep gives a pleasant transition while remaining reversible.
        p = p * p * (3.0 - 2.0 * p)
        self.value = self._origin + (self._target - self._origin) * p
        if p >= 1.0:
            self.value = self._target
        return self.value


class FrameScheduler:
    """Adaptive scheduler: real-time deadlines, capped work, no static redraw."""

    def __init__(self, idle_fps=8.0, active_fps=30.0, now=None):
        self.idle_fps = max(1.0, float(idle_fps))
        self.active_fps = max(self.idle_fps, float(active_fps))
        self._clock = now or time.monotonic
        self._next = self._clock()
        self.frames = 0

    def due(self, now=None, active=False):
        now = self._clock() if now is None else now
        if now < self._next:
            return False
        interval = 1.0 / (self.active_fps if active else self.idle_fps)
        self._next = now + interval
        self.frames += 1
        return True

    def wait_ms(self, now=None):
        now = self._clock() if now is None else now
        return max(1, int(max(0.0, self._next - now) * 1000))


class DirtyRegions:
    """Coalesces changed terminal rectangles for callers that support partial draws."""

    def __init__(self):
        self._regions = []

    def add(self, y, x, height=1, width=1):
        if height > 0 and width > 0:
            self._regions.append((int(y), int(x), int(height), int(width)))

    def take(self):
        regions = self._regions
        self._regions = []
        return regions

    def __bool__(self):
        return bool(self._regions)

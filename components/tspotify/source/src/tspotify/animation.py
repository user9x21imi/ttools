"""Small, terminal-native animation primitives shared by TTools TUIs."""

from __future__ import annotations

import time


def display_refresh_rate(default=60.0):
    """Return the active Windows display refresh rate without adding a dependency."""
    if __import__("os").name != "nt":
        return float(default)
    try:
        import ctypes

        class DevMode(ctypes.Structure):
            _fields_ = [("_pad", ctypes.c_byte * 120), ("dmDisplayFrequency", ctypes.c_uint32)]

        mode = DevMode()
        mode._pad[0] = 0
        mode.dmDisplayFrequency = 0
        if ctypes.windll.user32.EnumDisplaySettingsW(None, -1, ctypes.byref(mode)):
            value = float(mode.dmDisplayFrequency)
            if 1 <= value <= 1000:
                return value
    except (AttributeError, OSError, TypeError):
        pass
    return float(default)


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
        return abs(self.value - self._target) > 1e-6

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
            self._origin = self._target
        return self.value


class FrameScheduler:
    """Adaptive scheduler with monitor-aware pacing and overdue-frame dropping."""

    def __init__(self, idle_fps=8.0, active_fps=None, refresh_rate=None, now=None):
        self.idle_fps = max(1.0, float(idle_fps))
        self.refresh_rate = float(refresh_rate or display_refresh_rate())
        self.active_fps = max(self.idle_fps, float(active_fps or self.refresh_rate))
        self.terminal_fps = self.active_fps
        self._clock = now or time.monotonic
        self._next = self._clock()
        self.frames = 0
        self.dropped = 0
        self.frame_time = 0.0

    def due(self, now=None, active=False):
        now = self._clock() if now is None else now
        if now < self._next:
            return False
        interval = 1.0 / (self.terminal_fps if active else self.idle_fps)
        if now - self._next > interval:
            self.dropped += 1
        self._next = now + interval
        self.frames += 1
        return True

    def observe(self, elapsed, cells=0):
        """Adapt to measured terminal work while retaining the monitor as an upper bound."""
        self.frame_time = max(0.0, float(elapsed))
        if self.frame_time <= 0:
            return
        budget = max(self.frame_time * 1.25, 1.0 / self.refresh_rate)
        measured = min(self.refresh_rate, 1.0 / budget)
        self.terminal_fps = max(self.idle_fps, min(self.active_fps, measured))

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
        regions = list(self._regions)
        self._regions = []
        merged = []
        for region in regions:
            y, x, height, width = region
            current = (y, x, y + height, x + width)
            changed = True
            while changed:
                changed = False
                for index, other in enumerate(merged):
                    oy, ox, obottom, oright = other
                    # Adjacent rectangles can be emitted as one terminal
                    # write without leaving a gap between escape sequences.
                    if not (
                        current[2] < oy
                        or obottom < current[0]
                        or current[3] < ox
                        or oright < current[1]
                    ):
                        current = (
                            min(current[0], oy),
                            min(current[1], ox),
                            max(current[2], obottom),
                            max(current[3], oright),
                        )
                        merged.pop(index)
                        changed = True
                        break
            merged.append(current)
        return [(y, x, bottom - y, right - x) for y, x, bottom, right in merged]

    def __bool__(self):
        return bool(self._regions)

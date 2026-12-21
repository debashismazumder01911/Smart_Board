"""Freehand pen, calligraphy nib, highlighter, and laser pointer tools with low-latency adaptive smoothing."""

from __future__ import annotations

import math
import time
from typing import List, Optional, Tuple

from src.canvas.objects import StrokeObject, StrokePoint


def smooth_points_chaikin(points: List[StrokePoint], passes: int = 1) -> List[StrokePoint]:
    """Apply Chaikin corner-cutting curve refinement while preserving start & end anchors."""
    if len(points) < 3 or passes <= 0:
        return points
    current = list(points)
    for _ in range(passes):
        refined: List[StrokePoint] = [current[0]]
        for i in range(len(current) - 1):
            p0 = current[i]
            p1 = current[i + 1]
            q = StrokePoint(
                0.75 * p0.x + 0.25 * p1.x,
                0.75 * p0.y + 0.25 * p1.y,
                0.75 * p0.pressure + 0.25 * p1.pressure,
            )
            r = StrokePoint(
                0.25 * p0.x + 0.75 * p1.x,
                0.25 * p0.y + 0.75 * p1.y,
                0.25 * p0.pressure + 0.75 * p1.pressure,
            )
            refined.append(q)
            refined.append(r)
        refined.append(current[-1])
        current = refined
    return current


class PenTool:
    """Builds fast, expressive, velocity-modulated and curve-refined freehand strokes."""

    def __init__(
        self,
        color: str = "#1E293B",
        width: float = 3.5,
        pen_style: str = "pen",  # "pen" | "calligraphy" | "highlighter" | "laser"
        pressure_sensitivity: bool = True,
    ) -> None:
        self.color = color
        self.width = width
        self.pen_style = pen_style
        self.pressure_sensitivity = pressure_sensitivity
        self.active_stroke: Optional[StrokeObject] = None
        self.laser_trail: List[Tuple[float, float, float]] = []  # (x, y, timestamp)
        self._filt_x: float = 0.0
        self._filt_y: float = 0.0
        self._filt_p: float = 0.8
        self._last_raw_x: float = 0.0
        self._last_raw_y: float = 0.0
        self._last_raw_p: float = 0.8

    def begin(self, x: float, y: float, pressure: float = 0.7) -> None:
        init_p = max(0.35, min(1.15, pressure)) if self.pressure_sensitivity else 0.8
        if abs(pressure - 0.7) < 1e-4 and self.pen_style == "pen":
            init_p = 0.85

        if self.pen_style == "laser":
            self.laser_trail = [(x, y, time.monotonic())]
            self.active_stroke = None
            return

        self._filt_x = x
        self._filt_y = y
        self._filt_p = init_p
        self._last_raw_x = x
        self._last_raw_y = y
        self._last_raw_p = init_p

        opacity = 0.38 if self.pen_style == "highlighter" else 1.0
        self.active_stroke = StrokeObject(
            color=self.color,
            width=self.width,
            opacity=opacity,
            pen_style=self.pen_style,
            points=[StrokePoint(x, y, init_p)],
        )

    def move(self, x: float, y: float, pressure: float = 0.7) -> bool:
        """Append low-latency smoothed point if moved enough; return True if stroke updated."""
        if self.pen_style == "laser":
            now = time.monotonic()
            self.laser_trail.append((x, y, now))
            self.laser_trail = [(lx, ly, t) for (lx, ly, t) in self.laser_trail if now - t < 1.3]
            return True

        if self.active_stroke is None or not self.active_stroke.points:
            return False

        self._last_raw_x = x
        self._last_raw_y = y

        last = self.active_stroke.points[-1]
        raw_dist = math.hypot(x - last.x, y - last.y)
        if raw_dist < 0.60:
            return False

        # Low-latency velocity-adaptive EMA:
        # Preserves tight loops/diacritics on slow letters while staying glued to fast sweeps
        if raw_dist < 3.5:
            alpha = 0.66
        elif raw_dist < 12.0:
            alpha = 0.82
        else:
            alpha = 0.94

        self._filt_x = self._filt_x + alpha * (x - self._filt_x)
        self._filt_y = self._filt_y + alpha * (y - self._filt_y)

        if not self.pressure_sensitivity:
            p_target = 0.8
        elif abs(pressure - 0.7) > 0.02:
            # Hardware stylus pressure
            p_target = max(0.35, min(1.18, pressure))
        elif self.pen_style == "pen":
            # Subtle natural velocity-based ink modulation for mouse & standard touch boards
            if raw_dist < 5.5:
                p_target = 1.03
            elif raw_dist < 15.0:
                p_target = 0.91
            else:
                p_target = 0.78
        else:
            p_target = 0.85

        self._filt_p = self._filt_p + 0.28 * (p_target - self._filt_p)
        self._last_raw_p = self._filt_p

        if math.hypot(self._filt_x - last.x, self._filt_y - last.y) < 0.50:
            return False

        self.active_stroke.points.append(StrokePoint(self._filt_x, self._filt_y, self._filt_p))
        return True

    def recent_dirty_bounds(self) -> Optional[Tuple[float, float, float, float]]:
        """Return world bounding box (min_x, min_y, max_x, max_y) around active stroke tail."""
        if self.active_stroke is None or not self.active_stroke.points:
            return None
        tail = self.active_stroke.points[-8:]
        xs = [p.x for p in tail]
        ys = [p.y for p in tail]
        pad = max(24.0, self.width * 3.2)
        return (min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad)

    def end(self) -> Optional[StrokeObject]:
        if self.pen_style == "laser":
            return None
        finished = self.active_stroke
        self.active_stroke = None
        if finished and finished.points:
            last = finished.points[-1]
            # Anchor exact pen-up position so fast endings never get clipped
            if math.hypot(self._last_raw_x - last.x, self._last_raw_y - last.y) >= 0.4:
                end_p = max(0.35, self._last_raw_p * 0.86)
                finished.points.append(StrokePoint(self._last_raw_x, self._last_raw_y, end_p))
            elif len(finished.points) >= 3 and self.pen_style == "pen":
                finished.points[-1] = StrokePoint(last.x, last.y, max(0.35, last.pressure * 0.86))

            if len(finished.points) >= 4:
                finished.points = smooth_points_chaikin(finished.points, passes=1)
            return finished
        return None

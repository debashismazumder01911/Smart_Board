"""Touchscreen multi-touch, stylus tablet pressure, and palm rejection processor."""

from __future__ import annotations

import math
import time
from dataclasses import dataclass
from typing import Optional, Tuple

from PySide6.QtCore import QEvent, QPointF
from PySide6.QtGui import QEventPoint, QPointingDevice, QTabletEvent, QTouchEvent


@dataclass
class GestureUpdate:
    """Result of a two-finger pinch-zoom / pan gesture update."""

    pan_dx: float
    pan_dy: float
    zoom_factor: float
    focal_x: float
    focal_y: float


class TouchInputProcessor:
    """
    Processes Qt6 QTouchEvent and QTabletEvent inputs for interactive smart boards.

    Features:
    - Single-finger or stylus stroke tracking
    - Two-finger pinch-to-zoom and pan
    - Palm OR 3-4+ finger Duster Eraser wiping
    - Stylus palm rejection while actively writing with a stylus
    """

    def __init__(
        self,
        palm_rejection: bool = True,
        palm_diameter_px: float = 52.0,
        palm_duster_enabled: bool = True,
    ) -> None:
        self.palm_rejection = palm_rejection
        self.palm_diameter_px = palm_diameter_px
        self.palm_duster_enabled = palm_duster_enabled
        self._last_stylus_time: float = 0.0
        self._stylus_lockout_sec: float = 0.35
        self._gesture_active: bool = False
        self._duster_active: bool = False
        self.active_duster_radius: float = 46.0
        self._prev_centroid: Optional[QPointF] = None
        self._prev_span: Optional[float] = None

    def mark_stylus_active(self) -> None:
        self._last_stylus_time = time.monotonic()

    def is_stylus_recent(self) -> bool:
        return (time.monotonic() - self._last_stylus_time) < self._stylus_lockout_sec

    def _is_large_palm_contact(self, point) -> bool:
        diam = point.ellipseDiameters()
        return diam.width() >= self.palm_diameter_px or diam.height() >= self.palm_diameter_px

    def is_palm_contact(self, point) -> bool:
        if self.is_stylus_recent():
            return self.palm_rejection and self._is_large_palm_contact(point)
        if not self.palm_rejection:
            return False
        if not self.palm_duster_enabled:
            return self._is_large_palm_contact(point)
        return False

    @staticmethod
    def extract_tablet_state(event: QTabletEvent) -> Tuple[QPointF, float, bool]:
        """Return (position, pressure 0..1, is_eraser_tip)."""
        pos = event.position()
        pressure = max(0.15, min(1.0, float(event.pressure())))
        is_eraser = event.pointerType() == QPointingDevice.PointerType.Eraser
        return pos, pressure, is_eraser

    def _compute_duster_centroid_and_radius(self, points) -> Tuple[QPointF, float]:
        xs = [pt.position().x() for pt in points]
        ys = [pt.position().y() for pt in points]
        cx = sum(xs) / len(xs)
        cy = sum(ys) / len(ys)
        if len(points) >= 3:
            spread = max(max(xs) - min(xs), max(ys) - min(ys))
            radius = max(38.0, min(92.0, spread * 0.55 + 16.0))
        else:
            diam = points[0].ellipseDiameters()
            radius = max(42.0, min(92.0, max(diam.width(), diam.height()) * 0.58))
        return QPointF(cx, cy), radius

    def process_touch_event(
        self, event: QTouchEvent
    ) -> Tuple[str, Optional[QPointF], float, Optional[GestureUpdate]]:
        """
        Interpret a QTouchEvent into one of:
        - ("ignore", None, 0.0, None)
        - ("single_begin" | "single_update" | "single_end", pos, pressure, None)
        - ("gesture_begin" | "gesture_update" | "gesture_end", None, 0.0, GestureUpdate)
        - ("duster_begin" | "duster_update", pos, duster_radius, None)
        - ("duster_end", None, 0.0, None)
        """
        ev_type = event.type()
        raw_points = event.points()

        if ev_type == QEvent.Type.TouchCancel:
            was_duster = self._duster_active
            was_gesture = self._gesture_active
            self._duster_active = False
            self._gesture_active = False
            self._prev_centroid = None
            self._prev_span = None
            if was_duster:
                return ("duster_end", None, 0.0, None)
            return ("gesture_end" if was_gesture else "single_end", None, 0.0, None)

        active_points = [
            pt for pt in raw_points if pt.state() != QEventPoint.State.Released
        ]

        if ev_type == QEvent.Type.TouchEnd or not active_points:
            was_duster = self._duster_active
            was_gesture = self._gesture_active
            self._duster_active = False
            self._gesture_active = False
            self._prev_centroid = None
            self._prev_span = None
            if was_duster:
                return ("duster_end", None, 0.0, None)
            if was_gesture:
                return ("gesture_end", None, 0.0, None)
            if raw_points:
                pt = raw_points[0]
                pressure = max(0.25, min(1.0, float(pt.pressure()) if pt.pressure() > 0 else 0.7))
                return ("single_end", pt.position(), pressure, None)
            return ("single_end", None, 0.0, None)

        # Stylus lock protects against accidental resting palm while writing with stylus
        if self.is_stylus_recent():
            return ("ignore", None, 0.0, None)

        # 3-4+ fingers OR wide palm contact activates the Duster Eraser
        has_palm_blob = any(self._is_large_palm_contact(pt) for pt in active_points)
        wants_duster = self.palm_duster_enabled and (
            len(active_points) >= 3 or has_palm_blob or self._duster_active
        )
        if wants_duster:
            pos, duster_r = self._compute_duster_centroid_and_radius(active_points)
            self.active_duster_radius = duster_r
            self._gesture_active = False
            self._prev_centroid = None
            self._prev_span = None
            if not self._duster_active:
                self._duster_active = True
                return ("duster_begin", pos, duster_r, None)
            return ("duster_update", pos, duster_r, None)

        valid_points = [pt for pt in active_points if not self.is_palm_contact(pt)]
        if not valid_points:
            return ("ignore", None, 0.0, None)

        if len(valid_points) >= 2:
            p1 = valid_points[0].position()
            p2 = valid_points[1].position()
            centroid = QPointF((p1.x() + p2.x()) * 0.5, (p1.y() + p2.y()) * 0.5)
            span = max(12.0, math.hypot(p2.x() - p1.x(), p2.y() - p1.y()))

            if not self._gesture_active or self._prev_centroid is None or self._prev_span is None:
                self._gesture_active = True
                self._prev_centroid = centroid
                self._prev_span = span
                return ("gesture_begin", None, 0.0, GestureUpdate(0.0, 0.0, 1.0, centroid.x(), centroid.y()))

            dx = centroid.x() - self._prev_centroid.x()
            dy = centroid.y() - self._prev_centroid.y()
            zoom = span / self._prev_span
            self._prev_centroid = centroid
            self._prev_span = span
            return (
                "gesture_update",
                None,
                0.0,
                GestureUpdate(dx, dy, zoom, centroid.x(), centroid.y()),
            )

        # Single touch point
        if self._gesture_active:
            return ("ignore", None, 0.0, None)

        pt = valid_points[0]
        pos = pt.position()
        pressure = max(0.25, min(1.0, float(pt.pressure()) if pt.pressure() > 0 else 0.7))

        if ev_type == QEvent.Type.TouchBegin:
            return ("single_begin", pos, pressure, None)
        return ("single_update", pos, pressure, None)

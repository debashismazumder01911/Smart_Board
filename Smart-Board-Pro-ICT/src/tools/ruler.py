"""Interactive virtual Ruler and Protractor with pen edge-snapping."""

from __future__ import annotations

import math
from typing import Optional, Tuple

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPen


class RulerOverlay:
    """
    Virtual classroom ruler supporting:
    - Dragging to reposition
    - Rotation via handle or mouse wheel
    - Edge snapping so the Pen tool draws perfectly straight lines along the ruler
    """

    def __init__(self) -> None:
        self.visible: bool = False
        self.show_protractor: bool = False
        self.cx: float = 520.0
        self.cy: float = 340.0
        self.length: float = 480.0
        self.thickness: float = 68.0
        self.angle_deg: float = 0.0
        self._dragging: bool = False
        self._rotating: bool = False
        self._drag_offset: Tuple[float, float] = (0.0, 0.0)

    def toggle(self) -> bool:
        self.visible = not self.visible
        return self.visible

    def world_to_local(self, wx: float, wy: float) -> Tuple[float, float]:
        rad = math.radians(-self.angle_deg)
        dx = wx - self.cx
        dy = wy - self.cy
        lx = dx * math.cos(rad) - dy * math.sin(rad)
        ly = dx * math.sin(rad) + dy * math.cos(rad)
        return lx, ly

    def local_to_world(self, lx: float, ly: float) -> Tuple[float, float]:
        rad = math.radians(self.angle_deg)
        wx = self.cx + lx * math.cos(rad) - ly * math.sin(rad)
        wy = self.cy + lx * math.sin(rad) + ly * math.cos(rad)
        return wx, wy

    def rotate_handle_world(self) -> Tuple[float, float]:
        return self.local_to_world(self.length * 0.5 - 24.0, 0.0)

    def hit_test(self, wx: float, wy: float) -> str:
        """Return 'rotate', 'move', or ''."""
        if not self.visible:
            return ""
        rx, ry = self.rotate_handle_world()
        if math.hypot(wx - rx, wy - ry) <= 18.0:
            return "rotate"
        lx, ly = self.world_to_local(wx, wy)
        if abs(lx) <= self.length * 0.5 and abs(ly) <= self.thickness * 0.5:
            return "move"
        return ""

    def snap_point_to_edge(self, wx: float, wy: float, threshold: float = 20.0) -> Optional[Tuple[float, float]]:
        """If (wx, wy) is near the top or bottom ruler edge, project onto that edge."""
        if not self.visible:
            return None
        lx, ly = self.world_to_local(wx, wy)
        if abs(lx) > self.length * 0.5 + 16.0:
            return None
        top_y = -self.thickness * 0.5
        bot_y = self.thickness * 0.5
        if abs(ly - top_y) <= threshold:
            return self.local_to_world(max(-self.length * 0.5, min(self.length * 0.5, lx)), top_y)
        if abs(ly - bot_y) <= threshold:
            return self.local_to_world(max(-self.length * 0.5, min(self.length * 0.5, lx)), bot_y)
        return None

    def begin_drag(self, wx: float, wy: float) -> bool:
        hit = self.hit_test(wx, wy)
        if not hit:
            return False
        if hit == "rotate":
            self._rotating = True
        else:
            self._dragging = True
            self._drag_offset = (wx - self.cx, wy - self.cy)
        return True

    def update_drag(self, wx: float, wy: float) -> bool:
        if self._rotating:
            self.angle_deg = math.degrees(math.atan2(wy - self.cy, wx - self.cx))
            return True
        if self._dragging:
            self.cx = wx - self._drag_offset[0]
            self.cy = wy - self._drag_offset[1]
            return True
        return False

    def end_drag(self) -> None:
        self._dragging = False
        self._rotating = False

    def render(self, painter: QPainter) -> None:
        if not self.visible:
            return
        painter.save()
        painter.translate(self.cx, self.cy)
        painter.rotate(self.angle_deg)

        half_l = self.length * 0.5
        half_t = self.thickness * 0.5
        rect = QRectF(-half_l, -half_t, self.length, self.thickness)

        # Translucent acrylic ruler body
        painter.setPen(QPen(QColor("#0284C7"), 1.5))
        painter.setBrush(QBrush(QColor(224, 242, 254, 195)))
        painter.drawRoundedRect(rect, 6.0, 6.0)

        # Millimeter / Centimeter ticks along top edge (38px per cm at 96dpi)
        px_per_cm = 38.0
        px_per_mm = px_per_cm / 10.0
        painter.setPen(QPen(QColor("#0F172A"), 1.0))
        painter.setFont(QFont("JetBrains Mono", 8))

        total_mm = int((self.length - 20.0) / px_per_mm)
        start_x = -half_l + 10.0
        for mm in range(total_mm + 1):
            tx = start_x + mm * px_per_mm
            if mm % 10 == 0:
                tick_h = 18.0
                painter.drawText(QPointF(tx - 4.0, -half_t + 30.0), str(mm // 10))
            elif mm % 5 == 0:
                tick_h = 13.0
            else:
                tick_h = 8.0
            painter.drawLine(QPointF(tx, -half_t), QPointF(tx, -half_t + tick_h))

        # Angle readout & rotation handle
        painter.setPen(QPen(QColor("#0369A1")))
        painter.drawText(
            QRectF(-60, 4, 120, 22),
            Qt.AlignmentFlag.AlignCenter,
            f"{self.angle_deg % 360:.1f}°",
        )
        painter.setPen(QPen(QColor("#0284C7"), 1.5))
        painter.setBrush(QBrush(QColor("#FFFFFF")))
        painter.drawEllipse(QPointF(half_l - 24.0, 0.0), 10.0, 10.0)

        # Optional attached protractor arc
        if self.show_protractor:
            pr = 130.0
            arc_rect = QRectF(-pr, -half_t - pr, pr * 2.0, pr * 2.0)
            painter.setBrush(QBrush(QColor(240, 249, 255, 130)))
            painter.setPen(QPen(QColor("#0284C7"), 1.2))
            painter.drawPie(arc_rect, 0, 180 * 16)
            for deg in range(0, 181, 15):
                rad = math.radians(deg)
                x_out = pr * math.cos(rad)
                y_out = -half_t - pr * math.sin(rad)
                x_in = (pr - 12.0) * math.cos(rad)
                y_in = -half_t - (pr - 12.0) * math.sin(rad)
                painter.drawLine(QPointF(x_in, y_in), QPointF(x_out, y_out))

        painter.restore()

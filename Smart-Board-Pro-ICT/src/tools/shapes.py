"""Interactive geometric and ICT diagram shape creation tool."""

from __future__ import annotations

import math
from typing import Optional

from src.canvas.objects import ShapeObject


SHAPE_KINDS = [
    ("rectangle", "Rectangle"),
    ("rounded_rect", "Rounded Box"),
    ("ellipse", "Circle / Ellipse"),
    ("line", "Straight Line"),
    ("arrow", "Arrow"),
    ("double_arrow", "Double Arrow"),
    ("triangle", "Triangle"),
    ("right_triangle", "Right Triangle"),
    ("diamond", "Decision (Diamond)"),
    ("parallelogram", "Input/Output"),
    ("cylinder", "Database (Cylinder)"),
    ("coordinate_axes", "XY Coordinate Graph"),
]


class ShapeTool:
    """Rubber-band shape builder with optional proportional/angle lock."""

    def __init__(
        self,
        shape_kind: str = "rectangle",
        stroke_color: str = "#1E293B",
        fill_color: str = "",
        stroke_width: float = 2.5,
        dashed: bool = False,
    ) -> None:
        self.shape_kind = shape_kind
        self.stroke_color = stroke_color
        self.fill_color = fill_color
        self.stroke_width = stroke_width
        self.dashed = dashed
        self.preview_shape: Optional[ShapeObject] = None

    def begin(self, x: float, y: float) -> None:
        self.preview_shape = ShapeObject(
            shape_kind=self.shape_kind,
            x1=x,
            y1=y,
            x2=x,
            y2=y,
            stroke_color=self.stroke_color,
            fill_color=self.fill_color,
            stroke_width=self.stroke_width,
            dashed=self.dashed,
        )

    def move(self, x: float, y: float, constrain: bool = False) -> None:
        if self.preview_shape is None:
            return
        if constrain:
            dx = x - self.preview_shape.x1
            dy = y - self.preview_shape.y1
            if self.shape_kind in {"line", "arrow", "double_arrow"}:
                angle = math.atan2(dy, dx)
                snapped = round(angle / (math.pi / 4)) * (math.pi / 4)
                dist = math.hypot(dx, dy)
                x = self.preview_shape.x1 + dist * math.cos(snapped)
                y = self.preview_shape.y1 + dist * math.sin(snapped)
            else:
                side = max(abs(dx), abs(dy))
                x = self.preview_shape.x1 + math.copysign(side, dx or 1.0)
                y = self.preview_shape.y1 + math.copysign(side, dy or 1.0)
        self.preview_shape.x2 = x
        self.preview_shape.y2 = y

    def end(self) -> Optional[ShapeObject]:
        shape = self.preview_shape
        self.preview_shape = None
        if shape is None:
            return None
        if math.hypot(shape.x2 - shape.x1, shape.y2 - shape.y1) < 6.0:
            return None
        return shape

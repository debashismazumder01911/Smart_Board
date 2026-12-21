"""Serializable vector and media board objects with hit-testing and geometry helpers."""

from __future__ import annotations

import math
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple


RectF = Tuple[float, float, float, float]  # (x, y, width, height)


def _new_id() -> str:
    return uuid.uuid4().hex[:12]


def point_to_segment_distance(
    px: float, py: float, x1: float, y1: float, x2: float, y2: float
) -> float:
    """Compute minimum Euclidean distance from point (px, py) to segment (x1,y1)-(x2,y2)."""
    dx = x2 - x1
    dy = y2 - y1
    length_sq = dx * dx + dy * dy
    if length_sq <= 1e-9:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / length_sq))
    proj_x = x1 + t * dx
    proj_y = y1 + t * dy
    return math.hypot(px - proj_x, py - proj_y)


@dataclass
class StrokePoint:
    x: float
    y: float
    pressure: float = 0.7

    def to_list(self) -> List[float]:
        return [round(self.x, 2), round(self.y, 2), round(self.pressure, 3)]

    @classmethod
    def from_list(cls, raw: List[float]) -> "StrokePoint":
        if len(raw) >= 3:
            return cls(float(raw[0]), float(raw[1]), float(raw[2]))
        return cls(float(raw[0]), float(raw[1]), 0.7)


@dataclass
class BoardObject:
    """Base class for all canvas items."""

    obj_id: str = field(default_factory=_new_id)
    obj_type: str = "base"
    locked: bool = False
    z_index: int = 0

    def bounding_rect(self) -> RectF:
        return (0.0, 0.0, 0.0, 0.0)

    def contains_point(self, x: float, y: float, tolerance: float = 8.0) -> bool:
        bx, by, bw, bh = self.bounding_rect()
        return (bx - tolerance <= x <= bx + bw + tolerance) and (
            by - tolerance <= y <= by + bh + tolerance
        )

    def translate(self, dx: float, dy: float) -> None:
        raise NotImplementedError

    def to_dict(self) -> Dict[str, Any]:
        raise NotImplementedError

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BoardObject":
        kind = data.get("obj_type", "")
        mapping = {
            "stroke": StrokeObject,
            "shape": ShapeObject,
            "text": TextObject,
            "image": ImageObject,
            "ict_card": ICTCardObject,
        }
        target = mapping.get(kind)
        if target is None:
            raise ValueError(f"Unknown board object type: {kind!r}")
        return target.from_dict(data)


@dataclass
class StrokeObject(BoardObject):
    """Freehand pen, calligraphy, or highlighter stroke."""

    obj_type: str = "stroke"
    points: List[StrokePoint] = field(default_factory=list)
    color: str = "#1E293B"
    width: float = 3.5
    opacity: float = 1.0
    pen_style: str = "pen"  # "pen" | "calligraphy" | "highlighter"

    def bounding_rect(self) -> RectF:
        if not self.points:
            return (0.0, 0.0, 0.0, 0.0)
        xs = [p.x for p in self.points]
        ys = [p.y for p in self.points]
        pad = max(2.0, self.width * 0.75)
        min_x, max_x = min(xs) - pad, max(xs) + pad
        min_y, max_y = min(ys) - pad, max(ys) + pad
        return (min_x, min_y, max_x - min_x, max_y - min_y)

    def contains_point(self, x: float, y: float, tolerance: float = 10.0) -> bool:
        if not self.points:
            return False
        hit_dist = max(tolerance, self.width * 0.65 + 4.0)
        if len(self.points) == 1:
            p = self.points[0]
            return math.hypot(x - p.x, y - p.y) <= hit_dist
        for i in range(len(self.points) - 1):
            p1, p2 = self.points[i], self.points[i + 1]
            if point_to_segment_distance(x, y, p1.x, p1.y, p2.x, p2.y) <= hit_dist:
                return True
        return False

    def split_by_eraser(self, cx: float, cy: float, radius: float) -> Optional[List["StrokeObject"]]:
        """
        Split this stroke by removing points inside (cx, cy, radius).
        Returns None if the stroke is untouched, [] if completely erased,
        or a list of remaining StrokeObject fragments.
        """
        if not self.points:
            return None
        hit_any = False
        fragments: List[List[StrokePoint]] = []
        current: List[StrokePoint] = []
        eff_r = radius + self.width * 0.35

        for pt in self.points:
            if math.hypot(pt.x - cx, pt.y - cy) <= eff_r:
                hit_any = True
                if len(current) >= 2:
                    fragments.append(current)
                current = []
            else:
                current.append(StrokePoint(pt.x, pt.y, pt.pressure))
        if len(current) >= 2:
            fragments.append(current)
        elif len(current) == 1 and not hit_any:
            fragments.append(current)

        if not hit_any:
            return None

        result: List[StrokeObject] = []
        for frag in fragments:
            result.append(
                StrokeObject(
                    color=self.color,
                    width=self.width,
                    opacity=self.opacity,
                    pen_style=self.pen_style,
                    points=frag,
                    z_index=self.z_index,
                )
            )
        return result

    @staticmethod
    def _clip_segment_rect_t(
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        rx1: float,
        ry1: float,
        rx2: float,
        ry2: float,
    ) -> Optional[Tuple[float, float]]:
        """Return (t_enter, t_exit) in [0, 1] where segment (x1,y1)->(x2,y2) lies inside rect, or None."""
        dx = x2 - x1
        dy = y2 - y1
        t0, t1 = 0.0, 1.0
        for p, q in (
            (-dx, x1 - rx1),
            (dx, rx2 - x1),
            (-dy, y1 - ry1),
            (dy, ry2 - y1),
        ):
            if abs(p) <= 1e-12:
                if q < 0.0:
                    return None
            else:
                r = q / p
                if p < 0.0:
                    if r > t1:
                        return None
                    if r > t0:
                        t0 = r
                else:
                    if r < t0:
                        return None
                    if r < t1:
                        t1 = r
        return (t0, t1)

    def split_by_rect(
        self, rx1: float, ry1: float, rx2: float, ry2: float
    ) -> Optional[List["StrokeObject"]]:
        """
        Erase the exact portion of this stroke intersecting [rx1, rx2] x [ry1, ry2].
        Returns None if untouched, [] if completely erased, or remaining StrokeObject fragments.
        """
        if not self.points:
            return None
        min_x, max_x = min(rx1, rx2), max(rx1, rx2)
        min_y, max_y = min(ry1, ry2), max(ry1, ry2)

        bx, by, bw, bh = self.bounding_rect()
        if bx > max_x or bx + bw < min_x or by > max_y or by + bh < min_y:
            return None

        def _inside(pt: StrokePoint) -> bool:
            return min_x <= pt.x <= max_x and min_y <= pt.y <= max_y

        def _interp(a: StrokePoint, b: StrokePoint, t: float) -> StrokePoint:
            return StrokePoint(
                a.x + (b.x - a.x) * t,
                a.y + (b.y - a.y) * t,
                a.pressure + (b.pressure - a.pressure) * t,
            )

        if len(self.points) == 1:
            return [] if _inside(self.points[0]) else None

        hit_any = False
        fragments: List[List[StrokePoint]] = []
        current: List[StrokePoint] = []
        if not _inside(self.points[0]):
            current.append(StrokePoint(self.points[0].x, self.points[0].y, self.points[0].pressure))
        else:
            hit_any = True

        for i in range(len(self.points) - 1):
            p1 = self.points[i]
            p2 = self.points[i + 1]
            in1 = _inside(p1)
            in2 = _inside(p2)

            clipped = self._clip_segment_rect_t(p1.x, p1.y, p2.x, p2.y, min_x, min_y, max_x, max_y)
            if clipped is None:
                # Entirely outside rect
                if not current:
                    current.append(StrokePoint(p1.x, p1.y, p1.pressure))
                current.append(StrokePoint(p2.x, p2.y, p2.pressure))
                continue

            hit_any = True
            t_enter, t_exit = clipped

            if in1 and in2:
                if len(current) >= 2:
                    fragments.append(current)
                current = []
            elif (not in1) and in2:
                if t_enter > 1e-4:
                    current.append(_interp(p1, p2, t_enter))
                if len(current) >= 2:
                    fragments.append(current)
                current = []
            elif in1 and (not in2):
                if t_exit < 1.0 - 1e-4:
                    current = [_interp(p1, p2, t_exit), StrokePoint(p2.x, p2.y, p2.pressure)]
                else:
                    current = []
            else:
                # Both endpoints outside, segment crosses through selection rect
                if t_enter > 1e-4:
                    current.append(_interp(p1, p2, t_enter))
                if len(current) >= 2:
                    fragments.append(current)
                current = []
                if t_exit < 1.0 - 1e-4:
                    current = [_interp(p1, p2, t_exit), StrokePoint(p2.x, p2.y, p2.pressure)]

        if len(current) >= 2:
            fragments.append(current)

        if not hit_any:
            return None

        return [
            StrokeObject(
                color=self.color,
                width=self.width,
                opacity=self.opacity,
                pen_style=self.pen_style,
                points=frag,
                z_index=self.z_index,
            )
            for frag in fragments
        ]

    def translate(self, dx: float, dy: float) -> None:
        for pt in self.points:
            pt.x += dx
            pt.y += dy

    def to_dict(self) -> Dict[str, Any]:
        return {
            "obj_id": self.obj_id,
            "obj_type": "stroke",
            "locked": self.locked,
            "z_index": self.z_index,
            "color": self.color,
            "width": self.width,
            "opacity": self.opacity,
            "pen_style": self.pen_style,
            "points": [p.to_list() for p in self.points],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "StrokeObject":
        return cls(
            obj_id=data.get("obj_id", _new_id()),
            locked=bool(data.get("locked", False)),
            z_index=int(data.get("z_index", 0)),
            color=str(data.get("color", "#1E293B")),
            width=float(data.get("width", 3.5)),
            opacity=float(data.get("opacity", 1.0)),
            pen_style=str(data.get("pen_style", "pen")),
            points=[StrokePoint.from_list(p) for p in data.get("points", [])],
        )


@dataclass
class ShapeObject(BoardObject):
    """Geometric and ICT diagram shapes."""

    obj_type: str = "shape"
    shape_kind: str = "rectangle"
    # Supported: line, arrow, double_arrow, rectangle, rounded_rect, ellipse,
    # triangle, right_triangle, diamond, parallelogram, cylinder, coordinate_axes
    x1: float = 0.0
    y1: float = 0.0
    x2: float = 100.0
    y2: float = 80.0
    stroke_color: str = "#1E293B"
    fill_color: str = ""  # Empty means transparent
    stroke_width: float = 2.5
    dashed: bool = False

    def bounding_rect(self) -> RectF:
        min_x = min(self.x1, self.x2)
        min_y = min(self.y1, self.y2)
        w = abs(self.x2 - self.x1)
        h = abs(self.y2 - self.y1)
        pad = max(4.0, self.stroke_width)
        return (min_x - pad, min_y - pad, w + 2 * pad, h + 2 * pad)

    def contains_point(self, x: float, y: float, tolerance: float = 10.0) -> bool:
        if self.shape_kind in {"line", "arrow", "double_arrow"}:
            return (
                point_to_segment_distance(x, y, self.x1, self.y1, self.x2, self.y2)
                <= max(tolerance, self.stroke_width + 4.0)
            )
        return super().contains_point(x, y, tolerance=tolerance)

    def translate(self, dx: float, dy: float) -> None:
        self.x1 += dx
        self.y1 += dy
        self.x2 += dx
        self.y2 += dy

    def to_dict(self) -> Dict[str, Any]:
        return {
            "obj_id": self.obj_id,
            "obj_type": "shape",
            "locked": self.locked,
            "z_index": self.z_index,
            "shape_kind": self.shape_kind,
            "x1": round(self.x1, 2),
            "y1": round(self.y1, 2),
            "x2": round(self.x2, 2),
            "y2": round(self.y2, 2),
            "stroke_color": self.stroke_color,
            "fill_color": self.fill_color,
            "stroke_width": self.stroke_width,
            "dashed": self.dashed,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ShapeObject":
        return cls(
            obj_id=data.get("obj_id", _new_id()),
            locked=bool(data.get("locked", False)),
            z_index=int(data.get("z_index", 0)),
            shape_kind=str(data.get("shape_kind", "rectangle")),
            x1=float(data.get("x1", 0.0)),
            y1=float(data.get("y1", 0.0)),
            x2=float(data.get("x2", 100.0)),
            y2=float(data.get("y2", 80.0)),
            stroke_color=str(data.get("stroke_color", "#1E293B")),
            fill_color=str(data.get("fill_color", "")),
            stroke_width=float(data.get("stroke_width", 2.5)),
            dashed=bool(data.get("dashed", False)),
        )


@dataclass
class TextObject(BoardObject):
    """Unicode text box supporting Bangla and English scripts."""

    obj_type: str = "text"
    x: float = 0.0
    y: float = 0.0
    width: float = 360.0
    height: float = 90.0
    text: str = ""
    color: str = "#0F172A"
    font_family: str = "Nirmala UI"
    font_size: int = 24
    bold: bool = False
    italic: bool = False
    background_color: str = ""

    def bounding_rect(self) -> RectF:
        return (self.x, self.y, max(80.0, self.width), max(36.0, self.height))

    def translate(self, dx: float, dy: float) -> None:
        self.x += dx
        self.y += dy

    def to_dict(self) -> Dict[str, Any]:
        return {
            "obj_id": self.obj_id,
            "obj_type": "text",
            "locked": self.locked,
            "z_index": self.z_index,
            "x": round(self.x, 2),
            "y": round(self.y, 2),
            "width": round(self.width, 2),
            "height": round(self.height, 2),
            "text": self.text,
            "color": self.color,
            "font_family": self.font_family,
            "font_size": self.font_size,
            "bold": self.bold,
            "italic": self.italic,
            "background_color": self.background_color,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TextObject":
        return cls(
            obj_id=data.get("obj_id", _new_id()),
            locked=bool(data.get("locked", False)),
            z_index=int(data.get("z_index", 0)),
            x=float(data.get("x", 0.0)),
            y=float(data.get("y", 0.0)),
            width=float(data.get("width", 360.0)),
            height=float(data.get("height", 90.0)),
            text=str(data.get("text", "")),
            color=str(data.get("color", "#0F172A")),
            font_family=str(data.get("font_family", "Nirmala UI")),
            font_size=int(data.get("font_size", 24)),
            bold=bool(data.get("bold", False)),
            italic=bool(data.get("italic", False)),
            background_color=str(data.get("background_color", "")),
        )


@dataclass
class ImageObject(BoardObject):
    """Embedded raster image stored as base64 PNG/JPEG inside the project."""

    obj_type: str = "image"
    x: float = 0.0
    y: float = 0.0
    width: float = 320.0
    height: float = 240.0
    image_base64: str = ""
    mime_type: str = "image/png"
    caption: str = ""

    def bounding_rect(self) -> RectF:
        return (self.x, self.y, max(32.0, self.width), max(32.0, self.height))

    def translate(self, dx: float, dy: float) -> None:
        self.x += dx
        self.y += dy

    def to_dict(self) -> Dict[str, Any]:
        return {
            "obj_id": self.obj_id,
            "obj_type": "image",
            "locked": self.locked,
            "z_index": self.z_index,
            "x": round(self.x, 2),
            "y": round(self.y, 2),
            "width": round(self.width, 2),
            "height": round(self.height, 2),
            "image_base64": self.image_base64,
            "mime_type": self.mime_type,
            "caption": self.caption,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ImageObject":
        return cls(
            obj_id=data.get("obj_id", _new_id()),
            locked=bool(data.get("locked", False)),
            z_index=int(data.get("z_index", 0)),
            x=float(data.get("x", 0.0)),
            y=float(data.get("y", 0.0)),
            width=float(data.get("width", 320.0)),
            height=float(data.get("height", 240.0)),
            image_base64=str(data.get("image_base64", "")),
            mime_type=str(data.get("mime_type", "image/png")),
            caption=str(data.get("caption", "")),
        )


@dataclass
class ICTCardObject(BoardObject):
    """Structured ICT educational card placed onto the whiteboard from ICT Lab modules."""

    obj_type: str = "ict_card"
    x: float = 100.0
    y: float = 100.0
    width: float = 440.0
    height: float = 260.0
    title: str = "ICT Output"
    category: str = "number_system"  # number_system | truth_table | flowchart | sql | code
    headers: List[str] = field(default_factory=list)
    rows: List[List[str]] = field(default_factory=list)
    body_text: str = ""
    accent_color: str = "#0284C7"

    def bounding_rect(self) -> RectF:
        return (self.x, self.y, max(200.0, self.width), max(120.0, self.height))

    def translate(self, dx: float, dy: float) -> None:
        self.x += dx
        self.y += dy

    def to_dict(self) -> Dict[str, Any]:
        return {
            "obj_id": self.obj_id,
            "obj_type": "ict_card",
            "locked": self.locked,
            "z_index": self.z_index,
            "x": round(self.x, 2),
            "y": round(self.y, 2),
            "width": round(self.width, 2),
            "height": round(self.height, 2),
            "title": self.title,
            "category": self.category,
            "headers": list(self.headers),
            "rows": [list(r) for r in self.rows],
            "body_text": self.body_text,
            "accent_color": self.accent_color,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ICTCardObject":
        return cls(
            obj_id=data.get("obj_id", _new_id()),
            locked=bool(data.get("locked", False)),
            z_index=int(data.get("z_index", 0)),
            x=float(data.get("x", 100.0)),
            y=float(data.get("y", 100.0)),
            width=float(data.get("width", 440.0)),
            height=float(data.get("height", 260.0)),
            title=str(data.get("title", "ICT Output")),
            category=str(data.get("category", "number_system")),
            headers=[str(h) for h in data.get("headers", [])],
            rows=[[str(cell) for cell in r] for r in data.get("rows", [])],
            body_text=str(data.get("body_text", "")),
            accent_color=str(data.get("accent_color", "#0284C7")),
        )

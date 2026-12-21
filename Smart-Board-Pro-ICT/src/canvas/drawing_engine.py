"""Vector rendering engine and Undo/Redo command stack for Smart Board Pro ICT."""

from __future__ import annotations

import base64
import copy
import math
from typing import Dict, List, Optional, Tuple

from PySide6.QtCore import QLineF, QPointF, QRectF, Qt
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QImage,
    QPainter,
    QPainterPath,
    QPen,
    QPolygonF,
)

from src.canvas.commands import (
    AddObjectCommand,
    BoardCommand,
    ClearObjectsCommand,
    CommandStack,
    MoveObjectsCommand,
    RemoveObjectsCommand,
    ReplaceObjectsCommand,
    UpdateObjectCommand,
)
from src.canvas.objects import (
    BoardObject,
    ICTCardObject,
    ImageObject,
    ShapeObject,
    StrokeObject,
    TextObject,
)
from src.pages.page_manager import get_background_spec


class DrawingEngine:
    """Stateless high-DPI vector renderer for Smart Board Pro ICT."""

    def __init__(self) -> None:
        self._image_cache: Dict[str, QImage] = {}
        self._stroke_path_cache: Dict[Tuple[str, int], QPainterPath] = {}
        self._bucket_path_cache: Dict[Tuple[str, int], List[Tuple[float, QPainterPath]]] = {}

    def render_background(
        self,
        painter: QPainter,
        width: float,
        height: float,
        style: str = "slate_blue",
        grid_size: int = 32,
        pan_x: float = 0.0,
        pan_y: float = 0.0,
        zoom: float = 1.0,
    ) -> None:
        _key, _label, fill_hex, line_hex, is_dark, pattern = get_background_spec(style)
        bg_color = QColor(fill_hex)
        line_color = QColor(255, 255, 255, 24) if is_dark else QColor(line_hex)

        painter.fillRect(QRectF(0, 0, width, height), bg_color)
        if pattern == "solid":
            return

        step = max(10.0, grid_size * zoom)
        offset_x = pan_x % step
        offset_y = pan_y % step

        if pattern == "grid":
            painter.setPen(QPen(line_color, 1.0))
            grid_lines: List[QLineF] = []
            x = offset_x
            while x < width:
                grid_lines.append(QLineF(x, 0, x, height))
                x += step
            y = offset_y
            while y < height:
                grid_lines.append(QLineF(0, y, width, y))
                y += step
            if grid_lines:
                painter.drawLines(grid_lines)
        elif pattern == "lined":
            painter.setPen(QPen(line_color, 1.0))
            note_lines: List[QLineF] = []
            y = offset_y
            while y < height:
                note_lines.append(QLineF(0, y, width, y))
                y += step
            if note_lines:
                painter.drawLines(note_lines)
            margin_x = pan_x + 96.0 * zoom
            if 0 <= margin_x <= width:
                painter.setPen(QPen(QColor("#FCA5A5"), 1.5))
                painter.drawLine(QPointF(margin_x, 0), QPointF(margin_x, height))
        elif pattern == "dot_grid":
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(line_color))
            r = max(1.0, 1.4 * zoom)
            x = offset_x
            while x < width:
                y = offset_y
                while y < height:
                    painter.drawEllipse(QPointF(x, y), r, r)
                    y += step
                x += step

    def render_object(self, painter: QPainter, obj: BoardObject, cache_path: bool = True) -> None:
        painter.save()
        if isinstance(obj, StrokeObject):
            self._render_stroke(painter, obj, cache_path=cache_path)
        elif isinstance(obj, ShapeObject):
            self._render_shape(painter, obj)
        elif isinstance(obj, TextObject):
            self._render_text(painter, obj)
        elif isinstance(obj, ImageObject):
            self._render_image(painter, obj)
        elif isinstance(obj, ICTCardObject):
            self._render_ict_card(painter, obj)
        painter.restore()

    def _build_stroke_path(self, stroke: StrokeObject) -> QPainterPath:
        pts = stroke.points
        path = QPainterPath()
        path.moveTo(pts[0].x, pts[0].y)
        for i in range(1, len(pts) - 1):
            mid_x = (pts[i].x + pts[i + 1].x) * 0.5
            mid_y = (pts[i].y + pts[i + 1].y) * 0.5
            path.quadTo(pts[i].x, pts[i].y, mid_x, mid_y)
        path.lineTo(pts[-1].x, pts[-1].y)
        return path

    def _build_bucketed_pen_paths(self, stroke: StrokeObject) -> List[Tuple[float, QPainterPath]]:
        """Group quadratic Bezier curve segments into 8 smooth width buckets for ultra-crisp letter contours."""
        pts = stroke.points
        scales = (0.82, 0.87, 0.92, 0.96, 1.00, 1.04, 1.08, 1.12)
        n_buckets = len(scales)
        buckets: List[QPainterPath] = [QPainterPath() for _ in scales]

        def _target_bucket(pressure: float) -> int:
            p_norm = max(0.0, min(1.0, (pressure - 0.70) / 0.40))
            return min(n_buckets - 1, max(0, int(p_norm * (n_buckets - 0.01))))

        prev_x, prev_y = pts[0].x, pts[0].y
        cur_idx = _target_bucket(pts[0].pressure)
        for i in range(1, len(pts) - 1):
            mid_x = (pts[i].x + pts[i + 1].x) * 0.5
            mid_y = (pts[i].y + pts[i + 1].y) * 0.5
            target_idx = _target_bucket(pts[i].pressure)
            if target_idx > cur_idx:
                cur_idx += 1
            elif target_idx < cur_idx:
                cur_idx -= 1
            b_path = buckets[cur_idx]
            b_path.moveTo(prev_x, prev_y)
            b_path.quadTo(pts[i].x, pts[i].y, mid_x, mid_y)
            prev_x, prev_y = mid_x, mid_y

        last_target = _target_bucket(pts[-1].pressure)
        if last_target > cur_idx:
            cur_idx += 1
        elif last_target < cur_idx:
            cur_idx -= 1
        buckets[cur_idx].moveTo(prev_x, prev_y)
        buckets[cur_idx].lineTo(pts[-1].x, pts[-1].y)

        return [
            (max(0.75, stroke.width * scales[idx]), path)
            for idx, path in enumerate(buckets)
            if not path.isEmpty()
        ]

    def _render_stroke(
        self, painter: QPainter, stroke: StrokeObject, cache_path: bool = True
    ) -> None:
        pts = stroke.points
        if not pts:
            return

        color = QColor(stroke.color)
        if stroke.pen_style == "highlighter":
            color.setAlphaF(min(0.42, stroke.opacity))
            cap = Qt.PenCapStyle.FlatCap
        else:
            color.setAlphaF(max(0.05, min(1.0, stroke.opacity)))
            cap = Qt.PenCapStyle.RoundCap

        if len(pts) == 1:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(color))
            r = max(1.0, stroke.width * 0.5 * pts[0].pressure)
            painter.drawEllipse(QPointF(pts[0].x, pts[0].y), r, r)
            return

        if stroke.pen_style == "calligraphy":
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(color))
            nib_w = stroke.width * 1.4
            nib_h = stroke.width * 0.45
            angle = math.radians(35.0)
            dx_n = math.cos(angle) * nib_w * 0.5
            dy_n = math.sin(angle) * nib_h * 0.5
            for i in range(len(pts) - 1):
                p1, p2 = pts[i], pts[i + 1]
                poly = QPolygonF(
                    [
                        QPointF(p1.x - dx_n, p1.y + dy_n),
                        QPointF(p1.x + dx_n, p1.y - dy_n),
                        QPointF(p2.x + dx_n, p2.y - dy_n),
                        QPointF(p2.x - dx_n, p2.y + dy_n),
                    ]
                )
                painter.drawPolygon(poly)
            return

        # Natural expressive variable-width ink for Pen tool
        if stroke.pen_style == "pen" and len(pts) >= 4:
            if cache_path:
                b_key = (stroke.obj_id, len(pts))
                bucketed = self._bucket_path_cache.get(b_key)
                if bucketed is None:
                    bucketed = self._build_bucketed_pen_paths(stroke)
                    if len(self._bucket_path_cache) > 1500:
                        self._bucket_path_cache.clear()
                    self._bucket_path_cache[b_key] = bucketed
            else:
                bucketed = self._build_bucketed_pen_paths(stroke)

            painter.setBrush(Qt.BrushStyle.NoBrush)
            for w_px, b_path in bucketed:
                painter.setPen(QPen(color, w_px, Qt.PenStyle.SolidLine, cap, Qt.PenJoinStyle.RoundJoin))
                painter.drawPath(b_path)
            return

        if cache_path:
            cache_key = (stroke.obj_id, len(pts))
            path = self._stroke_path_cache.get(cache_key)
            if path is None:
                path = self._build_stroke_path(stroke)
                if len(self._stroke_path_cache) > 1500:
                    self._stroke_path_cache.clear()
                self._stroke_path_cache[cache_key] = path
        else:
            path = self._build_stroke_path(stroke)

        pen = QPen(color, stroke.width, Qt.PenStyle.SolidLine, cap, Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(path)

    def _render_shape(self, painter: QPainter, shape: ShapeObject) -> None:
        pen = QPen(
            QColor(shape.stroke_color),
            shape.stroke_width,
            Qt.PenStyle.DashLine if shape.dashed else Qt.PenStyle.SolidLine,
            Qt.PenCapStyle.RoundCap,
            Qt.PenJoinStyle.RoundJoin,
        )
        painter.setPen(pen)
        if shape.fill_color:
            fill = QColor(shape.fill_color)
            if fill.alpha() == 255:
                fill.setAlpha(60)
            painter.setBrush(QBrush(fill))
        else:
            painter.setBrush(Qt.BrushStyle.NoBrush)

        x1, y1, x2, y2 = shape.x1, shape.y1, shape.x2, shape.y2
        rx, ry = min(x1, x2), min(y1, y2)
        rw, rh = abs(x2 - x1), abs(y2 - y1)
        rect = QRectF(rx, ry, rw, rh)
        kind = shape.shape_kind

        if kind == "line":
            painter.drawLine(QPointF(x1, y1), QPointF(x2, y2))
        elif kind in {"arrow", "double_arrow"}:
            painter.drawLine(QPointF(x1, y1), QPointF(x2, y2))
            self._draw_arrowhead(painter, x1, y1, x2, y2, shape.stroke_width, shape.stroke_color)
            if kind == "double_arrow":
                self._draw_arrowhead(painter, x2, y2, x1, y1, shape.stroke_width, shape.stroke_color)
        elif kind == "rectangle":
            painter.drawRect(rect)
        elif kind == "rounded_rect":
            painter.drawRoundedRect(rect, 14.0, 14.0)
        elif kind == "ellipse":
            painter.drawEllipse(rect)
        elif kind == "triangle":
            poly = QPolygonF(
                [QPointF(rx + rw * 0.5, ry), QPointF(rx + rw, ry + rh), QPointF(rx, ry + rh)]
            )
            painter.drawPolygon(poly)
        elif kind == "right_triangle":
            poly = QPolygonF([QPointF(rx, ry), QPointF(rx + rw, ry + rh), QPointF(rx, ry + rh)])
            painter.drawPolygon(poly)
        elif kind == "diamond":
            poly = QPolygonF(
                [
                    QPointF(rx + rw * 0.5, ry),
                    QPointF(rx + rw, ry + rh * 0.5),
                    QPointF(rx + rw * 0.5, ry + rh),
                    QPointF(rx, ry + rh * 0.5),
                ]
            )
            painter.drawPolygon(poly)
        elif kind == "parallelogram":
            skew = rw * 0.2
            poly = QPolygonF(
                [
                    QPointF(rx + skew, ry),
                    QPointF(rx + rw, ry),
                    QPointF(rx + rw - skew, ry + rh),
                    QPointF(rx, ry + rh),
                ]
            )
            painter.drawPolygon(poly)
        elif kind == "cylinder":
            cap_h = max(12.0, min(28.0, rh * 0.22))
            painter.drawEllipse(QRectF(rx, ry, rw, cap_h))
            painter.drawLine(QPointF(rx, ry + cap_h * 0.5), QPointF(rx, ry + rh - cap_h * 0.5))
            painter.drawLine(
                QPointF(rx + rw, ry + cap_h * 0.5), QPointF(rx + rw, ry + rh - cap_h * 0.5)
            )
            painter.drawArc(QRectF(rx, ry + rh - cap_h, rw, cap_h), 180 * 16, 180 * 16)
        elif kind == "coordinate_axes":
            cx, cy = rx + rw * 0.5, ry + rh * 0.5
            painter.drawLine(QPointF(rx, cy), QPointF(rx + rw, cy))
            painter.drawLine(QPointF(cx, ry + rh), QPointF(cx, ry))
            self._draw_arrowhead(painter, rx, cy, rx + rw, cy, shape.stroke_width, shape.stroke_color)
            self._draw_arrowhead(painter, cx, ry + rh, cx, ry, shape.stroke_width, shape.stroke_color)
            # Tick marks every 24px
            step = 24.0
            tx = cx + step
            while tx < rx + rw - 12:
                painter.drawLine(QPointF(tx, cy - 4), QPointF(tx, cy + 4))
                tx += step
            tx = cx - step
            while tx > rx + 12:
                painter.drawLine(QPointF(tx, cy - 4), QPointF(tx, cy + 4))
                tx -= step
            ty = cy + step
            while ty < ry + rh - 12:
                painter.drawLine(QPointF(cx - 4, ty), QPointF(cx + 4, ty))
                ty += step
            ty = cy - step
            while ty > ry + 12:
                painter.drawLine(QPointF(cx - 4, ty), QPointF(cx + 4, ty))
                ty -= step

    def _draw_arrowhead(
        self,
        painter: QPainter,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        stroke_width: float,
        color_hex: str,
    ) -> None:
        angle = math.atan2(y2 - y1, x2 - x1)
        head_len = max(12.0, stroke_width * 4.2)
        p1 = QPointF(
            x2 - head_len * math.cos(angle - math.pi / 6),
            y2 - head_len * math.sin(angle - math.pi / 6),
        )
        p2 = QPointF(
            x2 - head_len * math.cos(angle + math.pi / 6),
            y2 - head_len * math.sin(angle + math.pi / 6),
        )
        painter.setBrush(QBrush(QColor(color_hex)))
        painter.drawPolygon(QPolygonF([QPointF(x2, y2), p1, p2]))

    def _render_text(self, painter: QPainter, txt: TextObject) -> None:
        rect = QRectF(txt.x, txt.y, max(80.0, txt.width), max(36.0, txt.height))
        if txt.background_color:
            painter.setPen(QPen(QColor("#CBD5E1"), 1.0))
            painter.setBrush(QBrush(QColor(txt.background_color)))
            painter.drawRoundedRect(rect, 8.0, 8.0)

        font = QFont(txt.font_family, max(8, txt.font_size))
        font.setBold(txt.bold)
        font.setItalic(txt.italic)
        font.setStyleStrategy(QFont.StyleStrategy.PreferQuality | QFont.StyleStrategy.PreferAntialias)
        painter.setFont(font)
        painter.setPen(QPen(QColor(txt.color)))
        painter.drawText(
            rect.adjusted(8, 6, -8, -6),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextWordWrap,
            txt.text,
        )

    def _render_image(self, painter: QPainter, img_obj: ImageObject) -> None:
        rect = QRectF(img_obj.x, img_obj.y, img_obj.width, img_obj.height)
        qimg = self._image_cache.get(img_obj.obj_id)
        if qimg is None and img_obj.image_base64:
            try:
                raw = base64.b64decode(img_obj.image_base64)
                loaded = QImage.fromData(raw)
                if not loaded.isNull():
                    qimg = loaded
                    self._image_cache[img_obj.obj_id] = qimg
            except Exception:
                qimg = None

        if qimg is not None:
            painter.drawImage(rect, qimg)
        else:
            painter.setPen(QPen(QColor("#94A3B8"), 1.5, Qt.PenStyle.DashLine))
            painter.setBrush(QBrush(QColor("#F1F5F9")))
            painter.drawRect(rect)
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, "Image")

    def _render_ict_card(self, painter: QPainter, card: ICTCardObject) -> None:
        rect = QRectF(card.x, card.y, card.width, card.height)
        painter.setPen(QPen(QColor("#CBD5E1"), 1.5))
        painter.setBrush(QBrush(QColor("#FFFFFF")))
        painter.drawRoundedRect(rect, 10.0, 10.0)

        # Header strip
        header_rect = QRectF(card.x, card.y, card.width, 36.0)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(QColor(card.accent_color)))
        painter.drawRoundedRect(header_rect, 10.0, 10.0)
        painter.drawRect(QRectF(card.x, card.y + 18.0, card.width, 18.0))

        title_font = QFont("Segoe UI", 11, QFont.Weight.DemiBold)
        painter.setFont(title_font)
        painter.setPen(QPen(QColor("#FFFFFF")))
        painter.drawText(
            header_rect.adjusted(12, 0, -12, 0),
            Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
            card.title,
        )

        body_top = card.y + 44.0
        if card.headers and card.rows:
            cols = len(card.headers)
            col_w = (card.width - 24.0) / max(1, cols)
            row_h = 26.0
            table_font = QFont("JetBrains Mono", 9)
            painter.setFont(table_font)

            # Column headers
            painter.setBrush(QBrush(QColor("#F1F5F9")))
            painter.setPen(QPen(QColor("#CBD5E1"), 1.0))
            for c_idx, h_text in enumerate(card.headers):
                cell = QRectF(card.x + 12.0 + c_idx * col_w, body_top, col_w, row_h)
                painter.drawRect(cell)
                painter.setPen(QPen(QColor("#0F172A")))
                painter.drawText(cell.adjusted(4, 0, -4, 0), Qt.AlignmentFlag.AlignCenter, str(h_text))
                painter.setPen(QPen(QColor("#CBD5E1"), 1.0))

            max_rows = min(len(card.rows), int((card.height - 80.0) // row_h))
            for r_idx in range(max_rows):
                row_y = body_top + (r_idx + 1) * row_h
                painter.setBrush(QBrush(QColor("#FFFFFF" if r_idx % 2 == 0 else "#F8FAFC")))
                for c_idx in range(cols):
                    val = card.rows[r_idx][c_idx] if c_idx < len(card.rows[r_idx]) else ""
                    cell = QRectF(card.x + 12.0 + c_idx * col_w, row_y, col_w, row_h)
                    painter.drawRect(cell)
                    painter.setPen(QPen(QColor("#1E293B")))
                    painter.drawText(cell.adjusted(4, 0, -4, 0), Qt.AlignmentFlag.AlignCenter, str(val))
                    painter.setPen(QPen(QColor("#CBD5E1"), 1.0))
        elif card.body_text:
            code_font = QFont("JetBrains Mono", 10)
            painter.setFont(code_font)
            painter.setPen(QPen(QColor("#1E293B")))
            body_rect = QRectF(card.x + 14.0, body_top, card.width - 28.0, card.height - 54.0)
            painter.drawText(
                body_rect,
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextWordWrap,
                card.body_text,
            )

    def render_selection_box(self, painter: QPainter, obj: BoardObject) -> None:
        bx, by, bw, bh = obj.bounding_rect()
        rect = QRectF(bx, by, bw, bh)
        painter.save()
        painter.setPen(QPen(QColor("#0284C7"), 1.6, Qt.PenStyle.DashLine))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRect(rect)
        # Corner handles
        painter.setPen(QPen(QColor("#0284C7"), 1.2))
        painter.setBrush(QBrush(QColor("#FFFFFF")))
        for hx, hy in [(bx, by), (bx + bw, by), (bx, by + bh), (bx + bw, by + bh)]:
            painter.drawRect(QRectF(hx - 4.5, hy - 4.5, 9.0, 9.0))
        painter.restore()

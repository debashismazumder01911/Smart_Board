"""Multi-format exporter for Smart Board Pro ICT lessons (PDF, PNG, SVG, HTML)."""

from __future__ import annotations

import html
from pathlib import Path
from typing import List

from src.canvas.objects import (
    BoardObject,
    ICTCardObject,
    ImageObject,
    ShapeObject,
    StrokeObject,
    TextObject,
)
from src.pages.page_manager import BoardPage, PageManager, get_background_spec


DEFAULT_PAGE_WIDTH = 1600
DEFAULT_PAGE_HEIGHT = 960


def render_page_to_svg_string(
    page: BoardPage, width: int = DEFAULT_PAGE_WIDTH, height: int = DEFAULT_PAGE_HEIGHT
) -> str:
    """Render a BoardPage into a standalone, Bangla-Unicode-safe SVG string."""
    _key, _label, bg_hex, line_hex, _is_dark, pattern = get_background_spec(page.background_style)
    lines: List[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">',
        f'<rect width="100%" height="100%" fill="{bg_hex}"/>',
    ]

    if pattern == "grid":
        lines.append(f'<g stroke="{line_hex}" stroke-width="1">')
        for x in range(0, width, 32):
            lines.append(f'<line x1="{x}" y1="0" x2="{x}" y2="{height}"/>')
        for y in range(0, height, 32):
            lines.append(f'<line x1="0" y1="{y}" x2="{width}" y2="{y}"/>')
        lines.append("</g>")
    elif pattern == "lined":
        lines.append(f'<g stroke="{line_hex}" stroke-width="1">')
        for y in range(32, height, 32):
            lines.append(f'<line x1="0" y1="{y}" x2="{width}" y2="{y}"/>')
        lines.append("</g>")
        lines.append(f'<line x1="96" y1="0" x2="96" y2="{height}" stroke="#FCA5A5" stroke-width="1.5"/>')

    for obj in page.objects:
        lines.append(_object_to_svg(obj))

    lines.append("</svg>")
    return "\n".join(lines)


def _object_to_svg(obj: BoardObject) -> str:
    if isinstance(obj, StrokeObject):
        if not obj.points:
            return ""
        opacity = min(0.42, obj.opacity) if obj.pen_style == "highlighter" else obj.opacity
        pts = obj.points
        if len(pts) == 1:
            p = pts[0]
            return (
                f'<circle cx="{p.x:.2f}" cy="{p.y:.2f}" r="{obj.width * 0.5:.2f}" '
                f'fill="{html.escape(obj.color)}" fill-opacity="{opacity:.2f}"/>'
            )
        d_parts = [f"M {pts[0].x:.2f} {pts[0].y:.2f}"]
        for i in range(1, len(pts) - 1):
            mx = (pts[i].x + pts[i + 1].x) * 0.5
            my = (pts[i].y + pts[i + 1].y) * 0.5
            d_parts.append(f"Q {pts[i].x:.2f} {pts[i].y:.2f} {mx:.2f} {my:.2f}")
        d_parts.append(f"L {pts[-1].x:.2f} {pts[-1].y:.2f}")
        d_attr = " ".join(d_parts)
        cap = "butt" if obj.pen_style == "highlighter" else "round"
        return (
            f'<path d="{d_attr}" fill="none" stroke="{html.escape(obj.color)}" '
            f'stroke-width="{obj.width:.2f}" stroke-opacity="{opacity:.2f}" '
            f'stroke-linecap="{cap}" stroke-linejoin="round"/>'
        )

    if isinstance(obj, ShapeObject):
        rx, ry = min(obj.x1, obj.x2), min(obj.y1, obj.y2)
        rw, rh = abs(obj.x2 - obj.x1), abs(obj.y2 - obj.y1)
        fill = html.escape(obj.fill_color) if obj.fill_color else "none"
        fill_op = ' fill-opacity="0.25"' if obj.fill_color else ""
        dash = ' stroke-dasharray="8 5"' if obj.dashed else ""
        common = (
            f'stroke="{html.escape(obj.stroke_color)}" stroke-width="{obj.stroke_width:.1f}" '
            f'fill="{fill}"{fill_op}{dash}'
        )
        k = obj.shape_kind
        if k in {"line", "arrow", "double_arrow"}:
            return f'<line x1="{obj.x1:.1f}" y1="{obj.y1:.1f}" x2="{obj.x2:.1f}" y2="{obj.y2:.1f}" {common}/>'
        if k in {"rectangle", "rounded_rect"}:
            rx_attr = ' rx="14"' if k == "rounded_rect" else ""
            return f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{rw:.1f}" height="{rh:.1f}"{rx_attr} {common}/>'
        if k == "ellipse":
            return (
                f'<ellipse cx="{rx + rw * 0.5:.1f}" cy="{ry + rh * 0.5:.1f}" '
                f'rx="{rw * 0.5:.1f}" ry="{rh * 0.5:.1f}" {common}/>'
            )
        if k == "diamond":
            pts = f"{rx+rw*0.5:.1f},{ry:.1f} {rx+rw:.1f},{ry+rh*0.5:.1f} {rx+rw*0.5:.1f},{ry+rh:.1f} {rx:.1f},{ry+rh*0.5:.1f}"
            return f'<polygon points="{pts}" {common}/>'
        if k == "triangle":
            pts = f"{rx+rw*0.5:.1f},{ry:.1f} {rx+rw:.1f},{ry+rh:.1f} {rx:.1f},{ry+rh:.1f}"
            return f'<polygon points="{pts}" {common}/>'
        return f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{rw:.1f}" height="{rh:.1f}" {common}/>'

    if isinstance(obj, TextObject):
        weight = "bold" if obj.bold else "normal"
        style = "italic" if obj.italic else "normal"
        y_base = obj.y + obj.font_size + 6
        escaped = html.escape(obj.text)
        return (
            f'<text x="{obj.x + 8:.1f}" y="{y_base:.1f}" fill="{html.escape(obj.color)}" '
            f'font-family="{html.escape(obj.font_family)}, Noto Sans Bengali, sans-serif" '
            f'font-size="{obj.font_size}" font-weight="{weight}" font-style="{style}">{escaped}</text>'
        )

    if isinstance(obj, ImageObject) and obj.image_base64:
        return (
            f'<image x="{obj.x:.1f}" y="{obj.y:.1f}" width="{obj.width:.1f}" height="{obj.height:.1f}" '
            f'href="data:{html.escape(obj.mime_type)};base64,{obj.image_base64}"/>'
        )

    if isinstance(obj, ICTCardObject):
        title = html.escape(obj.title)
        body = html.escape(obj.body_text or (" | ".join(obj.headers)))
        return (
            f'<g><rect x="{obj.x:.1f}" y="{obj.y:.1f}" width="{obj.width:.1f}" height="{obj.height:.1f}" '
            f'rx="10" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="1.5"/>'
            f'<rect x="{obj.x:.1f}" y="{obj.y:.1f}" width="{obj.width:.1f}" height="34" rx="10" '
            f'fill="{html.escape(obj.accent_color)}"/>'
            f'<text x="{obj.x + 12:.1f}" y="{obj.y + 22:.1f}" fill="#FFFFFF" font-size="14" '
            f'font-family="Segoe UI, sans-serif" font-weight="600">{title}</text>'
            f'<text x="{obj.x + 12:.1f}" y="{obj.y + 62:.1f}" fill="#1E293B" font-size="12" '
            f'font-family="JetBrains Mono, monospace">{body}</text></g>'
        )
    return ""


class LessonExporter:
    """Exports PageManager slides to SVG, HTML handout, PNG images, or multi-page PDF."""

    @staticmethod
    def export_svg(page: BoardPage, output_path: str) -> Path:
        target = Path(output_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        svg_str = render_page_to_svg_string(page)
        target.write_text(svg_str, encoding="utf-8")
        return target

    @staticmethod
    def export_html_handout(page_manager: PageManager, output_path: str, lesson_title: str = "ICT Lesson") -> Path:
        target = Path(output_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        sections: List[str] = []
        for idx, page in enumerate(page_manager.pages, start=1):
            svg = render_page_to_svg_string(page)
            sections.append(
                f'<section class="slide"><h2>{idx}. {html.escape(page.title)}</h2>'
                f'<div class="board-frame">{svg}</div></section>'
            )

        doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>{html.escape(lesson_title)} — Smart Board Pro ICT</title>
<style>
  body {{ font-family: 'Segoe UI', 'Nirmala UI', 'Noto Sans Bengali', sans-serif; background: #F8FAFC; color: #0F172A; margin: 0; padding: 32px; }}
  h1 {{ margin-top: 0; font-size: 28px; }}
  .slide {{ background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px; padding: 20px; margin-bottom: 24px; }}
  .slide h2 {{ margin: 0 0 12px; font-size: 18px; color: #1E293B; }}
  .board-frame svg {{ width: 100%; height: auto; border: 1px solid #CBD5E1; border-radius: 8px; display: block; }}
</style>
</head>
<body>
  <h1>{html.escape(lesson_title)}</h1>
  {''.join(sections)}
</body>
</html>"""
        target.write_text(doc, encoding="utf-8")
        return target

    @staticmethod
    def export_png(page: BoardPage, output_path: str, width: int = 3840, height: int = 2160) -> Path:
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QImage, QPainter
        from src.canvas.drawing_engine import DrawingEngine

        target = Path(output_path)
        target.parent.mkdir(parents=True, exist_ok=True)

        image = QImage(width, height, QImage.Format.Format_ARGB32)
        image.fill(Qt.GlobalColor.white)
        painter = QPainter(image)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

        engine = DrawingEngine()
        engine.render_background(painter, width, height, style=page.background_style)
        scale = min(width / float(DEFAULT_PAGE_WIDTH), height / float(DEFAULT_PAGE_HEIGHT))
        painter.save()
        painter.scale(scale, scale)
        for obj in page.objects:
            engine.render_object(painter, obj)
        painter.restore()
        painter.end()
        image.save(str(target), "PNG")
        return target

    @staticmethod
    def export_pdf(page_manager: PageManager, output_path: str) -> Path:
        from PySide6.QtCore import QMarginsF, QSizeF
        from PySide6.QtGui import QPageLayout, QPageSize, QPainter, QPdfWriter
        from src.canvas.drawing_engine import DrawingEngine

        target = Path(output_path)
        target.parent.mkdir(parents=True, exist_ok=True)

        writer = QPdfWriter(str(target))
        writer.setResolution(300)
        page_size = QPageSize(QSizeF(297, 180), QPageSize.Unit.Millimeter)
        writer.setPageLayout(
            QPageLayout(page_size, QPageLayout.Orientation.Landscape, QMarginsF(0, 0, 0, 0))
        )

        painter = QPainter(writer)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        engine = DrawingEngine()

        pw = writer.width()
        ph = writer.height()
        scale_x = pw / float(DEFAULT_PAGE_WIDTH)
        scale_y = ph / float(DEFAULT_PAGE_HEIGHT)
        scale = min(scale_x, scale_y)

        for idx, page in enumerate(page_manager.pages):
            if idx > 0:
                writer.newPage()
            painter.save()
            engine.render_background(painter, pw, ph, style=page.background_style)
            painter.scale(scale, scale)
            for obj in page.objects:
                engine.render_object(painter, obj)
            painter.restore()

        painter.end()
        return target

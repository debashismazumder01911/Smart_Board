"""Interactive smart board canvas widget supporting touch, stylus, mouse, and Bangla/English text."""

from __future__ import annotations

import base64
import math
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from PySide6.QtCore import QEvent, QPointF, QRect, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (
    QBrush,
    QColor,
    QCursor,
    QDragEnterEvent,
    QDropEvent,
    QFont,
    QImage,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QTabletEvent,
    QTouchEvent,
    QWheelEvent,
)
from PySide6.QtWidgets import QPushButton, QTextEdit, QWidget

from src.canvas.drawing_engine import (
    AddObjectCommand,
    ClearObjectsCommand,
    CommandStack,
    DrawingEngine,
    MoveObjectsCommand,
    RemoveObjectsCommand,
    ReplaceObjectsCommand,
    UpdateObjectCommand,
)
from src.canvas.commands import CompositeCommand
from src.canvas.objects import (
    BoardObject,
    ICTCardObject,
    ImageObject,
    StrokeObject,
    TextObject,
)
from src.canvas.touch_handler import TouchInputProcessor
from src.tools.eraser import EraserTool
from src.tools.pen import PenTool
from src.tools.ruler import RulerOverlay
from src.tools.shapes import ShapeTool
from src.tools.text import TextTool


class SmartBoardCanvas(QWidget):
    """High-DPI interactive teaching board canvas."""

    content_changed = Signal()
    selection_changed = Signal(object)  # Selected BoardObject or None
    zoom_changed = Signal(float)
    cursor_moved = Signal(float, float)
    history_changed = Signal(bool, bool)  # (can_undo, can_redo)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_AcceptTouchEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, True)
        self.setAttribute(Qt.WidgetAttribute.WA_StaticContents, False)
        self.setAttribute(Qt.WidgetAttribute.WA_InputMethodEnabled, False)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, False)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setStyleSheet("SmartBoardCanvas { border: none; outline: none; }")
        self.setAcceptDrops(True)
        self._win_pen_props_applied: bool = False
        self._pen_nib_cursor: QCursor = self._build_pen_nib_cursor()

        self.engine = DrawingEngine()
        self.touch_processor = TouchInputProcessor(palm_rejection=True)
        self.ruler = RulerOverlay()

        # Tools
        self.active_tool: str = "pen"
        self.pen_tool = PenTool(color="#FFFFFF", width=3.5, pen_style="pen")
        self.eraser_tool = EraserTool(radius=24.0, mode="duster")
        self.shape_tool = ShapeTool(shape_kind="rectangle", stroke_color="#FFFFFF", stroke_width=2.5)
        self.text_tool = TextTool(font_family="Nirmala UI", font_size=24, color="#FFFFFF")

        # Page state (synchronized by PageManager / MainWindow)
        self.objects: List[BoardObject] = []
        self.background_style: str = "slate_blue"
        self.grid_size: int = 32
        self.snap_to_grid: bool = False
        self.commands = CommandStack()

        # Viewport transform
        self.pan_x: float = 0.0
        self.pan_y: float = 0.0
        self.zoom: float = 1.0

        # Interaction state
        self._is_drawing: bool = False
        self._is_panning: bool = False
        self._is_duster_erasing: bool = False
        self._duster_world_pos: Optional[QPointF] = None
        self._duster_world_radius: float = 46.0
        self._duster_last_world: Optional[QPointF] = None
        self._active_erase_batch: Optional[CompositeCommand] = None
        self._erase_batch_changed: bool = False
        self._area_eraser_start: Optional[QPointF] = None
        self._area_eraser_curr: Optional[QPointF] = None
        self._active_input_mode: str = "none"  # "none" | "mouse" | "touch" | "tablet"
        self._pan_last_screen: QPointF = QPointF()
        self._selected_id: Optional[str] = None
        self._drag_start_world: Optional[QPointF] = None
        self._drag_accum_dx: float = 0.0
        self._drag_accum_dy: float = 0.0
        self._space_pan_active: bool = False

        # High-DPI static layer cache for 60-120fps smooth drawing
        self._static_cache: Optional[QPixmap] = None
        self._cache_dirty: bool = True
        self._cache_sig: Tuple = ()

        # Classroom presentation overlays
        self.spotlight_enabled: bool = False
        self.spotlight_center: QPointF = QPointF(520.0, 340.0)
        self.spotlight_radius: float = 175.0
        self._dragging_spotlight: bool = False

        self.curtain_enabled: bool = False
        self.curtain_y_ratio: float = 0.45  # Revealed portion from top (0..1)
        self._dragging_curtain: bool = False

        # Inline Bangla/English text editor overlay
        self._text_editor: Optional[QTextEdit] = None
        self._text_commit_btn: Optional[QPushButton] = None
        self._editing_text_obj: Optional[TextObject] = None
        self._text_world_pos: QPointF = QPointF()

        # Laser fade repaint timer
        self._laser_timer = QTimer(self)
        self._laser_timer.setInterval(45)
        self._laser_timer.timeout.connect(self._tick_laser)
        self.setCursor(self._pen_nib_cursor)

    # ------------------------------------------------------------------
    # Page binding, static cache & viewport helpers
    # ------------------------------------------------------------------

    def invalidate_cache(self) -> None:
        self._cache_dirty = True

    def _rebuild_static_cache(self) -> None:
        w, h = max(1, self.width()), max(1, self.height())
        render_dpr = max(2.0, float(self.devicePixelRatioF()))
        pix = QPixmap(math.ceil(w * render_dpr), math.ceil(h * render_dpr))
        pix.setDevicePixelRatio(render_dpr)

        p = QPainter(pix)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

        self.engine.render_background(
            p,
            w,
            h,
            style=self.background_style,
            grid_size=self.grid_size,
            pan_x=self.pan_x,
            pan_y=self.pan_y,
            zoom=self.zoom,
        )

        p.save()
        p.translate(self.pan_x, self.pan_y)
        p.scale(self.zoom, self.zoom)
        for obj in self.objects:
            self.engine.render_object(p, obj)
        p.restore()
        p.end()

        self._static_cache = pix
        self._cache_dirty = False
        self._cache_sig = (
            self.background_style,
            round(self.pan_x, 2),
            round(self.pan_y, 2),
            round(self.zoom, 4),
            w,
            h,
            len(self.objects),
            round(render_dpr, 3),
        )

    def _append_object_to_cache(self, obj: BoardObject) -> bool:
        """Incrementally paint a newly completed stroke/shape onto _static_cache in O(1) time."""
        w, h = max(1, self.width()), max(1, self.height())
        if self._cache_dirty or self._static_cache is None:
            return False
        render_dpr = max(2.0, float(self.devicePixelRatioF()))
        expected_prev_sig = (
            self.background_style,
            round(self.pan_x, 2),
            round(self.pan_y, 2),
            round(self.zoom, 4),
            w,
            h,
            len(self.objects) - 1,
            round(render_dpr, 3),
        )
        if self._cache_sig != expected_prev_sig:
            return False

        p = QPainter(self._static_cache)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        p.translate(self.pan_x, self.pan_y)
        p.scale(self.zoom, self.zoom)
        self.engine.render_object(p, obj)
        p.end()

        self._cache_sig = (
            self.background_style,
            round(self.pan_x, 2),
            round(self.pan_y, 2),
            round(self.zoom, 4),
            w,
            h,
            len(self.objects),
            round(render_dpr, 3),
        )
        return True

    def _update_object_region(self, obj: BoardObject) -> None:
        if self.spotlight_enabled or self.curtain_enabled:
            self.update()
            return
        bx, by, bw, bh = obj.bounding_rect()
        tl = self.world_to_screen(bx, by)
        br = self.world_to_screen(bx + bw, by + bh)
        extra = max(24, int(obj.width * self.zoom) + 18) if isinstance(obj, StrokeObject) else 18
        rect = QRect(
            int(tl.x()) - extra,
            int(tl.y()) - extra,
            max(36, int(br.x() - tl.x()) + extra * 2),
            max(36, int(br.y() - tl.y()) + extra * 2),
        )
        self.update(rect)

    def _update_active_stroke_region(self) -> None:
        bounds = self.pen_tool.recent_dirty_bounds()
        if bounds is None or self.spotlight_enabled or self.curtain_enabled:
            self.update()
            return
        min_wx, min_wy, max_wx, max_wy = bounds
        tl = self.world_to_screen(min_wx, min_wy)
        br = self.world_to_screen(max_wx, max_wy)
        rect = QRect(
            int(tl.x()) - 8,
            int(tl.y()) - 8,
            max(28, int(br.x() - tl.x()) + 16),
            max(28, int(br.y() - tl.y()) + 16),
        )
        self.update(rect)

    def load_page(
        self,
        objects: List[BoardObject],
        background_style: str,
        commands: CommandStack,
    ) -> None:
        self._commit_inline_text()
        self.objects = objects
        self.background_style = background_style
        self.commands = commands
        self._selected_id = None
        self.invalidate_cache()
        self.selection_changed.emit(None)
        self.history_changed.emit(self.commands.can_undo(), self.commands.can_redo())
        self.update()

    def screen_to_world(self, sx: float, sy: float) -> QPointF:
        return QPointF((sx - self.pan_x) / self.zoom, (sy - self.pan_y) / self.zoom)

    def world_to_screen(self, wx: float, wy: float) -> QPointF:
        return QPointF(wx * self.zoom + self.pan_x, wy * self.zoom + self.pan_y)

    def _snap_if_needed(self, wx: float, wy: float, allow_grid: bool = True) -> Tuple[float, float]:
        snapped_ruler = self.ruler.snap_point_to_edge(wx, wy)
        if snapped_ruler is not None:
            return snapped_ruler
        if allow_grid and self.snap_to_grid and self.grid_size > 4:
            g = float(self.grid_size)
            return round(wx / g) * g, round(wy / g) * g
        return wx, wy

    @staticmethod
    def _build_pen_nib_cursor() -> QCursor:
        """Small clean nib dot cursor without crosshair arms or focus ring."""
        pix = QPixmap(16, 16)
        pix.fill(Qt.GlobalColor.transparent)
        p = QPainter(pix)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setPen(QPen(QColor(15, 23, 42, 200), 1.0))
        p.setBrush(QBrush(QColor(255, 255, 255, 235)))
        p.drawEllipse(QPointF(8.0, 8.0), 2.3, 2.3)
        p.end()
        return QCursor(pix, 8, 8)

    def set_tool(self, tool_name: str) -> None:
        if tool_name != "text":
            self._commit_inline_text()
        if tool_name != "select" and self._selected_id is not None:
            self._selected_id = None
            self.selection_changed.emit(None)
        self.active_tool = tool_name
        if tool_name in {"pen", "calligraphy", "highlighter", "laser"}:
            self.pen_tool.pen_style = tool_name
        if tool_name in {"pen", "calligraphy", "highlighter", "laser"}:
            self.setCursor(self._pen_nib_cursor)
        elif tool_name in {"eraser", "area_eraser"}:
            self.setCursor(Qt.CursorShape.CrossCursor)
        elif tool_name == "pan":
            self.setCursor(Qt.CursorShape.OpenHandCursor)
        elif tool_name == "select":
            self.setCursor(Qt.CursorShape.ArrowCursor)
        elif tool_name == "text":
            self.setCursor(Qt.CursorShape.IBeamCursor)
        else:
            self.setCursor(Qt.CursorShape.CrossCursor)
        self.update()

    def set_zoom(self, new_zoom: float, focal_screen: Optional[QPointF] = None) -> None:
        clamped = max(0.25, min(4.0, new_zoom))
        if abs(clamped - self.zoom) < 1e-4:
            return
        if focal_screen is None:
            focal_screen = QPointF(self.width() * 0.5, self.height() * 0.5)
        world_before = self.screen_to_world(focal_screen.x(), focal_screen.y())
        self.zoom = clamped
        self.pan_x = focal_screen.x() - world_before.x() * self.zoom
        self.pan_y = focal_screen.y() - world_before.y() * self.zoom
        self.invalidate_cache()
        self.zoom_changed.emit(self.zoom)
        self.update()

    def reset_view(self) -> None:
        self.zoom = 1.0
        self.pan_x = 0.0
        self.pan_y = 0.0
        self.invalidate_cache()
        self.zoom_changed.emit(self.zoom)
        self.update()

    def undo(self) -> None:
        if self.commands.undo(self.objects):
            self._selected_id = None
            self.invalidate_cache()
            self.selection_changed.emit(None)
            self.history_changed.emit(self.commands.can_undo(), self.commands.can_redo())
            self.content_changed.emit()
            self.update()

    def redo(self) -> None:
        if self.commands.redo(self.objects):
            self._selected_id = None
            self.invalidate_cache()
            self.selection_changed.emit(None)
            self.history_changed.emit(self.commands.can_undo(), self.commands.can_redo())
            self.content_changed.emit()
            self.update()

    def clear_page(self) -> None:
        if not self.objects:
            return
        self.commands.push_and_execute(ClearObjectsCommand(), self.objects)
        self._selected_id = None
        self.invalidate_cache()
        self.selection_changed.emit(None)
        self.history_changed.emit(self.commands.can_undo(), self.commands.can_redo())
        self.content_changed.emit()
        self.update()

    def delete_selected(self) -> None:
        if not self._selected_id:
            return
        target = next((o for o in self.objects if o.obj_id == self._selected_id), None)
        if target and not target.locked:
            self.commands.push_and_execute(RemoveObjectsCommand([target], "Delete"), self.objects)
            self._selected_id = None
            self.invalidate_cache()
            self.selection_changed.emit(None)
            self.history_changed.emit(self.commands.can_undo(), self.commands.can_redo())
            self.content_changed.emit()
            self.update()

    def add_object_direct(self, obj: BoardObject, description: str = "Insert") -> None:
        self.commands.push_and_execute(AddObjectCommand(obj, description), self.objects)
        self._selected_id = obj.obj_id
        self.invalidate_cache()
        self.selection_changed.emit(obj)
        self.history_changed.emit(self.commands.can_undo(), self.commands.can_redo())
        self.content_changed.emit()
        self.update()

    def insert_image_file(self, file_path: str, pos_world: Optional[QPointF] = None) -> bool:
        path = Path(file_path)
        if not path.exists():
            return False
        img = QImage(str(path))
        if img.isNull():
            return False
        raw = path.read_bytes()
        b64 = base64.b64encode(raw).decode("ascii")
        max_w = 520.0
        scale = min(1.0, max_w / max(1, img.width()))
        w = img.width() * scale
        h = img.height() * scale
        if pos_world is None:
            center = self.screen_to_world(self.width() * 0.5, self.height() * 0.5)
            x, y = center.x() - w * 0.5, center.y() - h * 0.5
        else:
            x, y = pos_world.x(), pos_world.y()
        mime = "image/jpeg" if path.suffix.lower() in {".jpg", ".jpeg"} else "image/png"
        obj = ImageObject(x=x, y=y, width=w, height=h, image_base64=b64, mime_type=mime, caption=path.name)
        self.add_object_direct(obj, "Insert Image")
        return True

    def selected_object(self) -> Optional[BoardObject]:
        if not self._selected_id:
            return None
        return next((o for o in self.objects if o.obj_id == self._selected_id), None)

    # ------------------------------------------------------------------
    # Inline Bangla/English Unicode text editor
    # ------------------------------------------------------------------

    def _open_inline_text_editor(self, world_pos: QPointF, existing: Optional[TextObject] = None) -> None:
        self._commit_inline_text()
        self._editing_text_obj = existing
        self._text_world_pos = world_pos if existing is None else QPointF(existing.x, existing.y)
        screen_pos = self.world_to_screen(self._text_world_pos.x(), self._text_world_pos.y())

        editor = QTextEdit(self)
        editor.setAttribute(Qt.WidgetAttribute.WA_InputMethodEnabled, True)
        editor.setAcceptRichText(False)
        editor.setPlaceholderText("Type English or বাংলা টেক্সট...")
        font_fam = existing.font_family if existing else self.text_tool.font_family
        font_sz = existing.font_size if existing else self.text_tool.font_size
        font_col = existing.color if existing else self.text_tool.color
        editor_font = QFont(font_fam, max(12, int(font_sz * self.zoom)))
        editor_font.setStyleStrategy(QFont.StyleStrategy.PreferQuality | QFont.StyleStrategy.PreferAntialias)
        editor.setFont(editor_font)
        editor_bg = (
            "rgba(30,41,59,0.94)"
            if font_col.upper() in {"#FFFFFF", "#FACC15"}
            else "rgba(255,255,255,0.96)"
        )
        editor.setStyleSheet(
            f"QTextEdit {{ background: {editor_bg}; color: {font_col}; "
            "border: 2px solid #0284C7; border-radius: 6px; padding: 6px; }}"
        )
        if existing:
            editor.setPlainText(existing.text)
            w_px = max(240, int(existing.width * self.zoom))
            h_px = max(84, int(existing.height * self.zoom))
        else:
            w_px, h_px = 360, 100

        x_px = max(12, min(self.width() - w_px - 16, int(screen_pos.x())))
        y_px = max(12, min(self.height() - h_px - 48, int(screen_pos.y())))
        editor.setGeometry(x_px, y_px, w_px, h_px)
        editor.show()
        editor.setFocus()

        btn = QPushButton("Done ✓", self)
        btn.setStyleSheet(
            "QPushButton { background: #0284C7; color: white; border: none; "
            "border-radius: 4px; padding: 4px 12px; font-weight: 600; }"
        )
        btn.setGeometry(x_px + w_px - 86, y_px + h_px + 6, 86, 30)
        btn.clicked.connect(self._commit_inline_text)
        btn.show()

        self._text_editor = editor
        self._text_commit_btn = btn

    def _commit_inline_text(self) -> None:
        if self._text_editor is None:
            return
        content = self._text_editor.toPlainText().strip()
        editor_w = self._text_editor.width() / self.zoom
        editor_h = self._text_editor.height() / self.zoom
        self._text_editor.deleteLater()
        self._text_editor = None
        if self._text_commit_btn is not None:
            self._text_commit_btn.deleteLater()
            self._text_commit_btn = None

        existing = self._editing_text_obj
        self._editing_text_obj = None

        if existing is not None:
            if content:
                before = existing.to_dict()
                after = dict(before)
                after["text"] = content
                after["width"] = max(160.0, editor_w)
                after["height"] = max(48.0, editor_h)
                self.commands.push_and_execute(
                    UpdateObjectCommand(existing.obj_id, before, after, "Edit Text"),
                    self.objects,
                )
            else:
                self.commands.push_and_execute(RemoveObjectsCommand([existing], "Delete Text"), self.objects)
            self.history_changed.emit(self.commands.can_undo(), self.commands.can_redo())
            self.content_changed.emit()
        elif content:
            obj = self.text_tool.create_text_object(
                self._text_world_pos.x(),
                self._text_world_pos.y(),
                content,
                width=editor_w,
                height=editor_h,
            )
            self.add_object_direct(obj, "Add Text")
        self.update()

    # ------------------------------------------------------------------
    # Unified pointer down / move / up pipeline
    # ------------------------------------------------------------------

    def _handle_pointer_begin(self, screen_pos: QPointF, pressure: float, button_pan: bool = False) -> None:
        world = self.screen_to_world(screen_pos.x(), screen_pos.y())

        # Spotlight or Curtain drag takes priority if enabled
        if self.curtain_enabled:
            curtain_y = self.curtain_y_ratio * self.height()
            if abs(screen_pos.y() - curtain_y) <= 22.0:
                self._dragging_curtain = True
                return
        if self.spotlight_enabled:
            if (screen_pos - self.spotlight_center).manhattanLength() <= self.spotlight_radius * 1.4:
                self._dragging_spotlight = True
                return

        if button_pan or self.active_tool == "pan" or self._space_pan_active:
            self._is_panning = True
            self._pan_last_screen = screen_pos
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            return

        # Virtual ruler dragging/rotating
        if self.ruler.begin_drag(world.x(), world.y()):
            self.update()
            return

        if self.active_tool == "text":
            # Check if clicking existing TextObject to edit
            for obj in reversed(self.objects):
                if isinstance(obj, TextObject) and obj.contains_point(world.x(), world.y()):
                    self._open_inline_text_editor(world, existing=obj)
                    return
            self._open_inline_text_editor(world, existing=None)
            return

        if self.active_tool == "select":
            hit_obj = None
            for obj in reversed(self.objects):
                if obj.contains_point(world.x(), world.y()):
                    hit_obj = obj
                    break
            self._selected_id = hit_obj.obj_id if hit_obj else None
            self.selection_changed.emit(hit_obj)
            if hit_obj is not None and not hit_obj.locked:
                self._drag_start_world = world
                self._drag_accum_dx = 0.0
                self._drag_accum_dy = 0.0
            self.update()
            return

        if self.active_tool in {"pen", "calligraphy", "highlighter", "laser"}:
            if self._selected_id is not None:
                self._selected_id = None
                self.selection_changed.emit(None)
            self._is_drawing = True
            sx, sy = self._snap_if_needed(world.x(), world.y(), allow_grid=False)
            self.pen_tool.begin(sx, sy, pressure)
            if self.active_tool == "laser" and not self._laser_timer.isActive():
                self._laser_timer.start()
            self.update()
            return

        if self.active_tool == "eraser":
            self._is_drawing = True
            self._begin_erase_batch(
                description="Duster Erase" if self.eraser_tool.mode == "duster" else "Eraser"
            )
            eff_r = self.eraser_tool.effective_radius()
            self._apply_duster_step(world.x(), world.y(), radius_override=eff_r)
            return

        if self.active_tool == "area_eraser":
            self._is_drawing = True
            self._area_eraser_start = world
            self._area_eraser_curr = world
            self.update()
            return

        if self.active_tool == "shapes":
            self._is_drawing = True
            sx, sy = self._snap_if_needed(world.x(), world.y())
            self.shape_tool.begin(sx, sy)
            self.update()

    def _handle_pointer_move(
        self, screen_pos: QPointF, pressure: float, shift_held: bool = False
    ) -> None:
        world = self.screen_to_world(screen_pos.x(), screen_pos.y())
        if not self._is_drawing:
            self.cursor_moved.emit(world.x(), world.y())

        if self._dragging_curtain:
            self.curtain_y_ratio = max(0.05, min(0.98, screen_pos.y() / max(1, self.height())))
            self.update()
            return
        if self._dragging_spotlight:
            self.spotlight_center = screen_pos
            self.update()
            return

        if self._is_panning:
            delta = screen_pos - self._pan_last_screen
            self.pan_x += delta.x()
            self.pan_y += delta.y()
            self._pan_last_screen = screen_pos
            self.update()
            return

        if self.ruler.update_drag(world.x(), world.y()):
            self.update()
            return

        if self.active_tool == "select" and self._drag_start_world is not None and self._selected_id:
            dx = world.x() - self._drag_start_world.x()
            dy = world.y() - self._drag_start_world.y()
            target = self.selected_object()
            if target is not None:
                target.translate(dx, dy)
                self._drag_accum_dx += dx
                self._drag_accum_dy += dy
                self._drag_start_world = world
                self.invalidate_cache()
                self.update()
            return

        if not self._is_drawing:
            return

        if self.active_tool in {"pen", "calligraphy", "highlighter", "laser"}:
            sx, sy = self._snap_if_needed(world.x(), world.y(), allow_grid=False)
            if self.pen_tool.move(sx, sy, pressure):
                if self.active_tool == "laser":
                    self.update()
                else:
                    self._update_active_stroke_region()
        elif self.active_tool == "eraser":
            eff_r = self.eraser_tool.effective_radius()
            self._apply_duster_step(world.x(), world.y(), radius_override=eff_r)
        elif self.active_tool == "area_eraser":
            self._area_eraser_curr = world
            self.update()
        elif self.active_tool == "shapes":
            sx, sy = self._snap_if_needed(world.x(), world.y())
            self.shape_tool.move(sx, sy, constrain=shift_held)
            self.update()

    def _handle_pointer_end(self) -> None:
        self._dragging_curtain = False
        self._dragging_spotlight = False
        self.ruler.end_drag()

        if self._is_panning:
            self._is_panning = False
            self.invalidate_cache()
            self.setCursor(
                Qt.CursorShape.OpenHandCursor if self.active_tool == "pan" else Qt.CursorShape.ArrowCursor
            )
            self.update()
            return

        if self.active_tool == "select" and self._drag_start_world is not None:
            self._drag_start_world = None
            if self._selected_id and (abs(self._drag_accum_dx) > 0.5 or abs(self._drag_accum_dy) > 0.5):
                target = self.selected_object()
                if target is not None:
                    # Revert raw drag and push undoable MoveObjectsCommand
                    target.translate(-self._drag_accum_dx, -self._drag_accum_dy)
                    self.commands.push_and_execute(
                        MoveObjectsCommand([target.obj_id], self._drag_accum_dx, self._drag_accum_dy),
                        self.objects,
                    )
                    self.invalidate_cache()
                    self.history_changed.emit(self.commands.can_undo(), self.commands.can_redo())
                    self.content_changed.emit()
            self._drag_accum_dx = 0.0
            self._drag_accum_dy = 0.0
            self.update()
            return

        if not self._is_drawing:
            return
        self._is_drawing = False

        if self.active_tool in {"pen", "calligraphy", "highlighter"}:
            stroke = self.pen_tool.end()
            if stroke is not None:
                self.commands.push_and_execute(AddObjectCommand(stroke, "Draw Stroke"), self.objects)
                if not self._append_object_to_cache(stroke):
                    self.invalidate_cache()
                self.history_changed.emit(self.commands.can_undo(), self.commands.can_redo())
                self.content_changed.emit()
                self._update_object_region(stroke)
                return
        elif self.active_tool == "eraser":
            self._finish_erase_batch()
            return
        elif self.active_tool == "area_eraser":
            start = self._area_eraser_start
            curr = self._area_eraser_curr
            self._area_eraser_start = None
            self._area_eraser_curr = None
            if start is not None and curr is not None:
                self._apply_area_erase(start.x(), start.y(), curr.x(), curr.y())
            self.update()
            return
        elif self.active_tool == "shapes":
            shape = self.shape_tool.end()
            if shape is not None:
                self.commands.push_and_execute(AddObjectCommand(shape, "Draw Shape"), self.objects)
                if not self._append_object_to_cache(shape):
                    self.invalidate_cache()
                self.history_changed.emit(self.commands.can_undo(), self.commands.can_redo())
                self.content_changed.emit()
        self.update()

    def _cancel_accidental_live_stroke(self) -> None:
        """Discard a tiny unintended dot if 1st touch quickly became a multi-finger duster/pinch."""
        if self._is_drawing and self.active_tool in {"pen", "calligraphy", "highlighter", "laser"}:
            st = self.pen_tool.active_stroke
            if st is not None and len(st.points) <= 4:
                self.pen_tool.active_stroke = None
                self._is_drawing = False

    def _begin_erase_batch(self, description: str = "Duster Erase") -> None:
        self._is_duster_erasing = True
        self._duster_last_world = None
        self._active_erase_batch = CompositeCommand(description=description)
        self._erase_batch_changed = False

    def _apply_duster_step(
        self,
        wx: float,
        wy: float,
        radius_override: Optional[float] = None,
        force_mode: Optional[str] = None,
    ) -> None:
        if self._active_erase_batch is None:
            self._begin_erase_batch()
        assert self._active_erase_batch is not None
        eff_r = self.eraser_tool.effective_radius(
            radius_override=radius_override, mode_override=force_mode
        )
        self._duster_world_pos = QPointF(wx, wy)
        self._duster_world_radius = eff_r

        prev = self._duster_last_world
        px, py = (prev.x(), prev.y()) if prev is not None else (wx, wy)
        self._duster_last_world = QPointF(wx, wy)

        step_changed = self.eraser_tool.erase_along_into_batch(
            px,
            py,
            wx,
            wy,
            self.objects,
            self._active_erase_batch,
            radius_override=eff_r,
            force_mode=force_mode,
        )
        if step_changed:
            self._erase_batch_changed = True
            self.invalidate_cache()
        self.update()

    def _finish_erase_batch(self) -> None:
        batch = self._active_erase_batch
        changed = self._erase_batch_changed
        self._active_erase_batch = None
        self._erase_batch_changed = False
        self._is_duster_erasing = False
        self._duster_world_pos = None
        self._duster_last_world = None
        if batch is not None and changed and batch.commands:
            self.commands.push_executed(batch)
            self.invalidate_cache()
            self.history_changed.emit(self.commands.can_undo(), self.commands.can_redo())
            self.content_changed.emit()
        self.update()

    def _apply_area_erase(self, x1: float, y1: float, x2: float, y2: float) -> None:
        to_remove, to_split = self.eraser_tool.erase_in_rect(x1, y1, x2, y2, self.objects)
        batch = CompositeCommand(description="Selection Erase")
        if to_remove:
            batch.append_and_execute(RemoveObjectsCommand(to_remove, "Selection Erase"), self.objects)
        for old_stroke, frags in to_split:
            batch.append_and_execute(
                ReplaceObjectsCommand(old_stroke, frags, "Selection Erase"), self.objects
            )
        if batch.commands:
            self.commands.push_executed(batch)
            self.invalidate_cache()
            self.history_changed.emit(self.commands.can_undo(), self.commands.can_redo())
            self.content_changed.emit()

    def _apply_eraser(self, wx: float, wy: float) -> None:
        to_remove, to_split = self.eraser_tool.erase_at(wx, wy, self.objects)
        changed = False
        if to_remove:
            self.commands.push_and_execute(RemoveObjectsCommand(to_remove, "Erase"), self.objects)
            changed = True
        for old_stroke, frags in to_split:
            self.commands.push_and_execute(
                ReplaceObjectsCommand(old_stroke, frags, "Partial Erase"), self.objects
            )
            changed = True
        if changed:
            self.invalidate_cache()
            self.history_changed.emit(self.commands.can_undo(), self.commands.can_redo())
            self.content_changed.emit()
            self.update()

    def _tick_laser(self) -> None:
        now = time.monotonic()
        self.pen_tool.laser_trail = [
            (x, y, t) for (x, y, t) in self.pen_tool.laser_trail if now - t < 1.3
        ]
        if not self.pen_tool.laser_trail:
            self._laser_timer.stop()
        self.update()

    # ------------------------------------------------------------------
    # Qt Events: Touch, Tablet/Stylus, Mouse, Wheel, Keys, Drag-Drop, Paint
    # ------------------------------------------------------------------

    def event(self, ev: QEvent) -> bool:
        if ev.type() in (
            QEvent.Type.TouchBegin,
            QEvent.Type.TouchUpdate,
            QEvent.Type.TouchEnd,
            QEvent.Type.TouchCancel,
        ):
            touch_ev = ev  # type: ignore[assignment]
            if isinstance(touch_ev, QTouchEvent):
                kind, pos, pressure, gesture = self.touch_processor.process_touch_event(touch_ev)
                if kind == "single_begin" and pos is not None:
                    self._active_input_mode = "touch"
                    self._handle_pointer_begin(pos, pressure)
                elif kind == "single_update" and pos is not None:
                    self._active_input_mode = "touch"
                    self._handle_pointer_move(pos, pressure)
                elif kind == "single_end":
                    self._handle_pointer_end()
                    self._active_input_mode = "none"
                elif kind == "duster_begin" and pos is not None:
                    self._active_input_mode = "touch"
                    self._cancel_accidental_live_stroke()
                    world = self.screen_to_world(pos.x(), pos.y())
                    world_r = max(24.0, pressure / max(0.25, self.zoom))
                    self._begin_erase_batch(description="Palm / Multi-Finger Duster")
                    self._apply_duster_step(
                        world.x(), world.y(), radius_override=world_r, force_mode="duster"
                    )
                elif kind == "duster_update" and pos is not None:
                    self._active_input_mode = "touch"
                    world = self.screen_to_world(pos.x(), pos.y())
                    world_r = max(24.0, pressure / max(0.25, self.zoom))
                    self._apply_duster_step(
                        world.x(), world.y(), radius_override=world_r, force_mode="duster"
                    )
                elif kind == "duster_end":
                    self._finish_erase_batch()
                    self._active_input_mode = "none"
                elif kind == "gesture_begin":
                    self._cancel_accidental_live_stroke()
                    self._active_input_mode = "touch"
                elif kind == "gesture_update" and gesture is not None:
                    self._active_input_mode = "touch"
                    self.pan_x += gesture.pan_dx
                    self.pan_y += gesture.pan_dy
                    self.set_zoom(
                        self.zoom * gesture.zoom_factor,
                        QPointF(gesture.focal_x, gesture.focal_y),
                    )
                elif kind == "gesture_end":
                    self._active_input_mode = "none"
                elif ev.type() in (QEvent.Type.TouchEnd, QEvent.Type.TouchCancel):
                    if self._is_duster_erasing:
                        self._finish_erase_batch()
                    if self._is_drawing:
                        self._handle_pointer_end()
                    self._active_input_mode = "none"
                ev.accept()
                return True
        return super().event(ev)

    def tabletEvent(self, ev: QTabletEvent) -> None:
        self.touch_processor.mark_stylus_active()
        pos, pressure, is_eraser = self.touch_processor.extract_tablet_state(ev)
        prev_tool = self.active_tool
        if is_eraser:
            self.active_tool = "eraser"
        if ev.type() == QEvent.Type.TabletPress:
            self._active_input_mode = "tablet"
            self._handle_pointer_begin(pos, pressure)
        elif ev.type() == QEvent.Type.TabletMove:
            if self._active_input_mode in {"none", "tablet"}:
                self._handle_pointer_move(pos, pressure)
        elif ev.type() == QEvent.Type.TabletRelease:
            self._handle_pointer_end()
            self._active_input_mode = "none"
        if is_eraser:
            self.active_tool = prev_tool
        ev.accept()

    def mousePressEvent(self, ev: QMouseEvent) -> None:
        if ev.source() != Qt.MouseEventSource.MouseEventNotSynthesized:
            ev.accept()
            return
        if self._active_input_mode in {"touch", "tablet"}:
            ev.accept()
            return
        self._active_input_mode = "mouse"
        is_pan_btn = ev.button() in (Qt.MouseButton.MiddleButton, Qt.MouseButton.RightButton)
        self._handle_pointer_begin(ev.position(), 0.7, button_pan=is_pan_btn)
        ev.accept()

    def mouseMoveEvent(self, ev: QMouseEvent) -> None:
        if ev.source() != Qt.MouseEventSource.MouseEventNotSynthesized:
            ev.accept()
            return
        if self._active_input_mode in {"touch", "tablet"}:
            ev.accept()
            return
        shift_held = bool(ev.modifiers() & Qt.KeyboardModifier.ShiftModifier)
        self._handle_pointer_move(ev.position(), 0.7, shift_held=shift_held)
        ev.accept()

    def mouseReleaseEvent(self, ev: QMouseEvent) -> None:
        if ev.source() != Qt.MouseEventSource.MouseEventNotSynthesized:
            ev.accept()
            return
        if self._active_input_mode in {"touch", "tablet"}:
            ev.accept()
            return
        self._handle_pointer_end()
        self._active_input_mode = "none"
        ev.accept()

    def mouseDoubleClickEvent(self, ev: QMouseEvent) -> None:
        world = self.screen_to_world(ev.position().x(), ev.position().y())
        for obj in reversed(self.objects):
            if isinstance(obj, TextObject) and obj.contains_point(world.x(), world.y()):
                self._open_inline_text_editor(world, existing=obj)
                ev.accept()
                return
        super().mouseDoubleClickEvent(ev)

    def wheelEvent(self, ev: QWheelEvent) -> None:
        world = self.screen_to_world(ev.position().x(), ev.position().y())
        if self.ruler.visible and self.ruler.hit_test(world.x(), world.y()):
            delta_deg = 2.5 if ev.angleDelta().y() > 0 else -2.5
            self.ruler.angle_deg += delta_deg
            self.update()
            ev.accept()
            return

        factor = 1.12 if ev.angleDelta().y() > 0 else 1.0 / 1.12
        self.set_zoom(self.zoom * factor, ev.position())
        ev.accept()

    def keyPressEvent(self, ev) -> None:
        if ev.key() == Qt.Key.Key_Space:
            self._space_pan_active = True
            self.setCursor(Qt.CursorShape.OpenHandCursor)
        elif ev.key() in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace) and self._text_editor is None:
            self.delete_selected()
        elif ev.key() == Qt.Key.Key_Escape:
            self._commit_inline_text()
            self._selected_id = None
            self.selection_changed.emit(None)
            self.update()
        super().keyPressEvent(ev)

    def keyReleaseEvent(self, ev) -> None:
        if ev.key() == Qt.Key.Key_Space:
            self._space_pan_active = False
            self.set_tool(self.active_tool)
        super().keyReleaseEvent(ev)

    def dragEnterEvent(self, ev: QDragEnterEvent) -> None:
        if ev.mimeData().hasUrls():
            ev.acceptProposedAction()

    def dropEvent(self, ev: QDropEvent) -> None:
        world = self.screen_to_world(ev.position().x(), ev.position().y())
        for url in ev.mimeData().urls():
            local = url.toLocalFile()
            if Path(local).suffix.lower() in {".png", ".jpg", ".jpeg", ".bmp", ".webp"}:
                self.insert_image_file(local, world)

    def showEvent(self, ev) -> None:
        super().showEvent(ev)
        if sys.platform == "win32" and not self._win_pen_props_applied:
            self._win_pen_props_applied = True
            try:
                import ctypes

                # Disable Windows pen/touch press-and-hold ring, tap feedback, and flicks on board canvas
                ctypes.windll.user32.SetPropW(
                    ctypes.c_void_p(int(self.winId())),
                    "MicrosoftTabletPenServiceProperty",
                    ctypes.c_void_p(0x00010219),
                )
            except Exception:
                pass

    def resizeEvent(self, ev) -> None:
        self.invalidate_cache()
        super().resizeEvent(ev)

    def paintEvent(self, ev) -> None:
        render_dpr = max(2.0, float(self.devicePixelRatioF()))
        sig = (
            self.background_style,
            round(self.pan_x, 2),
            round(self.pan_y, 2),
            round(self.zoom, 4),
            self.width(),
            self.height(),
            len(self.objects),
            round(render_dpr, 3),
        )
        if self._cache_dirty or self._static_cache is None or sig != self._cache_sig:
            self._rebuild_static_cache()

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, False)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

        dirty = ev.rect()
        if not dirty.isEmpty():
            painter.setClipRect(dirty)

        if self._static_cache is not None:
            if not dirty.isEmpty():
                dpr = max(1.0, float(self._static_cache.devicePixelRatio()))
                src = QRectF(
                    dirty.x() * dpr,
                    dirty.y() * dpr,
                    dirty.width() * dpr,
                    dirty.height() * dpr,
                )
                painter.drawPixmap(QRectF(dirty), self._static_cache, src)
            else:
                painter.drawPixmap(0, 0, self._static_cache)

        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        # World-space live/overlay objects only
        painter.save()
        painter.translate(self.pan_x, self.pan_y)
        painter.scale(self.zoom, self.zoom)

        if self.pen_tool.active_stroke is not None:
            self.engine.render_object(painter, self.pen_tool.active_stroke, cache_path=False)

        if self.shape_tool.preview_shape is not None:
            self.engine.render_object(painter, self.shape_tool.preview_shape)

        # Laser trail
        if self.pen_tool.laser_trail:
            now = time.monotonic()
            for i in range(len(self.pen_tool.laser_trail) - 1):
                x1, y1, t1 = self.pen_tool.laser_trail[i]
                x2, y2, _ = self.pen_tool.laser_trail[i + 1]
                alpha = max(0.0, 1.0 - (now - t1) / 1.3)
                col = QColor(239, 68, 68, int(255 * alpha))
                painter.setPen(QPen(col, 6.0 * alpha + 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                painter.drawLine(QPointF(x1, y1), QPointF(x2, y2))

        selected = self.selected_object()
        if selected is not None:
            self.engine.render_selection_box(painter, selected)

        # Live Duster Eraser pad overlay (palm / 3-4 fingers / manual duster brush)
        if self._is_duster_erasing and self._duster_world_pos is not None:
            r = self._duster_world_radius
            painter.setPen(QPen(QColor("#EF4444"), 2.0 / max(0.3, self.zoom), Qt.PenStyle.DashLine))
            painter.setBrush(QBrush(QColor(254, 226, 226, 130)))
            painter.drawEllipse(self._duster_world_pos, r, r)
            pad_w = max(24.0, r * 0.95)
            pad_h = max(14.0, r * 0.52)
            pad_rect = QRectF(
                self._duster_world_pos.x() - pad_w * 0.5,
                self._duster_world_pos.y() - pad_h * 0.5,
                pad_w,
                pad_h,
            )
            painter.setPen(QPen(QColor("#991B1B"), 1.6 / max(0.3, self.zoom)))
            painter.setBrush(QBrush(QColor(255, 255, 255, 215)))
            painter.drawRoundedRect(pad_rect, 5.0, 5.0)
            painter.setFont(QFont("Segoe UI", max(7, int(9 / max(0.5, self.zoom))), QFont.Weight.DemiBold))
            painter.drawText(pad_rect, Qt.AlignmentFlag.AlignCenter, "Duster")

        # Live Selection Eraser marquee rectangle overlay
        if self._area_eraser_start is not None and self._area_eraser_curr is not None:
            rx = min(self._area_eraser_start.x(), self._area_eraser_curr.x())
            ry = min(self._area_eraser_start.y(), self._area_eraser_curr.y())
            rw = abs(self._area_eraser_curr.x() - self._area_eraser_start.x())
            rh = abs(self._area_eraser_curr.y() - self._area_eraser_start.y())
            sel_rect = QRectF(rx, ry, rw, rh)
            painter.setPen(QPen(QColor("#EF4444"), 2.0 / max(0.3, self.zoom), Qt.PenStyle.DashLine))
            painter.setBrush(QBrush(QColor(239, 68, 68, 34)))
            painter.drawRect(sel_rect)
            if rw > 40 and rh > 22:
                painter.setPen(QPen(QColor("#991B1B")))
                painter.setFont(QFont("Segoe UI", max(8, int(9 / max(0.5, self.zoom))), QFont.Weight.DemiBold))
                painter.drawText(
                    sel_rect.adjusted(6, 4, -6, -4),
                    Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft,
                    f"Erase {int(rw)}×{int(rh)}",
                )

        self.ruler.render(painter)
        painter.restore()

        # Screen-space Classroom Spotlight Overlay
        if self.spotlight_enabled:
            overlay = QPainterPath()
            overlay.addRect(QRectF(0, 0, self.width(), self.height()))
            hole = QPainterPath()
            hole.addEllipse(self.spotlight_center, self.spotlight_radius, self.spotlight_radius)
            dimmed = overlay.subtracted(hole)
            painter.fillPath(dimmed, QBrush(QColor(15, 23, 42, 185)))
            painter.setPen(QPen(QColor("#38BDF8"), 2.5))
            painter.drawEllipse(self.spotlight_center, self.spotlight_radius, self.spotlight_radius)

        # Screen-space Curtain Shade Overlay
        if self.curtain_enabled:
            cy = self.curtain_y_ratio * self.height()
            painter.fillRect(QRectF(0, cy, self.width(), self.height() - cy), QBrush(QColor("#0F172A")))
            painter.setPen(QPen(QColor("#38BDF8"), 3.0))
            painter.drawLine(QPointF(0, cy), QPointF(self.width(), cy))
            painter.setBrush(QBrush(QColor("#38BDF8")))
            handle_rect = QRectF(self.width() * 0.5 - 50, cy - 12, 100, 24)
            painter.drawRoundedRect(handle_rect, 12, 12)
            painter.setPen(QPen(QColor("#0F172A")))
            painter.drawText(handle_rect, Qt.AlignmentFlag.AlignCenter, "Drag Curtain")

        painter.end()

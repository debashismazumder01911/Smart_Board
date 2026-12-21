"""Icon-only, touch-friendly primary teaching toolbar for Smart Board Pro ICT."""

from __future__ import annotations

from typing import Dict, Optional

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPainterPath, QPen, QPixmap, QPolygonF
from PySide6.QtWidgets import (
    QButtonGroup,
    QToolBar,
    QToolButton,
    QWidget,
)

from src.core.settings import tr


def _render_icon_pixmap(kind: str, stroke_hex: str, size: int = 24) -> QPixmap:
    """Render a High-DPI vector icon pixmap for a toolbar action or drawing tool."""
    dpr = 2
    pix = QPixmap(size * dpr, size * dpr)
    pix.setDevicePixelRatio(dpr)
    pix.fill(Qt.GlobalColor.transparent)

    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    stroke = QColor(stroke_hex)
    pen = QPen(stroke, 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)

    if kind == "undo":
        path = QPainterPath()
        path.moveTo(6, 9)
        path.lineTo(14, 9)
        path.arcTo(QRectF(9, 9, 10, 10), 90, -180)
        path.lineTo(11, 19)
        p.drawPath(path)
        p.drawLine(QPointF(6, 9), QPointF(9.5, 5.5))
        p.drawLine(QPointF(6, 9), QPointF(9.5, 12.5))
    elif kind == "redo":
        path = QPainterPath()
        path.moveTo(18, 9)
        path.lineTo(10, 9)
        path.arcTo(QRectF(5, 9, 10, 10), 90, 180)
        path.lineTo(13, 19)
        p.drawPath(path)
        p.drawLine(QPointF(18, 9), QPointF(14.5, 5.5))
        p.drawLine(QPointF(18, 9), QPointF(14.5, 12.5))
    elif kind == "select":
        poly = QPolygonF([
            QPointF(6, 4),
            QPointF(6, 18.5),
            QPointF(9.8, 15.0),
            QPointF(12.8, 20.5),
            QPointF(15.0, 19.3),
            QPointF(12.0, 13.8),
            QPointF(17.5, 13.5),
        ])
        p.setBrush(stroke if stroke_hex == "#FFFFFF" else QColor("#E2E8F0"))
        p.drawPolygon(poly)
    elif kind == "pan":
        p.drawLine(QPointF(12, 3.5), QPointF(12, 20.5))
        p.drawLine(QPointF(3.5, 12), QPointF(20.5, 12))
        for ax, ay, bx, by, cx, cy in [
            (9.5, 6, 12, 3.5, 14.5, 6),
            (9.5, 18, 12, 20.5, 14.5, 18),
            (6, 9.5, 3.5, 12, 6, 14.5),
            (18, 9.5, 20.5, 12, 18, 14.5),
        ]:
            p.drawLine(QPointF(ax, ay), QPointF(bx, by))
            p.drawLine(QPointF(cx, cy), QPointF(bx, by))
    elif kind == "pen":
        poly = QPolygonF([
            QPointF(16.5, 4.0),
            QPointF(20.0, 7.5),
            QPointF(8.5, 19.0),
            QPointF(4.0, 20.0),
            QPointF(5.0, 15.5),
        ])
        p.drawPolygon(poly)
        p.drawLine(QPointF(14.0, 6.5), QPointF(17.5, 10.0))
    elif kind == "calligraphy":
        nib = QPolygonF([
            QPointF(14.5, 3.5),
            QPointF(20.0, 6.5),
            QPointF(12.5, 17.5),
            QPointF(6.5, 19.5),
            QPointF(7.5, 13.5),
        ])
        p.drawPolygon(nib)
        p.drawLine(QPointF(6.5, 19.5), QPointF(12.0, 12.0))
        p.drawEllipse(QPointF(12.8, 11.2), 1.3, 1.3)
    elif kind == "highlighter":
        # Chisel tip highlighter + yellow/bright highlight strip
        p.save()
        p.setPen(QPen(QColor("#FACC15"), 3.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(QPointF(4.5, 20.0), QPointF(17.5, 20.0))
        p.restore()
        body = QPolygonF([
            QPointF(14.0, 4.0),
            QPointF(19.0, 9.0),
            QPointF(10.5, 17.5),
            QPointF(5.5, 12.5),
        ])
        p.drawPolygon(body)
        p.drawLine(QPointF(5.5, 12.5), QPointF(4.5, 17.0))
        p.drawLine(QPointF(4.5, 17.0), QPointF(10.5, 17.5))
    elif kind == "laser":
        # Laser wand + glowing red beam dot
        p.drawLine(QPointF(4.5, 19.5), QPointF(12.5, 11.5))
        red = QColor("#EF4444")
        p.setPen(QPen(red, 1.8))
        p.setBrush(red)
        p.drawEllipse(QPointF(16.5, 7.5), 2.8, 2.8)
        for rx1, ry1, rx2, ry2 in [
            (16.5, 2.5, 16.5, 3.8),
            (21.5, 7.5, 20.2, 7.5),
            (13.0, 4.0, 14.0, 5.0),
            (20.0, 4.0, 19.0, 5.0),
        ]:
            p.drawLine(QPointF(rx1, ry1), QPointF(rx2, ry2))
    elif kind == "eraser":
        er = QPolygonF([
            QPointF(13.0, 5.0),
            QPointF(20.0, 12.0),
            QPointF(12.0, 20.0),
            QPointF(6.5, 20.0),
            QPointF(4.0, 17.5),
            QPointF(11.0, 10.5),
        ])
        p.drawPolygon(er)
        p.drawLine(QPointF(9.2, 8.8), QPointF(16.2, 15.8))
        p.drawLine(QPointF(4.0, 20.0), QPointF(20.0, 20.0))
    elif kind == "area_eraser":
        # Dashed selection rectangle + corner erase block
        dash_pen = QPen(stroke, 1.6, Qt.PenStyle.DashLine, Qt.PenCapStyle.RoundCap)
        p.setPen(dash_pen)
        p.drawRect(QRectF(4.0, 4.0, 13.5, 13.5))
        p.setPen(pen)
        er_box = QPolygonF([
            QPointF(14.5, 11.5),
            QPointF(20.5, 15.5),
            QPointF(16.5, 20.5),
            QPointF(10.5, 16.5),
        ])
        p.setBrush(QColor("#FCA5A5") if stroke_hex != "#FFFFFF" else QColor("#FFFFFF"))
        p.drawPolygon(er_box)
    elif kind == "shapes":
        p.drawRect(QRectF(4.0, 4.5, 10.0, 10.0))
        p.drawEllipse(QRectF(9.5, 9.5, 10.5, 10.5))
    elif kind == "text":
        p.setFont(QFont("Georgia", 14, QFont.Weight.Bold))
        p.drawText(QRectF(2, 2, 20, 20), Qt.AlignmentFlag.AlignCenter, "T")
    elif kind == "ruler":
        # Ruler bar with tick marks + protractor arc
        p.drawRoundedRect(QRectF(3.5, 14.5, 17.0, 5.5), 1.2, 1.2)
        for tx in (6.5, 9.5, 12.5, 15.5, 18.0):
            p.drawLine(QPointF(tx, 14.5), QPointF(tx, 17.0))
        p.drawArc(QRectF(5.5, 5.5, 13.0, 13.0), 0, 180 * 16)
        p.drawLine(QPointF(5.5, 12.0), QPointF(18.5, 12.0))
    elif kind == "image":
        p.drawRoundedRect(QRectF(3.5, 4.5, 17.0, 15.0), 2.0, 2.0)
        p.drawEllipse(QPointF(8.5, 9.0), 1.6, 1.6)
        p.drawLine(QPointF(4.5, 17.0), QPointF(10.0, 12.5))
        p.drawLine(QPointF(10.0, 12.5), QPointF(13.5, 15.5))
        p.drawLine(QPointF(13.5, 15.5), QPointF(16.0, 13.0))
        p.drawLine(QPointF(16.0, 13.0), QPointF(19.5, 17.0))
    elif kind == "clear_page":
        # Trash / clear page icon
        p.drawLine(QPointF(5.0, 7.0), QPointF(19.0, 7.0))
        p.drawRect(QRectF(9.5, 4.0, 5.0, 3.0))
        p.drawRoundedRect(QRectF(6.5, 7.0, 11.0, 13.0), 1.5, 1.5)
        p.drawLine(QPointF(10.0, 10.5), QPointF(10.0, 17.0))
        p.drawLine(QPointF(14.0, 10.5), QPointF(14.0, 17.0))
    elif kind == "spotlight":
        p.drawEllipse(QPointF(12.0, 12.0), 7.5, 7.5)
        p.drawEllipse(QPointF(12.0, 12.0), 3.0, 3.0)
        p.drawLine(QPointF(12.0, 2.5), QPointF(12.0, 4.5))
        p.drawLine(QPointF(12.0, 19.5), QPointF(12.0, 21.5))
        p.drawLine(QPointF(2.5, 12.0), QPointF(4.5, 12.0))
        p.drawLine(QPointF(19.5, 12.0), QPointF(21.5, 12.0))
    elif kind == "curtain":
        # Presentation curtain / shade icon
        p.drawLine(QPointF(3.5, 5.0), QPointF(20.5, 5.0))
        p.drawRoundedRect(QRectF(4.5, 5.0, 15.0, 10.0), 1.2, 1.2)
        p.drawLine(QPointF(4.5, 19.5), QPointF(19.5, 19.5))
        p.drawLine(QPointF(12.0, 15.0), QPointF(12.0, 18.0))
        p.drawLine(QPointF(10.0, 16.8), QPointF(14.0, 16.8))
    elif kind == "timer":
        p.drawEllipse(QPointF(12.0, 13.0), 7.0, 7.0)
        p.drawLine(QPointF(10.0, 3.5), QPointF(14.0, 3.5))
        p.drawLine(QPointF(12.0, 3.5), QPointF(12.0, 6.0))
        p.drawLine(QPointF(12.0, 13.0), QPointF(12.0, 9.0))
        p.drawLine(QPointF(12.0, 13.0), QPointF(15.2, 14.8))
    elif kind == "fullscreen":
        for pts in [
            ((4.5, 9.0), (4.5, 4.5), (9.0, 4.5)),
            ((15.0, 4.5), (19.5, 4.5), (19.5, 9.0)),
            ((4.5, 15.0), (4.5, 19.5), (9.0, 19.5)),
            ((15.0, 19.5), (19.5, 19.5), (19.5, 15.0)),
        ]:
            p.drawLine(QPointF(*pts[0]), QPointF(*pts[1]))
            p.drawLine(QPointF(*pts[1]), QPointF(*pts[2]))

    p.end()
    return pix


def _make_toolbar_icon(kind: str) -> QIcon:
    """Create multi-state vector QIcon (normal dark ink, active white ink, disabled muted)."""
    icon = QIcon()
    icon.addPixmap(_render_icon_pixmap(kind, "#1E293B"), QIcon.Mode.Normal, QIcon.State.Off)
    icon.addPixmap(_render_icon_pixmap(kind, "#FFFFFF"), QIcon.Mode.Normal, QIcon.State.On)
    icon.addPixmap(_render_icon_pixmap(kind, "#94A3B8"), QIcon.Mode.Disabled, QIcon.State.Off)
    return icon


class BoardToolbar(QToolBar):
    """Primary top teaching toolbar with compact crisp icons and 40px touch targets."""

    tool_selected = Signal(str)
    undo_requested = Signal()
    redo_requested = Signal()
    clear_requested = Signal()
    ruler_toggled = Signal(bool)
    image_insert_requested = Signal()
    spotlight_toggled = Signal(bool)
    curtain_toggled = Signal(bool)
    timer_requested = Signal()
    fullscreen_requested = Signal()

    def __init__(self, lang: str = "en", parent: Optional[QWidget] = None) -> None:
        super().__init__("Teaching Tools", parent)
        self._lang = lang
        self.setMovable(False)
        self.setIconSize(QSize(22, 22))
        self.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)

        self._tool_group = QButtonGroup(self)
        self._tool_group.setExclusive(True)
        self._tool_buttons: Dict[str, QToolButton] = {}
        self._action_buttons: Dict[str, QToolButton] = {}

        self._build_buttons()

    def _make_btn(self, key: str, checkable: bool = False) -> QToolButton:
        btn = QToolButton(self)
        btn.setIcon(_make_toolbar_icon(key))
        btn.setIconSize(QSize(22, 22))
        btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
        btn.setToolTip(tr(self._lang, key))
        btn.setAccessibleName(tr(self._lang, key))
        btn.setCheckable(checkable)
        btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        btn.setFixedSize(40, 38)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        return btn

    def _build_buttons(self) -> None:
        self._undo_btn = self._make_btn("undo")
        self._undo_btn.clicked.connect(self.undo_requested.emit)
        self.addWidget(self._undo_btn)

        self._redo_btn = self._make_btn("redo")
        self._redo_btn.clicked.connect(self.redo_requested.emit)
        self.addWidget(self._redo_btn)
        self.addSeparator()

        drawing_tools = [
            "select",
            "pan",
            "pen",
            "calligraphy",
            "highlighter",
            "laser",
            "eraser",
            "area_eraser",
            "shapes",
            "text",
        ]
        for tname in drawing_tools:
            btn = self._make_btn(tname, checkable=True)
            btn.clicked.connect(lambda _chk=False, t=tname: self.tool_selected.emit(t))
            self._tool_group.addButton(btn)
            self._tool_buttons[tname] = btn
            self.addWidget(btn)

        self._tool_buttons["pen"].setChecked(True)
        self.addSeparator()

        self._ruler_btn = self._make_btn("ruler", checkable=True)
        self._ruler_btn.toggled.connect(self.ruler_toggled.emit)
        self._action_buttons["ruler"] = self._ruler_btn
        self.addWidget(self._ruler_btn)

        img_btn = self._make_btn("image")
        img_btn.clicked.connect(self.image_insert_requested.emit)
        self._action_buttons["image"] = img_btn
        self.addWidget(img_btn)

        clear_btn = self._make_btn("clear_page")
        clear_btn.clicked.connect(self.clear_requested.emit)
        self._action_buttons["clear_page"] = clear_btn
        self.addWidget(clear_btn)
        self.addSeparator()

        self._spot_btn = self._make_btn("spotlight", checkable=True)
        self._spot_btn.toggled.connect(self.spotlight_toggled.emit)
        self._action_buttons["spotlight"] = self._spot_btn
        self.addWidget(self._spot_btn)

        self._curtain_btn = self._make_btn("curtain", checkable=True)
        self._curtain_btn.toggled.connect(self.curtain_toggled.emit)
        self._action_buttons["curtain"] = self._curtain_btn
        self.addWidget(self._curtain_btn)

        timer_btn = self._make_btn("timer")
        timer_btn.clicked.connect(self.timer_requested.emit)
        self._action_buttons["timer"] = timer_btn
        self.addWidget(timer_btn)

        fs_btn = self._make_btn("fullscreen")
        fs_btn.clicked.connect(self.fullscreen_requested.emit)
        self._action_buttons["fullscreen"] = fs_btn
        self.addWidget(fs_btn)

    def set_active_tool(self, tool_name: str) -> None:
        if tool_name in self._tool_buttons:
            self._tool_buttons[tool_name].setChecked(True)

    def set_history_enabled(self, can_undo: bool, can_redo: bool) -> None:
        self._undo_btn.setEnabled(can_undo)
        self._redo_btn.setEnabled(can_redo)

    def retranslate(self, lang: str) -> None:
        self._lang = lang
        self._undo_btn.setToolTip(tr(lang, "undo"))
        self._redo_btn.setToolTip(tr(lang, "redo"))
        for key, btn in self._tool_buttons.items():
            label = tr(lang, key)
            btn.setToolTip(label)
            btn.setAccessibleName(label)
        for key, btn in self._action_buttons.items():
            label = tr(lang, key)
            btn.setToolTip(label)
            btn.setAccessibleName(label)

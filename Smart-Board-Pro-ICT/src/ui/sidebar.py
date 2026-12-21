"""Compact left icon-rail navigation for Pages, ICT Lab, and tool property panels."""

from __future__ import annotations

from typing import Dict, Optional, Tuple

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QStackedWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from src.core.settings import tr
from src.pages.page_manager import PAGE_BACKGROUNDS, PageManager
from src.ui.properties import PropertiesPanel


def _make_color_swatch(hex_color: str) -> QIcon:
    pix = QPixmap(16, 16)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setPen(QPen(QColor("#64748B"), 1.0))
    p.setBrush(QColor(hex_color))
    p.drawRoundedRect(QRectF(1.5, 1.5, 13, 13), 3.0, 3.0)
    p.end()
    return QIcon(pix)


def _make_vector_icon(kind: str, stroke: str = "#1E293B", accent: str = "#0284C7") -> QIcon:
    """Render crisp High-DPI vector icons without external asset dependencies."""
    size = 24
    dpr = 2
    pix = QPixmap(size * dpr, size * dpr)
    pix.setDevicePixelRatio(dpr)
    pix.fill(Qt.GlobalColor.transparent)

    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    pen = QPen(QColor(stroke), 1.7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)

    if kind == "pages":
        p.drawRoundedRect(QRectF(4, 3, 12, 15), 2.0, 2.0)
        p.drawLine(QPointF(7, 8), QPointF(13, 8))
        p.drawLine(QPointF(7, 11.5), QPointF(13, 11.5))
        p.drawLine(QPointF(18, 7), QPointF(19.5, 7))
        p.drawLine(QPointF(19.5, 7), QPointF(19.5, 20.5))
        p.drawLine(QPointF(19.5, 20.5), QPointF(8.5, 20.5))
        p.drawLine(QPointF(8.5, 20.5), QPointF(8.5, 18.5))
    elif kind == "ict_lab":
        p.drawRoundedRect(QRectF(6.5, 6.5, 11, 11), 2.2, 2.2)
        p.drawRect(QRectF(9.8, 9.8, 4.4, 4.4))
        for offset in (9.0, 12.0, 15.0):
            p.drawLine(QPointF(offset, 3.5), QPointF(offset, 6.3))
            p.drawLine(QPointF(offset, 17.7), QPointF(offset, 20.5))
            p.drawLine(QPointF(3.5, offset), QPointF(6.3, offset))
            p.drawLine(QPointF(17.7, offset), QPointF(20.5, offset))
    elif kind == "color":
        # Palette ring + live selected ink color center dot
        p.drawEllipse(QRectF(4, 4, 16, 16))
        p.setPen(QPen(QColor("#475569"), 1.0))
        p.setBrush(QColor(accent))
        p.drawEllipse(QRectF(8.0, 8.0, 8.0, 8.0))
    elif kind == "stroke":
        # Three progressive stroke lines + eraser block
        p.setPen(QPen(QColor(stroke), 1.3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(QPointF(4, 7), QPointF(20, 7))
        p.setPen(QPen(QColor(stroke), 2.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(QPointF(4, 12), QPointF(20, 12))
        p.setPen(QPen(QColor(stroke), 3.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(QPointF(4, 17.5), QPointF(20, 17.5))
    elif kind == "shape":
        p.drawRect(QRectF(4.5, 5, 9.5, 9.5))
        p.setBrush(QColor("#E0F2FE"))
        p.drawEllipse(QRectF(10, 9.5, 9.5, 9.5))
    elif kind == "text":
        p.setFont(QFont("Georgia", 13, QFont.Weight.Bold))
        p.drawText(QRectF(2, 2, 20, 20), Qt.AlignmentFlag.AlignCenter, "T")
    elif kind == "input":
        # Smartboard stylus + touch ripple icon
        p.drawRoundedRect(QRectF(4, 5, 16, 12), 2.0, 2.0)
        p.drawLine(QPointF(9, 20), QPointF(15, 20))
        p.drawLine(QPointF(12, 17), QPointF(12, 20))
        p.drawLine(QPointF(9, 13.5), QPointF(15.5, 7.5))
    elif kind == "add_page":
        p.drawRoundedRect(QRectF(4.5, 3.5, 15, 17), 2.2, 2.2)
        p.drawLine(QPointF(12, 8.5), QPointF(12, 15.5))
        p.drawLine(QPointF(8.5, 12), QPointF(15.5, 12))
    elif kind == "number_system":
        p.setFont(QFont("Consolas", 9, QFont.Weight.Bold))
        p.drawText(QRectF(1, 2, 22, 20), Qt.AlignmentFlag.AlignCenter, "01")
    elif kind == "logic_gates":
        path = QPainterPath()
        path.moveTo(6, 6)
        path.lineTo(12, 6)
        path.arcTo(QRectF(6, 6, 12, 12), 90, -180)
        path.lineTo(6, 18)
        path.closeSubpath()
        p.drawPath(path)
        p.drawLine(QPointF(3, 9.5), QPointF(6, 9.5))
        p.drawLine(QPointF(3, 14.5), QPointF(6, 14.5))
        p.drawLine(QPointF(18, 12), QPointF(21, 12))
    elif kind == "flowchart":
        p.drawRoundedRect(QRectF(7, 3.5, 10, 4.5), 2.0, 2.0)
        p.drawLine(QPointF(12, 8), QPointF(12, 11))
        poly = QPainterPath()
        poly.moveTo(12, 11)
        poly.lineTo(18, 15.5)
        poly.lineTo(12, 20)
        poly.lineTo(6, 15.5)
        poly.closeSubpath()
        p.drawPath(poly)
    elif kind == "database_lab":
        p.drawEllipse(QRectF(5.5, 4, 13, 4.5))
        p.drawLine(QPointF(5.5, 6.2), QPointF(5.5, 17.5))
        p.drawLine(QPointF(18.5, 6.2), QPointF(18.5, 17.5))
        p.drawArc(QRectF(5.5, 15.2, 13, 4.5), 180 * 16, 180 * 16)
        p.drawArc(QRectF(5.5, 10.5, 13, 4.0), 180 * 16, 180 * 16)
    elif kind == "code_editor":
        p.drawLine(QPointF(8.5, 7.5), QPointF(4, 12))
        p.drawLine(QPointF(4, 12), QPointF(8.5, 16.5))
        p.drawLine(QPointF(15.5, 7.5), QPointF(20, 12))
        p.drawLine(QPointF(20, 12), QPointF(15.5, 16.5))
        p.drawLine(QPointF(13.5, 6), QPointF(10.5, 18))
    elif kind == "translator":
        p.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        p.drawText(QRectF(1, 2, 12, 12), Qt.AlignmentFlag.AlignCenter, "A")
        p.drawText(QRectF(11, 10, 12, 12), Qt.AlignmentFlag.AlignCenter, "অ")
        p.drawLine(QPointF(14, 6), QPointF(19, 6))
        p.drawLine(QPointF(5, 18), QPointF(10, 18))
    elif kind == "calculator":
        p.drawRoundedRect(QRectF(5, 3, 14, 18), 2.2, 2.2)
        p.setBrush(QColor("#CBD7BE"))
        p.drawRect(QRectF(7.5, 5.5, 9, 4.0))
        p.setBrush(QColor(stroke))
        for ry in (12.0, 15.0, 18.0):
            for rx in (8.0, 12.0, 16.0):
                p.drawEllipse(QPointF(rx, ry), 0.9, 0.9)

    p.end()
    return QIcon(pix)


class BoardSidebar(QWidget):
    """Compact left icon rail (54px) with expandable Pages, ICT Lab, and Tool Properties drawers."""

    page_selected = Signal(int)
    add_page_requested = Signal()
    duplicate_page_requested = Signal(int)
    delete_page_requested = Signal(int)
    background_changed = Signal(str)
    open_ict_tool_requested = Signal(str)

    RAIL_WIDTH = 54
    DRAWER_WIDTH = 224

    @staticmethod
    def _rail_caption(lang: str, key: str) -> str:
        en_map = {
            "pages": "Pages",
            "ict_tools": "ICT Lab",
            "color": "Color",
            "stroke": "Stroke",
            "shape": "Shape",
            "text": "Text",
            "input": "Input",
        }
        bn_map = {
            "pages": "পৃষ্ঠা",
            "ict_tools": "ল্যাব",
            "color": "রঙ",
            "stroke": "স্ট্রোক",
            "shape": "আকৃতি",
            "text": "টেক্সট",
            "input": "ইনপুট",
        }
        return (bn_map if lang == "bn" else en_map).get(key, key)

    @staticmethod
    def _drawer_heading(lang: str, key: str) -> str:
        titles: Dict[str, Tuple[str, str]] = {
            "pages": ("Pages", "পৃষ্ঠাসমূহ"),
            "ict_tools": ("ICT Lab", "আইসিটি ল্যাব"),
            "color": ("Ink & Shape Color", "কালি ও শেপের রঙ"),
            "stroke": ("Stroke & Eraser", "স্ট্রোক ও ইরেজার"),
            "shape": ("Shape Tool", "শেপ টুল"),
            "text": ("Text (Bangla / EN)", "টেক্সট ও ফন্ট"),
            "input": ("Smart Board Input", "স্মার্ট বোর্ড ইনপুট"),
        }
        pair = titles.get(key, (key, key))
        return pair[1] if lang == "bn" else pair[0]

    def __init__(
        self,
        lang: str = "en",
        properties: Optional[PropertiesPanel] = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._lang = lang
        self._properties = properties
        self._active_panel: Optional[int] = None
        self._active_ink_hex: str = "#FFFFFF"
        self._panel_keys = ["pages", "ict_tools", "color", "stroke", "shape", "text", "input"]
        self._rail_buttons: Dict[str, QToolButton] = {}

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # 1. Compact vertical icon rail (54px)
        self._rail = QWidget(self)
        self._rail.setFixedWidth(self.RAIL_WIDTH)
        self._rail.setStyleSheet(
            "QWidget { background: #FFFFFF; border-right: 1px solid #CBD5E1; }"
            "QToolButton { background: transparent; border: 1px solid transparent; border-radius: 6px; "
            "padding: 2px 1px; font-size: 8.5px; font-weight: 600; color: #334155; }"
            "QToolButton:hover { background: #F1F5F9; border-color: #CBD5E1; }"
            "QToolButton:checked { background: #E0F2FE; border-color: #0284C7; color: #0369A1; }"
        )
        rail_v = QVBoxLayout(self._rail)
        rail_v.setContentsMargins(4, 6, 4, 6)
        rail_v.setSpacing(4)

        self._rail_group = QButtonGroup(self)
        self._rail_group.setExclusive(False)

        rail_specs = [
            (0, "pages", "pages", "Pages"),
            (1, "ict_tools", "ict_lab", "ICT Lab"),
        ]
        prop_specs = [
            (2, "color", "color", "Ink & Shape Color"),
            (3, "stroke", "stroke", "Stroke & Eraser"),
            (4, "shape", "shape", "Shape Tool"),
            (5, "text", "text", "Text (Bangla / English)"),
            (6, "input", "input", "Smart Board Input"),
        ]

        for idx, key, icon_name, tooltip in rail_specs:
            btn = self._create_rail_btn(idx, key, icon_name, tooltip)
            rail_v.addWidget(btn, 0, Qt.AlignmentFlag.AlignHCenter)

        sep1 = QFrame(self._rail)
        sep1.setFrameShape(QFrame.Shape.HLine)
        sep1.setStyleSheet("color: #E2E8F0;")
        rail_v.addWidget(sep1)

        if self._properties is not None:
            for idx, key, icon_name, tooltip in prop_specs:
                btn = self._create_rail_btn(idx, key, icon_name, tooltip)
                rail_v.addWidget(btn, 0, Qt.AlignmentFlag.AlignHCenter)

            sep2 = QFrame(self._rail)
            sep2.setFrameShape(QFrame.Shape.HLine)
            sep2.setStyleSheet("color: #E2E8F0;")
            rail_v.addWidget(sep2)

        self._quick_add_btn = QToolButton(self._rail)
        self._quick_add_btn.setIcon(_make_vector_icon("add_page", "#475569"))
        self._quick_add_btn.setIconSize(QSize(16, 16))
        self._quick_add_btn.setToolTip(tr(lang, "add_page"))
        self._quick_add_btn.setFixedSize(44, 30)
        self._quick_add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._quick_add_btn.clicked.connect(self.add_page_requested.emit)
        rail_v.addWidget(self._quick_add_btn, 0, Qt.AlignmentFlag.AlignHCenter)

        self._rail_page_badge = QLabel("1/1", self._rail)
        self._rail_page_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._rail_page_badge.setStyleSheet(
            "font-size: 9.5px; font-weight: 600; color: #64748B; border: none; padding: 1px;"
        )
        rail_v.addWidget(self._rail_page_badge)
        rail_v.addStretch()

        root.addWidget(self._rail)

        # 2. Expandable compact drawer (collapsed by default)
        self._drawer = QWidget(self)
        self._drawer.setFixedWidth(self.DRAWER_WIDTH)
        self._drawer.setObjectName("SidebarDrawer")
        self._drawer.setStyleSheet(
            "QWidget#SidebarDrawer { background: #F8FAFC; border-right: 1px solid #CBD5E1; }"
        )

        drawer_v = QVBoxLayout(self._drawer)
        drawer_v.setContentsMargins(6, 6, 6, 6)
        drawer_v.setSpacing(6)

        hdr = QHBoxLayout()
        self._drawer_title = QLabel(tr(lang, "pages"))
        self._drawer_title.setFont(QFont("Segoe UI", 10, QFont.Weight.DemiBold))
        collapse_btn = QToolButton()
        collapse_btn.setText("«")
        collapse_btn.setToolTip("Collapse sidebar")
        collapse_btn.setFixedSize(26, 24)
        collapse_btn.clicked.connect(self.collapse_drawer)
        hdr.addWidget(self._drawer_title, stretch=1)
        hdr.addWidget(collapse_btn)
        drawer_v.addLayout(hdr)

        self._stack = QStackedWidget(self._drawer)
        self._stack.addWidget(self._build_pages_tab())
        self._stack.addWidget(self._build_ict_tab())
        if self._properties is not None:
            for key in ("color", "stroke", "shape", "text", "input"):
                self._stack.addWidget(self._properties.sections[key])
            self._properties.color_changed.connect(self.set_active_color)

        drawer_v.addWidget(self._stack)

        self._drawer.hide()
        root.addWidget(self._drawer)
        self.setFixedWidth(self.RAIL_WIDTH)

    def _create_rail_btn(self, idx: int, key: str, icon_name: str, tooltip: str) -> QToolButton:
        btn = QToolButton(self._rail)
        stroke = "#0284C7" if key in {"pages", "ict_tools"} else "#334155"
        btn.setIcon(_make_vector_icon(icon_name, stroke, self._active_ink_hex))
        btn.setIconSize(QSize(16, 16))
        btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        btn.setText(self._rail_caption(self._lang, key))
        btn.setToolTip(tooltip)
        btn.setCheckable(True)
        btn.setFixedSize(46, 40)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.clicked.connect(lambda _chk=False, i=idx: self._toggle_panel(i))
        self._rail_group.addButton(btn, idx)
        self._rail_buttons[key] = btn
        return btn

    def set_active_color(self, hex_col: str) -> None:
        self._active_ink_hex = hex_col
        if "color" in self._rail_buttons:
            self._rail_buttons["color"].setIcon(_make_vector_icon("color", "#334155", hex_col))

    def _toggle_panel(self, index: int) -> None:
        if self._active_panel == index and self._drawer.isVisible():
            self.collapse_drawer()
            return
        if index >= self._stack.count():
            return
        self._active_panel = index
        self._stack.setCurrentIndex(index)
        key = self._panel_keys[index]
        self._drawer_title.setText(self._drawer_heading(self._lang, key))
        for k, btn in self._rail_buttons.items():
            btn.setChecked(self._panel_keys.index(k) == index)
        self._drawer.show()
        self.setFixedWidth(self.RAIL_WIDTH + self.DRAWER_WIDTH)

    def collapse_drawer(self) -> None:
        self._active_panel = None
        for btn in self._rail_buttons.values():
            btn.setChecked(False)
        self._drawer.hide()
        self.setFixedWidth(self.RAIL_WIDTH)

    def _build_pages_tab(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(8)

        self._page_list = QListWidget()
        self._page_list.currentRowChanged.connect(self._on_row_changed)
        v.addWidget(self._page_list)

        btn_row = QHBoxLayout()
        self._add_btn = QPushButton(tr(self._lang, "add_page"))
        self._add_btn.setMinimumHeight(34)
        self._add_btn.clicked.connect(self.add_page_requested.emit)

        self._dup_btn = QPushButton(tr(self._lang, "duplicate_page"))
        self._dup_btn.setMinimumHeight(34)
        self._dup_btn.clicked.connect(
            lambda: self.duplicate_page_requested.emit(self._page_list.currentRow())
        )

        self._del_btn = QPushButton(tr(self._lang, "delete_page"))
        self._del_btn.setMinimumHeight(34)
        self._del_btn.clicked.connect(
            lambda: self.delete_page_requested.emit(self._page_list.currentRow())
        )
        btn_row.addWidget(self._add_btn)
        btn_row.addWidget(self._dup_btn)
        btn_row.addWidget(self._del_btn)
        v.addLayout(btn_row)

        self._bg_lbl = QLabel("Page Background:")
        v.addWidget(self._bg_lbl)
        self._bg_combo = QComboBox()
        for key, label, fill_hex, _line_hex, _is_dark, _pattern in PAGE_BACKGROUNDS:
            self._bg_combo.addItem(_make_color_swatch(fill_hex), label, key)
        self._bg_combo.currentIndexChanged.connect(
            lambda: self.background_changed.emit(str(self._bg_combo.currentData()))
        )
        v.addWidget(self._bg_combo)
        return w

    def _build_ict_tab(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(8)

        self._ict_buttons: Dict[str, QPushButton] = {}
        tools = [
            "number_system",
            "logic_gates",
            "flowchart",
            "database_lab",
            "code_editor",
            "translator",
            "calculator",
        ]
        for key in tools:
            btn = QPushButton(tr(self._lang, key))
            btn.setIcon(_make_vector_icon(key, "#0284C7"))
            btn.setIconSize(QSize(18, 18))
            btn.setMinimumHeight(40)
            btn.setStyleSheet("text-align: left; padding-left: 8px;")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _chk=False, k=key: self._launch_ict_tool(k))
            self._ict_buttons[key] = btn
            v.addWidget(btn)
        v.addStretch()
        return w

    def _launch_ict_tool(self, key: str) -> None:
        self.open_ict_tool_requested.emit(key)
        self.collapse_drawer()

    def _on_row_changed(self, row: int) -> None:
        if row >= 0:
            self.page_selected.emit(row)

    def refresh_pages(self, manager: PageManager) -> None:
        self._page_list.blockSignals(True)
        self._page_list.clear()
        for idx, page in enumerate(manager.pages, start=1):
            count = len(page.objects)
            item = QListWidgetItem(f"{idx}. {page.title}  ({count} items)")
            item.setSizeHint(item.sizeHint().expandedTo(self._page_list.sizeHint() * 0 + self._page_list.gridSize()))
            self._page_list.addItem(item)
        self._page_list.setCurrentRow(manager.current_index)
        self._page_list.blockSignals(False)

        self._rail_page_badge.setText(f"{manager.current_index + 1}/{len(manager.pages)}")

        self._bg_combo.blockSignals(True)
        idx = self._bg_combo.findData(manager.current_page.background_style)
        if idx >= 0:
            self._bg_combo.setCurrentIndex(idx)
        self._bg_combo.blockSignals(False)

    def retranslate(self, lang: str) -> None:
        self._lang = lang
        for key, btn in self._rail_buttons.items():
            btn.setText(self._rail_caption(lang, key))
        self._quick_add_btn.setToolTip(tr(lang, "add_page"))
        if self._active_panel is not None and self._active_panel < len(self._panel_keys):
            self._drawer_title.setText(self._drawer_heading(lang, self._panel_keys[self._active_panel]))
        self._add_btn.setText(tr(lang, "add_page"))
        self._dup_btn.setText(tr(lang, "duplicate_page"))
        self._del_btn.setText(tr(lang, "delete_page"))
        for key, btn in self._ict_buttons.items():
            btn.setText(tr(lang, key))

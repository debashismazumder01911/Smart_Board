"""Main application window orchestrating canvas, pages, tools, ICT Lab, save/export, and shortcuts."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, Optional

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QCloseEvent, QKeyEvent
from PySide6.QtWidgets import (
    QApplication,
    QDockWidget,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QStackedWidget,
    QStatusBar,
    QTextEdit,
    QWidget,
)

from src import __app_name__, __version__
from src.canvas.board import SmartBoardCanvas
from src.canvas.objects import ICTCardObject
from src.core.settings import AppSettings, tr
from src.core.shortcuts import ShortcutManager
from src.database.project_store import ProjectStore
from src.export.exporter import LessonExporter
from src.ict_tools.calculator import CalculatorWidget
from src.ict_tools.code_editor import CodeEditorWidget
from src.ict_tools.database import DatabaseLabWidget
from src.ict_tools.flowchart import FlowchartWidget
from src.ict_tools.logic_gates import LogicGatesWidget
from src.ict_tools.number_system import NumberSystemWidget
from src.pages.page_manager import PageManager, get_background_spec
from src.services.autosave import AutosaveService
from src.services.recovery import RecoveryManager
from src.services.screen_tools import ClassTimerDialog
from src.translation.translator import TranslatorWidget
from src.ui.properties import PropertiesPanel
from src.ui.sidebar import BoardSidebar
from src.ui.toolbar import BoardToolbar


LIGHT_QSS = """
QMainWindow, QWidget { background-color: #F8FAFC; color: #0F172A; }
QToolBar { background: #FFFFFF; border-bottom: 1px solid #CBD5E1; spacing: 4px; padding: 4px; }
QToolButton, QPushButton {
    background: #FFFFFF; color: #0F172A; border: 1px solid #CBD5E1;
    border-radius: 6px; padding: 5px 10px; font-weight: 500;
}
QToolBar QToolButton { padding: 4px; }
QToolButton:hover, QPushButton:hover { background: #F1F5F9; border-color: #94A3B8; }
QToolButton:checked { background: #0284C7; color: #FFFFFF; border-color: #0284C7; }
QGroupBox { font-weight: 600; border: 1px solid #E2E8F0; border-radius: 8px; margin-top: 8px; padding-top: 10px; }
QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 4px; }
QLineEdit, QTextEdit, QComboBox, QSpinBox, QListWidget, QTableWidget, QTreeWidget {
    background: #FFFFFF; color: #0F172A; border: 1px solid #CBD5E1; border-radius: 6px; padding: 4px;
}
*:focus, QWidget:focus { outline: none; }
"""


class MainWindow(QMainWindow):
    """Primary desktop window for Smart Board Pro ICT."""

    def __init__(self, settings: Optional[AppSettings] = None) -> None:
        super().__init__()
        self.settings = settings or AppSettings.load()
        self.setStyleSheet(LIGHT_QSS)

        self.page_manager = PageManager(default_background=self.settings.default_background)
        self.current_project_path: str = ""
        self._dirty: bool = False
        self._timer_dialog: Optional[ClassTimerDialog] = None

        self.canvas = SmartBoardCanvas(self)
        self.canvas.grid_size = self.settings.grid_size
        self.canvas.snap_to_grid = self.settings.snap_to_grid
        self.canvas.touch_processor.palm_rejection = self.settings.palm_rejection
        self.canvas.touch_processor.palm_duster_enabled = self.settings.palm_duster_enabled
        self.canvas.eraser_tool.mode = self.settings.eraser_mode
        self.canvas.eraser_tool.radius = self.settings.eraser_radius
        self.canvas.pen_tool.pressure_sensitivity = self.settings.pressure_sensitivity
        self.canvas.pen_tool.color = self.settings.pen_color
        self.canvas.pen_tool.width = self.settings.pen_width
        self.canvas.shape_tool.stroke_color = self.settings.pen_color
        self.canvas.text_tool.color = self.settings.pen_color
        self.canvas.text_tool.font_family = self.settings.font_family
        self.canvas.text_tool.font_size = self.settings.font_size

        self.toolbar = BoardToolbar(lang=self.settings.language, parent=self)
        self.properties = PropertiesPanel(embedded=True, parent=self)
        self.sidebar = BoardSidebar(lang=self.settings.language, properties=self.properties, parent=self)

        self._build_layout()
        self._build_menus()
        self._build_ict_dock()
        self._build_statusbar()
        self._connect_signals()
        self._register_shortcuts()

        # Background autosave & recovery
        self.recovery_manager = RecoveryManager()
        self.autosave = AutosaveService(
            self.page_manager,
            get_project_path=lambda: self.current_project_path,
            recovery_manager=self.recovery_manager,
            interval_sec=self.settings.autosave_interval_sec,
            parent=self,
        )
        if self.settings.autosave_enabled:
            self.autosave.start()

        self._sync_canvas_to_current_page()
        self.properties.sync_from_settings(
            pen_width=self.settings.pen_width,
            snap_to_grid=self.settings.snap_to_grid,
            palm_rejection=self.settings.palm_rejection,
            pressure_sensitivity=self.settings.pressure_sensitivity,
            palm_duster_enabled=self.settings.palm_duster_enabled,
            eraser_mode=self.settings.eraser_mode,
        )
        self.sidebar.set_active_color(self.settings.pen_color)
        self._update_window_title()

    # ------------------------------------------------------------------
    # UI Construction
    # ------------------------------------------------------------------

    def _build_layout(self) -> None:
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, self.toolbar)

        central = QWidget(self)
        row = QHBoxLayout(central)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)
        row.addWidget(self.sidebar)
        row.addWidget(self.canvas, stretch=1)
        self.setCentralWidget(central)

    def _build_menus(self) -> None:
        mbar = self.menuBar()

        file_menu = mbar.addMenu("&File")
        self._act_new = file_menu.addAction(tr(self.settings.language, "file_new"), self.new_project)
        self._act_open = file_menu.addAction(tr(self.settings.language, "file_open"), self.open_project_dialog)
        self._act_save = file_menu.addAction(tr(self.settings.language, "file_save"), self.save_project)
        self._act_save_as = file_menu.addAction(tr(self.settings.language, "file_save_as"), self.save_project_as)
        file_menu.addSeparator()
        file_menu.addAction("Export PDF...", lambda: self.export_dialog("pdf"))
        file_menu.addAction("Export PNG...", lambda: self.export_dialog("png"))
        file_menu.addAction("Export SVG...", lambda: self.export_dialog("svg"))
        file_menu.addAction("Export HTML Handout...", lambda: self.export_dialog("html"))
        file_menu.addSeparator()
        file_menu.addAction("Exit", self.close)

        edit_menu = mbar.addMenu("&Edit")
        edit_menu.addAction("Undo", self.canvas.undo)
        edit_menu.addAction("Redo", self.canvas.redo)
        edit_menu.addAction("Delete Selected", self.canvas.delete_selected)
        edit_menu.addAction("Clear Page", self.canvas.clear_page)

        view_menu = mbar.addMenu("&View")
        view_menu.addAction("Zoom In", lambda: self.canvas.set_zoom(self.canvas.zoom * 1.15))
        view_menu.addAction("Zoom Out", lambda: self.canvas.set_zoom(self.canvas.zoom / 1.15))
        view_menu.addAction("Reset View (100%)", self.canvas.reset_view)
        view_menu.addAction("Toggle Protractor on Ruler", self._toggle_protractor)
        view_menu.addAction("Toggle Fullscreen (F11)", self.toggle_fullscreen)

        ict_menu = mbar.addMenu("&ICT Lab")
        for key, label in [
            ("number_system", "Number System & Binary"),
            ("logic_gates", "Logic Gates & Truth Table"),
            ("flowchart", "Flowchart & Code Studio"),
            ("database_lab", "SQL & Database Lab"),
            ("code_editor", "Python / HTML / C Lab"),
            ("translator", "EN ↔ বাংলা Translator"),
            ("calculator", "Scientific Calculator (fx-991)"),
        ]:
            ict_menu.addAction(label, lambda _c=False, k=key: self.open_ict_tool(k))

        help_menu = mbar.addMenu("&Help")
        help_menu.addAction("About Smart Board Pro ICT", self._show_about)

    def _build_ict_dock(self) -> None:
        self._ict_dock = QDockWidget("ICT Educational Lab", self)
        self._ict_dock.setMinimumWidth(460)
        self._ict_stack = QStackedWidget()

        self._ict_widgets: Dict[str, QWidget] = {
            "number_system": NumberSystemWidget(),
            "logic_gates": LogicGatesWidget(),
            "flowchart": FlowchartWidget(),
            "database_lab": DatabaseLabWidget(),
            "code_editor": CodeEditorWidget(),
            "translator": TranslatorWidget(online_enabled=self.settings.online_translation_enabled),
            "calculator": CalculatorWidget(),
        }
        self._ict_indices: Dict[str, int] = {}
        for key, widget in self._ict_widgets.items():
            idx = self._ict_stack.addWidget(widget)
            self._ict_indices[key] = idx
            if hasattr(widget, "insert_card_requested"):
                widget.insert_card_requested.connect(self._insert_ict_card)
            if isinstance(widget, TranslatorWidget):
                widget.insert_to_board.connect(self._insert_translated_text)

        self._ict_dock.setWidget(self._ict_stack)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self._ict_dock)
        self._ict_dock.hide()

    def _build_statusbar(self) -> None:
        sb = QStatusBar(self)
        self.setStatusBar(sb)

        self._status_lbl = QLabel(tr(self.settings.language, "ready"))
        self._page_lbl = QLabel("Page 1 / 1")
        self._zoom_lbl = QLabel("100%")
        self._coords_lbl = QLabel("X: 0  Y: 0")

        self._lang_btn = QPushButton("EN / বাংলা")
        self._lang_btn.setFixedHeight(26)
        self._lang_btn.clicked.connect(self._toggle_language)

        zoom_out_btn = QPushButton("-")
        zoom_out_btn.setFixedSize(28, 26)
        zoom_out_btn.clicked.connect(lambda: self.canvas.set_zoom(self.canvas.zoom / 1.15))

        zoom_in_btn = QPushButton("+")
        zoom_in_btn.setFixedSize(28, 26)
        zoom_in_btn.clicked.connect(lambda: self.canvas.set_zoom(self.canvas.zoom * 1.15))

        sb.addWidget(self._status_lbl, stretch=1)
        sb.addPermanentWidget(self._coords_lbl)
        sb.addPermanentWidget(self._page_lbl)
        sb.addPermanentWidget(zoom_out_btn)
        sb.addPermanentWidget(self._zoom_lbl)
        sb.addPermanentWidget(zoom_in_btn)
        sb.addPermanentWidget(self._lang_btn)

    def _connect_signals(self) -> None:
        # Toolbar -> Canvas
        self.toolbar.tool_selected.connect(self._on_tool_selected)
        self.toolbar.undo_requested.connect(self.canvas.undo)
        self.toolbar.redo_requested.connect(self.canvas.redo)
        self.toolbar.clear_requested.connect(self._confirm_clear_page)
        self.toolbar.ruler_toggled.connect(self._on_ruler_toggled)
        self.toolbar.image_insert_requested.connect(self._insert_image_dialog)
        self.toolbar.spotlight_toggled.connect(self._on_spotlight_toggled)
        self.toolbar.curtain_toggled.connect(self._on_curtain_toggled)
        self.toolbar.timer_requested.connect(self._open_class_timer)
        self.toolbar.fullscreen_requested.connect(self.toggle_fullscreen)

        # Sidebar -> PageManager / ICT Dock
        self.sidebar.page_selected.connect(self._select_page)
        self.sidebar.add_page_requested.connect(self._add_page)
        self.sidebar.duplicate_page_requested.connect(self._duplicate_page)
        self.sidebar.delete_page_requested.connect(self._delete_page)
        self.sidebar.background_changed.connect(self._change_page_background)
        self.sidebar.open_ict_tool_requested.connect(self.open_ict_tool)

        # Properties -> Canvas
        self.properties.color_changed.connect(self._set_active_color)
        self.properties.stroke_width_changed.connect(self._set_stroke_width)
        self.properties.eraser_mode_changed.connect(self._set_eraser_mode)
        self.properties.shape_kind_changed.connect(self._set_shape_kind)
        self.properties.shape_fill_toggled.connect(self._set_shape_fill)
        self.properties.font_changed.connect(self._set_text_font)
        self.properties.snap_to_grid_toggled.connect(self._set_snap_to_grid)
        self.properties.palm_rejection_toggled.connect(self._set_palm_rejection)
        self.properties.palm_duster_toggled.connect(self._set_palm_duster)
        self.properties.pressure_toggled.connect(self._set_pressure_sensitivity)
        self.properties.delete_selected_requested.connect(self.canvas.delete_selected)

        # Canvas -> MainWindow
        self.canvas.content_changed.connect(self._on_canvas_modified)
        self.canvas.history_changed.connect(self.toolbar.set_history_enabled)
        self.canvas.zoom_changed.connect(lambda z: self._zoom_lbl.setText(f"{int(round(z * 100))}%"))
        self.canvas.cursor_moved.connect(lambda x, y: self._coords_lbl.setText(f"X: {int(x)}  Y: {int(y)}"))

    def _register_shortcuts(self) -> None:
        self._shortcuts = ShortcutManager(self)
        self._shortcuts.register_many(
            {
                "new_project": self.new_project,
                "open_project": self.open_project_dialog,
                "save_project": self.save_project,
                "save_project_as": self.save_project_as,
                "export_project": lambda: self.export_dialog("pdf"),
                "undo": self.canvas.undo,
                "redo": self.canvas.redo,
                "redo_alt": self.canvas.redo,
                "tool_select": lambda: self._on_tool_selected("select"),
                "tool_pen": lambda: self._on_tool_selected("pen"),
                "tool_highlighter": lambda: self._on_tool_selected("highlighter"),
                "tool_eraser": lambda: self._on_tool_selected("eraser"),
                "tool_area_eraser": lambda: self._on_tool_selected("area_eraser"),
                "tool_shapes": lambda: self._on_tool_selected("shapes"),
                "tool_text": lambda: self._on_tool_selected("text"),
                "tool_ruler": lambda: self.toolbar._ruler_btn.toggle(),
                "zoom_in": lambda: self.canvas.set_zoom(self.canvas.zoom * 1.15),
                "zoom_out": lambda: self.canvas.set_zoom(self.canvas.zoom / 1.15),
                "zoom_reset": self.canvas.reset_view,
                "prev_page": lambda: self._select_page(self.page_manager.current_index - 1),
                "next_page": lambda: self._select_page(self.page_manager.current_index + 1),
                "new_page": self._add_page,
                "toggle_fullscreen": self.toggle_fullscreen,
                "toggle_spotlight": lambda: self.toolbar._spot_btn.toggle(),
            }
        )

    # ------------------------------------------------------------------
    # Actions & Handlers
    # ------------------------------------------------------------------

    def _on_tool_selected(self, tool_name: str) -> None:
        self.toolbar.set_active_tool(tool_name)
        self.canvas.set_tool(tool_name)
        if tool_name == "highlighter":
            self.canvas.pen_tool.width = self.settings.highlighter_width
            self.canvas.pen_tool.color = self.settings.highlighter_color
        elif tool_name in {"pen", "calligraphy"}:
            self.canvas.pen_tool.color = self.settings.pen_color
            self.canvas.pen_tool.width = self.settings.pen_width
        elif tool_name == "eraser" and self.canvas.eraser_tool.mode == "area":
            self.canvas.eraser_tool.mode = "duster"

    def _set_active_color(self, hex_col: str) -> None:
        self.settings.pen_color = hex_col
        self.canvas.pen_tool.color = hex_col
        self.canvas.shape_tool.stroke_color = hex_col
        self.canvas.text_tool.color = hex_col
        self.sidebar.set_active_color(hex_col)

    def _set_stroke_width(self, width: float) -> None:
        self.settings.pen_width = width
        self.canvas.pen_tool.width = width
        self.canvas.shape_tool.stroke_width = max(1.5, width * 0.8)
        self.canvas.eraser_tool.radius = max(14.0, width * 2.2)

    def _set_eraser_mode(self, mode: str) -> None:
        self.canvas.eraser_tool.mode = mode
        self.settings.eraser_mode = mode
        if mode == "area":
            self._on_tool_selected("area_eraser")
        else:
            self._on_tool_selected("eraser")

    def _set_shape_kind(self, kind: str) -> None:
        self.canvas.shape_tool.shape_kind = kind
        self._on_tool_selected("shapes")

    def _set_shape_fill(self, enabled: bool) -> None:
        self.canvas.shape_tool.fill_color = self.canvas.shape_tool.stroke_color if enabled else ""

    def _set_text_font(self, family: str, size: int, bold: bool, italic: bool) -> None:
        self.canvas.text_tool.font_family = family
        self.canvas.text_tool.font_size = size
        self.canvas.text_tool.bold = bold
        self.canvas.text_tool.italic = italic

    def _set_snap_to_grid(self, enabled: bool) -> None:
        self.canvas.snap_to_grid = enabled
        self.settings.snap_to_grid = enabled

    def _set_palm_rejection(self, enabled: bool) -> None:
        self.canvas.touch_processor.palm_rejection = enabled
        self.settings.palm_rejection = enabled

    def _set_palm_duster(self, enabled: bool) -> None:
        self.canvas.touch_processor.palm_duster_enabled = enabled
        self.settings.palm_duster_enabled = enabled

    def _set_pressure_sensitivity(self, enabled: bool) -> None:
        self.canvas.pen_tool.pressure_sensitivity = enabled
        self.settings.pressure_sensitivity = enabled

    def _on_ruler_toggled(self, visible: bool) -> None:
        self.canvas.ruler.visible = visible
        self.canvas.update()

    def _toggle_protractor(self) -> None:
        if not self.canvas.ruler.visible:
            self.toolbar._ruler_btn.setChecked(True)
        self.canvas.ruler.show_protractor = not self.canvas.ruler.show_protractor
        self.canvas.update()

    def _on_spotlight_toggled(self, enabled: bool) -> None:
        self.canvas.spotlight_enabled = enabled
        self.canvas.update()

    def _on_curtain_toggled(self, enabled: bool) -> None:
        self.canvas.curtain_enabled = enabled
        self.canvas.update()

    def _open_class_timer(self) -> None:
        if self._timer_dialog is None:
            self._timer_dialog = ClassTimerDialog(self)
        self._timer_dialog.show()
        self._timer_dialog.raise_()

    def toggle_fullscreen(self) -> None:
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()

    def _confirm_clear_page(self) -> None:
        reply = QMessageBox.question(
            self,
            "Clear Page",
            "Clear all drawings and objects on the current page?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.canvas.clear_page()

    # ------------------------------------------------------------------
    # Page Management
    # ------------------------------------------------------------------

    def _sync_canvas_to_current_page(self) -> None:
        page = self.page_manager.current_page
        self.canvas.load_page(page.objects, page.background_style, page.commands)
        self.sidebar.refresh_pages(self.page_manager)
        self._page_lbl.setText(
            f"Page {self.page_manager.current_index + 1} / {len(self.page_manager.pages)}"
        )

    def _select_page(self, index: int) -> None:
        self.page_manager.select_page(index)
        self._sync_canvas_to_current_page()

    def _add_page(self) -> None:
        self.page_manager.add_page()
        self._on_canvas_modified()
        self._sync_canvas_to_current_page()

    def _duplicate_page(self, index: int) -> None:
        if index < 0:
            index = self.page_manager.current_index
        self.page_manager.duplicate_page(index)
        self._on_canvas_modified()
        self._sync_canvas_to_current_page()

    def _delete_page(self, index: int) -> None:
        if index < 0:
            index = self.page_manager.current_index
        if self.page_manager.delete_page(index):
            self._on_canvas_modified()
            self._sync_canvas_to_current_page()

    def _change_page_background(self, bg_style: str) -> None:
        self.page_manager.current_page.background_style = bg_style
        self.canvas.background_style = bg_style
        _key, _label, _fill_hex, _line_hex, is_dark, _pattern = get_background_spec(bg_style)
        curr_ink = self.settings.pen_color.upper()
        if is_dark and curr_ink in {"#0F172A", "#1E293B"}:
            self._set_active_color("#FFFFFF")
        elif not is_dark and curr_ink == "#FFFFFF":
            self._set_active_color("#0F172A")
        self.canvas.invalidate_cache()
        self._on_canvas_modified()
        self.canvas.update()

    # ------------------------------------------------------------------
    # ICT Tools Integration
    # ------------------------------------------------------------------

    def open_ict_tool(self, tool_key: str) -> None:
        if tool_key in self._ict_indices:
            self._ict_stack.setCurrentIndex(self._ict_indices[tool_key])
            self._ict_dock.show()
            self._ict_dock.raise_()

    def _insert_ict_card(self, card: ICTCardObject) -> None:
        center = self.canvas.screen_to_world(self.canvas.width() * 0.45, self.canvas.height() * 0.4)
        card.x = center.x() - card.width * 0.5
        card.y = center.y() - card.height * 0.5
        self.canvas.add_object_direct(card, f"Insert {card.title}")

    def _insert_translated_text(self, text: str) -> None:
        center = self.canvas.screen_to_world(self.canvas.width() * 0.4, self.canvas.height() * 0.4)
        obj = self.canvas.text_tool.create_text_object(center.x(), center.y(), text, width=420, height=110)
        self.canvas.add_object_direct(obj, "Insert Translation")

    def _insert_image_dialog(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Insert Image", "", "Images (*.png *.jpg *.jpeg *.bmp *.webp)"
        )
        if file_path:
            self.canvas.insert_image_file(file_path)

    # ------------------------------------------------------------------
    # File Save / Load / Recovery / Export
    # ------------------------------------------------------------------

    def _on_canvas_modified(self) -> None:
        self._dirty = True
        self.autosave.mark_dirty()
        self.sidebar.refresh_pages(self.page_manager)
        self._update_window_title()

    def _update_window_title(self) -> None:
        name = Path(self.current_project_path).name if self.current_project_path else "Untitled Lesson"
        star = " *" if self._dirty else ""
        self.setWindowTitle(f"{name}{star} — {__app_name__} v{__version__}")

    def new_project(self) -> None:
        if self._dirty:
            ans = QMessageBox.question(
                self,
                "Unsaved Changes",
                "Start a new lesson? Unsaved changes on the current lesson will be discarded.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if ans != QMessageBox.StandardButton.Yes:
                return
        self.page_manager.reset_new_project(self.settings.default_background)
        self.current_project_path = ""
        self._dirty = False
        self.autosave.mark_clean()
        self._sync_canvas_to_current_page()
        self._update_window_title()

    def open_project_dialog(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Open Lesson Project", "", "Smart Board Pro ICT (*.sbict)"
        )
        if path:
            self.open_project_file(path)

    def open_project_file(self, file_path: str) -> None:
        try:
            ProjectStore.load_project(file_path, self.page_manager)
            self.current_project_path = file_path
            self._dirty = False
            self.autosave.mark_clean()
            self.settings.add_recent_file(file_path)
            self._sync_canvas_to_current_page()
            self._update_window_title()
            self._status_lbl.setText(f"Opened {Path(file_path).name}")
        except Exception as exc:
            QMessageBox.critical(self, "Open Failed", f"Could not open project:\n{exc}")

    def restore_recovery_snapshot(self, snapshot_path: Path) -> None:
        try:
            payload = ProjectStore.load_project(str(snapshot_path), self.page_manager)
            self.current_project_path = str(payload.get("original_project_path", ""))
            self._dirty = True
            self._sync_canvas_to_current_page()
            self._update_window_title()
            self._status_lbl.setText("Recovered previous session")
        except Exception as exc:
            QMessageBox.warning(self, "Recovery Warning", f"Could not restore snapshot: {exc}")

    def save_project(self) -> None:
        if not self.current_project_path:
            self.save_project_as()
            return
        try:
            saved = ProjectStore.save_project(self.current_project_path, self.page_manager)
            self.current_project_path = str(saved)
            self._dirty = False
            self.autosave.mark_clean()
            self.settings.add_recent_file(str(saved))
            self._update_window_title()
            self._status_lbl.setText(f"Saved to {saved.name}")
        except Exception as exc:
            QMessageBox.critical(self, "Save Failed", f"Could not save project:\n{exc}")

    def save_project_as(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "Save Lesson Project", "lesson.sbict", "Smart Board Pro ICT (*.sbict)"
        )
        if not path:
            return
        self.current_project_path = path
        self.save_project()

    def export_dialog(self, fmt: str) -> None:
        filters = {
            "pdf": ("Export Multi-Page PDF", "lesson.pdf", "PDF Document (*.pdf)"),
            "png": ("Export Current Page as PNG", "page.png", "PNG Image (*.png)"),
            "svg": ("Export Current Page as SVG", "page.svg", "SVG Vector (*.svg)"),
            "html": ("Export Lesson HTML Handout", "lesson_handout.html", "HTML File (*.html)"),
        }
        title, default_name, flt = filters[fmt]
        path, _ = QFileDialog.getSaveFileName(self, title, default_name, flt)
        if not path:
            return
        try:
            if fmt == "pdf":
                LessonExporter.export_pdf(self.page_manager, path)
            elif fmt == "png":
                LessonExporter.export_png(self.page_manager.current_page, path)
            elif fmt == "svg":
                LessonExporter.export_svg(self.page_manager.current_page, path)
            elif fmt == "html":
                LessonExporter.export_html_handout(self.page_manager, path, Path(path).stem)
            self._status_lbl.setText(f"Exported {Path(path).name}")
        except Exception as exc:
            QMessageBox.critical(self, "Export Failed", f"Could not export:\n{exc}")

    def _toggle_language(self) -> None:
        self.settings.language = "bn" if self.settings.language == "en" else "en"
        self.settings.save()
        self.toolbar.retranslate(self.settings.language)
        self.sidebar.retranslate(self.settings.language)
        self._status_lbl.setText(tr(self.settings.language, "ready"))

    def _show_about(self) -> None:
        QMessageBox.information(
            self,
            f"About {__app_name__}",
            (
                f"{__app_name__} v{__version__}\n\n"
                "Interactive Windows Desktop Smart Board & ICT Teaching Suite.\n"
                "Supports Touch, Stylus, Mouse, Bangla Unicode, and Offline ICT Labs."
            ),
        )

    def closeEvent(self, ev: QCloseEvent) -> None:
        self.canvas._commit_inline_text()
        self.settings.window_maximized = self.isMaximized()
        self.settings.save()
        if self._dirty:
            ans = QMessageBox.question(
                self,
                "Save Before Exit",
                "You have unsaved changes. Save lesson before closing?",
                QMessageBox.StandardButton.Save
                | QMessageBox.StandardButton.Discard
                | QMessageBox.StandardButton.Cancel,
            )
            if ans == QMessageBox.StandardButton.Cancel:
                ev.ignore()
                return
            if ans == QMessageBox.StandardButton.Save:
                self.save_project()
        self.autosave.stop()
        ev.accept()

    def _is_typing_widget_focused(self) -> bool:
        fw = QApplication.focusWidget()
        return isinstance(fw, (QLineEdit, QTextEdit, QPlainTextEdit))

    def keyPressEvent(self, ev: QKeyEvent) -> None:
        if not self._is_typing_widget_focused() and self.canvas._text_editor is None:
            if ev.key() in (Qt.Key.Key_Space, Qt.Key.Key_Delete, Qt.Key.Key_Backspace, Qt.Key.Key_Escape):
                self.canvas.keyPressEvent(ev)
                return
        super().keyPressEvent(ev)

    def keyReleaseEvent(self, ev: QKeyEvent) -> None:
        if not self._is_typing_widget_focused() and self.canvas._text_editor is None:
            if ev.key() == Qt.Key.Key_Space:
                self.canvas.keyReleaseEvent(ev)
                return
        super().keyReleaseEvent(ev)

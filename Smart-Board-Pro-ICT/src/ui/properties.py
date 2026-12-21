"""Contextual tool properties modules for Color, Stroke & Eraser, Shapes, Text, and Smart Board Input."""

from __future__ import annotations

from typing import Dict, Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from src.tools.shapes import SHAPE_KINDS


COLOR_PALETTE = [
    "#0F172A",  # Slate Ink
    "#FFFFFF",  # Chalk White
    "#DC2626",  # Crimson
    "#0284C7",  # Azure
    "#059669",  # Emerald
    "#D97706",  # Amber
    "#7C3AED",  # Violet
    "#FACC15",  # Highlighter Yellow
]


class PropertiesPanel(QWidget):
    """Controller & modular section builder for stroke color/width, eraser, shapes, Bangla text, and touch."""

    color_changed = Signal(str)
    stroke_width_changed = Signal(float)
    eraser_mode_changed = Signal(str)
    shape_kind_changed = Signal(str)
    shape_fill_toggled = Signal(bool)
    font_changed = Signal(str, int, bool, bool)
    snap_to_grid_toggled = Signal(bool)
    palm_rejection_toggled = Signal(bool)
    palm_duster_toggled = Signal(bool)
    pressure_toggled = Signal(bool)
    delete_selected_requested = Signal()

    def __init__(self, embedded: bool = False, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._embedded = embedded
        self.sections: Dict[str, QWidget] = {
            "color": self._build_color_section(),
            "stroke": self._build_stroke_section(),
            "shape": self._build_shape_section(),
            "text": self._build_text_section(),
            "input": self._build_input_section(),
        }

        if not embedded:
            self.setMinimumWidth(220)
            self.setMaximumWidth(265)
            layout = QVBoxLayout(self)
            layout.setContentsMargins(8, 8, 8, 8)
            layout.setSpacing(10)
            for key in ("color", "stroke", "shape", "text", "input"):
                layout.addWidget(self.sections[key])
            layout.addStretch()

    def _build_color_section(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(8)

        grp = QGroupBox("Ink & Shape Color")
        grid = QGridLayout(grp)
        grid.setSpacing(6)
        for idx, hex_col in enumerate(COLOR_PALETTE):
            btn = QPushButton()
            btn.setFixedSize(40, 32)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setStyleSheet(
                f"background-color: {hex_col}; border: 1.5px solid #94A3B8; border-radius: 6px;"
            )
            btn.clicked.connect(lambda _c=False, h=hex_col: self.color_changed.emit(h))
            grid.addWidget(btn, idx // 4, idx % 4)
        v.addWidget(grp)
        v.addStretch()
        return w

    def _build_stroke_section(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(8)

        grp = QGroupBox("Stroke & Eraser")
        sv = QVBoxLayout(grp)
        self._width_label = QLabel("Thickness: 3.5 px")
        self._width_slider = QSlider(Qt.Orientation.Horizontal)
        self._width_slider.setRange(1, 36)
        self._width_slider.setValue(4)
        self._width_slider.valueChanged.connect(self._on_width_change)
        sv.addWidget(self._width_label)
        sv.addWidget(self._width_slider)

        sv.addWidget(QLabel("Eraser Mode:"))
        self._eraser_combo = QComboBox()
        self._eraser_combo.addItem("Duster Eraser (Palm / 3-4 Fingers / Brush)", "duster")
        self._eraser_combo.addItem("Selection Eraser (Select Area Box)", "area")
        self._eraser_combo.addItem("Partial Eraser (Point Split)", "point")
        self._eraser_combo.addItem("Object Eraser (Whole Stroke)", "stroke")
        self._eraser_combo.currentIndexChanged.connect(
            lambda: self.eraser_mode_changed.emit(str(self._eraser_combo.currentData()))
        )
        sv.addWidget(self._eraser_combo)
        v.addWidget(grp)
        v.addStretch()
        return w

    def _build_shape_section(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(8)

        grp = QGroupBox("Shape Tool")
        shv = QVBoxLayout(grp)
        self._shape_combo = QComboBox()
        for kind, label in SHAPE_KINDS:
            self._shape_combo.addItem(label, kind)
        self._shape_combo.currentIndexChanged.connect(
            lambda: self.shape_kind_changed.emit(str(self._shape_combo.currentData()))
        )
        shv.addWidget(self._shape_combo)
        self._fill_chk = QCheckBox("Fill Shape Interior")
        self._fill_chk.toggled.connect(self.shape_fill_toggled.emit)
        shv.addWidget(self._fill_chk)
        v.addWidget(grp)
        v.addStretch()
        return w

    def _build_text_section(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(8)

        grp = QGroupBox("Text (Bangla / English)")
        tv = QVBoxLayout(grp)
        self._font_combo = QComboBox()
        self._font_combo.addItems(
            ["Nirmala UI", "Noto Sans Bengali", "Kalpurush", "Vrinda", "Segoe UI", "JetBrains Mono"]
        )
        self._font_combo.currentTextChanged.connect(self._emit_font)

        size_row = QHBoxLayout()
        size_row.addWidget(QLabel("Size:"))
        self._font_size = QSpinBox()
        self._font_size.setRange(10, 96)
        self._font_size.setValue(24)
        self._font_size.valueChanged.connect(self._emit_font)
        size_row.addWidget(self._font_size)

        style_row = QHBoxLayout()
        self._bold_chk = QCheckBox("Bold")
        self._italic_chk = QCheckBox("Italic")
        self._bold_chk.toggled.connect(self._emit_font)
        self._italic_chk.toggled.connect(self._emit_font)
        style_row.addWidget(self._bold_chk)
        style_row.addWidget(self._italic_chk)

        tv.addWidget(self._font_combo)
        tv.addLayout(size_row)
        tv.addLayout(style_row)
        v.addWidget(grp)
        v.addStretch()
        return w

    def _build_input_section(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(8)

        grp = QGroupBox("Smart Board Input")
        bv = QVBoxLayout(grp)
        self._snap_chk = QCheckBox("Snap Shapes to Grid")
        self._snap_chk.toggled.connect(self.snap_to_grid_toggled.emit)
        self._palm_chk = QCheckBox("Palm Rejection (Stylus)")
        self._palm_chk.setChecked(True)
        self._palm_chk.toggled.connect(self.palm_rejection_toggled.emit)
        self._palm_duster_chk = QCheckBox("Palm / 3-4 Finger Duster")
        self._palm_duster_chk.setChecked(True)
        self._palm_duster_chk.toggled.connect(self.palm_duster_toggled.emit)
        self._pressure_chk = QCheckBox("Stylus Pressure")
        self._pressure_chk.setChecked(True)
        self._pressure_chk.toggled.connect(self.pressure_toggled.emit)
        bv.addWidget(self._snap_chk)
        bv.addWidget(self._palm_chk)
        bv.addWidget(self._palm_duster_chk)
        bv.addWidget(self._pressure_chk)
        v.addWidget(grp)

        del_btn = QPushButton("Delete Selected Item")
        del_btn.setMinimumHeight(34)
        del_btn.clicked.connect(self.delete_selected_requested.emit)
        v.addWidget(del_btn)
        v.addStretch()
        return w

    def sync_from_settings(
        self,
        pen_width: float,
        snap_to_grid: bool,
        palm_rejection: bool,
        pressure_sensitivity: bool,
        palm_duster_enabled: bool = True,
        eraser_mode: str = "duster",
    ) -> None:
        w_val = max(1, min(36, int(round(pen_width))))
        self._width_slider.blockSignals(True)
        self._width_slider.setValue(w_val)
        self._width_slider.blockSignals(False)
        self._width_label.setText(f"Thickness: {w_val} px")

        self._eraser_combo.blockSignals(True)
        e_idx = self._eraser_combo.findData(eraser_mode)
        if e_idx >= 0:
            self._eraser_combo.setCurrentIndex(e_idx)
        self._eraser_combo.blockSignals(False)

        for chk, val in (
            (self._snap_chk, snap_to_grid),
            (self._palm_chk, palm_rejection),
            (self._palm_duster_chk, palm_duster_enabled),
            (self._pressure_chk, pressure_sensitivity),
        ):
            chk.blockSignals(True)
            chk.setChecked(val)
            chk.blockSignals(False)

    def _on_width_change(self, val: int) -> None:
        self._width_label.setText(f"Thickness: {val} px")
        self.stroke_width_changed.emit(float(val))

    def _emit_font(self) -> None:
        self.font_changed.emit(
            self._font_combo.currentText(),
            self._font_size.value(),
            self._bold_chk.isChecked(),
            self._italic_chk.isChecked(),
        )

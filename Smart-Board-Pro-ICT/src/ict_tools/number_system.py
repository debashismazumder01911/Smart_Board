"""Interactive Number System Converter, Binary Arithmetic, and Unicode Inspector widget."""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from src.canvas.objects import ICTCardObject
from src.ict_tools.engines import NumberSystemEngine


class NumberSystemWidget(QWidget):
    """Classroom interactive Number System & Unicode Lab."""

    insert_card_requested = Signal(object)  # ICTCardObject

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._last_result = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        title = QLabel("Number System Converter & Binary Lab")
        title.setFont(QFont("Segoe UI", 12, QFont.Weight.DemiBold))
        layout.addWidget(title)

        tabs = QTabWidget()
        tabs.addTab(self._build_converter_tab(), "Base Converter")
        tabs.addTab(self._build_binary_add_tab(), "Binary Arithmetic")
        tabs.addTab(self._build_unicode_tab(), "ASCII / বাংলা Unicode")
        layout.addWidget(tabs)

        self._convert_now()

    def _build_converter_tab(self) -> QWidget:
        panel = QWidget()
        v = QVBoxLayout(panel)
        v.setSpacing(8)

        in_row = QHBoxLayout()
        self._base_combo = QComboBox()
        self._base_combo.addItem("Decimal (10)", 10)
        self._base_combo.addItem("Binary (2)", 2)
        self._base_combo.addItem("Octal (8)", 8)
        self._base_combo.addItem("Hexadecimal (16)", 16)
        self._base_combo.currentIndexChanged.connect(self._convert_now)

        self._input_edit = QLineEdit("25.625")
        self._input_edit.setFont(QFont("JetBrains Mono", 11))
        self._input_edit.textChanged.connect(self._convert_now)
        in_row.addWidget(self._base_combo)
        in_row.addWidget(self._input_edit)
        v.addLayout(in_row)

        self._err_label = QLabel("")
        self._err_label.setStyleSheet("color: #DC2626; font-size: 12px;")
        v.addWidget(self._err_label)

        form = QFormLayout()
        mono = QFont("JetBrains Mono", 11, QFont.Weight.Medium)
        self._bin_out = QLineEdit()
        self._oct_out = QLineEdit()
        self._dec_out = QLineEdit()
        self._hex_out = QLineEdit()
        self._comp8_out = QLineEdit()
        for fld in (self._bin_out, self._oct_out, self._dec_out, self._hex_out, self._comp8_out):
            fld.setReadOnly(True)
            fld.setFont(mono)
        form.addRow("Binary (2):", self._bin_out)
        form.addRow("Octal (8):", self._oct_out)
        form.addRow("Decimal (10):", self._dec_out)
        form.addRow("Hex (16):", self._hex_out)
        form.addRow("2's Comp (8-bit):", self._comp8_out)
        v.addLayout(form)

        v.addWidget(QLabel("Step-by-Step Division / Positional Breakdown:"))
        self._steps_table = QTableWidget(0, 4)
        self._steps_table.setHorizontalHeaderLabels(["Dividend", "Base", "Quotient", "Remainder"])
        self._steps_table.horizontalHeader().setStretchLastSection(True)
        v.addWidget(self._steps_table)

        insert_btn = QPushButton("Insert Conversion Card to Board")
        insert_btn.setMinimumHeight(38)
        insert_btn.clicked.connect(self._emit_board_card)
        v.addWidget(insert_btn)
        return panel

    def _build_binary_add_tab(self) -> QWidget:
        panel = QWidget()
        v = QVBoxLayout(panel)
        form = QFormLayout()
        self._bin_a = QLineEdit("10110")
        self._bin_b = QLineEdit("01101")
        self._bin_res = QLabel("")
        self._bin_res.setFont(QFont("JetBrains Mono", 11))
        calc_btn = QPushButton("Calculate A + B")
        calc_btn.setMinimumHeight(36)
        calc_btn.clicked.connect(self._calc_binary_add)
        form.addRow("Binary A:", self._bin_a)
        form.addRow("Binary B:", self._bin_b)
        v.addLayout(form)
        v.addWidget(calc_btn)
        v.addWidget(self._bin_res)
        v.addStretch()
        self._calc_binary_add()
        return panel

    def _build_unicode_tab(self) -> QWidget:
        panel = QWidget()
        v = QVBoxLayout(panel)
        self._uni_input = QLineEdit("ICT বাংলা")
        self._uni_input.textChanged.connect(self._update_unicode_table)
        v.addWidget(QLabel("Inspect UTF-16 / Unicode Codepoints (English & বাংলা):"))
        v.addWidget(self._uni_input)
        self._uni_table = QTableWidget(0, 4)
        self._uni_table.setHorizontalHeaderLabels(["Char", "Codepoint", "Decimal", "Binary"])
        self._uni_table.horizontalHeader().setStretchLastSection(True)
        v.addWidget(self._uni_table)
        self._update_unicode_table()
        return panel

    def _convert_now(self) -> None:
        base = int(self._base_combo.currentData())
        raw = self._input_edit.text().strip()
        try:
            res = NumberSystemEngine.convert_all(raw, base)
        except ValueError as exc:
            self._err_label.setText(str(exc))
            return
        self._err_label.setText("")
        self._last_result = res
        self._bin_out.setText(res.binary)
        self._oct_out.setText(res.octal)
        self._dec_out.setText(res.decimal)
        self._hex_out.setText(res.hexadecimal)
        self._comp8_out.setText(res.twos_complement_8bit)

        self._steps_table.setRowCount(len(res.steps_from_decimal))
        for r, step in enumerate(res.steps_from_decimal):
            self._steps_table.setItem(r, 0, QTableWidgetItem(step.dividend_or_factor))
            self._steps_table.setItem(r, 1, QTableWidgetItem(str(step.base)))
            self._steps_table.setItem(r, 2, QTableWidgetItem(step.quotient_or_int))
            self._steps_table.setItem(r, 3, QTableWidgetItem(step.remainder_or_frac))

    def _calc_binary_add(self) -> None:
        try:
            res = NumberSystemEngine.binary_add(self._bin_a.text(), self._bin_b.text())
            self._bin_res.setText(
                f"{self._bin_a.text()} ({res['a_dec']}) + {self._bin_b.text()} ({res['b_dec']}) "
                f"= {res['sum_bin']} ({res['sum_dec']})"
            )
        except ValueError:
            self._bin_res.setText("Invalid binary digits (use only 0 and 1).")

    def _update_unicode_table(self) -> None:
        txt = self._uni_input.text()
        self._uni_table.setRowCount(len(txt))
        for i, ch in enumerate(txt):
            cp = ord(ch)
            self._uni_table.setItem(i, 0, QTableWidgetItem(ch))
            self._uni_table.setItem(i, 1, QTableWidgetItem(f"U+{cp:04X}"))
            self._uni_table.setItem(i, 2, QTableWidgetItem(str(cp)))
            self._uni_table.setItem(i, 3, QTableWidgetItem(format(cp, "b")))

    def _emit_board_card(self) -> None:
        if self._last_result is None:
            return
        r = self._last_result
        card = ICTCardObject(
            title=f"Number System: ({r.input_value})_{r.input_base}",
            category="number_system",
            width=460,
            height=240,
            headers=["System", "Base", "Converted Value"],
            rows=[
                ["Binary", "2", r.binary],
                ["Octal", "8", r.octal],
                ["Decimal", "10", r.decimal],
                ["Hexadecimal", "16", r.hexadecimal],
                ["2's Comp", "8-bit", r.twos_complement_8bit],
            ],
            accent_color="#0284C7",
        )
        self.insert_card_requested.emit(card)

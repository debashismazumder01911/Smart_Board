"""Offline English <-> Bangla ICT glossary and optional online translation widget."""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from src.translation.engine import ICT_EN_TO_BN, TranslationResult, TranslatorEngine


class TranslatorWidget(QWidget):
    """Interactive EN <-> Bangla ICT translation & classroom glossary panel."""

    insert_to_board = Signal(str)

    def __init__(self, online_enabled: bool = False, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.engine = TranslatorEngine()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        header = QLabel("EN ↔ বাংলা ICT Translator & Classroom Glossary")
        header.setFont(QFont("Segoe UI", 12, QFont.Weight.DemiBold))
        layout.addWidget(header)

        ctrl_row = QHBoxLayout()
        self._dir_combo = QComboBox()
        self._dir_combo.addItem("English → বাংলা", ("en", "bn"))
        self._dir_combo.addItem("বাংলা → English", ("bn", "en"))
        self._online_chk = QCheckBox("Use Online Translation API (optional)")
        self._online_chk.setChecked(online_enabled)
        ctrl_row.addWidget(self._dir_combo)
        ctrl_row.addWidget(self._online_chk)
        ctrl_row.addStretch()
        layout.addLayout(ctrl_row)

        self._input = QTextEdit()
        self._input.setMaximumHeight(82)
        self._input.setPlaceholderText("Enter ICT term or sentence (e.g., Logic Gate, Algorithm, সংখ্যা পদ্ধতি)...")
        layout.addWidget(self._input)

        btn_row = QHBoxLayout()
        translate_btn = QPushButton("Translate")
        translate_btn.setMinimumHeight(36)
        translate_btn.clicked.connect(self._on_translate)
        insert_btn = QPushButton("Insert to Board")
        insert_btn.setMinimumHeight(36)
        insert_btn.clicked.connect(self._on_insert)
        btn_row.addWidget(translate_btn)
        btn_row.addWidget(insert_btn)
        layout.addLayout(btn_row)

        self._output = QTextEdit()
        self._output.setReadOnly(True)
        self._output.setMaximumHeight(86)
        layout.addWidget(self._output)

        search_row = QHBoxLayout()
        search_row.addWidget(QLabel("Offline Glossary Filter:"))
        self._search_edit = QLineEdit()
        self._search_edit.setPlaceholderText("Filter 80+ offline ICT terms...")
        self._search_edit.textChanged.connect(self._populate_glossary)
        search_row.addWidget(self._search_edit)
        layout.addLayout(search_row)

        self._table = QTableWidget(0, 2)
        self._table.setHorizontalHeaderLabels(["English Term", "বাংলা অর্থ / পরিভাষা"])
        self._table.horizontalHeader().setStretchLastSection(True)
        self._table.setColumnWidth(0, 175)
        self._table.cellDoubleClicked.connect(self._on_glossary_double_click)
        layout.addWidget(self._table)

        self._populate_glossary("")

    def _on_translate(self) -> None:
        src, dst = self._dir_combo.currentData()
        res = self.engine.translate(
            self._input.toPlainText(),
            source_lang=src,
            target_lang=dst,
            allow_online=self._online_chk.isChecked(),
        )
        self._output.setPlainText(f"{res.translated_text}\n\n[Source: {res.mode}]")

    def _on_insert(self) -> None:
        txt = self._output.toPlainText().split("\n\n[Source:")[0].strip()
        if not txt:
            txt = self._input.toPlainText().strip()
        if txt:
            self.insert_to_board.emit(txt)

    def _populate_glossary(self, query: str) -> None:
        rows = self.engine.search_glossary(query)
        self._table.setRowCount(len(rows))
        for r, (en, bn) in enumerate(rows):
            self._table.setItem(r, 0, QTableWidgetItem(en.title()))
            self._table.setItem(r, 1, QTableWidgetItem(bn))

    def _on_glossary_double_click(self, row: int, _col: int) -> None:
        en_item = self._table.item(row, 0)
        bn_item = self._table.item(row, 1)
        if en_item and bn_item:
            self.insert_to_board.emit(f"{en_item.text()} — {bn_item.text()}")

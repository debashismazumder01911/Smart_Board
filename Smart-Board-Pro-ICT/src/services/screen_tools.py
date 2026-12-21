"""Floating classroom timer and stopwatch dialog."""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)


class ClassTimerDialog(QDialog):
    """Non-modal floating classroom countdown timer & stopwatch."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Classroom Timer")
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
        self.resize(310, 190)

        self._remaining_sec: int = 300
        self._running: bool = False

        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._tick)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        self._display = QLabel("05:00")
        self._display.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._display.setFont(QFont("JetBrains Mono", 34, QFont.Weight.Bold))
        self._display.setStyleSheet(
            "color: #0F172A; background: #F1F5F9; border-radius: 10px; padding: 10px;"
        )
        layout.addWidget(self._display)

        preset_row = QHBoxLayout()
        preset_row.addWidget(QLabel("Minutes:"))
        self._min_spin = QSpinBox()
        self._min_spin.setRange(1, 120)
        self._min_spin.setValue(5)
        self._min_spin.valueChanged.connect(self._apply_minutes)
        preset_row.addWidget(self._min_spin)
        layout.addLayout(preset_row)

        btn_row = QHBoxLayout()
        self._start_btn = QPushButton("Start")
        self._start_btn.setMinimumHeight(38)
        self._start_btn.clicked.connect(self._toggle)

        reset_btn = QPushButton("Reset")
        reset_btn.setMinimumHeight(38)
        reset_btn.clicked.connect(self._reset)

        btn_row.addWidget(self._start_btn)
        btn_row.addWidget(reset_btn)
        layout.addLayout(btn_row)

    def _apply_minutes(self, mins: int) -> None:
        if not self._running:
            self._remaining_sec = mins * 60
            self._update_label()

    def _toggle(self) -> None:
        if self._running:
            self._timer.stop()
            self._running = False
            self._start_btn.setText("Resume")
        else:
            if self._remaining_sec <= 0:
                self._remaining_sec = self._min_spin.value() * 60
            self._timer.start()
            self._running = True
            self._start_btn.setText("Pause")

    def _reset(self) -> None:
        self._timer.stop()
        self._running = False
        self._remaining_sec = self._min_spin.value() * 60
        self._start_btn.setText("Start")
        self._display.setStyleSheet(
            "color: #0F172A; background: #F1F5F9; border-radius: 10px; padding: 10px;"
        )
        self._update_label()

    def _tick(self) -> None:
        if self._remaining_sec > 0:
            self._remaining_sec -= 1
            self._update_label()
        if self._remaining_sec == 0:
            self._timer.stop()
            self._running = False
            self._start_btn.setText("Start")
            self._display.setStyleSheet(
                "color: #FFFFFF; background: #DC2626; border-radius: 10px; padding: 10px;"
            )

    def _update_label(self) -> None:
        mins, secs = divmod(self._remaining_sec, 60)
        self._display.setText(f"{mins:02d}:{secs:02d}")

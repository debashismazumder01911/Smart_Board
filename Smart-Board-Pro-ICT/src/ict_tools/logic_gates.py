"""Interactive Digital Logic Gate Simulator & Truth Table Generator."""

from __future__ import annotations

import uuid
from typing import Dict, List, Optional, Tuple

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QMouseEvent, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QComboBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from src.canvas.objects import ICTCardObject
from src.ict_tools.engines import (
    GATE_INPUT_COUNTS,
    LOGIC_GATE_PRESETS,
    LogicCircuitEngine,
    LogicNode,
)


class LogicSchematicCanvas(QWidget):
    """Interactive schematic editor supporting gate dragging, input toggling, and wiring."""

    circuit_changed = Signal()

    def __init__(self, engine: LogicCircuitEngine, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.engine = engine
        self.setMinimumHeight(250)
        self._dragging_id: Optional[str] = None
        self._drag_offset = QPointF()
        self._wiring_src_id: Optional[str] = None
        self._hover_pos = QPointF()
        self.setMouseTracking(True)

    def _pin_positions(self, node: LogicNode) -> Tuple[List[QPointF], Optional[QPointF]]:
        in_count = GATE_INPUT_COUNTS.get(node.gate_type, 2)
        w, h = 76.0, 44.0
        in_pins: List[QPointF] = []
        if in_count == 1:
            in_pins.append(QPointF(node.x, node.y + h * 0.5))
        elif in_count == 2:
            in_pins.append(QPointF(node.x, node.y + h * 0.28))
            in_pins.append(QPointF(node.x, node.y + h * 0.72))
        out_pin = None if node.gate_type == "OUTPUT" else QPointF(node.x + w, node.y + h * 0.5)
        return in_pins, out_pin

    def mousePressEvent(self, ev: QMouseEvent) -> None:
        pos = ev.position()
        # 1. Check input pins first to complete a wire
        if self._wiring_src_id is not None:
            for nid, node in self.engine.nodes.items():
                in_pins, _ = self._pin_positions(node)
                for pin_idx, p_pt in enumerate(in_pins):
                    if (pos - p_pt).manhattanLength() <= 14.0:
                        self.engine.connect(uuid.uuid4().hex[:8], self._wiring_src_id, nid, pin_idx)
                        self._wiring_src_id = None
                        self.engine.evaluate()
                        self.circuit_changed.emit()
                        self.update()
                        return
            self._wiring_src_id = None
            self.update()
            return

        # 2. Check output pins to start a wire
        for nid, node in self.engine.nodes.items():
            _, out_pin = self._pin_positions(node)
            if out_pin is not None and (pos - out_pin).manhattanLength() <= 13.0:
                self._wiring_src_id = nid
                self._hover_pos = pos
                self.update()
                return

        # 3. Check node body: toggle INPUT on right-click or double-click, drag on left-click
        for nid, node in reversed(list(self.engine.nodes.items())):
            rect = QRectF(node.x, node.y, 76.0, 44.0)
            if rect.contains(pos):
                if ev.button() == Qt.MouseButton.RightButton:
                    self.engine.remove_node(nid)
                    self.engine.evaluate()
                    self.circuit_changed.emit()
                    self.update()
                    return
                if node.gate_type == "INPUT" and pos.x() < node.x + 28.0:
                    node.state = 1 - node.state
                    self.engine.evaluate()
                    self.circuit_changed.emit()
                    self.update()
                    return
                self._dragging_id = nid
                self._drag_offset = QPointF(pos.x() - node.x, pos.y() - node.y)
                return

    def mouseDoubleClickEvent(self, ev: QMouseEvent) -> None:
        pos = ev.position()
        for node in self.engine.nodes.values():
            if node.gate_type == "INPUT" and QRectF(node.x, node.y, 76.0, 44.0).contains(pos):
                node.state = 1 - node.state
                self.engine.evaluate()
                self.circuit_changed.emit()
                self.update()
                return

    def mouseMoveEvent(self, ev: QMouseEvent) -> None:
        self._hover_pos = ev.position()
        if self._dragging_id and self._dragging_id in self.engine.nodes:
            node = self.engine.nodes[self._dragging_id]
            node.x = max(8.0, min(self.width() - 84.0, ev.position().x() - self._drag_offset.x()))
            node.y = max(8.0, min(self.height() - 52.0, ev.position().y() - self._drag_offset.y()))
            self.update()
        elif self._wiring_src_id:
            self.update()

    def mouseReleaseEvent(self, ev: QMouseEvent) -> None:
        self._dragging_id = None

    def paintEvent(self, ev) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.fillRect(self.rect(), QColor("#F8FAFC"))

        # Subtle dot grid
        painter.setPen(QPen(QColor("#CBD5E1"), 1.0))
        for gx in range(16, self.width(), 24):
            for gy in range(16, self.height(), 24):
                painter.drawPoint(gx, gy)

        # Draw wires
        for wire in self.engine.wires:
            src = self.engine.nodes.get(wire.src_node_id)
            dst = self.engine.nodes.get(wire.dst_node_id)
            if not src or not dst:
                continue
            _, p_start = self._pin_positions(src)
            in_pins, _ = self._pin_positions(dst)
            if p_start is None or wire.dst_pin >= len(in_pins):
                continue
            p_end = in_pins[wire.dst_pin]
            active = bool(src.state)
            col = QColor("#059669" if active else "#64748B")
            painter.setPen(QPen(col, 2.6 if active else 1.8))
            mid_x = (p_start.x() + p_end.x()) * 0.5
            path = QPainterPath(p_start)
            path.cubicTo(QPointF(mid_x, p_start.y()), QPointF(mid_x, p_end.y()), p_end)
            painter.drawPath(path)

        # Active wiring preview
        if self._wiring_src_id and self._wiring_src_id in self.engine.nodes:
            _, p_start = self._pin_positions(self.engine.nodes[self._wiring_src_id])
            if p_start is not None:
                painter.setPen(QPen(QColor("#0284C7"), 2.0, Qt.PenStyle.DashLine))
                painter.drawLine(p_start, self._hover_pos)

        # Draw nodes
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.DemiBold))
        for node in self.engine.nodes.values():
            rect = QRectF(node.x, node.y, 76.0, 44.0)
            is_high = bool(node.state)
            if node.gate_type in {"INPUT", "OUTPUT"}:
                fill = QColor("#DCFCE7" if is_high else "#E2E8F0")
                border = QColor("#059669" if is_high else "#475569")
            else:
                fill = QColor("#FFFFFF")
                border = QColor("#0284C7" if is_high else "#334155")

            painter.setPen(QPen(border, 1.8))
            painter.setBrush(QBrush(fill))
            painter.drawRoundedRect(rect, 8.0, 8.0)

            text = f"{node.label}={node.state}" if node.gate_type in {"INPUT", "OUTPUT"} else node.gate_type
            painter.setPen(QPen(QColor("#0F172A")))
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, text)

            in_pins, out_pin = self._pin_positions(node)
            painter.setBrush(QBrush(QColor("#FFFFFF")))
            painter.setPen(QPen(QColor("#334155"), 1.5))
            for p_in in in_pins:
                painter.drawEllipse(p_in, 4.5, 4.5)
            if out_pin is not None:
                painter.setBrush(QBrush(QColor("#0284C7")))
                painter.drawEllipse(out_pin, 5.0, 5.0)
        painter.end()


class LogicGatesWidget(QWidget):
    """Digital Logic Gate Simulator, Boolean Evaluator, and Truth Table panel."""

    insert_card_requested = Signal(object)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.engine = LogicCircuitEngine()
        self._node_counter = 1

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        title = QLabel("Digital Logic Gate Simulator & Truth Table")
        title.setFont(QFont("Segoe UI", 12, QFont.Weight.DemiBold))
        layout.addWidget(title)

        preset_row = QHBoxLayout()
        self._preset_combo = QComboBox()
        self._preset_combo.addItems(LOGIC_GATE_PRESETS)
        self._preset_combo.currentIndexChanged.connect(lambda _idx: self._load_preset())
        load_btn = QPushButton("Load Circuit")
        load_btn.clicked.connect(self._load_preset)
        clear_btn = QPushButton("Clear")
        clear_btn.clicked.connect(self._clear_circuit)
        preset_row.addWidget(self._preset_combo, stretch=1)
        preset_row.addWidget(load_btn)
        preset_row.addWidget(clear_btn)
        layout.addLayout(preset_row)

        gate_grid = QGridLayout()
        gate_grid.setSpacing(4)
        gate_palette = [
            "INPUT", "AND", "OR", "NOT", "BUFFER",
            "OUTPUT", "NAND", "NOR", "XOR", "XNOR",
        ]
        for idx, gtype in enumerate(gate_palette):
            btn = QPushButton(gtype)
            btn.setMinimumHeight(28)
            btn.clicked.connect(lambda _chk=False, g=gtype: self._add_gate(g))
            gate_grid.addWidget(btn, idx // 5, idx % 5)
        layout.addLayout(gate_grid)

        hint = QLabel("Click left half of INPUT or double-click INPUT to toggle 0/1. Click blue output pin then input pin to wire. Right-click removes gate.")
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #475569; font-size: 11px;")
        layout.addWidget(hint)

        self._schematic = LogicSchematicCanvas(self.engine)
        self._schematic.circuit_changed.connect(self._refresh_truth_table)
        layout.addWidget(self._schematic, stretch=2)

        expr_row = QHBoxLayout()
        self._expr_edit = QLineEdit("(A AND B) OR (NOT C)")
        eval_btn = QPushButton("Eval Boolean Expr")
        eval_btn.clicked.connect(self._eval_boolean_expr)
        expr_row.addWidget(self._expr_edit)
        expr_row.addWidget(eval_btn)
        layout.addLayout(expr_row)

        self._truth_table = QTableWidget(0, 0)
        self._truth_table.setMaximumHeight(180)
        layout.addWidget(self._truth_table, stretch=1)

        insert_btn = QPushButton("Insert Truth Table to Board")
        insert_btn.setMinimumHeight(36)
        insert_btn.clicked.connect(self._emit_truth_table_card)
        layout.addWidget(insert_btn)

        self._load_preset()

    def _clear_circuit(self) -> None:
        self.engine.clear()
        self._node_counter = 1
        self._refresh_truth_table()
        self._schematic.update()

    def _add_gate(self, gate_type: str) -> None:
        idx = self._node_counter
        self._node_counter += 1
        if gate_type == "INPUT":
            existing_in = sum(1 for n in self.engine.nodes.values() if n.gate_type == "INPUT")
            label = chr(ord("A") + min(25, existing_in))
        elif gate_type == "OUTPUT":
            existing_out = sum(1 for n in self.engine.nodes.values() if n.gate_type == "OUTPUT")
            label = f"Y{existing_out + 1}" if existing_out else "Y"
        else:
            label = gate_type
        node = LogicNode(
            node_id=f"g{idx}",
            gate_type=gate_type,
            label=label,
            x=40.0 + ((idx * 35) % 240),
            y=40.0 + ((idx * 25) % 140),
        )
        self.engine.add_node(node)
        self.engine.evaluate()
        self._refresh_truth_table()
        self._schematic.update()

    def _load_preset(self) -> None:
        name = self._preset_combo.currentText()
        self.engine.load_preset(name)
        expr_map = {
            "AND gate": "A AND B",
            "OR gate": "A OR B",
            "NOT gate": "NOT A",
            "NAND gate": "NOT (A AND B)",
            "NOR gate": "NOT (A OR B)",
            "XOR gate": "A XOR B",
            "XNOR gate": "NOT (A XOR B)",
            "Buffer Gate": "A",
            "AND + NOT Gate": "NOT (A AND B)",
            "NAND Universal Gate": "A AND B",
            "Half Adder": "A XOR B",
        }
        if name in expr_map:
            self._expr_edit.setText(expr_map[name])
        self._refresh_truth_table()
        self._schematic.update()

    def _refresh_truth_table(self) -> None:
        headers, rows = self.engine.generate_truth_table()
        self._fill_table(headers, rows)

    def _eval_boolean_expr(self) -> None:
        try:
            headers, rows = LogicCircuitEngine.evaluate_boolean_expression(self._expr_edit.text())
            self._fill_table(headers, rows)
        except ValueError as exc:
            self._truth_table.setRowCount(1)
            self._truth_table.setColumnCount(1)
            self._truth_table.setHorizontalHeaderLabels(["Error"])
            self._truth_table.setItem(0, 0, QTableWidgetItem(str(exc)))

    def _fill_table(self, headers: List[str], rows: List[List[int]]) -> None:
        self._truth_table.setColumnCount(len(headers))
        self._truth_table.setHorizontalHeaderLabels(headers)
        self._truth_table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for c, val in enumerate(row):
                item = QTableWidgetItem(str(val))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self._truth_table.setItem(r, c, item)

    def _emit_truth_table_card(self) -> None:
        cols = self._truth_table.columnCount()
        rows_cnt = self._truth_table.rowCount()
        if cols == 0 or rows_cnt == 0:
            return
        headers = [self._truth_table.horizontalHeaderItem(c).text() for c in range(cols)]
        rows = [
            [self._truth_table.item(r, c).text() if self._truth_table.item(r, c) else "" for c in range(cols)]
            for r in range(rows_cnt)
        ]
        card = ICTCardObject(
            title=f"Truth Table — {self._preset_combo.currentText()}",
            category="truth_table",
            width=440,
            height=max(200, 90 + min(8, rows_cnt) * 26),
            headers=headers,
            rows=rows,
            accent_color="#059669",
        )
        self.insert_card_requested.emit(card)

"""Interactive Flowchart Studio with Pseudocode, C, and Python code generation."""

from __future__ import annotations

import uuid
from typing import Optional

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QMouseEvent, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QPushButton,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from src.canvas.objects import ICTCardObject
from src.ict_tools.engines import FlowchartEdge, FlowchartEngine, FlowchartNode


class FlowchartPreviewCanvas(QWidget):
    """Draggable interactive flowchart diagram view."""

    graph_changed = Signal()

    def __init__(self, engine: FlowchartEngine, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.engine = engine
        self.setMinimumHeight(280)
        self._drag_id: Optional[str] = None
        self._drag_offset = QPointF()

    def mousePressEvent(self, ev: QMouseEvent) -> None:
        pos = ev.position()
        for nid, node in reversed(list(self.engine.nodes.items())):
            rect = QRectF(node.x - 75, node.y - 24, 150, 48)
            if rect.contains(pos):
                if ev.button() == Qt.MouseButton.RightButton:
                    txt, ok = QInputDialog.getText(self, "Edit Step", "Node label:", text=node.text)
                    if ok and txt.strip():
                        node.text = txt.strip()
                        self.graph_changed.emit()
                        self.update()
                    return
                self._drag_id = nid
                self._drag_offset = QPointF(pos.x() - node.x, pos.y() - node.y)
                return

    def mouseMoveEvent(self, ev: QMouseEvent) -> None:
        if self._drag_id and self._drag_id in self.engine.nodes:
            node = self.engine.nodes[self._drag_id]
            node.x = max(80.0, min(self.width() - 80.0, ev.position().x() - self._drag_offset.x()))
            node.y = max(28.0, min(self.height() - 28.0, ev.position().y() - self._drag_offset.y()))
            self.update()

    def mouseReleaseEvent(self, ev: QMouseEvent) -> None:
        self._drag_id = None

    def paintEvent(self, ev) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.fillRect(self.rect(), QColor("#F8FAFC"))

        # Edges
        painter.setPen(QPen(QColor("#475569"), 1.8))
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        for edge in self.engine.edges:
            src = self.engine.nodes.get(edge.src_id)
            dst = self.engine.nodes.get(edge.dst_id)
            if not src or not dst:
                continue
            painter.drawLine(QPointF(src.x, src.y + 22), QPointF(dst.x, dst.y - 22))
            if edge.label:
                mx = (src.x + dst.x) * 0.5
                my = (src.y + dst.y) * 0.5
                painter.drawText(QPointF(mx + 6, my), edge.label)

        # Nodes
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Medium))
        for node in self.engine.nodes.values():
            rect = QRectF(node.x - 74, node.y - 22, 148, 44)
            painter.setPen(QPen(QColor("#0284C7"), 1.7))
            painter.setBrush(QBrush(QColor("#FFFFFF")))
            if node.kind in {"start", "end"}:
                painter.drawRoundedRect(rect, 22, 22)
            elif node.kind == "decision":
                poly = QPolygonF(
                    [
                        QPointF(node.x, node.y - 26),
                        QPointF(node.x + 82, node.y),
                        QPointF(node.x, node.y + 26),
                        QPointF(node.x - 82, node.y),
                    ]
                )
                painter.drawPolygon(poly)
            elif node.kind in {"input", "output"}:
                poly = QPolygonF(
                    [
                        QPointF(node.x - 62, node.y - 22),
                        QPointF(node.x + 78, node.y - 22),
                        QPointF(node.x + 62, node.y + 22),
                        QPointF(node.x - 78, node.y + 22),
                    ]
                )
                painter.drawPolygon(poly)
            else:
                painter.drawRect(rect)

            painter.setPen(QPen(QColor("#0F172A")))
            painter.drawText(rect.adjusted(6, 2, -6, -2), Qt.AlignmentFlag.AlignCenter, node.text)
        painter.end()


class FlowchartWidget(QWidget):
    """Flowchart Studio generating Pseudocode, C, and Python code."""

    insert_card_requested = Signal(object)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.engine = FlowchartEngine()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        title = QLabel("Algorithm & Flowchart Studio")
        title.setFont(QFont("Segoe UI", 12, QFont.Weight.DemiBold))
        layout.addWidget(title)

        top = QHBoxLayout()
        self._preset_combo = QComboBox()
        self._preset_combo.addItems(
            ["Largest of Two Numbers", "Sum of 1 to N Loop", "Celsius to Fahrenheit"]
        )
        load_btn = QPushButton("Load Preset")
        load_btn.clicked.connect(self._load_preset)
        add_btn = QPushButton("+ Add Step")
        add_btn.clicked.connect(self._add_step)
        top.addWidget(self._preset_combo)
        top.addWidget(load_btn)
        top.addWidget(add_btn)
        layout.addLayout(top)

        self._canvas = FlowchartPreviewCanvas(self.engine)
        self._canvas.graph_changed.connect(self._refresh_code)
        layout.addWidget(self._canvas, stretch=2)

        self._code_tabs = QTabWidget()
        self._pseudo_view = QTextEdit()
        self._c_view = QTextEdit()
        self._py_view = QTextEdit()
        for ed in (self._pseudo_view, self._c_view, self._py_view):
            ed.setReadOnly(True)
            ed.setFont(QFont("JetBrains Mono", 9))
        self._code_tabs.addTab(self._pseudo_view, "Algorithm / Pseudocode")
        self._code_tabs.addTab(self._c_view, "C Code")
        self._code_tabs.addTab(self._py_view, "Python Code")
        self._code_tabs.setMaximumHeight(175)
        layout.addWidget(self._code_tabs, stretch=1)

        insert_btn = QPushButton("Insert Algorithm Card to Board")
        insert_btn.setMinimumHeight(36)
        insert_btn.clicked.connect(self._emit_board_card)
        layout.addWidget(insert_btn)

        self._load_preset()

    def _load_preset(self) -> None:
        self.engine.load_preset(self._preset_combo.currentText())
        self._refresh_code()
        self._canvas.update()

    def _add_step(self) -> None:
        text, ok = QInputDialog.getText(self, "Add Flowchart Step", "Step instruction (e.g. sum = a + b):")
        if not ok or not text.strip():
            return
        nid = uuid.uuid4().hex[:6]
        last_nodes = sorted(self.engine.nodes.values(), key=lambda n: n.y)
        y_pos = (last_nodes[-1].y + 70) if last_nodes else 60.0
        node = FlowchartNode(nid, "process", text.strip(), 240.0, min(380.0, y_pos))
        self.engine.nodes[nid] = node
        if last_nodes:
            self.engine.edges.append(FlowchartEdge(last_nodes[-1].node_id, nid))
        self._refresh_code()
        self._canvas.update()

    def _refresh_code(self) -> None:
        self._pseudo_view.setPlainText(self.engine.to_pseudocode())
        self._c_view.setPlainText(self.engine.to_c_code())
        self._py_view.setPlainText(self.engine.to_python_code())

    def _emit_board_card(self) -> None:
        card = ICTCardObject(
            title=f"Algorithm: {self._preset_combo.currentText()}",
            category="flowchart",
            width=480,
            height=260,
            body_text=self._pseudo_view.toPlainText(),
            accent_color="#7C3AED",
        )
        self.insert_card_requested.emit(card)

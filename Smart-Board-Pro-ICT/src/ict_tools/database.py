"""Interactive SQL & Relational Database Lab powered by embedded SQLite."""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from src.canvas.objects import ICTCardObject
from src.ict_tools.engines import SQLiteLabEngine


SAMPLE_QUERIES = {
    "Select All Students": "SELECT roll, name, group_name, gpa FROM students ORDER BY gpa DESC;",
    "JOIN Students & ICT Marks": (
        "SELECT s.roll, s.name, sub.title, r.marks\n"
        "FROM students s\n"
        "JOIN results r ON s.roll = r.roll\n"
        "JOIN subjects sub ON r.subject_code = sub.subject_code\n"
        "ORDER BY r.marks DESC;"
    ),
    "Group Average GPA": "SELECT group_name, COUNT(*) AS count, ROUND(AVG(gpa), 2) AS avg_gpa FROM students GROUP BY group_name;",
    "Insert New Student": "INSERT INTO students (roll, name, group_name, gpa) VALUES (106, 'Mehedi Hasan', 'Science', 4.92);\nSELECT * FROM students;",
}


class DatabaseLabWidget(QWidget):
    """Offline relational SQL lab for classroom demonstration."""

    insert_card_requested = Signal(object)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.engine = SQLiteLabEngine()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        title = QLabel("SQL & Relational Database Lab (SQLite)")
        title.setFont(QFont("Segoe UI", 12, QFont.Weight.DemiBold))
        layout.addWidget(title)

        sample_row = QHBoxLayout()
        self._sample_combo = QComboBox()
        self._sample_combo.addItems(list(SAMPLE_QUERIES.keys()))
        self._sample_combo.currentTextChanged.connect(self._apply_sample)
        reset_btn = QPushButton("Reset DB")
        reset_btn.clicked.connect(self._reset_db)
        sample_row.addWidget(self._sample_combo)
        sample_row.addWidget(reset_btn)
        layout.addLayout(sample_row)

        self._schema_tree = QTreeWidget()
        self._schema_tree.setHeaderLabels(["Tables & Columns", "Type"])
        self._schema_tree.setMaximumHeight(130)
        layout.addWidget(self._schema_tree)

        self._sql_edit = QTextEdit()
        self._sql_edit.setFont(QFont("JetBrains Mono", 10))
        self._sql_edit.setMaximumHeight(110)
        layout.addWidget(self._sql_edit)

        btn_row = QHBoxLayout()
        run_btn = QPushButton("Run SQL Query")
        run_btn.setMinimumHeight(36)
        run_btn.clicked.connect(self._run_sql)
        insert_btn = QPushButton("Insert Result to Board")
        insert_btn.setMinimumHeight(36)
        insert_btn.clicked.connect(self._emit_board_card)
        btn_row.addWidget(run_btn)
        btn_row.addWidget(insert_btn)
        layout.addLayout(btn_row)

        self._status_lbl = QLabel("")
        self._status_lbl.setStyleSheet("color: #0369A1; font-size: 12px;")
        layout.addWidget(self._status_lbl)

        self._result_table = QTableWidget(0, 0)
        layout.addWidget(self._result_table)

        self._refresh_schema()
        self._apply_sample(self._sample_combo.currentText())
        self._run_sql()

    def _apply_sample(self, key: str) -> None:
        if key in SAMPLE_QUERIES:
            self._sql_edit.setPlainText(SAMPLE_QUERIES[key])

    def _reset_db(self) -> None:
        self.engine.load_sample_ict_database()
        self._refresh_schema()
        self._run_sql()

    def _refresh_schema(self) -> None:
        self._schema_tree.clear()
        for tbl_name, cols in self.engine.list_tables().items():
            tbl_item = QTreeWidgetItem([tbl_name, "TABLE"])
            for cname, ctype, is_pk in cols:
                pk_mark = " (PK)" if is_pk else ""
                tbl_item.addChild(QTreeWidgetItem([f"{cname}{pk_mark}", ctype]))
            self._schema_tree.addTopLevelItem(tbl_item)
        self._schema_tree.expandAll()

    def _run_sql(self) -> None:
        try:
            headers, rows, msg = self.engine.execute_sql(self._sql_edit.toPlainText())
            self._status_lbl.setStyleSheet("color: #059669; font-size: 12px;")
            self._status_lbl.setText(msg)
            self._result_table.setColumnCount(len(headers))
            self._result_table.setHorizontalHeaderLabels(headers)
            self._result_table.setRowCount(len(rows))
            for r, row in enumerate(rows):
                for c, val in enumerate(row):
                    self._result_table.setItem(r, c, QTableWidgetItem(val))
            self._refresh_schema()
        except Exception as exc:
            self._status_lbl.setStyleSheet("color: #DC2626; font-size: 12px;")
            self._status_lbl.setText(f"SQL Error: {exc}")

    def _emit_board_card(self) -> None:
        cols = self._result_table.columnCount()
        rows_cnt = self._result_table.rowCount()
        if cols == 0:
            return
        headers = [self._result_table.horizontalHeaderItem(c).text() for c in range(cols)]
        rows = [
            [self._result_table.item(r, c).text() if self._result_table.item(r, c) else "" for c in range(cols)]
            for r in range(rows_cnt)
        ]
        card = ICTCardObject(
            title="SQL Query Output",
            category="sql",
            width=480,
            height=max(200, 95 + min(7, rows_cnt) * 26),
            headers=headers,
            rows=rows,
            accent_color="#0F766E",
        )
        self.insert_card_requested.emit(card)

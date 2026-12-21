"""ICT Code Lab: Python runner, W3Schools-compliant HTML5 live lab, C runner, and syntax highlighter."""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QFont, QSyntaxHighlighter, QTextCharFormat
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTextBrowser,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from src.canvas.objects import ICTCardObject
from src.ict_tools.html_rules import W3S_HTML5_BOILERPLATE, validate_w3s_html


CODE_TEMPLATES = {
    "W3S HTML — Basic Page (<!DOCTYPE html>)": (
        "HTML",
        W3S_HTML5_BOILERPLATE,
    ),
    "W3S HTML — HSC ICT Student Table": (
        "HTML",
        "<!DOCTYPE html>\n"
        '<html lang="en">\n'
        "<head>\n"
        '  <meta charset="UTF-8">\n'
        "  <title>HSC ICT Result Sheet</title>\n"
        "  <style>\n"
        "    body { font-family: 'Nirmala UI', Arial, sans-serif; color: #0F172A; }\n"
        "    table { border-collapse: collapse; width: 100%; }\n"
        "    th, td { border: 1px solid #94A3B8; padding: 6px 10px; text-align: left; }\n"
        "    th { background-color: #E2E8F0; }\n"
        "  </style>\n"
        "</head>\n"
        "<body>\n"
        "  <h2>HSC ICT Result Sheet (ফলাফল)</h2>\n"
        "  <table>\n"
        "    <tr><th>Roll</th><th>Name</th><th>Marks</th></tr>\n"
        "    <tr><td>101</td><td>Amina Khatun</td><td>94</td></tr>\n"
        "    <tr><td>102</td><td>তানিয়া রহমান</td><td>96</td></tr>\n"
        "  </table>\n"
        "</body>\n"
        "</html>\n",
    ),
    "W3S HTML — Formatting, Lists & Links": (
        "HTML",
        "<!DOCTYPE html>\n"
        '<html lang="en">\n'
        "<head>\n"
        '  <meta charset="UTF-8">\n'
        "  <title>HTML Text Formatting & Lists</title>\n"
        "</head>\n"
        "<body>\n"
        "  <h1>W3Schools HTML5 Formatting</h1>\n"
        "  <p>Water formula: H<sub>2</sub>O and math: (a + b)<sup>2</sup></p>\n"
        "  <p><b>Bold</b>, <strong>Important</strong>, <i>Italic</i>, <mark>Highlighted</mark></p>\n"
        "  <h3>Ordered List (&lt;ol&gt;)</h3>\n"
        "  <ol>\n"
        "    <li>Input</li>\n"
        "    <li>Process</li>\n"
        "    <li>Output</li>\n"
        "  </ol>\n"
        '  <p><a href="https://www.w3schools.com/html/">Learn HTML at W3Schools</a></p>\n'
        "</body>\n"
        "</html>\n",
    ),
    "Python — Factorial & Bangla Output": (
        "Python",
        "# Smart Board Pro ICT — Python Example\n"
        "def factorial(n):\n"
        "    res = 1\n"
        "    for i in range(1, n + 1):\n"
        "        res *= i\n"
        "    return res\n\n"
        "for k in range(1, 6):\n"
        "    print(f'{k}! = {factorial(k)}')\n"
        "print('বাংলা আউটপুট: প্রোগ্রাম সফল হয়েছে!')\n",
    ),
    "C — Sum of Series (1 + 2 + ... + N)": (
        "C",
        "#include <stdio.h>\n\n"
        "int main() {\n"
        "    int n = 10, sum = 0;\n"
        "    for (int i = 1; i <= n; i++) {\n"
        "        sum += i;\n"
        "    }\n"
        '    printf("Sum 1..%d = %d\\n", n, sum);\n'
        "    return 0;\n"
        "}\n",
    ),
}


class SimpleCodeHighlighter(QSyntaxHighlighter):
    """Lightweight keyword, HTML tag, attribute, string, and comment highlighter."""

    def __init__(self, document) -> None:
        super().__init__(document)
        self._kw_fmt = QTextCharFormat()
        self._kw_fmt.setForeground(QColor("#0284C7"))
        self._kw_fmt.setFontWeight(QFont.Weight.Bold)

        self._tag_fmt = QTextCharFormat()
        self._tag_fmt.setForeground(QColor("#991B1B"))
        self._tag_fmt.setFontWeight(QFont.Weight.DemiBold)

        self._attr_fmt = QTextCharFormat()
        self._attr_fmt.setForeground(QColor("#B45309"))

        self._str_fmt = QTextCharFormat()
        self._str_fmt.setForeground(QColor("#059669"))

        self._cmt_fmt = QTextCharFormat()
        self._cmt_fmt.setForeground(QColor("#64748B"))

        self._keywords = {
            "def", "return", "for", "while", "if", "elif", "else", "import", "from",
            "print", "int", "float", "void", "include", "printf", "scanf", "DOCTYPE",
        }

    def highlightBlock(self, text: str) -> None:
        for match in re.finditer(r"\b[A-Za-z_]+\b", text):
            if match.group(0) in self._keywords:
                self.setFormat(match.start(), match.end() - match.start(), self._kw_fmt)
        for match in re.finditer(r"</?[A-Za-z!][A-Za-z0-9:-]*|>", text):
            self.setFormat(match.start(), match.end() - match.start(), self._tag_fmt)
        for match in re.finditer(r"\b([a-z-]+)(?==)", text):
            self.setFormat(match.start(), match.end() - match.start(), self._attr_fmt)
        for match in re.finditer(r"(['\"])(?:\\.|(?!\1).)*\1", text):
            self.setFormat(match.start(), match.end() - match.start(), self._str_fmt)
        for match in re.finditer(r"(#|//).*$|<!--.*?-->", text):
            self.setFormat(match.start(), match.end() - match.start(), self._cmt_fmt)


class CodeEditorWidget(QWidget):
    """Offline classroom coding lab for Python, W3Schools HTML5, and C."""

    insert_card_requested = Signal(object)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        title = QLabel("ICT Code Lab (Python / W3S HTML5 / C)")
        title.setFont(QFont("Segoe UI", 12, QFont.Weight.DemiBold))
        layout.addWidget(title)

        top = QHBoxLayout()
        self._template_combo = QComboBox()
        self._template_combo.addItems(list(CODE_TEMPLATES.keys()))
        self._template_combo.currentTextChanged.connect(self._load_template)

        self._lang_combo = QComboBox()
        self._lang_combo.addItems(["HTML", "Python", "C"])
        self._lang_combo.currentTextChanged.connect(self._on_lang_changed)

        self._w3s_btn = QPushButton("W3S Boilerplate")
        self._w3s_btn.setToolTip("Insert standard W3Schools HTML5 document skeleton")
        self._w3s_btn.clicked.connect(self._insert_w3s_boilerplate)

        top.addWidget(self._template_combo, stretch=1)
        top.addWidget(self._lang_combo)
        top.addWidget(self._w3s_btn)
        layout.addLayout(top)

        self._editor = QTextEdit()
        self._editor.setFont(QFont("JetBrains Mono", 10))
        self._highlighter = SimpleCodeHighlighter(self._editor.document())
        layout.addWidget(self._editor, stretch=2)

        btn_row = QHBoxLayout()
        run_btn = QPushButton("Run / Render")
        run_btn.setMinimumHeight(34)
        run_btn.clicked.connect(self._run_code)
        self._check_w3s_btn = QPushButton("Check W3S Rules")
        self._check_w3s_btn.setMinimumHeight(34)
        self._check_w3s_btn.clicked.connect(self._validate_html_only)
        insert_btn = QPushButton("Insert Code Card")
        insert_btn.setMinimumHeight(34)
        insert_btn.clicked.connect(self._emit_board_card)
        btn_row.addWidget(run_btn)
        btn_row.addWidget(self._check_w3s_btn)
        btn_row.addWidget(insert_btn)
        layout.addLayout(btn_row)

        self._w3s_status = QLabel("")
        self._w3s_status.setWordWrap(True)
        self._w3s_status.setStyleSheet(
            "background: #F1F5F9; color: #334155; border: 1px solid #CBD5E1; "
            "border-radius: 6px; padding: 6px; font-size: 11px;"
        )
        layout.addWidget(self._w3s_status)

        self._output_browser = QTextBrowser()
        self._output_browser.setFont(QFont("JetBrains Mono", 10))
        self._output_browser.setMaximumHeight(190)
        layout.addWidget(self._output_browser, stretch=1)

        self._load_template(self._template_combo.currentText())

    def _on_lang_changed(self, lang: str) -> None:
        is_html = lang == "HTML"
        self._w3s_btn.setVisible(is_html)
        self._check_w3s_btn.setVisible(is_html)
        self._w3s_status.setVisible(is_html)

    def _insert_w3s_boilerplate(self) -> None:
        self._lang_combo.setCurrentText("HTML")
        self._editor.setPlainText(W3S_HTML5_BOILERPLATE)
        self._run_code()

    def _load_template(self, name: str) -> None:
        if name in CODE_TEMPLATES:
            lang, code = CODE_TEMPLATES[name]
            self._lang_combo.setCurrentText(lang)
            self._editor.setPlainText(code)
            self._on_lang_changed(lang)
            if lang == "HTML":
                self._run_code()

    def _validate_html_only(self) -> None:
        res = validate_w3s_html(self._editor.toPlainText())
        self._w3s_status.setVisible(True)
        self._w3s_status.setText(res.format_report())
        if res.is_strict_w3s_clean:
            self._w3s_status.setStyleSheet(
                "background: #DCFCE7; color: #166534; border: 1px solid #86EFAC; "
                "border-radius: 6px; padding: 6px; font-size: 11px;"
            )
        elif res.is_valid:
            self._w3s_status.setStyleSheet(
                "background: #FEF9C3; color: #854D0E; border: 1px solid #FDE047; "
                "border-radius: 6px; padding: 6px; font-size: 11px;"
            )
        else:
            self._w3s_status.setStyleSheet(
                "background: #FEE2E2; color: #991B1B; border: 1px solid #FCA5A5; "
                "border-radius: 6px; padding: 6px; font-size: 11px;"
            )

    def _run_code(self) -> None:
        lang = self._lang_combo.currentText()
        code = self._editor.toPlainText()
        if lang == "HTML":
            self._validate_html_only()
            self._output_browser.setHtml(code)
            return

        if lang == "Python":
            try:
                proc = subprocess.run(
                    [sys.executable, "-c", code],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    timeout=5,
                )
                out = proc.stdout
                if proc.stderr:
                    out += "\n[stderr]\n" + proc.stderr
                self._output_browser.setPlainText(out or "(Program finished with no output)")
            except subprocess.TimeoutExpired:
                self._output_browser.setPlainText("Execution timed out after 5 seconds.")
            except Exception as exc:
                self._output_browser.setPlainText(f"Execution error: {exc}")
            return

        # C execution via gcc / clang if installed on Windows/MinGW
        compiler = shutil.which("gcc") or shutil.which("clang")
        if not compiler:
            self._output_browser.setPlainText(
                "No local C compiler (gcc/clang) found in PATH.\n"
                "Install MinGW-w64 gcc on Windows to compile & run C programs directly here."
            )
            return
        with tempfile.TemporaryDirectory() as tmpdir:
            src_file = Path(tmpdir) / "program.c"
            exe_file = Path(tmpdir) / "program.exe"
            src_file.write_text(code, encoding="utf-8")
            comp = subprocess.run(
                [compiler, str(src_file), "-o", str(exe_file)],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if comp.returncode != 0:
                self._output_browser.setPlainText(comp.stderr or comp.stdout)
                return
            run_res = subprocess.run([str(exe_file)], capture_output=True, text=True, timeout=5)
            self._output_browser.setPlainText(run_res.stdout + run_res.stderr)

    def _emit_board_card(self) -> None:
        lang = self._lang_combo.currentText()
        card = ICTCardObject(
            title=f"{lang} Code Snippet",
            category="code",
            width=480,
            height=270,
            body_text=self._editor.toPlainText(),
            accent_color="#1E293B",
        )
        self.insert_card_requested.emit(card)

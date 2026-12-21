"""Natural-V.P.A.M. style Scientific & BASE-N Calculator widget for Smart Board Pro ICT."""

from __future__ import annotations

from typing import Callable, Optional, Tuple

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont, QKeyEvent
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from src.canvas.objects import ICTCardObject
from src.ict_tools.calculator_engine import ScientificCalculatorEngine


class CalculatorWidget(QWidget):
    """Realistic Natural-V.P.A.M. Scientific & BASE-N Calculator docked in ICT Lab."""

    insert_card_requested = Signal(object)  # ICTCardObject

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.engine = ScientificCalculatorEngine()
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._build_ui()
        self._refresh_lcd()

    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(6, 6, 6, 6)
        outer.setSpacing(6)

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        outer.addWidget(scroll, stretch=1)

        holder = QWidget()
        holder_v = QVBoxLayout(holder)
        holder_v.setContentsMargins(4, 4, 4, 4)
        holder_v.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        scroll.setWidget(holder)

        # Metallic-silver chassis with dark navy outer rim
        chassis = QFrame()
        chassis.setFixedWidth(366)
        chassis.setObjectName("CalcChassis")
        chassis.setStyleSheet(
            """
            QFrame#CalcChassis {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #ECEEF4, stop:0.55 #E0E3EC, stop:1 #D3D7E2);
                border: 4px solid #30344E;
                border-radius: 26px;
            }
            """
        )
        cv = QVBoxLayout(chassis)
        cv.setContentsMargins(16, 14, 16, 16)
        cv.setSpacing(8)

        # Header branding strip
        hdr = QHBoxLayout()
        brand_lbl = QLabel("ICT-991 ES")
        brand_lbl.setStyleSheet(
            "font-family: 'Segoe UI', sans-serif; font-size: 13px; font-weight: 800; "
            "color: #334155; letter-spacing: 0.6px; background: transparent;"
        )
        vpam_lbl = QLabel("NATURAL-V.P.A.M.")
        vpam_lbl.setStyleSheet(
            "font-family: 'Consolas', monospace; font-size: 11px; font-weight: 700; "
            "font-style: italic; color: #0F766E; background: transparent;"
        )
        hdr.addWidget(brand_lbl)
        hdr.addStretch()
        hdr.addWidget(vpam_lbl)
        cv.addLayout(hdr)

        # Olive-green dot-matrix LCD panel
        lcd_bezel = QFrame()
        lcd_bezel.setStyleSheet(
            "background: #CBD7BE; border: 2px solid #8A9780; border-radius: 8px;"
        )
        lv = QVBoxLayout(lcd_bezel)
        lv.setContentsMargins(10, 6, 10, 8)
        lv.setSpacing(2)

        self._lcd_status = QLabel("COMP   DEG")
        self._lcd_status.setStyleSheet(
            "font-family: 'Consolas', monospace; font-size: 10px; font-weight: 700; "
            "color: #1F2937; background: transparent; border: none;"
        )
        self._lcd_expr = QLabel("")
        self._lcd_expr.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self._lcd_expr.setMinimumHeight(24)
        self._lcd_expr.setWordWrap(False)
        self._lcd_expr.setStyleSheet(
            "font-family: 'Consolas', 'Courier New', monospace; font-size: 14px; font-weight: 600; "
            "color: #111827; background: transparent; border: none;"
        )

        res_row = QHBoxLayout()
        res_row.setContentsMargins(0, 0, 0, 0)
        self._lcd_base_tag = QLabel("")
        self._lcd_base_tag.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignBottom)
        self._lcd_base_tag.setStyleSheet(
            "font-family: 'Consolas', monospace; font-size: 12px; font-weight: 700; "
            "color: #0F172A; background: transparent; border: none;"
        )
        self._lcd_result = QLabel("0")
        self._lcd_result.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignBottom)
        self._lcd_result.setMinimumHeight(34)
        self._lcd_result.setStyleSheet(
            "font-family: 'Consolas', 'Courier New', monospace; font-size: 23px; font-weight: 700; "
            "color: #0F172A; background: transparent; border: none;"
        )
        res_row.addStretch()
        res_vbox = QVBoxLayout()
        res_vbox.setContentsMargins(0, 0, 0, 0)
        res_vbox.setSpacing(0)
        res_vbox.addWidget(self._lcd_base_tag)
        res_vbox.addWidget(self._lcd_result)
        res_row.addLayout(res_vbox)

        lv.addWidget(self._lcd_status)
        lv.addWidget(self._lcd_expr)
        lv.addLayout(res_row)
        cv.addWidget(lcd_bezel)

        # Top Control Cluster: SHIFT, ALPHA | REPLAY D-Pad | MODE, ON
        top_cluster = QHBoxLayout()
        top_cluster.setSpacing(6)

        shift_cell = self._make_labeled_pill("SHIFT", "#B45309", self._toggle_shift)
        alpha_cell = self._make_labeled_pill("ALPHA", "#BE123C", self._toggle_alpha)

        # Circular REPLAY D-Pad
        replay_frame = QFrame()
        replay_frame.setFixedSize(92, 68)
        replay_frame.setStyleSheet(
            "background: qradialgradient(cx:0.5, cy:0.5, radius:0.55, stop:0 #6E7699, stop:1 #545B7A); "
            "border: 2px solid #3D435C; border-radius: 34px;"
        )
        rp_grid = QGridLayout(replay_frame)
        rp_grid.setContentsMargins(6, 4, 6, 4)
        rp_grid.setSpacing(0)
        rp_btn_qss = (
            "QPushButton { background: transparent; color: #E2E8F0; border: none; "
            "font-size: 9px; font-weight: 700; padding: 0px; }"
            "QPushButton:hover { color: #FFFFFF; }"
        )
        up_b = QPushButton("▲")
        dn_b = QPushButton("▼")
        lt_b = QPushButton("◄")
        rt_b = QPushButton("►")
        mid_lbl = QLabel("REPLAY")
        mid_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        mid_lbl.setStyleSheet("color: #CBD5E1; font-size: 7px; font-weight: 700; background: transparent; border: none;")
        for b in (up_b, dn_b, lt_b, rt_b):
            b.setStyleSheet(rp_btn_qss)
            b.setFixedSize(22, 18)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
        up_b.clicked.connect(self._on_replay_prev)
        dn_b.clicked.connect(self._on_replay_next)
        lt_b.clicked.connect(self._on_del)
        rt_b.clicked.connect(self._on_replay_next)
        rp_grid.addWidget(up_b, 0, 1, Qt.AlignmentFlag.AlignCenter)
        rp_grid.addWidget(lt_b, 1, 0, Qt.AlignmentFlag.AlignCenter)
        rp_grid.addWidget(mid_lbl, 1, 1, Qt.AlignmentFlag.AlignCenter)
        rp_grid.addWidget(rt_b, 1, 2, Qt.AlignmentFlag.AlignCenter)
        rp_grid.addWidget(dn_b, 2, 1, Qt.AlignmentFlag.AlignCenter)

        mode_cell = self._make_labeled_pill(
            "MODE SETUP", "#334155", self._open_mode_menu, top_sub="MODE  SETUP", top_color="#B45309"
        )
        on_cell = self._make_labeled_pill("ON", "#334155", self._on_power_reset)

        top_cluster.addWidget(shift_cell)
        top_cluster.addWidget(alpha_cell)
        top_cluster.addWidget(replay_frame)
        top_cluster.addWidget(mode_cell)
        top_cluster.addWidget(on_cell)
        cv.addLayout(top_cluster)

        # Scientific Dark-Slate Function Grid (4 rows x 6 cols)
        sci_grid = QGridLayout()
        sci_grid.setHorizontalSpacing(5)
        sci_grid.setVerticalSpacing(4)

        sci_rows: Tuple[Tuple[Optional[Tuple[str, str, str, str, Callable[[], None]]], ...], ...] = (
            (
                ("CALC", "SOLVE", "#B45309", "CALC", self._on_equals),
                ("∫dx", "d/dx", "#B45309", "∫", lambda: self._tok("abs(")),
                None,
                None,
                ("x⁻¹", "x!", "#B45309", "x⁻¹", self._on_reciprocal_or_fact),
                ("log■", "Σ", "#B45309", "log■", lambda: self._tok("log(")),
            ),
            (
                ("a/b", "■/□", "#B45309", "a/b", lambda: self._tok("/")),
                ("√■", "³√", "#B45309", "√", self._on_sqrt_or_cbrt),
                ("x²", "DEC", "#0F766E", "x²", self._on_sq_or_dec),
                ("x^■", "HEX", "#0F766E", "x^■", self._on_pow_or_hex),
                ("log", "BIN", "#0F766E", "log", self._on_log_or_bin),
                ("ln", "OCT", "#0F766E", "ln", self._on_ln_or_oct),
            ),
            (
                ("(-)", "A", "#BE123C", "(-)", self._on_neg_or_hex_a),
                ("°'\"", "B", "#BE123C", "°'\"", lambda: self._hex_or_tok("B", "")),
                ("hyp", "Abs C", "#BE123C", "hyp", self._on_hyp_or_c),
                ("sin", "sin⁻¹ D", "#B45309", "sin", lambda: self._trig_or_hex("sin(", "asin(", "sinh(", "D")),
                ("cos", "cos⁻¹ E", "#B45309", "cos", lambda: self._trig_or_hex("cos(", "acos(", "cosh(", "E")),
                ("tan", "tan⁻¹ F", "#B45309", "tan", lambda: self._trig_or_hex("tan(", "atan(", "tanh(", "F")),
            ),
            (
                ("RCL", "STO", "#B45309", "RCL", self._on_rcl),
                ("ENG", "←", "#B45309", "ENG", self._on_eng),
                ("(", "%", "#B45309", "(", lambda: self._tok("(")),
                (")", "X", "#BE123C", ")", lambda: self._tok(")")),
                ("S⇔D", "Y", "#BE123C", "S⇔D", self._on_sd),
                ("M+", "M-", "#B45309", "M+", self._on_m_plus),
            ),
        )

        for r_idx, row in enumerate(sci_rows):
            for c_idx, spec in enumerate(row):
                if spec is None:
                    continue
                label, sub_txt, sub_col, _key, cb = spec
                sci_grid.addWidget(self._make_func_key(label, sub_txt, sub_col, cb), r_idx, c_idx)
        cv.addLayout(sci_grid)

        # Numeric & Primary Operators Grid (4 rows x 5 cols)
        num_grid = QGridLayout()
        num_grid.setHorizontalSpacing(6)
        num_grid.setVerticalSpacing(5)

        num_rows = (
            (
                ("7", "CONST", "#B45309", "silver", lambda: self._tok("7")),
                ("8", "CONV", "#B45309", "silver", lambda: self._tok("8")),
                ("9", "CLR", "#B45309", "silver", self._on_nine_or_clr),
                ("DEL", "INS", "#B45309", "orange", self._on_del),
                ("AC", "OFF", "#B45309", "orange", self._on_ac),
            ),
            (
                ("4", "MATRIX", "#B45309", "silver", lambda: self._tok("4")),
                ("5", "VECTOR", "#B45309", "silver", lambda: self._tok("5")),
                ("6", "", "#B45309", "silver", lambda: self._tok("6")),
                ("×", "nPr", "#B45309", "silver", self._on_mul_or_npr),
                ("÷", "nCr", "#B45309", "silver", self._on_div_or_ncr),
            ),
            (
                ("1", "STAT", "#B45309", "silver", lambda: self._tok("1")),
                ("2", "CMPLX", "#B45309", "silver", lambda: self._tok("2")),
                ("3", "BASE", "#0F766E", "silver", self._on_three_or_base),
                ("+", "Pol", "#B45309", "silver", lambda: self._tok("+")),
                ("−", "Rec", "#B45309", "silver", lambda: self._tok("-")),
            ),
            (
                ("0", "Rnd", "#B45309", "silver", lambda: self._tok("0")),
                ("·", "Ran#", "#B45309", "silver", self._on_dot_or_ran),
                ("×10ˣ", "π  e", "#B45309", "silver", self._on_exp10_or_const),
                ("Ans", "DRG", "#B45309", "silver", self._on_ans_or_drg),
                ("=", "", "#B45309", "silver", self._on_equals),
            ),
        )

        for r_idx, row in enumerate(num_rows):
            for c_idx, (label, sub_txt, sub_col, style_kind, cb) in enumerate(row):
                num_grid.addWidget(
                    self._make_num_key(label, sub_txt, sub_col, style_kind, cb), r_idx, c_idx
                )
        cv.addLayout(num_grid)

        # Quick Smart Board action bar below chassis
        actions_row = QHBoxLayout()
        actions_row.setSpacing(6)
        self._mode_toggle_btn = QPushButton("Switch COMP ↔ BASE-N")
        self._mode_toggle_btn.setMinimumHeight(32)
        self._mode_toggle_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._mode_toggle_btn.clicked.connect(self._toggle_comp_basen)

        insert_btn = QPushButton("Insert to Board")
        insert_btn.setMinimumHeight(32)
        insert_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        insert_btn.setStyleSheet(
            "QPushButton { background: #0284C7; color: #FFFFFF; border: none; border-radius: 6px; font-weight: 600; }"
            "QPushButton:hover { background: #0369A1; }"
        )
        insert_btn.clicked.connect(self._insert_to_board)

        actions_row.addWidget(self._mode_toggle_btn)
        actions_row.addWidget(insert_btn)

        holder_v.addWidget(chassis)
        holder_v.addLayout(actions_row)
        holder_v.addStretch()
        self._hyp_active = False

    # ------------------------------------------------------------------
    # Button Builders
    # ------------------------------------------------------------------

    def _make_labeled_pill(
        self,
        text: str,
        label_color: str,
        cb: Callable[[], None],
        top_sub: str = "",
        top_color: Optional[str] = None,
    ) -> QWidget:
        box = QWidget()
        v = QVBoxLayout(box)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(2)
        lbl = QLabel(top_sub or text)
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl.setStyleSheet(
            f"font-size: 7.5px; font-weight: 700; color: {top_color or label_color}; background: transparent;"
        )
        btn = QPushButton("")
        btn.setFixedSize(44, 24)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setStyleSheet(
            "QPushButton { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #6E7699, stop:1 #505776); "
            "color: #FFFFFF; border: 1.5px solid #3C425B; border-radius: 12px; font-size: 8px; font-weight: 700; }"
            "QPushButton:hover { background: #64748B; }"
            "QPushButton:pressed { background: #334155; }"
        )
        btn.clicked.connect(cb)
        v.addWidget(lbl)
        v.addWidget(btn, 0, Qt.AlignmentFlag.AlignCenter)
        return box

    def _make_func_key(
        self, label: str, sub_txt: str, sub_color: str, cb: Callable[[], None]
    ) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(1)

        sub = QLabel(sub_txt)
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub.setStyleSheet(
            f"font-size: 7.5px; font-weight: 700; color: {sub_color}; background: transparent;"
        )

        btn = QPushButton(label)
        btn.setFixedHeight(23)
        btn.setMinimumWidth(46)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setStyleSheet(
            "QPushButton { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #3D425B, stop:1 #23273A); "
            "color: #FFFFFF; border: 1px solid #181B29; border-radius: 7px; font-size: 10px; font-weight: 700; padding: 0px 2px; }"
            "QPushButton:hover { background: #475569; }"
            "QPushButton:pressed { background: #1E293B; }"
        )
        btn.clicked.connect(cb)
        v.addWidget(sub)
        v.addWidget(btn)
        return w

    def _make_num_key(
        self, label: str, sub_txt: str, sub_color: str, style_kind: str, cb: Callable[[], None]
    ) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(1)

        sub = QLabel(sub_txt)
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub.setStyleSheet(
            f"font-size: 8px; font-weight: 700; color: {sub_color}; background: transparent;"
        )

        btn = QPushButton(label)
        btn.setFixedHeight(29)
        btn.setMinimumWidth(54)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        if style_kind == "orange":
            btn.setStyleSheet(
                "QPushButton { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #FB923C, stop:1 #EA580C); "
                "color: #111827; border: 1.5px solid #9A3412; border-radius: 9px; font-size: 13px; font-weight: 800; }"
                "QPushButton:hover { background: #F97316; }"
                "QPushButton:pressed { background: #C2410C; }"
            )
        else:
            btn.setStyleSheet(
                "QPushButton { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #F8FAFC, stop:1 #D5DAE4); "
                "color: #111827; border: 1.5px solid #64748B; border-radius: 9px; font-size: 14px; font-weight: 700; }"
                "QPushButton:hover { background: #FFFFFF; }"
                "QPushButton:pressed { background: #CBD5E1; }"
            )
        btn.clicked.connect(cb)
        v.addWidget(sub)
        v.addWidget(btn)
        return w

    # ------------------------------------------------------------------
    # Button Handlers & Keyboard Support
    # ------------------------------------------------------------------

    def _refresh_lcd(self) -> None:
        snap = self.engine.snapshot()
        badges = []
        if snap.shift_active:
            badges.append("[S]")
        if snap.alpha_active:
            badges.append("[A]")
        if snap.memory_active:
            badges.append("M")
        badges.append(snap.mode)
        badges.append(snap.angle_unit)
        self._lcd_status.setText("   ".join(badges))
        self._lcd_expr.setText(snap.expression)
        self._lcd_base_tag.setText(snap.base_label if snap.mode == "BASE-N" else "")
        self._lcd_result.setText(snap.display_value)

    def _tok(self, token: str) -> None:
        self.engine.append_token(token)
        self._refresh_lcd()

    def _hex_or_tok(self, hex_digit: str, comp_token: str) -> None:
        if (self.engine.mode == "BASE-N" and self.engine.base == 16) or self.engine.alpha_active:
            self.engine.append_token(hex_digit)
        elif comp_token:
            self.engine.append_token(comp_token)
        self._refresh_lcd()

    def _toggle_shift(self) -> None:
        self.engine.shift_active = not self.engine.shift_active
        self.engine.alpha_active = False
        self._refresh_lcd()

    def _toggle_alpha(self) -> None:
        self.engine.alpha_active = not self.engine.alpha_active
        self.engine.shift_active = False
        self._refresh_lcd()

    def _open_mode_menu(self) -> None:
        menu = QMenu(self)
        menu.addAction("1: COMP (Scientific)", lambda: self._set_mode("COMP"))
        menu.addAction("3: BASE-N (DEC)", lambda: self._set_mode("BASE-N", 10))
        menu.addAction("BASE-N (HEX)", lambda: self._set_mode("BASE-N", 16))
        menu.addAction("BASE-N (BIN)", lambda: self._set_mode("BASE-N", 2))
        menu.addAction("BASE-N (OCT)", lambda: self._set_mode("BASE-N", 8))
        menu.addSeparator()
        menu.addAction(f"Angle Unit: {self.engine.angle_unit} (Cycle)", self._cycle_angle)
        menu.exec(self.mapToGlobal(self.rect().center()))

    def _set_mode(self, mode: str, base: Optional[int] = None) -> None:
        self.engine.set_mode(mode, base=base)
        self._refresh_lcd()

    def _toggle_comp_basen(self) -> None:
        if self.engine.mode == "COMP":
            self.engine.set_mode("BASE-N", 8)
        else:
            self.engine.set_mode("COMP")
        self._refresh_lcd()

    def _cycle_angle(self) -> None:
        self.engine.cycle_angle_unit()
        self._refresh_lcd()

    def _on_power_reset(self) -> None:
        self.engine.clear_all()
        self._refresh_lcd()

    def _on_ac(self) -> None:
        self.engine.clear_all()
        self._refresh_lcd()

    def _on_del(self) -> None:
        self.engine.backspace()
        self._refresh_lcd()

    def _on_equals(self) -> None:
        self.engine.evaluate()
        self._refresh_lcd()

    def _on_replay_prev(self) -> None:
        self.engine.replay_prev()
        self._refresh_lcd()

    def _on_replay_next(self) -> None:
        self.engine.replay_next()
        self._refresh_lcd()

    def _on_reciprocal_or_fact(self) -> None:
        self._tok("!" if self.engine.shift_active else "^(-1)")

    def _on_sqrt_or_cbrt(self) -> None:
        self._tok("cbrt(" if self.engine.shift_active else "sqrt(")

    def _on_sq_or_dec(self) -> None:
        if self.engine.mode == "BASE-N" or self.engine.shift_active:
            self.engine.shift_active = False
            self.engine.switch_base(10)
            self._refresh_lcd()
        else:
            self._tok("^2")

    def _on_pow_or_hex(self) -> None:
        if self.engine.mode == "BASE-N" or self.engine.shift_active:
            self.engine.shift_active = False
            self.engine.switch_base(16)
            self._refresh_lcd()
        else:
            self._tok("^")

    def _on_log_or_bin(self) -> None:
        if self.engine.mode == "BASE-N" or self.engine.shift_active:
            self.engine.shift_active = False
            self.engine.switch_base(2)
            self._refresh_lcd()
        else:
            self._tok("log(")

    def _on_ln_or_oct(self) -> None:
        if self.engine.mode == "BASE-N" or self.engine.shift_active:
            self.engine.shift_active = False
            self.engine.switch_base(8)
            self._refresh_lcd()
        else:
            self._tok("ln(")

    def _on_neg_or_hex_a(self) -> None:
        if (self.engine.mode == "BASE-N" and self.engine.base == 16) or self.engine.alpha_active:
            self._tok("A")
        else:
            self._tok("-")

    def _on_hyp_or_c(self) -> None:
        if (self.engine.mode == "BASE-N" and self.engine.base == 16) or self.engine.alpha_active:
            self._tok("C")
        elif self.engine.shift_active:
            self._tok("abs(")
        else:
            self._hyp_active = not self._hyp_active
            self._refresh_lcd()

    def _trig_or_hex(self, norm: str, inv: str, hyp: str, hex_ch: str) -> None:
        if (self.engine.mode == "BASE-N" and self.engine.base == 16) or self.engine.alpha_active:
            self._tok(hex_ch)
            return
        if self._hyp_active:
            self._hyp_active = False
            self._tok(hyp)
        elif self.engine.shift_active:
            self._tok(inv)
        else:
            self._tok(norm)

    def _on_rcl(self) -> None:
        self.engine.memory_recall()
        self._refresh_lcd()

    def _on_eng(self) -> None:
        self.engine.toggle_eng()
        self._refresh_lcd()

    def _on_sd(self) -> None:
        self.engine.toggle_sd()
        self._refresh_lcd()

    def _on_m_plus(self) -> None:
        sign = -1 if self.engine.shift_active else 1
        self.engine.shift_active = False
        self.engine.memory_add(sign)
        self._refresh_lcd()

    def _on_nine_or_clr(self) -> None:
        if self.engine.shift_active:
            self.engine.memory = 0.0
            self.engine.clear_all()
            self._refresh_lcd()
        else:
            self._tok("9")

    def _on_three_or_base(self) -> None:
        if self.engine.shift_active:
            self.engine.set_mode("BASE-N", 8)
            self._refresh_lcd()
        else:
            self._tok("3")

    def _on_mul_or_npr(self) -> None:
        self._tok("P" if self.engine.shift_active else "×")

    def _on_div_or_ncr(self) -> None:
        self._tok("C" if self.engine.shift_active else "÷")

    def _on_dot_or_ran(self) -> None:
        self._tok("Ran#" if self.engine.shift_active else ".")

    def _on_exp10_or_const(self) -> None:
        if self.engine.shift_active:
            self._tok("π")
        elif self.engine.alpha_active:
            self._tok("e")
        else:
            self._tok("×10^")

    def _on_ans_or_drg(self) -> None:
        if self.engine.shift_active:
            self.engine.shift_active = False
            self.engine.cycle_angle_unit()
            self._refresh_lcd()
        else:
            self._tok("Ans")

    def _insert_to_board(self) -> None:
        snap = self.engine.snapshot()
        if snap.mode == "BASE-N":
            val = self.engine.last_base_int
            body = (
                f"Mode: BASE-N ({snap.base_label})\n"
                f"Expr: {snap.expression or '0'} = {snap.display_value}\n"
                f"DEC: {val}  |  HEX: {self.engine._int_to_base(val, 16)}\n"
                f"BIN: {self.engine._int_to_base(val, 2)}  |  OCT: {self.engine._int_to_base(val, 8)}"
            )
        else:
            body = f"Mode: {snap.mode} ({snap.angle_unit})\n{snap.expression or '0'} = {snap.display_value}"

        card = ICTCardObject(
            title="Scientific Calculator Result",
            category="number_system",
            body_text=body,
            width=420,
            height=155,
            accent_color="#0F766E",
        )
        self.insert_card_requested.emit(card)

    def keyPressEvent(self, ev: QKeyEvent) -> None:
        key = ev.key()
        text = ev.text()
        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Equal):
            self._on_equals()
            ev.accept()
            return
        if key == Qt.Key.Key_Backspace:
            self._on_del()
            ev.accept()
            return
        if key == Qt.Key.Key_Escape:
            self._on_ac()
            ev.accept()
            return
        if text in "0123456789.+-*/()^":
            mapped = {"*": "×", "/": "÷"}.get(text, text)
            self._tok(mapped)
            ev.accept()
            return
        if text.upper() in "ABCDEF" and self.engine.mode == "BASE-N" and self.engine.base == 16:
            self._tok(text.upper())
            ev.accept()
            return
        super().keyPressEvent(ev)

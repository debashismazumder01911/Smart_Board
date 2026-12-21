"""Pure-Python Scientific & BASE-N Calculator engine (Natural-V.P.A.M. style)."""

from __future__ import annotations

import ast
import math
import operator
import random
import re
from dataclasses import dataclass
from fractions import Fraction
from typing import Dict, List, Optional, Tuple


@dataclass
class CalculatorSnapshot:
    expression: str
    display_value: str
    mode: str  # "COMP" | "BASE-N"
    base: int  # 10 | 16 | 2 | 8
    angle_unit: str  # "DEG" | "RAD" | "GRAD"
    shift_active: bool
    alpha_active: bool
    memory_active: bool
    fraction_mode: bool
    error: str = ""

    @property
    def base_label(self) -> str:
        return {10: "Dec", 16: "Hex", 2: "Bin", 8: "Oct"}.get(self.base, "Dec")


class ScientificCalculatorEngine:
    """Evaluates scientific COMP expressions and DEC/HEX/BIN/OCT BASE-N arithmetic safely."""

    _ALLOWED_BINOPS = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv,
        ast.Mod: operator.mod,
        ast.Pow: operator.pow,
    }

    def __init__(self) -> None:
        self.mode: str = "COMP"  # "COMP" | "BASE-N"
        self.base: int = 10  # 10 | 16 | 2 | 8
        self.angle_unit: str = "DEG"  # "DEG" | "RAD" | "GRAD"
        self.shift_active: bool = False
        self.alpha_active: bool = False
        self.fraction_mode: bool = False
        self.eng_mode: bool = False

        self.expression: str = ""
        self.last_result_num: float = 0.0
        self.last_base_int: int = 0
        self.display_value: str = "0"
        self.memory: float = 0.0
        self.error: str = ""
        self.history: List[Tuple[str, str]] = []
        self._history_cursor: int = -1

    # ------------------------------------------------------------------
    # Mode & State Controls
    # ------------------------------------------------------------------

    def clear_all(self) -> None:
        self.expression = ""
        self.error = ""
        self.shift_active = False
        self.alpha_active = False
        self.fraction_mode = False
        self.eng_mode = False
        if self.mode == "BASE-N":
            self.last_base_int = 0
            self.display_value = self._format_base_display(0)
        else:
            self.display_value = "0"

    def backspace(self) -> None:
        if self.error:
            self.error = ""
            return
        for token in (
            "asin(",
            "acos(",
            "atan(",
            "sinh(",
            "cosh(",
            "tanh(",
            "sin(",
            "cos(",
            "tan(",
            "sqrt(",
            "cbrt(",
            "log(",
            "ln(",
            "abs(",
            "Ans",
            "Ran#",
            "×10^",
        ):
            if self.expression.endswith(token):
                self.expression = self.expression[: -len(token)]
                return
        self.expression = self.expression[:-1]

    def set_mode(self, mode: str, base: Optional[int] = None) -> None:
        if mode not in {"COMP", "BASE-N"}:
            return
        self.mode = mode
        self.error = ""
        self.shift_active = False
        self.alpha_active = False
        if mode == "BASE-N":
            if base in {10, 16, 2, 8}:
                self.base = base
            try:
                int_val = int(round(self.last_result_num))
            except Exception:
                int_val = 0
            self.last_base_int = int_val
            self.expression = ""
            self.display_value = self._format_base_display(self.last_base_int)
        else:
            self.base = 10
            self.display_value = self._format_float(self.last_result_num)

    def switch_base(self, new_base: int) -> None:
        if new_base not in {10, 16, 2, 8}:
            return
        # If user typed an integer in current base, evaluate/convert it first
        if self.mode == "BASE-N" and self.expression.strip():
            self.evaluate()
        elif self.mode == "COMP":
            if self.expression.strip():
                self.evaluate()
            try:
                self.last_base_int = int(round(self.last_result_num))
            except Exception:
                self.last_base_int = 0
            self.mode = "BASE-N"
        self.base = new_base
        self.error = ""
        self.expression = ""
        self.display_value = self._format_base_display(self.last_base_int)

    def cycle_angle_unit(self) -> str:
        order = ("DEG", "RAD", "GRAD")
        idx = (order.index(self.angle_unit) + 1) % len(order)
        self.angle_unit = order[idx]
        return self.angle_unit

    def append_token(self, token: str) -> None:
        if self.error:
            self.error = ""
            self.expression = ""
        self.expression += token
        self.shift_active = False
        self.alpha_active = False

    def toggle_sd(self) -> str:
        if self.mode == "BASE-N" or self.error:
            return self.display_value
        self.fraction_mode = not self.fraction_mode
        self.display_value = self._format_comp_display(self.last_result_num)
        return self.display_value

    def toggle_eng(self) -> str:
        if self.mode == "BASE-N" or self.error:
            return self.display_value
        self.eng_mode = not self.eng_mode
        self.fraction_mode = False
        self.display_value = self._format_comp_display(self.last_result_num)
        return self.display_value

    def memory_add(self, sign: int = 1) -> None:
        if self.expression.strip():
            self.evaluate()
        if not self.error:
            val = float(self.last_base_int) if self.mode == "BASE-N" else self.last_result_num
            self.memory += sign * val

    def memory_recall(self) -> None:
        if self.mode == "BASE-N":
            self.append_token(self._int_to_base(int(round(self.memory)), self.base))
        else:
            self.append_token(self._format_float(self.memory))

    def replay_prev(self) -> None:
        if not self.history:
            return
        if self._history_cursor < 0:
            self._history_cursor = len(self.history) - 1
        elif self._history_cursor > 0:
            self._history_cursor -= 1
        expr, res = self.history[self._history_cursor]
        self.expression = expr
        self.display_value = res

    def replay_next(self) -> None:
        if not self.history or self._history_cursor < 0:
            return
        if self._history_cursor < len(self.history) - 1:
            self._history_cursor += 1
            expr, res = self.history[self._history_cursor]
            self.expression = expr
            self.display_value = res
        else:
            self._history_cursor = -1

    # ------------------------------------------------------------------
    # Evaluation
    # ------------------------------------------------------------------

    def evaluate(self, raw_expr: Optional[str] = None) -> str:
        expr = (raw_expr if raw_expr is not None else self.expression).strip()
        if raw_expr is not None:
            self.expression = raw_expr
        if not expr:
            return self.display_value

        self.error = ""
        self.fraction_mode = False
        self.eng_mode = False
        try:
            if self.mode == "BASE-N":
                val = self._eval_base_n(expr, self.base)
                self.last_base_int = val
                self.last_result_num = float(val)
                self.display_value = self._format_base_display(val)
            else:
                val_f = self._eval_comp(expr)
                if math.isnan(val_f) or math.isinf(val_f):
                    raise ValueError("Math ERROR")
                self.last_result_num = val_f
                self.last_base_int = int(round(val_f))
                self.display_value = self._format_comp_display(val_f)
            self.history.append((expr, self.display_value))
            if len(self.history) > 50:
                self.history.pop(0)
            self._history_cursor = -1
        except ZeroDivisionError:
            self.error = "Math ERROR (÷0)"
            self.display_value = self.error
        except Exception as exc:
            msg = str(exc) or "Syntax ERROR"
            self.error = msg if "ERROR" in msg else "Syntax ERROR"
            self.display_value = self.error
        return self.display_value

    def snapshot(self) -> CalculatorSnapshot:
        return CalculatorSnapshot(
            expression=self.expression,
            display_value=self.display_value,
            mode=self.mode,
            base=self.base,
            angle_unit=self.angle_unit,
            shift_active=self.shift_active,
            alpha_active=self.alpha_active,
            memory_active=abs(self.memory) > 1e-12,
            fraction_mode=self.fraction_mode,
            error=self.error,
        )

    # ------------------------------------------------------------------
    # Safe COMP AST Evaluation
    # ------------------------------------------------------------------

    def _to_rad(self, x: float) -> float:
        if self.angle_unit == "DEG":
            return math.radians(x)
        if self.angle_unit == "GRAD":
            return x * (math.pi / 200.0)
        return x

    def _from_rad(self, rad: float) -> float:
        if self.angle_unit == "DEG":
            return math.degrees(rad)
        if self.angle_unit == "GRAD":
            return rad * (200.0 / math.pi)
        return rad

    def _preprocess_comp(self, expr: str) -> str:
        s = expr.strip()
        s = s.replace("×10^", "*10**")
        s = s.replace("×", "*").replace("÷", "/").replace("−", "-")
        s = s.replace("π", "pi").replace("^", "**")
        s = s.replace("Ran#", "ran()")
        # Factorial postfix n! -> fact(n)
        s = re.sub(r"(\([^()]*\)|\d+(?:\.\d+)?)\s*!", r"fact(\1)", s)
        # Permutation / Combination infix: 5P2 / 5C2 -> nPr(5,2) / nCr(5,2)
        s = re.sub(r"(\d+(?:\.\d+)?)\s*P\s*(\d+(?:\.\d+)?)", r"nPr(\1,\2)", s)
        s = re.sub(r"(\d+(?:\.\d+)?)\s*C\s*(\d+(?:\.\d+)?)", r"nCr(\1,\2)", s)
        # Implicit multiplication: 2pi, 2(3), )(, 2sin(30)
        s = re.sub(r"(\d|\))\s*(?=(pi|Ans|sin|cos|tan|asin|acos|atan|sinh|cosh|tanh|sqrt|cbrt|log|ln|abs|fact)\b|\()", r"\1*", s)
        s = re.sub(r"(\d|\))\s*(?=\be\b)", r"\1*", s)
        s = re.sub(r"\b(pi|Ans|e)\s*(?=(\d|\())", r"\1*", s)
        return s

    def _eval_comp(self, expr: str) -> float:
        norm = self._preprocess_comp(expr)
        tree = ast.parse(norm, mode="eval")

        env_vars: Dict[str, float] = {
            "pi": math.pi,
            "e": math.e,
            "Ans": self.last_result_num,
        }
        env_funcs = {
            "sin": lambda x: math.sin(self._to_rad(x)),
            "cos": lambda x: math.cos(self._to_rad(x)),
            "tan": lambda x: math.tan(self._to_rad(x)),
            "asin": lambda x: self._from_rad(math.asin(x)),
            "acos": lambda x: self._from_rad(math.acos(x)),
            "atan": lambda x: self._from_rad(math.atan(x)),
            "sinh": math.sinh,
            "cosh": math.cosh,
            "tanh": math.tanh,
            "sqrt": math.sqrt,
            "cbrt": lambda x: math.copysign(abs(x) ** (1.0 / 3.0), x),
            "log": math.log10,
            "ln": math.log,
            "abs": abs,
            "fact": lambda x: float(math.factorial(int(x))) if float(x).is_integer() and x >= 0 else (_ for _ in ()).throw(ValueError("Math ERROR")),
            "nPr": lambda n, r: float(math.perm(int(n), int(r))),
            "nCr": lambda n, r: float(math.comb(int(n), int(r))),
            "ran": lambda: round(random.random(), 3),
        }

        def _visit(node: ast.AST) -> float:
            if isinstance(node, ast.Expression):
                return _visit(node.body)
            if isinstance(node, ast.Constant):
                if isinstance(node.value, (int, float)):
                    return float(node.value)
                raise ValueError("Syntax ERROR")
            if isinstance(node, ast.Name):
                if node.id in env_vars:
                    return env_vars[node.id]
                raise ValueError("Syntax ERROR")
            if isinstance(node, ast.UnaryOp):
                val = _visit(node.operand)
                if isinstance(node.op, ast.UAdd):
                    return +val
                if isinstance(node.op, ast.USub):
                    return -val
                raise ValueError("Syntax ERROR")
            if isinstance(node, ast.BinOp):
                fn = self._ALLOWED_BINOPS.get(type(node.op))
                if fn is None:
                    raise ValueError("Syntax ERROR")
                left = _visit(node.left)
                right = _visit(node.right)
                return float(fn(left, right))
            if isinstance(node, ast.Call):
                if not isinstance(node.func, ast.Name) or node.func.id not in env_funcs:
                    raise ValueError("Syntax ERROR")
                args = [_visit(a) for a in node.args]
                return float(env_funcs[node.func.id](*args))
            raise ValueError("Syntax ERROR")

        res = _visit(tree)
        # Clean trig floating noise near 0 (e.g. sin(180°) -> 0)
        if abs(res) < 1e-12:
            res = 0.0
        return res

    # ------------------------------------------------------------------
    # BASE-N Evaluation (DEC / HEX / BIN / OCT)
    # ------------------------------------------------------------------

    def _eval_base_n(self, expr: str, base: int) -> int:
        valid_digits = "0123456789ABCDEF"[:base]
        s = expr.strip().upper()
        s = s.replace("×", "*").replace("÷", "//").replace("/", "//").replace("−", "-")
        # Replace numeric literals in base with decimal integers
        tokens = re.findall(r"[0-9A-F]+|[+\-*()]+|//|\s+", s)
        rebuilt: List[str] = []
        for tok in tokens:
            if not tok.strip():
                continue
            if re.fullmatch(r"[0-9A-F]+", tok):
                if any(ch not in valid_digits for ch in tok):
                    raise ValueError(f"Syntax ERROR (Base {base})")
                rebuilt.append(str(int(tok, base)))
            elif tok in {"+", "-", "*", "//", "(", ")"}:
                rebuilt.append(tok)
            else:
                raise ValueError("Syntax ERROR")

        joined = "".join(rebuilt)
        if not joined:
            return 0
        tree = ast.parse(joined, mode="eval")

        def _visit_int(node: ast.AST) -> int:
            if isinstance(node, ast.Expression):
                return _visit_int(node.body)
            if isinstance(node, ast.Constant) and isinstance(node.value, int):
                return int(node.value)
            if isinstance(node, ast.UnaryOp):
                v = _visit_int(node.operand)
                return +v if isinstance(node.op, ast.UAdd) else -v
            if isinstance(node, ast.BinOp):
                l = _visit_int(node.left)
                r = _visit_int(node.right)
                if isinstance(node.op, ast.Add):
                    return l + r
                if isinstance(node.op, ast.Sub):
                    return l - r
                if isinstance(node.op, ast.Mult):
                    return l * r
                if isinstance(node.op, (ast.FloorDiv, ast.Div)):
                    if r == 0:
                        raise ZeroDivisionError()
                    return int(l // r)
            raise ValueError("Syntax ERROR")

        return _visit_int(tree)

    # ------------------------------------------------------------------
    # Formatting Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _int_to_base(val: int, base: int) -> str:
        if val == 0:
            return "0"
        neg = val < 0
        n = abs(int(val))
        digits = "0123456789ABCDEF"
        out: List[str] = []
        while n > 0:
            out.append(digits[n % base])
            n //= base
        return ("-" if neg else "") + "".join(reversed(out))

    def _format_base_display(self, val: int) -> str:
        raw = self._int_to_base(val, self.base)
        if val == 0 and self.base in {2, 8}:
            return "0000000000"
        return raw

    @staticmethod
    def _format_float(val: float) -> str:
        if abs(val) < 1e-12:
            return "0"
        if abs(val - round(val)) < 1e-10 and abs(val) < 1e12:
            return str(int(round(val)))
        if abs(val) >= 1e10 or (abs(val) < 1e-4 and val != 0):
            return f"{val:.6g}"
        return f"{val:.10f}".rstrip("0").rstrip(".")

    def _format_comp_display(self, val: float) -> str:
        if self.fraction_mode and abs(val) < 1e6:
            frac = Fraction(val).limit_denominator(10000)
            if frac.denominator != 1:
                return f"{frac.numerator}/{frac.denominator}"
            return str(frac.numerator)
        if self.eng_mode and val != 0:
            exp3 = int(math.floor(math.log10(abs(val)) / 3.0) * 3)
            mant = val / (10.0 ** exp3)
            return f"{self._format_float(mant)}×10^{exp3}"
        return self._format_float(val)

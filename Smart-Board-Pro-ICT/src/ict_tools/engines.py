"""Pure-Python computational engines for ICT educational modules (Number System, Logic Gates, Flowchart, SQL)."""

from __future__ import annotations

import itertools
import re
import sqlite3
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple


# ==============================================================================
# 1. NUMBER SYSTEM & BINARY ARITHMETIC ENGINE
# ==============================================================================

DIGITS = "0123456789ABCDEF"


@dataclass
class ConversionStep:
    dividend_or_factor: str
    base: int
    quotient_or_int: str
    remainder_or_frac: str


@dataclass
class NumberConversionResult:
    input_value: str
    input_base: int
    binary: str
    octal: str
    decimal: str
    hexadecimal: str
    steps_to_decimal: List[str]
    steps_from_decimal: List[ConversionStep]
    twos_complement_8bit: str
    twos_complement_16bit: str


class NumberSystemEngine:
    """Bidirectional integer & fractional conversion across bases 2, 8, 10, 16."""

    @staticmethod
    def validate(value: str, base: int) -> Tuple[bool, str]:
        cleaned = value.strip().upper()
        if not cleaned:
            return False, "Enter a number to convert."
        if cleaned.startswith("-"):
            cleaned = cleaned[1:]
        if cleaned.count(".") > 1:
            return False, "Only one radix point (.) is allowed."
        allowed = set(DIGITS[:base]) | {"."}
        bad = [ch for ch in cleaned if ch not in allowed]
        if bad:
            return False, f"Invalid digit(s) {''.join(bad)} for base {base}."
        if cleaned in {"", "."}:
            return False, "Enter at least one digit."
        return True, ""

    @staticmethod
    def to_decimal(value: str, base: int, precision: int = 12) -> Tuple[float, List[str]]:
        cleaned = value.strip().upper()
        neg = cleaned.startswith("-")
        if neg:
            cleaned = cleaned[1:]

        if "." in cleaned:
            int_part, frac_part = cleaned.split(".", 1)
        else:
            int_part, frac_part = cleaned, ""

        steps: List[str] = []
        total = 0.0

        n_int = len(int_part)
        int_terms: List[str] = []
        for idx, ch in enumerate(int_part):
            power = n_int - 1 - idx
            digit_val = DIGITS.index(ch)
            total += digit_val * (base ** power)
            int_terms.append(f"{digit_val}×{base}^{power}")

        frac_terms: List[str] = []
        for idx, ch in enumerate(frac_part, start=1):
            digit_val = DIGITS.index(ch)
            total += digit_val * (base ** (-idx))
            frac_terms.append(f"{digit_val}×{base}^-{idx}")

        expr = " + ".join(int_terms + frac_terms)
        if expr:
            steps.append(f"({cleaned})_{base} = {expr} = {round(total, precision):g}")
        if neg:
            total = -total
        return total, steps

    @staticmethod
    def from_decimal(dec_value: float, target_base: int, frac_digits: int = 8) -> Tuple[str, List[ConversionStep]]:
        neg = dec_value < 0
        abs_val = abs(dec_value)
        int_part = int(abs_val)
        frac_part = abs_val - int_part

        steps: List[ConversionStep] = []
        if int_part == 0:
            int_digits = ["0"]
            steps.append(ConversionStep("0", target_base, "0", "0"))
        else:
            int_digits = []
            cur = int_part
            while cur > 0:
                q, r = divmod(cur, target_base)
                rem_ch = DIGITS[r]
                steps.append(ConversionStep(str(cur), target_base, str(q), rem_ch))
                int_digits.append(rem_ch)
                cur = q
            int_digits.reverse()

        frac_str = ""
        if frac_part > 1e-10:
            f_digits: List[str] = []
            cur_f = frac_part
            for _ in range(frac_digits):
                if cur_f <= 1e-10:
                    break
                prod = cur_f * target_base
                whole = int(prod + 1e-12)
                f_digits.append(DIGITS[min(whole, target_base - 1)])
                cur_f = max(0.0, prod - whole)
            if f_digits:
                frac_str = "." + "".join(f_digits)

        prefix = "-" if neg else ""
        return prefix + "".join(int_digits) + frac_str, steps

    @staticmethod
    def twos_complement(integer_val: int, bits: int = 8) -> str:
        mask = (1 << bits) - 1
        return format(integer_val & mask, f"0{bits}b")

    @classmethod
    def convert_all(cls, value: str, base: int) -> NumberConversionResult:
        ok, err = cls.validate(value, base)
        if not ok:
            raise ValueError(err)
        dec_val, to_dec_steps = cls.to_decimal(value, base)
        if abs(dec_val - round(dec_val)) < 1e-10:
            dec_str = str(int(round(dec_val)))
        else:
            dec_str = f"{dec_val:.8f}".rstrip("0").rstrip(".")

        bin_str, steps_bin = cls.from_decimal(dec_val, 2)
        oct_str, steps_oct = cls.from_decimal(dec_val, 8)
        hex_str, steps_hex = cls.from_decimal(dec_val, 16)

        target_steps = steps_bin if base != 2 else steps_hex
        int_for_comp = int(round(dec_val))
        return NumberConversionResult(
            input_value=value.strip().upper(),
            input_base=base,
            binary=bin_str,
            octal=oct_str,
            decimal=dec_str,
            hexadecimal=hex_str,
            steps_to_decimal=to_dec_steps,
            steps_from_decimal=target_steps,
            twos_complement_8bit=cls.twos_complement(int_for_comp, 8),
            twos_complement_16bit=cls.twos_complement(int_for_comp, 16),
        )

    @staticmethod
    def binary_add(bin_a: str, bin_b: str) -> Dict[str, str]:
        a_int = int(bin_a.strip(), 2)
        b_int = int(bin_b.strip(), 2)
        s = a_int + b_int
        return {
            "a_dec": str(a_int),
            "b_dec": str(b_int),
            "sum_bin": bin(s)[2:],
            "sum_dec": str(s),
        }


# ==============================================================================
# 2. LOGIC GATE & BOOLEAN ALGEBRA ENGINE
# ==============================================================================

GATE_INPUT_COUNTS: Dict[str, int] = {
    "INPUT": 0,
    "OUTPUT": 1,
    "NOT": 1,
    "BUFFER": 1,
    "AND": 2,
    "OR": 2,
    "NAND": 2,
    "NOR": 2,
    "XOR": 2,
    "XNOR": 2,
}

LOGIC_GATE_PRESETS: List[str] = [
    "AND gate",
    "OR gate",
    "NOT gate",
    "NAND gate",
    "NOR gate",
    "XOR gate",
    "XNOR gate",
    "Buffer Gate",
    "Half Adder",
    "AND + NOT Gate",
    "NAND Universal Gate",
]


@dataclass
class LogicNode:
    node_id: str
    gate_type: str  # INPUT, OUTPUT, AND, OR, NOT, BUFFER, NAND, NOR, XOR, XNOR
    label: str
    x: float = 100.0
    y: float = 100.0
    state: int = 0  # 0 or 1


@dataclass
class LogicWire:
    wire_id: str
    src_node_id: str
    dst_node_id: str
    dst_pin: int = 0  # 0 or 1


class LogicCircuitEngine:
    """Evaluates digital logic schematics and generates complete truth tables."""

    def __init__(self) -> None:
        self.nodes: Dict[str, LogicNode] = {}
        self.wires: List[LogicWire] = []

    def clear(self) -> None:
        self.nodes.clear()
        self.wires.clear()

    def add_node(self, node: LogicNode) -> None:
        self.nodes[node.node_id] = node

    def remove_node(self, node_id: str) -> None:
        self.nodes.pop(node_id, None)
        self.wires = [
            w for w in self.wires if w.src_node_id != node_id and w.dst_node_id != node_id
        ]

    def connect(self, wire_id: str, src_id: str, dst_id: str, dst_pin: int = 0) -> bool:
        if src_id == dst_id or src_id not in self.nodes or dst_id not in self.nodes:
            return False
        # Replace any existing wire feeding the exact same destination pin
        self.wires = [
            w for w in self.wires if not (w.dst_node_id == dst_id and w.dst_pin == dst_pin)
        ]
        self.wires.append(LogicWire(wire_id, src_id, dst_id, dst_pin))
        return True

    @staticmethod
    def eval_gate(gate_type: str, inputs: List[int]) -> int:
        a = inputs[0] if len(inputs) > 0 else 0
        b = inputs[1] if len(inputs) > 1 else 0
        if gate_type == "NOT":
            return 1 - int(bool(a))
        if gate_type in {"BUFFER", "OUTPUT"}:
            return int(bool(a))
        if gate_type == "AND":
            return int(bool(a and b))
        if gate_type == "OR":
            return int(bool(a or b))
        if gate_type == "NAND":
            return 1 - int(bool(a and b))
        if gate_type == "NOR":
            return 1 - int(bool(a or b))
        if gate_type == "XOR":
            return int(bool(a) != bool(b))
        if gate_type == "XNOR":
            return int(bool(a) == bool(b))
        return 0

    def load_preset(self, preset_name: str) -> None:
        """Load a standard single-gate or multi-gate educational schematic preset."""
        self.clear()
        single_gate_map = {
            "AND gate": "AND",
            "OR gate": "OR",
            "NOT gate": "NOT",
            "NAND gate": "NAND",
            "NOR gate": "NOR",
            "XOR gate": "XOR",
            "XNOR gate": "XNOR",
            "Buffer Gate": "BUFFER",
        }
        if preset_name in single_gate_map:
            gtype = single_gate_map[preset_name]
            if GATE_INPUT_COUNTS[gtype] == 1:
                self.add_node(LogicNode("a", "INPUT", "A", 36, 95, 1))
                self.add_node(LogicNode("g1", gtype, gtype, 180, 95))
                self.add_node(LogicNode("y", "OUTPUT", "Y", 325, 95))
                self.connect("w1", "a", "g1", 0)
                self.connect("w2", "g1", "y", 0)
            else:
                self.add_node(LogicNode("a", "INPUT", "A", 36, 48, 1))
                self.add_node(LogicNode("b", "INPUT", "B", 36, 142, 0))
                self.add_node(LogicNode("g1", gtype, gtype, 180, 95))
                self.add_node(LogicNode("y", "OUTPUT", "Y", 325, 95))
                self.connect("w1", "a", "g1", 0)
                self.connect("w2", "b", "g1", 1)
                self.connect("w3", "g1", "y", 0)
        elif preset_name == "Half Adder":
            self.add_node(LogicNode("a", "INPUT", "A", 24, 40, 1))
            self.add_node(LogicNode("b", "INPUT", "B", 24, 140, 1))
            self.add_node(LogicNode("xor1", "XOR", "XOR", 165, 40))
            self.add_node(LogicNode("and1", "AND", "AND", 165, 140))
            self.add_node(LogicNode("s", "OUTPUT", "Sum", 310, 40))
            self.add_node(LogicNode("c", "OUTPUT", "Carry", 310, 140))
            self.connect("w1", "a", "xor1", 0)
            self.connect("w2", "b", "xor1", 1)
            self.connect("w3", "a", "and1", 0)
            self.connect("w4", "b", "and1", 1)
            self.connect("w5", "xor1", "s", 0)
            self.connect("w6", "and1", "c", 0)
        elif preset_name == "NAND Universal Gate":
            self.add_node(LogicNode("a", "INPUT", "A", 24, 45, 1))
            self.add_node(LogicNode("b", "INPUT", "B", 24, 135, 1))
            self.add_node(LogicNode("n1", "NAND", "NAND", 145, 90))
            self.add_node(LogicNode("n2", "NAND", "NOT", 255, 90))
            self.add_node(LogicNode("y", "OUTPUT", "Y", 365, 90))
            self.connect("w1", "a", "n1", 0)
            self.connect("w2", "b", "n1", 1)
            self.connect("w3", "n1", "n2", 0)
            self.connect("w4", "n1", "n2", 1)
            self.connect("w5", "n2", "y", 0)
        else:  # AND + NOT Gate
            self.add_node(LogicNode("a", "INPUT", "A", 24, 50, 1))
            self.add_node(LogicNode("b", "INPUT", "B", 24, 140, 0))
            self.add_node(LogicNode("and1", "AND", "AND", 160, 95))
            self.add_node(LogicNode("not1", "NOT", "NOT", 270, 95))
            self.add_node(LogicNode("y", "OUTPUT", "Y", 375, 95))
            self.connect("w1", "a", "and1", 0)
            self.connect("w2", "b", "and1", 1)
            self.connect("w3", "and1", "not1", 0)
            self.connect("w4", "not1", "y", 0)
        self.evaluate()

    def evaluate(self) -> Dict[str, int]:
        """Propagate signals through DAG (bounded iterations to stay cycle-safe)."""
        outputs: Dict[str, int] = {
            nid: (node.state if node.gate_type == "INPUT" else 0)
            for nid, node in self.nodes.items()
        }
        incoming: Dict[str, Dict[int, str]] = {nid: {} for nid in self.nodes}
        for w in self.wires:
            if w.dst_node_id in incoming:
                incoming[w.dst_node_id][w.dst_pin] = w.src_node_id

        max_iters = max(4, len(self.nodes) + 2)
        for _ in range(max_iters):
            changed = False
            for nid, node in self.nodes.items():
                if node.gate_type == "INPUT":
                    val = node.state
                else:
                    pin_count = GATE_INPUT_COUNTS.get(node.gate_type, 2)
                    in_vals = [
                        outputs.get(incoming[nid].get(pin, ""), 0) for pin in range(pin_count)
                    ]
                    val = self.eval_gate(node.gate_type, in_vals)
                if outputs[nid] != val:
                    outputs[nid] = val
                    node.state = val
                    changed = True
                else:
                    node.state = val
            if not changed:
                break
        return outputs

    def generate_truth_table(self) -> Tuple[List[str], List[List[int]]]:
        inputs = sorted(
            [n for n in self.nodes.values() if n.gate_type == "INPUT"],
            key=lambda n: n.label,
        )
        outputs = sorted(
            [n for n in self.nodes.values() if n.gate_type == "OUTPUT"],
            key=lambda n: n.label,
        )
        if not inputs or not outputs:
            return [], []
        if len(inputs) > 5:
            inputs = inputs[:5]

        saved_states = {n.node_id: n.state for n in inputs}
        headers = [n.label for n in inputs] + [n.label for n in outputs]
        rows: List[List[int]] = []

        for combo in itertools.product([0, 1], repeat=len(inputs)):
            for idx, val in enumerate(combo):
                inputs[idx].state = val
            res = self.evaluate()
            row = list(combo) + [res.get(out.node_id, 0) for out in outputs]
            rows.append(row)

        for nid, old_s in saved_states.items():
            self.nodes[nid].state = old_s
        self.evaluate()
        return headers, rows

    @classmethod
    def evaluate_boolean_expression(cls, expr: str) -> Tuple[List[str], List[List[int]]]:
        """Evaluate Boolean algebra expression like '(A AND B) OR NOT C' into a truth table."""
        cleaned = expr.strip()
        if not cleaned:
            raise ValueError("Expression cannot be empty.")

        # Support algebraic shorthand: A', A*B, A.B, A+B, AND, OR, NOT, XOR
        py_expr = cleaned
        py_expr = re.sub(r"\b([A-Za-z])\s*'", r"(not \1)", py_expr)
        py_expr = py_expr.replace("+", " or ").replace("*", " and ").replace(".", " and ")
        py_expr = re.sub(r"\bAND\b", " and ", py_expr, flags=re.IGNORECASE)
        py_expr = re.sub(r"\bOR\b", " or ", py_expr, flags=re.IGNORECASE)
        py_expr = re.sub(r"\bNOT\b", " not ", py_expr, flags=re.IGNORECASE)
        py_expr = re.sub(r"\bXOR\b", " != ", py_expr, flags=re.IGNORECASE)

        tokens = re.findall(r"\b[A-Za-z_][A-Za-z0-9_]*\b", py_expr)
        keywords = {"and", "or", "not", "True", "False"}
        vars_found = sorted({t for t in tokens if t not in keywords})
        if not vars_found or len(vars_found) > 5:
            raise ValueError("Use 1 to 5 single-letter variables (e.g. A, B, C).")

        headers = vars_found + ["Y"]
        rows: List[List[int]] = []
        for combo in itertools.product([0, 1], repeat=len(vars_found)):
            env: Dict[str, Any] = {vars_found[i]: bool(combo[i]) for i in range(len(vars_found))}
            val = eval(py_expr, {"__builtins__": {}}, env)
            rows.append(list(combo) + [int(bool(val))])
        return headers, rows


# ==============================================================================
# 3. FLOWCHART & ALGORITHM STUDIO ENGINE
# ==============================================================================

@dataclass
class FlowchartNode:
    node_id: str
    kind: str  # start | end | input | output | process | decision
    text: str
    x: float
    y: float


@dataclass
class FlowchartEdge:
    src_id: str
    dst_id: str
    label: str = ""  # "", "Yes", "No"


class FlowchartEngine:
    """Models flowcharts and generates Pseudocode, C, and Python code."""

    def __init__(self) -> None:
        self.nodes: Dict[str, FlowchartNode] = {}
        self.edges: List[FlowchartEdge] = []

    def clear(self) -> None:
        self.nodes.clear()
        self.edges.clear()

    def load_preset(self, preset_name: str) -> None:
        self.clear()
        if preset_name == "Largest of Two Numbers":
            items = [
                FlowchartNode("n1", "start", "Start", 240, 30),
                FlowchartNode("n2", "input", "Input A, B", 240, 110),
                FlowchartNode("n3", "decision", "Is A > B?", 240, 200),
                FlowchartNode("n4", "output", "Print A is Largest", 70, 310),
                FlowchartNode("n5", "output", "Print B is Largest", 410, 310),
                FlowchartNode("n6", "end", "End", 240, 410),
            ]
            edges = [
                FlowchartEdge("n1", "n2"),
                FlowchartEdge("n2", "n3"),
                FlowchartEdge("n3", "n4", "Yes"),
                FlowchartEdge("n3", "n5", "No"),
                FlowchartEdge("n4", "n6"),
                FlowchartEdge("n5", "n6"),
            ]
        elif preset_name == "Sum of 1 to N Loop":
            items = [
                FlowchartNode("n1", "start", "Start", 240, 30),
                FlowchartNode("n2", "input", "Input N", 240, 105),
                FlowchartNode("n3", "process", "sum = 0, i = 1", 240, 180),
                FlowchartNode("n4", "decision", "Is i <= N?", 240, 260),
                FlowchartNode("n5", "process", "sum = sum + i; i = i + 1", 430, 260),
                FlowchartNode("n6", "output", "Print sum", 240, 355),
                FlowchartNode("n7", "end", "End", 240, 430),
            ]
            edges = [
                FlowchartEdge("n1", "n2"),
                FlowchartEdge("n2", "n3"),
                FlowchartEdge("n3", "n4"),
                FlowchartEdge("n4", "n5", "Yes"),
                FlowchartEdge("n5", "n4"),
                FlowchartEdge("n4", "n6", "No"),
                FlowchartEdge("n6", "n7"),
            ]
        else:  # Celsius to Fahrenheit
            items = [
                FlowchartNode("n1", "start", "Start", 240, 30),
                FlowchartNode("n2", "input", "Input C", 240, 120),
                FlowchartNode("n3", "process", "F = (9 * C) / 5 + 32", 240, 210),
                FlowchartNode("n4", "output", "Print F", 240, 300),
                FlowchartNode("n5", "end", "End", 240, 390),
            ]
            edges = [
                FlowchartEdge("n1", "n2"),
                FlowchartEdge("n2", "n3"),
                FlowchartEdge("n3", "n4"),
                FlowchartEdge("n4", "n5"),
            ]
        for n in items:
            self.nodes[n.node_id] = n
        self.edges = edges

    def to_pseudocode(self) -> str:
        if not self.nodes:
            return ""
        lines: List[str] = []
        visited = set()
        ordered = sorted(self.nodes.values(), key=lambda n: (n.y, n.x))
        step = 1
        for node in ordered:
            if node.node_id in visited:
                continue
            visited.add(node.node_id)
            if node.kind == "start":
                lines.append(f"Step {step}: BEGIN")
            elif node.kind == "end":
                lines.append(f"Step {step}: STOP")
            elif node.kind == "decision":
                out_edges = [e for e in self.edges if e.src_id == node.node_id]
                branches = ", ".join(
                    f"if {e.label or 'branch'} -> {self.nodes[e.dst_id].text}"
                    for e in out_edges
                    if e.dst_id in self.nodes
                )
                lines.append(f"Step {step}: IF ({node.text}) THEN [{branches}]")
            else:
                lines.append(f"Step {step}: {node.text}")
            step += 1
        return "\n".join(lines)

    def to_python_code(self) -> str:
        ordered = sorted(self.nodes.values(), key=lambda n: (n.y, n.x))
        lines: List[str] = ["# Auto-generated Python from Flowchart Studio"]
        for node in ordered:
            if node.kind == "input":
                vars_part = node.text.replace("Input", "").replace("input", "").strip()
                for v in [x.strip() for x in vars_part.split(",") if x.strip()]:
                    lines.append(f"{v} = float(input('Enter {v}: '))")
            elif node.kind == "process":
                for stmt in node.text.split(";"):
                    if stmt.strip():
                        lines.append(stmt.strip())
            elif node.kind == "decision":
                cond = node.text.replace("Is ", "").replace("?", "").strip()
                lines.append(f"if {cond}:")
                yes_edge = next((e for e in self.edges if e.src_id == node.node_id and e.label.lower() in {"yes", "true"}), None)
                no_edge = next((e for e in self.edges if e.src_id == node.node_id and e.label.lower() in {"no", "false"}), None)
                if yes_edge and yes_edge.dst_id in self.nodes:
                    lines.append(f"    print({self.nodes[yes_edge.dst_id].text!r})")
                if no_edge and no_edge.dst_id in self.nodes:
                    lines.append("else:")
                    lines.append(f"    print({self.nodes[no_edge.dst_id].text!r})")
            elif node.kind == "output":
                msg = node.text.replace("Print", "").strip()
                if msg.isidentifier():
                    lines.append(f"print({msg})")
                else:
                    lines.append(f"print({msg!r})")
        return "\n".join(lines)

    def to_c_code(self) -> str:
        lines: List[str] = [
            "#include <stdio.h>",
            "",
            "int main() {",
            "    /* Auto-generated C template from Flowchart */",
        ]
        ordered = sorted(self.nodes.values(), key=lambda n: (n.y, n.x))
        for node in ordered:
            if node.kind == "input":
                lines.append(f"    // {node.text}")
            elif node.kind == "process":
                lines.append(f"    {node.text};")
            elif node.kind == "decision":
                cond = node.text.replace("Is ", "").replace("?", "").strip()
                lines.append(f"    if ({cond}) {{")
                lines.append("        // True branch")
                lines.append("    } else {")
                lines.append("        // False branch")
                lines.append("    }")
            elif node.kind == "output":
                lines.append(f'    printf("{node.text}\\n");')
        lines.extend(["    return 0;", "}"])
        return "\n".join(lines)


# ==============================================================================
# 4. SQL & RELATIONAL DATABASE LAB ENGINE (SQLite)
# ==============================================================================

class SQLiteLabEngine:
    """Offline embedded SQLite lab preloaded with HSC ICT sample relational tables."""

    def __init__(self, db_path: str = ":memory:") -> None:
        self.conn = sqlite3.connect(db_path)
        self.conn.execute("PRAGMA foreign_keys = ON;")
        self.load_sample_ict_database()

    def load_sample_ict_database(self) -> None:
        cur = self.conn.cursor()
        cur.executescript(
            """
            DROP TABLE IF EXISTS results;
            DROP TABLE IF EXISTS students;
            DROP TABLE IF EXISTS subjects;

            CREATE TABLE students (
                roll INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                group_name TEXT NOT NULL,
                gpa REAL DEFAULT 0.0
            );

            CREATE TABLE subjects (
                subject_code INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                marks_total INTEGER NOT NULL
            );

            CREATE TABLE results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                roll INTEGER NOT NULL,
                subject_code INTEGER NOT NULL,
                marks INTEGER NOT NULL,
                FOREIGN KEY (roll) REFERENCES students(roll),
                FOREIGN KEY (subject_code) REFERENCES subjects(subject_code)
            );

            INSERT INTO students (roll, name, group_name, gpa) VALUES
                (101, 'Amina Khatun', 'Science', 5.00),
                (102, 'Rafiqul Islam', 'Science', 4.83),
                (103, 'Nusrat Jahan', 'Business', 4.67),
                (104, 'Tanvir Ahmed', 'Humanities', 4.50),
                (105, 'তানিয়া রহমান', 'Science', 5.00);

            INSERT INTO subjects (subject_code, title, marks_total) VALUES
                (275, 'Information & Communication Technology', 100),
                (174, 'Physics', 100),
                (176, 'Chemistry', 100);

            INSERT INTO results (roll, subject_code, marks) VALUES
                (101, 275, 94),
                (102, 275, 86),
                (103, 275, 79),
                (104, 275, 74),
                (105, 275, 96);
            """
        )
        self.conn.commit()

    def execute_sql(self, sql_text: str) -> Tuple[List[str], List[List[str]], str]:
        """Run one or more SQL statements; return (headers, rows, status_message)."""
        cleaned = sql_text.strip()
        if not cleaned:
            return [], [], "Enter an SQL query."

        cur = self.conn.cursor()
        statements = [s.strip() for s in cleaned.split(";") if s.strip()]
        headers: List[str] = []
        rows: List[List[str]] = []
        affected = 0

        for stmt in statements:
            cur.execute(stmt)
            if cur.description is not None:
                headers = [col[0] for col in cur.description]
                rows = [[("" if v is None else str(v)) for v in row] for row in cur.fetchall()]
            else:
                affected += max(0, cur.rowcount)
        self.conn.commit()

        if headers:
            return headers, rows, f"Returned {len(rows)} row(s)."
        return [], [], f"Executed {len(statements)} statement(s); {affected} row(s) affected."

    def list_tables(self) -> Dict[str, List[Tuple[str, str, bool]]]:
        """Return {table_name: [(col_name, col_type, is_pk), ...]}."""
        cur = self.conn.cursor()
        cur.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name;"
        )
        tables: Dict[str, List[Tuple[str, str, bool]]] = {}
        for (tbl_name,) in cur.fetchall():
            cur.execute(f'PRAGMA table_info("{tbl_name}");')
            cols = [(r[1], r[2], bool(r[5])) for r in cur.fetchall()]
            tables[tbl_name] = cols
        return tables

    def close(self) -> None:
        self.conn.close()

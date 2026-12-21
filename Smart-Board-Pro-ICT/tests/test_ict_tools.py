"""Automated tests for all 5 ICT educational tool engines and EN-Bangla translator."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.ict_tools.engines import (
    FlowchartEngine,
    LogicCircuitEngine,
    LogicNode,
    NumberSystemEngine,
    SQLiteLabEngine,
)
from src.translation.engine import TranslatorEngine


class TestICTToolEngines(unittest.TestCase):
    def test_number_system_integer_and_fractional(self) -> None:
        res = NumberSystemEngine.convert_all("25.625", 10)
        self.assertEqual(res.binary, "11001.101")
        self.assertEqual(res.octal, "31.5")
        self.assertEqual(res.hexadecimal, "19.A")

        res_hex = NumberSystemEngine.convert_all("1F", 16)
        self.assertEqual(res_hex.decimal, "31")
        self.assertEqual(res_hex.binary, "11111")

        # 2's complement for -5 in 8-bit: 11111011
        self.assertEqual(NumberSystemEngine.twos_complement(-5, 8), "11111011")

        # Binary addition
        added = NumberSystemEngine.binary_add("1011", "0101")
        self.assertEqual(added["sum_bin"], "10000")
        self.assertEqual(added["sum_dec"], "16")

    def test_logic_gate_half_adder_and_truth_table(self) -> None:
        eng = LogicCircuitEngine()
        eng.add_node(LogicNode("a", "INPUT", "A", state=1))
        eng.add_node(LogicNode("b", "INPUT", "B", state=1))
        eng.add_node(LogicNode("xor1", "XOR", "XOR"))
        eng.add_node(LogicNode("and1", "AND", "AND"))
        eng.add_node(LogicNode("sum", "OUTPUT", "Sum"))
        eng.add_node(LogicNode("carry", "OUTPUT", "Carry"))

        eng.connect("w1", "a", "xor1", 0)
        eng.connect("w2", "b", "xor1", 1)
        eng.connect("w3", "a", "and1", 0)
        eng.connect("w4", "b", "and1", 1)
        eng.connect("w5", "xor1", "sum", 0)
        eng.connect("w6", "and1", "carry", 0)

        out = eng.evaluate()
        self.assertEqual(out["sum"], 0)
        self.assertEqual(out["carry"], 1)

        headers, rows = eng.generate_truth_table()
        self.assertEqual(headers, ["A", "B", "Carry", "Sum"])
        self.assertEqual(len(rows), 4)
        # Row (1, 1) -> Carry=1, Sum=0
        self.assertEqual(rows[3], [1, 1, 1, 0])

    def test_boolean_expression_evaluator(self) -> None:
        headers, rows = LogicCircuitEngine.evaluate_boolean_expression("(A AND B) OR NOT A")
        self.assertEqual(headers, ["A", "B", "Y"])
        # A=0,B=0 -> 1; A=0,B=1 -> 1; A=1,B=0 -> 0; A=1,B=1 -> 1
        self.assertEqual([r[-1] for r in rows], [1, 1, 0, 1])

    def test_all_standard_logic_gate_presets_and_truth_tables(self) -> None:
        from src.ict_tools.engines import LOGIC_GATE_PRESETS

        expected_outputs = {
            "AND gate": [0, 0, 0, 1],
            "OR gate": [0, 1, 1, 1],
            "NOT gate": [1, 0],
            "NAND gate": [1, 1, 1, 0],
            "NOR gate": [1, 0, 0, 0],
            "XOR gate": [0, 1, 1, 0],
            "XNOR gate": [1, 0, 0, 1],
            "Buffer Gate": [0, 1],
        }
        for preset_name, expected_y in expected_outputs.items():
            self.assertIn(preset_name, LOGIC_GATE_PRESETS)
            eng = LogicCircuitEngine()
            eng.load_preset(preset_name)
            headers, rows = eng.generate_truth_table()
            self.assertEqual(headers[-1], "Y")
            self.assertEqual([r[-1] for r in rows], expected_y, msg=f"Failed preset: {preset_name}")


    def test_flowchart_code_generation(self) -> None:
        fc = FlowchartEngine()
        fc.load_preset("Largest of Two Numbers")
        pseudo = fc.to_pseudocode()
        py_code = fc.to_python_code()
        c_code = fc.to_c_code()
        self.assertIn("BEGIN", pseudo)
        self.assertIn("if A > B:", py_code)
        self.assertIn("#include <stdio.h>", c_code)

    def test_sqlite_database_lab_queries(self) -> None:
        db = SQLiteLabEngine()
        try:
            tables = db.list_tables()
            self.assertIn("students", tables)
            self.assertIn("results", tables)

            headers, rows, msg = db.execute_sql(
                "SELECT s.name, r.marks FROM students s JOIN results r ON s.roll = r.roll WHERE s.roll = 105;"
            )
            self.assertEqual(headers, ["name", "marks"])
            self.assertEqual(rows, [["তানিয়া রহমান", "96"]])
            self.assertIn("1 row", msg)
        finally:
            db.close()

    def test_offline_bangla_ict_translator(self) -> None:
        tr_eng = TranslatorEngine()
        res = tr_eng.translate("logic gate", source_lang="en", target_lang="bn", allow_online=False)
        self.assertEqual(res.mode, "offline-dictionary")
        self.assertIn("লজিক গেট", res.translated_text)

        matches = tr_eng.search_glossary("binary")
        self.assertTrue(any(en == "binary" for en, _ in matches))

    def test_w3s_html_validator_rules(self) -> None:
        from src.ict_tools.html_rules import W3S_HTML5_BOILERPLATE, validate_w3s_html

        clean_res = validate_w3s_html(W3S_HTML5_BOILERPLATE)
        self.assertTrue(clean_res.is_valid)
        self.assertTrue(clean_res.is_strict_w3s_clean)

        bad_html = "<HTML><BODY><H1>Title</h1><p>Unclosed<img src='a.png'></BODY></HTML>"
        bad_res = validate_w3s_html(bad_html)
        self.assertFalse(bad_res.is_valid)
        self.assertTrue(any("DOCTYPE" in e for e in bad_res.errors))
        self.assertTrue(any("<head>" in e or "<title>" in e for e in bad_res.errors))
        self.assertTrue(any("Unclosed <p>" in e or "Closing </body>" in e for e in bad_res.errors))
        self.assertTrue(any("alt" in w for w in bad_res.warnings))
        self.assertTrue(any("lowercase" in w for w in bad_res.warnings))

    def test_scientific_calculator_comp_and_basen(self) -> None:
        from src.ict_tools.calculator_engine import ScientificCalculatorEngine

        calc = ScientificCalculatorEngine()
        # COMP mode: arithmetic, trig in DEG, S<=>D fraction toggle, factorial, nCr, implicit mul, M+/RCL
        self.assertEqual(calc.evaluate("2+3×4"), "14")
        self.assertEqual(calc.evaluate("sin(30)"), "0.5")
        self.assertEqual(calc.toggle_sd(), "1/2")
        self.assertEqual(calc.evaluate("5!"), "120")
        self.assertEqual(calc.evaluate("5C2"), "10")
        self.assertEqual(calc.evaluate("2π"), "6.2831853072")

        calc.evaluate("7")
        calc.memory_add(1)
        calc.clear_all()
        calc.memory_recall()
        calc.append_token("+3")
        self.assertEqual(calc.evaluate(), "10")

        # BASE-N mode: HEX arithmetic, BIN/OCT conversion, zero OCT dot-matrix readout
        calc.evaluate("0")
        calc.switch_base(8)
        self.assertEqual(calc.snapshot().base_label, "Oct")
        self.assertEqual(calc.display_value, "0000000000")

        calc.switch_base(16)
        self.assertEqual(calc.evaluate("1F+1"), "20")
        calc.switch_base(2)
        self.assertEqual(calc.display_value, "100000")
        calc.switch_base(8)
        self.assertEqual(calc.display_value, "40")
        calc.clear_all()
        self.assertEqual(calc.display_value, "0000000000")


if __name__ == "__main__":
    unittest.main()

from io import BytesIO
import runpy
import unittest

from openpyxl import load_workbook


CLI = runpy.run_path("benchmarks/assignment3-workbooks/audit10/score.py")


class Audit10PublicScorerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = CLI["published_tasks"]()

    def test_ten_tasks_and_formula_oracles(self):
        from grader import RULES, apply_values, split_ref, validate
        from xlsx_calc import Calculator

        self.assertEqual(len(self.tasks), 10)
        self.assertEqual(set(self.tasks), set(RULES))
        for case, rule in RULES.items():
            with self.subTest(case=case):
                _, assets = self.tasks[case]
                template = assets["input.xlsx"]
                workbook = load_workbook(BytesIO(template), data_only=False, keep_links=False)
                try:
                    apply_values(workbook, rule["correct_formulas"])
                    repaired = BytesIO()
                    workbook.save(repaired)
                finally:
                    workbook.close()
                self.assertEqual(validate(template, repaired.getvalue(), rule), [])

                actual = load_workbook(BytesIO(template), data_only=False, keep_links=False)
                oracle = load_workbook(BytesIO(template), data_only=False, keep_links=False)
                try:
                    apply_values(oracle, rule["correct_formulas"])
                    actual_calc = Calculator(actual)
                    oracle_calc = Calculator(oracle)
                    differences = []
                    for reference in dict.fromkeys(rule["targets"] + rule["outputs"]):
                        sheet, cell = split_ref(reference)
                        differences.append(
                            actual_calc.value(sheet, cell) != oracle_calc.value(sheet, cell)
                        )
                    self.assertTrue(any(differences), f"{case} 损坏输入未被参考区分")
                finally:
                    actual.close()
                    oracle.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)

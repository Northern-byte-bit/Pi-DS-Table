"""Contract tests using the public templates only."""
from collections import Counter
from io import BytesIO
from pathlib import Path
import json
import runpy
import unittest

from openpyxl import load_workbook

BANK = Path(__file__).resolve().parents[1] / 'benchmarks/assignment3-workbooks'
CLI = runpy.run_path(str(BANK / 'score.py'))
from scoring import maintenance, ops10_rules, v5_r1


class HandoverReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = CLI['published_tasks']()

    def asset(self, name):
        return self.tasks[name][1][1]['input.xlsx']

    def tables(self, name):
        wb = load_workbook(BytesIO(self.asset(name)), read_only=True)
        try:
            return {sheet.title: list(sheet.values) for sheet in wb}
        finally:
            wb.close()

    def test_scenario_counts(self):
        modeling = json.loads((BANK/'mb10-v4/checks.json').read_text())
        audit = json.loads((BANK/'audit10/rules.json').read_text())
        counts = Counter()
        for case, (suite, _) in self.tasks.items():
            if suite.startswith('mb10'):
                counts['model'] += len(modeling[case]['cases'])
            elif suite == 'audit10':
                counts['audit'] += 1 + len(audit[case]['scenarios'])
            elif suite == 'v5-r1':
                counts['decide'] += 1 + len(v5_r1.probes(int(case[-2:])))
            elif suite == 'maintenance10':
                counts['maintain'] += 1 + len(maintenance.SCENARIOS[case])
            else:
                self.assertEqual(suite, 'ops10')
                counts['fill'] += len(CLI['ops10'].scenarios_for(case))
        self.assertEqual(counts, dict(model=142, audit=30, fill=32, maintain=30, decide=30))
        self.assertEqual(sum(counts.values())-len(self.tasks), 214)

    def test_batch_lookup_is_keyed_and_sensitive(self):
        book = load_workbook(BytesIO(self.asset('ops-M03')))
        try:
            ops10_rules.change(book, 'M03', 'parameters')
            policy = {row[0]: row[1] for row in list(book['Policy'].values)[3:]}
            self.assertEqual(len(policy), len(set(policy.values())))
            result = ops10_rules.expected(book, 'M03')['CalcB', 'B4']
            self.assertAlmostEqual(result, .09)
            self.assertNotAlmostEqual(result, abs(book['RawB']['B4'].value-policy['A']))
        finally:
            book.close()

    def test_cpi_reselects_month_and_recomputes_all_seven_values(self):
        assets = self.tasks['SBD02'][1][1]
        def calculate(changes):
            return v5_r1.results(2, BytesIO(assets['input.xlsx']), assets, changes)['复核']
        base = calculate({})
        key, value = map(calculate, v5_r1.probes(2))
        self.assertEqual((base[5, 6], base[5, 7]), (.6, 'release'))
        self.assertEqual((key[5, 6], key[5, 7]), (-.9, 'return'))
        for i in range(3, 10):
            self.assertNotEqual(base[i, 6], value[i, 6])

    def test_daily_electricity_bill_preserves_unit_price_precision(self):
        _, out = maintenance.expected('M19', self.tables('M19'), {'电价!B2': .865})
        self.assertEqual(out['账单01!D2'], 7.38)

    def test_receivables_recompute_without_reopening_posting_decisions(self):
        source = self.tables('M17')
        fixed, base = maintenance.expected('M17', source, {})
        edits = {name+'!C'+str(i): 0 for name, table in source.items() if name.startswith('明细')
                 for i in range(2, len(table)+1)}
        posted, altered = maintenance.expected('M17', source, edits)
        self.assertEqual(fixed, posted)
        self.assertNotEqual(base['结算!E12'], altered['结算!E12'])
        self.assertEqual(base['结算!F12'], altered['结算!F12'])


if __name__ == '__main__':
    unittest.main()

import base64
from io import BytesIO
from pathlib import Path
import runpy
import unittest

from openpyxl import load_workbook

from deliverables import normalize
from protocol import sha

ROOT = Path(__file__).resolve().parents[1]
CLI = runpy.run_path(str(ROOT / 'benchmarks/assignment3-workbooks/score.py'))


class PublishedScorerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = CLI['published_tasks']()

    def test_public_inputs_and_frozen_assets_match(self):
        self.assertEqual(len(self.tasks), 50)
        _, (task, assets) = self.tasks['ops-M03']
        spec = normalize(task['deliverable'])
        self.assertIn('风险等级从 0 起算', task['prompt'])
        entry = {
            'id': task['id'], 'difficulty': task['difficulty'], 'capability': task['capability'],
            'deliverable': spec,
            'task': {'id': task['id'], 'prompt': task['prompt'],
                     'resources': {**task['resources'], 'deliveryName': spec['name']}},
            'assets': {name: {'sha256': sha(data), 'data': base64.b64encode(data).decode('ascii')}
                       for name, data in assets.items()},
        }
        CLI['match_plan']({'tasks': [entry]}, self.tasks)
        entry['assets']['input.xlsx']['data'] = base64.b64encode(b'altered').decode('ascii')
        with self.assertRaisesRegex(ValueError, '冻结附件内容不一致'):
            CLI['match_plan']({'tasks': [entry]}, self.tasks)

    def test_mb10_batch_registry(self):
        import sys
        sys.path.insert(0, str(ROOT / 'benchmarks/assignment3-workbooks/mb10-v4'))
        from verify_keys import rebuild

        a = {k: pair for k, (suite, pair) in self.tasks.items() if suite == 'mb10-a'}
        b = {k: pair for k, (suite, pair) in self.tasks.items() if suite == 'mb10-b'}
        self.assertEqual(set(a), {'MB4-E05', 'MB4-E08', 'MB4-M05', 'MB4-H05', 'MB4-H09'})
        self.assertEqual(set(b), {'MB4-E06', 'MB4-M02', 'MB4-M07', 'MB4-H07', 'MB4-H10'})
        self.assertEqual(set(rebuild()), set(a) | set(b))
        for group in (a, b):
            for case, (task, assets) in group.items():
                with self.subTest(case=case):
                    self.assertEqual(set(assets), {'input.xlsx'})
                    self.assertEqual(task['deliverable']['sheets'], ['Model'])
                    spec = normalize(task['deliverable'])
                    resources = dict(task['resources'])
                    if spec['name'] != 'output.xlsx':
                        resources['deliveryName'] = spec['name']
                    entry = {
                        'id': task['id'], 'difficulty': task['difficulty'],
                        'capability': task['capability'], 'deliverable': spec,
                        'task': {'id': task['id'], 'prompt': task['prompt'],
                                 'resources': resources},
                        'assets': {name: {'sha256': sha(data),
                                          'data': base64.b64encode(data).decode('ascii')}
                                   for name, data in assets.items()},
                    }
                    CLI['match_plan']({'tasks': [entry]}, self.tasks)

    def test_maintenance_inputs(self):
        from scoring.maintenance import SCENARIOS

        group = {k: pair for k, (suite, pair) in self.tasks.items() if suite == 'maintenance10'}
        self.assertEqual(set(group), {f'M{i}' for i in range(11, 21)})
        self.assertEqual(set(SCENARIOS), set(group))
        for case, (task, assets) in group.items():
            with self.subTest(case=case):
                self.assertEqual(set(assets), {'input.xlsx'})
                self.assertEqual(len(SCENARIOS[case]), 2)
                self.assertNotIn('增量', task['resources']['writeRanges'])
                self.assertNotIn('增量', task['deliverable']['required_ranges'])
                book = load_workbook(BytesIO(assets['input.xlsx']), read_only=True)
                try:
                    self.assertEqual(book.sheetnames, task['deliverable']['sheets'])
                    self.assertEqual(book.sheetnames[-1], '增量')
                    self.assertGreater(book['增量'].max_row, 1)
                finally:
                    book.close()

    def test_maintenance_preserves_updates_and_requires_formulas(self):
        from scoring.maintenance import SCENARIOS, expected, validate

        _, (_, assets) = self.tasks['M11']
        book = load_workbook(BytesIO(assets['input.xlsx']))
        try:
            source = {sheet.title: list(sheet.values) for sheet in book}
            constants, targets = expected('M11', source, {})
            for edits in SCENARIOS['M11']:
                changed = expected('M11', source, edits)[1]
                self.assertNotEqual(changed['季报!B5'], targets['季报!B5'])
                self.assertEqual(changed['季报!B2'], targets['季报!B2'])
            for key, value in {**constants, **dict.fromkeys(targets, '=1')}.items():
                sheet, cell = key.split('!')
                book[sheet][cell] = value
            validate(book, source, constants, targets)
            book['季报']['B5'] = targets['季报!B5']
            with self.assertRaisesRegex(ValueError, '应填写公式'):
                validate(book, source, constants, targets)
            book['季报']['B5'] = '=1'
            book['增量']['A2'] = 'changed'
            with self.assertRaisesRegex(ValueError, '受保护内容'):
                validate(book, source, constants, targets)
        finally:
            book.close()

    def test_h03_scene_distinguishes_the_wrong_parameter_row(self):
        from scoring.ops10_rules import change, expected

        _, (_, assets) = self.tasks['ops-H03']
        with BytesIO(assets['input.xlsx']) as source:
            book = load_workbook(source)
            try:
                change(book, 'H03', 'guarantee_reference')
                correct_rate = book['Policy']['F4'].value
                wrong_rate = book['Policy']['F9'].value
                results = expected(book, 'H03')
            finally:
                book.close()
        net = sum(results['Summary', f'D{r}'] for r in range(4, 10))
        self.assertGreater(net, 0)
        self.assertNotEqual(correct_rate, wrong_rate)
        self.assertAlmostEqual(results['Summary', 'D11'], net * (1 - correct_rate))
        self.assertNotAlmostEqual(results['Summary', 'D11'], net * (1 - wrong_rate))


if __name__ == '__main__':
    unittest.main()

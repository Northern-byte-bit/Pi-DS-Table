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
        self.assertEqual(len(self.tasks), 20)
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

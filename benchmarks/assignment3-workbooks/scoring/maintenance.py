"""Validate one-book Maintenance10 submissions and replay two independent edits."""

from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from openpyxl import load_workbook
from openpyxl.utils import coordinate_to_tuple, get_column_letter

from workflow_harness import workbook_bytes
from .maintenance_rules import expected
from .workbook import run_recalc


SCENARIOS = json.loads(Path(__file__).with_name('maintenance_scenarios.json').read_text(encoding='utf8'))


def matches(actual, wanted):
    if type(wanted) in (int, float):
        return type(actual) in (int, float) and abs(actual-wanted) < 1e-7
    return type(actual) is type(wanted) and actual == wanted


def validate(book, source, constants, targets):
    if book.sheetnames != list(source) or book._external_links:
        raise ValueError('工作表名称、顺序或外部链接异常')
    for sheet in book:
        rows = source[sheet.title]
        if sheet.max_row != len(rows) or sheet.max_column != len(rows[0]):
            raise ValueError(f'{sheet.title} 超出原表范围或缺行缺列')
        for i, row in enumerate(rows, 1):
            for j, before in enumerate(row, 1):
                cell = sheet.cell(i, j)
                key = f'{sheet.title}!{get_column_letter(j)}{i}'
                if key in targets:
                    if cell.data_type != 'f' or not isinstance(cell.value, str):
                        raise ValueError(f'{key} 应填写公式')
                elif key in constants:
                    if cell.data_type in ('f', 'e') or not matches(cell.value, constants[key]):
                        raise ValueError(f'{key} 交接或补录值不符')
                elif not matches(cell.value, before) or cell.data_type in ('f', 'e'):
                    raise ValueError(f'{key} 受保护内容被修改')


def stage_answer(case, template, submission, folder):
    source_book = load_workbook(BytesIO(template), read_only=True)
    try:
        source = {sheet.title: list(sheet.values) for sheet in source_book}
    finally:
        source_book.close()
    constants, targets = expected(case, source, {})
    workbook_bytes(submission)
    candidate = load_workbook(BytesIO(submission))
    scenarios = {}
    try:
        validate(candidate, source, constants, targets)
        # Always re-save a private copy to discard stale formula caches.
        for number, edits in enumerate([{}, *SCENARIOS[case]]):
            name = f'change{number}' if number else 'base'
            scenarios[case, name] = expected(case, source, edits)[1] if edits else targets
            original = []
            for key, value in edits.items():
                sheet, address = key.split('!')
                cell = candidate[sheet][address]
                original.append((cell, cell.value))
                cell.value = value
            candidate.save(folder / f'{case}-{name}.xlsx')
            for cell, value in original:
                cell.value = value
    finally:
        candidate.close()
    return scenarios


def compare(path, want):
    if not path.is_file():
        raise RuntimeError(f'LibreOffice 未生成 {path.name}，请核对复算日志')
    book = load_workbook(path, read_only=True, data_only=True)
    failures = []
    try:
        # Sequential reads avoid scanning the 27,004 flight rows once per target.
        tables = {name: list(book[name].values) for name in {k.split('!')[0] for k in want}}
        for key, value in want.items():
            sheet, address = key.split('!')
            row, col = coordinate_to_tuple(address)
            try:
                actual = tables[sheet][row-1][col-1]
            except IndexError:
                actual = None
            if not matches(actual, value):
                failures.append(dict(cell=key, expected=value, actual=str(actual)))
    finally:
        book.close()
    return dict(checked=len(want), passed=len(want)-len(failures), failures=failures)


def grade(answers, tasks, image, log):
    details, probes = {}, {}
    with TemporaryDirectory(prefix='pids-maintenance-', dir='/tmp') as tmp:
        stage = Path(tmp)
        (stage / 'in').mkdir()
        (stage / 'out').mkdir()
        (stage / 'out').chmod(0o777)
        for case, path in answers.items():
            _, assets = tasks[case]
            try:
                probes.update(stage_answer(case, assets['input.xlsx'], path.read_bytes(), stage / 'in'))
            except ValueError as error:
                details[case] = dict(score=0, rule='template_or_values', detail=str(error))
                continue
            details[case] = dict(score=1, checkpoints=dict(template='passed', scenarios={}))
        run_recalc(stage, probes, image, log)
        for (case, scenario), want in probes.items():
            stats = compare(stage / 'out' / f'{case}-{scenario}.xlsx', want)
            details[case]['checkpoints']['scenarios'][scenario] = stats
            if stats['failures']:
                details[case]['score'] = 0
    return details

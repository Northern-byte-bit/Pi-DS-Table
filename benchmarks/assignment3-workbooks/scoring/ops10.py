"""Grade Ops10 templates: template contract, then every required scene."""

from copy import copy
from io import BytesIO
import math
from pathlib import Path
from tempfile import TemporaryDirectory

from openpyxl import load_workbook
from openpyxl.utils.cell import get_column_letter, range_boundaries

from xlsx_io import _screen as screen_workbook
from .ops10_rules import change, expected
from .workbook import run_recalc


def layout(sheet):
    return (
        sheet.merged_cells, sheet.freeze_panes,
        {k: d.width for k, d in sheet.column_dimensions.items()},
        {k: d.height for k, d in sheet.row_dimensions.items()},
    )


def validate_template(original, candidate, targets):
    if original.sheetnames != candidate.sheetnames:
        raise ValueError("工作表名称或顺序变化")
    for sheet in original:
        other = candidate[sheet.title]
        if layout(sheet) != layout(other):
            raise ValueError(f"{sheet.title} 版式变化")
        # Sparse iteration also checks extra cells far outside the used table.
        for pos in sorted(sheet._cells.keys() | other._cells.keys()):
            before, after = sheet.cell(*pos), other.cell(*pos)
            label = f"{sheet.title}!{before.coordinate}"
            if (sheet.title, before.coordinate) in targets:
                if after.data_type != "f":
                    raise ValueError(f"{label} 缺少公式")
            elif before.value != after.value or before.data_type != after.data_type:
                raise ValueError(f"{label} 非目标单元格变化")
            for attr in ("font", "fill", "alignment", "border", "number_format", "protection"):
                if copy(getattr(before, attr)) != copy(getattr(after, attr)):
                    raise ValueError(f"{label} 格式变化 {attr}")


def coordinates(task):
    targets = set()
    for name, ranges in task["resources"]["writeRanges"].items():
        for ref in ranges:
            left, top, right, bottom = range_boundaries(ref)
            for row in range(top, bottom + 1):
                for col in range(left, right + 1):
                    targets.add((name, get_column_letter(col) + str(row)))
    return targets


def grade(answers, tasks, image, log):
    """Evaluate the original scenario rules with the pinned workbook engine."""
    details, probes = {}, {}
    with TemporaryDirectory(prefix='pids-ops-grade-', dir='/tmp') as tmp:
        stage = Path(tmp)
        (stage / 'in').mkdir()
        (stage / 'out').mkdir()
        (stage / 'out').chmod(0o777)
        for case, path in answers.items():
            task, assets = tasks[case]
            template = assets['input.xlsx']
            raw = path.read_bytes()
            targets = coordinates(task)
            try:
                # Keep the original XML, relationship and layout protections.
                # Formula semantics are evaluated by the pinned office engine.
                screen_workbook(raw)
                with BytesIO(raw) as submitted_bytes, BytesIO(template) as template_bytes:
                    candidate = load_workbook(submitted_bytes, keep_links=False)
                    original = load_workbook(template_bytes, keep_links=False)
                    try:
                        validate_template(original, candidate, targets)
                    finally:
                        candidate.close()
                        original.close()
            except ValueError as error:
                details[case] = {'score': 0, 'rule': 'template', 'detail': str(error)}
                details[case]['checkpoints'] = {'template': 'failed', 'scenarios': {}}
                continue
            scenarios = ['base', 'observations', 'parameters']
            if case == 'ops-H02':
                scenarios.append('exhausted')
            elif case == 'ops-H03':
                scenarios.append('guarantee_reference')
            for scenario in scenarios:
                source = load_workbook(BytesIO(template), keep_links=False)
                candidate = load_workbook(BytesIO(raw), keep_links=False)
                try:
                    change(source, case[-3:], scenario)
                    change(candidate, case[-3:], scenario)
                    want = expected(source, case[-3:])
                    if want.keys() != targets:
                        raise RuntimeError(f'{case} 验收范围与题面不匹配')
                    probes[case, scenario] = want
                    candidate.save(stage / 'in' / f'{case}-{scenario}.xlsx')
                finally:
                    source.close()
                    candidate.close()
            details[case] = {'score': 1, 'cases': len(scenarios), 'targets': len(targets)}
            details[case]['checkpoints'] = {'template': 'passed', 'scenarios': {}}

        run_recalc(stage, probes, image, log)
        for (case, scenario), want in probes.items():
            path = stage / 'out' / f'{case}-{scenario}.xlsx'
            if not path.is_file():
                raise RuntimeError(f'{case} {scenario} 合同复算未产出，请检查 {log}')
            workbook = load_workbook(path, data_only=True, keep_links=False)
            try:
                failures = []
                for (sheet, cell), value in want.items():
                    actual = workbook[sheet][cell].value
                    if type(actual) not in (int, float) or not math.isclose(actual, value, rel_tol=0, abs_tol=1e-6):
                        issue = dict(case=scenario, sheet=sheet, cell=cell, actual=actual, expected=value)
                        if details[case]['score']:
                            details[case].update(score=0, **issue)
                        failures.append(issue)
                details[case]['checkpoints']['scenarios'][scenario] = {
                    'checked': len(want), 'passed': len(want) - len(failures), 'failures': failures,
                }
            finally:
                workbook.close()
    return details

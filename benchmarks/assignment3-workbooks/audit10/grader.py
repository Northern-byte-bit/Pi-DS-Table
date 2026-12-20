"""Grade Audit10 root-cause formula repairs under hidden input changes."""

from __future__ import annotations

from io import BytesIO
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from openpyxl import load_workbook
from openpyxl.worksheet.formula import ArrayFormula, DataTableFormula

from xlsx_io import _screen as screen_workbook
from scoring.workbook import run_recalc


RULES = json.loads(
    (Path(__file__).with_name("rules.json")).read_text(encoding="utf-8")
)
MAX_ERRORS = 50


def split_ref(reference: str) -> tuple[str, str]:
    return reference.rsplit("!", 1)


def normalize_formula(value: Any) -> str:
    if isinstance(value, ArrayFormula):
        value = value.text
    if not isinstance(value, str) or not value.startswith("="):
        return ""
    return "".join(value.upper().replace("$", "").split())


def normalized_value(value: Any) -> Any:
    if isinstance(value, ArrayFormula):
        return ("array_formula", normalize_formula(value.text), value.ref)
    if isinstance(value, DataTableFormula):
        return ("data_table_formula", tuple(sorted(vars(value).items())))
    if isinstance(value, str) and value.startswith("="):
        return ("formula", normalize_formula(value))
    if isinstance(value, float):
        if math.isnan(value):
            return ("nan",)
        return ("float", format(value, ".15g"))
    return value


def color_signature(color: Any) -> tuple[Any, ...]:
    if color is None:
        return (None, None, None, None, None)
    return (color.type, color.rgb, color.indexed, color.theme, color.tint)


def side_signature(side: Any) -> tuple[Any, ...]:
    return (side.style, color_signature(side.color))


def style_signature(cell: Any) -> tuple[Any, ...]:
    return (
        (
            cell.font.name,
            cell.font.sz,
            cell.font.bold,
            cell.font.italic,
            cell.font.vertAlign,
            color_signature(cell.font.color),
        ),
        (
            cell.fill.fill_type,
            color_signature(cell.fill.fgColor),
            color_signature(cell.fill.bgColor),
        ),
        tuple(
            side_signature(getattr(cell.border, edge))
            for edge in ("left", "right", "top", "bottom")
        ),
        (
            cell.alignment.horizontal,
            cell.alignment.vertical,
            cell.alignment.textRotation,
            cell.alignment.wrapText,
            cell.alignment.shrinkToFit,
            cell.alignment.indent,
        ),
        cell.number_format,
        (cell.protection.locked, cell.protection.hidden),
    )


def layout(sheet: Any) -> tuple[Any, ...]:
    return (
        sheet.max_row,
        sheet.max_column,
        str(sheet.freeze_panes) if sheet.freeze_panes else None,
        tuple(sorted(str(item) for item in sheet.merged_cells.ranges)),
        sheet.sheet_view.showGridLines,
        tuple(
            sorted(
                (key, item.height, item.hidden, item.outlineLevel, item.collapsed)
                for key, item in sheet.row_dimensions.items()
            )
        ),
        tuple(
            sorted(
                (key, item.width, item.hidden, item.outlineLevel, item.collapsed)
                for key, item in sheet.column_dimensions.items()
            )
        ),
    )


def metadata(cell: Any) -> tuple[Any, ...]:
    hyperlink = cell.hyperlink
    comment = cell.comment
    return (
        None if hyperlink is None else (hyperlink.target, hyperlink.location),
        None if comment is None else (comment.text, comment.author),
    )


def validate(template: bytes, submission: bytes, rule: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    screen_workbook(submission)
    original = load_workbook(BytesIO(template), data_only=False, keep_links=False)
    candidate = load_workbook(BytesIO(submission), data_only=False, keep_links=False)
    targets = set(rule["targets"])
    try:
        if original.sheetnames != candidate.sheetnames:
            return ["工作表名称或顺序变化"]
        for sheet_name in original.sheetnames:
            before_sheet = original[sheet_name]
            after_sheet = candidate[sheet_name]
            if layout(before_sheet) != layout(after_sheet):
                errors.append(f"{sheet_name}: 工作表版式变化")
            positions = set(before_sheet._cells) | set(after_sheet._cells)
            for row, column in sorted(positions):
                before = before_sheet.cell(row, column)
                after = after_sheet.cell(row, column)
                reference = f"{sheet_name}!{before.coordinate}"
                if reference in targets:
                    if after.data_type != "f" or not normalize_formula(after.value):
                        errors.append(f"{reference}: 根因修复必须保留为公式")
                elif (
                    normalized_value(before.value) != normalized_value(after.value)
                    or before.data_type != after.data_type
                ):
                    errors.append(f"{reference}: 非目标值、公式或类型变化")
                if style_signature(before) != style_signature(after):
                    errors.append(f"{reference}: 格式变化")
                if metadata(before) != metadata(after):
                    errors.append(f"{reference}: 批注或链接变化")
                if len(errors) >= MAX_ERRORS:
                    return errors
    finally:
        original.close()
        candidate.close()
    return errors


def apply_values(workbook: Any, values: dict[str, Any]) -> None:
    for reference, value in values.items():
        sheet_name, coordinate = split_ref(reference)
        workbook[sheet_name][coordinate] = value


def comparable(actual: Any, expected: Any) -> bool:
    if isinstance(actual, (int, float)) and isinstance(expected, (int, float)):
        return math.isclose(float(actual), float(expected), rel_tol=1e-9, abs_tol=1e-6)
    return actual == expected


def grade(answers, tasks, image, log):
    """Validate preservation, then compare recalculated outputs with a formula oracle."""
    details: dict[str, Any] = {}
    comparisons: dict[tuple[str, str], list[str]] = {}
    probes: dict[tuple[str, str], dict] = {}

    with TemporaryDirectory(prefix="pids-audit10-grade-", dir="/tmp") as tmp:
        stage = Path(tmp)
        (stage / "in").mkdir()
        (stage / "out").mkdir()
        (stage / "out").chmod(0o777)

        for case, submission_path in answers.items():
            task, assets = tasks[case]
            template = assets["input.xlsx"]
            submission = submission_path.read_bytes()
            rule = RULES[case]
            try:
                errors = validate(template, submission, rule)
            except (KeyError, OSError, ValueError) as error:
                errors = [str(error)]
            if errors:
                details[case] = {
                    "score": 0,
                    "rule": "preservation",
                    "errors": errors,
                    "checkpoints": {"preservation": "failed", "scenarios": {}},
                }
                continue

            details[case] = {
                "score": 1,
                "targets": len(rule["targets"]),
                "checkpoints": {"preservation": "passed", "scenarios": {}},
            }
            references = list(dict.fromkeys(rule["targets"] + rule["outputs"]))
            scenarios = [("base", {})] + [
                (f"change-{number}", scenario)
                for number, scenario in enumerate(rule["scenarios"], start=1)
            ]
            for scenario_name, scenario in scenarios:
                actual = load_workbook(BytesIO(submission), data_only=False, keep_links=False)
                oracle = load_workbook(BytesIO(template), data_only=False, keep_links=False)
                try:
                    apply_values(oracle, rule["correct_formulas"])
                    apply_values(actual, scenario)
                    apply_values(oracle, scenario)
                    actual_key = f"{case}-actual"
                    oracle_key = f"{case}-oracle"
                    actual.save(stage / "in" / f"{actual_key}-{scenario_name}.xlsx")
                    oracle.save(stage / "in" / f"{oracle_key}-{scenario_name}.xlsx")
                    probes[actual_key, scenario_name] = {}
                    probes[oracle_key, scenario_name] = {}
                    comparisons[case, scenario_name] = references
                finally:
                    actual.close()
                    oracle.close()

        run_recalc(stage, probes, image, log)

        for (case, scenario_name), references in comparisons.items():
            actual_path = stage / "out" / f"{case}-actual-{scenario_name}.xlsx"
            oracle_path = stage / "out" / f"{case}-oracle-{scenario_name}.xlsx"
            if not actual_path.is_file() or not oracle_path.is_file():
                raise RuntimeError(f"{case} {scenario_name} 复算未产出，请查看 {log}")
            actual = load_workbook(actual_path, data_only=True, keep_links=False)
            oracle = load_workbook(oracle_path, data_only=True, keep_links=False)
            failures = []
            try:
                for reference in references:
                    sheet_name, coordinate = split_ref(reference)
                    value = actual[sheet_name][coordinate].value
                    expected = oracle[sheet_name][coordinate].value
                    if not comparable(value, expected):
                        failures.append(
                            {
                                "sheet": sheet_name,
                                "cell": coordinate,
                                "actual": value,
                                "expected": expected,
                            }
                        )
                if failures and details[case]["score"]:
                    details[case].update(
                        score=0,
                        rule="dynamic_recalculation",
                        scenario=scenario_name,
                        first_failure=failures[0],
                    )
                details[case]["checkpoints"]["scenarios"][scenario_name] = {
                    "checked": len(references),
                    "passed": len(references) - len(failures),
                    "failures": failures,
                }
            finally:
                actual.close()
                oracle.close()

    return details

"""Bounded read-only workbook observations inside the task container."""

from datetime import date, datetime, time
import json
import re
import sys

from openpyxl import load_workbook
from openpyxl.utils.cell import get_column_letter, range_boundaries


def value(cell, string_limit=96):
    v = cell.value
    if isinstance(v, (date, datetime, time)):
        return v.isoformat()
    if isinstance(v, str):
        return short_text(v, string_limit)
    if v is None or type(v) in (int, float, bool):
        return v
    if hasattr(v, 'text'):
        return str(v.text)[:string_limit]
    return str(v)[:string_limit]


def short_text(text, limit=96):
    return text if limit is None or len(text) <= limit else text[:limit - 3] + '...'


def small_cell_map(path, *, cached=False):
    cells = {}
    budget = 4096
    workbook = load_workbook(path, read_only=True, data_only=cached, keep_links=False)
    try:
        if len(workbook.worksheets) > 8:
            return None
        for sheet in workbook.worksheets:
            sheet.reset_dimensions()
            for row in sheet.iter_rows():
                budget -= max(1, len(row))
                if budget < 0:
                    return None
                for cell in row:
                    if cell.value is not None:
                        cells[sheet.title, cell.coordinate] = (cell.data_type, value(cell, None))
    finally:
        workbook.close()
    return cells


def review_preview(original, draft, recalculated):
    """Return calculated values only when all authored cell changes fit in the preview."""
    source = small_cell_map(original)
    output = small_cell_map(draft)
    if source is None or output is None:
        return None
    changed = [key for key in sorted(source.keys() | output.keys()) if source.get(key) != output.get(key)]
    if not changed or len(changed) > 24:
        return None
    cached = small_cell_map(recalculated, cached=True)
    if cached is None:
        return None
    values = []
    for sheet, address in changed:
        item = cached.get((sheet, address), (None, None))[1]
        values.append([sheet, address, short_text(item) if isinstance(item, str) else item])
    preview = json.dumps(values, ensure_ascii=False, allow_nan=False, separators=(',', ':'))
    return preview if len(preview.encode()) <= 3072 else None


def locate(book, sheet, tokens):
    found = []
    sheets = [book[sheet]] if sheet else book.worksheets
    terms = [token.casefold() for token in tokens if token.strip()]
    if not terms:
        return found
    scanned = 0
    for ws in sheets:
        for row in ws:
            scanned += len(row)
            if scanned > 100000:
                return found
            for cell in row:
                if cell.data_type != 's' or not isinstance(cell.value, str):
                    continue
                if any(term in cell.value.casefold() for term in terms):
                    found.append([ws.title, cell.coordinate, value(cell)])
                    if len(found) == 16:
                        return found
    return found


def observe(book, sheet, address):
    if not re.fullmatch(r'[A-Za-z]{1,3}[1-9][0-9]{0,6}(?::[A-Za-z]{1,3}[1-9][0-9]{0,6})?', address):
        raise ValueError('需要 A1 或 A1:D12 形式的区域')
    a, b, c, d = range_boundaries(address)
    if c > 16384 or d > 1048576 or a > c or b > d or (c-a+1)*(d-b+1) > 160:
        raise ValueError('读取区域必须在 Excel 边界内且不超过 160 格')
    ws = book[sheet] if sheet else book.worksheets[0]
    return {'sheet': ws.title, 'range': address, 'first_row': b, 'first_column': a,
            'rows': [[value(cell) for cell in row] for row in ws.iter_rows(min_row=b,max_row=d,min_col=a,max_col=c)]}


def cell_content(cell):
    if cell is None or cell.value is None:
        return None
    data = cell.value
    if cell.data_type == 'f' and not isinstance(data, str):
        data = vars(data)
    return cell.data_type, data


def validate_edit_scope(original, output, ranges):
    if original.sheetnames != output.sheetnames:
        raise ValueError('按公开可写区域修改时须保留原工作表及顺序')
    for source in original:
        edited = output[source.title]
        permitted = set()
        for reference in ranges.get(source.title, []):
            left, top, right, bottom = range_boundaries(reference)
            permitted.update((row, col) for row in range(top, bottom + 1) for col in range(left, right + 1))
        for row, col in sorted((source._cells.keys() | edited._cells.keys()) - permitted):
            if cell_content(source._cells.get((row, col))) != cell_content(edited._cells.get((row, col))):
                raise ValueError(f'交付文件修改了公开可写区域之外的单元格：{source.title}!{get_column_letter(col)}{row}')


def validate_delivery(book, spec):
    missing = sorted(set(spec['sheets']) - set(book.sheetnames))
    if missing:
        raise ValueError('交付文件缺少公开要求的工作表：' + '、'.join(missing))
    ranges = spec.get('write_ranges')
    if spec.get('preserve_source_sheets') or ranges:
        original = load_workbook('/input/input.xlsx', read_only=not ranges, keep_links=False)
        try:
            missing = sorted(set(original.sheetnames) - set(book.sheetnames))
            if missing:
                raise ValueError('交付文件缺少原始工作表：' + '、'.join(missing))
            if ranges:
                validate_edit_scope(original, book, ranges)
        finally:
            original.close()
    for kind in ('required_cells', 'required_ranges'):
        for name, references in spec[kind].items():
            for reference in references:
                left, top, right, bottom = range_boundaries(reference)
                rows = book[name].iter_rows(min_row=top, max_row=bottom, min_col=left, max_col=right)
                seen = 0
                for seen, row in enumerate(rows, 1):
                    for column, cell in enumerate(row, left):
                        if cell.value is None or (isinstance(cell.value, str) and not cell.value.strip()):
                            raise ValueError(f'交付文件公开必填单元格为空：{name}!{get_column_letter(column)}{top+seen-1}')
                if seen != bottom-top+1:
                    raise ValueError(f'交付文件公开必填区域不完整：{name}!{reference}')


def report_review_errors(book, spec):
    errors = []
    for kind in ('required_cells', 'required_ranges'):
        for name, references in spec[kind].items():
            if name not in book.sheetnames:
                continue
            for reference in references:
                left, top, right, bottom = range_boundaries(reference)
                rows = book[name].iter_rows(min_row=top, max_row=bottom, min_col=left, max_col=right)
                for row_number, row in enumerate(rows, top):
                    for column, cell in enumerate(row, left):
                        if cell.data_type == 'e':
                            errors.append(f'{name}!{get_column_letter(column)}{row_number} {cell.value}')
                            if len(errors) == 5:
                                print('公开必填单元格有公式错误：' + '、'.join(errors))
                                return
    if errors:
        print('公开必填单元格有公式错误：' + '、'.join(errors))


def main():
    mode, raw = sys.argv[1:]
    if mode == 'review_preview':
        preview = review_preview('/input/input.xlsx', '/work/output.xlsx', raw)
        if preview is not None:
            print('复算变更格（工作表、坐标、结果）：' + preview)
        return
    options = json.loads(raw)
    if mode == 'validate_delivery':
        with_book = load_workbook('/work/output.xlsx', read_only=not options.get('write_ranges'), keep_links=False)
        try:
            validate_delivery(with_book, options)
        finally:
            with_book.close()
        return
    which = options.get('book', 'input')
    if which == 'review':
        path = options.get('review_path', '')
        if not re.fullmatch(r'/work/recalc\.[A-Za-z0-9]+/output\.xlsx', path):
            raise ValueError('请先复算当前编辑稿')
    else:
        path = {'input':'/input/input.xlsx','output':'/work/output.xlsx'}[which]
    wb = load_workbook(path,read_only=True,data_only=options.get('cached', which == 'review'),keep_links=False)
    try:
        sheet = options.get('sheet')
        if mode == 'inspect_workbook':
            result = {'sheets':[[ws.title,ws.max_row,ws.max_column] for ws in wb],
                      'matches':locate(wb,sheet,options.get('keywords',[]))}
        elif mode == 'review_errors':
            report_review_errors(wb, options['public_spec'])
            return
        else:
            result = observe(wb,sheet,options['range'])
        print(json.dumps(result,ensure_ascii=False,allow_nan=False,separators=(',',':')))
    finally:
        wb.close()


if __name__ == '__main__':
    try:
        main()
    except (FileNotFoundError, KeyError, ValueError) as error:
        sys.exit(str(error))

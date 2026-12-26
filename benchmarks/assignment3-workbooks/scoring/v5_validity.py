"""Honor explicit percentage units and validate SBD08 funding and output layout."""

import re

from openpyxl import load_workbook

from .v5_schema import RETAINED
from protocol import require
from . import v5_semantic as semantic
from .v5_semantic import equivalent, normalize_for_recalc
from .v5_oracle import round_to


PERCENT_OUTPUTS = {3, 4, 5}
FORMAT_LITERAL = re.compile(r'"[^"]*"|[\\_*].|\[[^]]*\]')
ROAD_HEADER_ALIASES = {
    '该年现金底线': '现金底线',
    '该年覆盖底线': '覆盖底线',
    '该年结论': '当年结论',
}


def road_source_probe(original):
    book=load_workbook(original,data_only=True,read_only=True)
    try:
        cash=book['Cash Flow']
        closing=cash['G32'].value
        require(cash['G5'].value==2026 and semantic.is_amount(closing),'SBD08 缺少 FY2026 年末现金')
        # Apply a consistent FY2027 interest revision to all three input snapshots.
        # E33 and the cash-flow series must be recalculated from their source cells.
        dscr = book['DSCR']
        interest = dscr['E7'].value
        require(dscr['E5'].value == 2027 and semantic.is_amount(interest)
                and interest == dscr['E22'].value == book['P&L']['E30'].value,
                'SBD08 利息底稿不一致')
        revised = interest + .5
        return {'Cash Flow': {'G32': closing-2}, 'P&L': {'E30': revised},
                'DSCR': {'E7': revised, 'E22': revised}}
    finally:
        book.close()


def snapshot_source_probe(n, original):
    """Recheck source-value dependencies in the frozen GDP and monthly cash snapshots."""
    if n not in (5,10):
        return None
    book=load_workbook(original,data_only=True,read_only=True)
    try:
        if n==5:
            archive=book['routput']
            require(archive['ZG1'].value=='ROUTPUT22M8' and archive['A303'].value=='2022:Q2',
                    'SBD05 未找到 2022Q2 当时档案')
            # A hypothetical revision flips the second quarter's growth sign in that vintage.
            return 1,{'routput':{'ZG303':19750}},('版本复核',23,15,'return','release')
        cash=book['Cashflow (Monthly)']
        date=cash['AM4'].value
        receipt,reported_net=cash['AM60'].value,cash['AM74'].value
        require((date.year,date.month)==(2028,5) and all(semantic.is_amount(x) for x in (receipt,reported_net)),
                'SBD10 未找到 2028 年 5 月房款及融资后净现金快照')
        # The approved source is a value snapshot. Restate the receipt and its reconciled total together.
        return 2,{cash.title:{'AM60':receipt+2,'AM74':reported_net+2}},('分红月度审批',31,22,'hold','release')
    finally:
        book.close()


def road_headers(workbook):
    expected_headers={sheet:{(1,c):label for c,label in enumerate(labels,1)}
                      for sheet,labels in RETAINED[8].items()}
    expected_headers['方案审批'][5,1]='推荐'
    failures=[]
    for sheet,headers in expected_headers.items():
        if sheet not in workbook:
            continue
        rows=list(workbook[sheet].iter_rows(max_row=max(r for r,c in headers),
                                           max_col=max(c for r,c in headers),values_only=True))
        for (r,c),expected in headers.items():
            actual=rows[r-1][c-1] if r<=len(rows) else None
            label=''.join(actual.split()) if isinstance(actual,str) else ''
            if label not in (expected,ROAD_HEADER_ALIASES.get(expected)):
                failures.append({'rule':'output_header','sheet':sheet,'row':r,'column':c,
                                 'expected':expected,'actual':actual})
    return sum(map(len,expected_headers.values())),failures


def no_debt_funds(original, base):
    cash_data = load_workbook(original, data_only=True, read_only=True)
    try:
        rows = list(cash_data['Cash Flow'].values)
        cash_cols = {year:i for i,year in enumerate(rows[4]) if type(year) is int}
        expected = base['底稿核对']
        reconstructions = {}
        for (r,c), year in expected.items():
            if c!=1 or expected[r,7]!=0 or expected[r,3] is not None or year not in cash_cols:
                continue
            column = cash_cols[year]
            cash_lines = [rows[i-1][column] for i in (13,16,17,18)]
            accounting_lines = [rows[i-1][column] for i in (7,8,10)]
            if all(semantic.is_amount(v) for v in cash_lines+accounting_lines):
                reconstructions[year] = (sum(cash_lines),sum(accounting_lines))
        return reconstructions
    finally:
        cash_data.close()


def inspect(original, answer, n, base, scope):
    disposition = semantic.inspect(original, answer, n, base, scope)
    if n==8:
        disposition['layout']['no_debt_funds'] = no_debt_funds(original, base)
    return disposition


def alternate_funds(name, r, c, expected, alternatives):
    values = expected[name]
    if name=='底稿核对' and c in (3,4):
        year = values[r,1]
        return alternatives[year][c-3] if year in alternatives else None
    if name=='逐年放行' and c==7:
        year = values[r,3]
        if year in alternatives:
            return alternatives[year][0]-values[r,4]
    return None


def matches_rate(name, r, c, actual, expected):
    if semantic.value_matches(6,name,r,c,actual,expected):
        return True
    # The brief does not prescribe extra precision for the two displayed margins.
    return c in (4,5) and round_to(actual,1)==round_to(expected,1)


def check(workbook, expected, n, layout):
    report = semantic.check(workbook, expected, n, layout)
    failures = report['failures']
    if n==8:
        alternatives = layout.get('no_debt_funds',{})
        accepted = []
        for error in failures:
            if error['rule']!='result' or error['expected'] is not None:
                continue
            name, r, c = error['sheet'],error['row'],error['column']
            other = alternate_funds(name,r,c,expected,alternatives)
            if other is not None and equivalent(n,name,(r,c),error['actual'],other):
                accepted.append(error)
        report['failures'] = [error for error in failures if error not in accepted]
        headers_checked,header_failures=road_headers(workbook)
        report['checked']+=headers_checked
        report['failures'].extend(header_failures)
        report['validity_equivalences'] = {'supported_no_debt_funds':len(accepted)}
    if n==6 and '分部发稿复核' in workbook:
        name = '分部发稿复核'
        offsets = layout.get(name,{})
        row_offset = offsets.get('row_offset',0)
        col_offset = offsets.get('column_offset',0)
        rates = {}
        cells = expected[name]
        rows = workbook[name].iter_rows(min_row=2+row_offset,max_row=max(r for r,c in cells)+row_offset,
                                       min_col=3+col_offset,max_col=5+col_offset)
        for r, row in enumerate(rows,2):
            for c, cell in zip(sorted(PERCENT_OUTPUTS),row):
                want, got = cells[r,c], cell.value
                if semantic.is_amount(want) and semantic.is_amount(got):
                    fmt = FORMAT_LITERAL.sub('',cell.number_format or '')
                    is_percent = all(section.count('%')==1 for section in fmt.split(';')[:3])
                    actual = got*100 if is_percent else got
                    rates[r,c] = (matches_rate(name,r,c,actual,want),want,got,actual,is_percent)
        preserved = [error for error in failures if error['rule']!='result' or error['sheet']!=name or
                     (error['row'],error['column']) not in rates]
        preserved.extend({'rule':'result','sheet':name,'row':r,'column':c,'expected':want,'actual':got,
                          'actual_percent_units':actual} for (r,c),(ok,want,got,actual,_) in rates.items() if not ok)
        report['failures'] = preserved
        report['validity_equivalences'] = {'formatted_percent_outputs_correct':sum(ok and fmt for ok,_,_,_,fmt in rates.values()),
                                           'display_precision_accepted':sum(ok and not semantic.value_matches(n,name,r,c,actual,want)
                                                 for (r,c),(ok,want,_,actual,_) in rates.items())}
    return report

"""V5.1 representation-aware grading. Calculation rules stay in the frozen V5 oracle."""

from collections import Counter
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
import re
from zipfile import ZipFile
from xml.etree.ElementTree import fromstring

from openpyxl import load_workbook
from openpyxl.formula import Tokenizer
from openpyxl.utils import coordinate_to_tuple

from .v5_schema import LABELS


ACTION={'release':'release','approve':'release','approved':'release','return':'return','hold':'hold','none':'none',
        '放行':'release','通过':'release','退回':'return','暂缓':'hold','待补':'hold','无申请':'none'}
MODERN={'AGGREGATE':'_xlfn.AGGREGATE','MINIFS':'_xlfn.MINIFS','MAXIFS':'_xlfn.MAXIFS',
        'XLOOKUP':'_xlfn.XLOOKUP','XMATCH':'_xlfn.XMATCH','LET':'_xlfn.LET',
        'FILTER':'_xlfn._xlws.FILTER','SORT':'_xlfn._xlws.SORT','SORTBY':'_xlfn.SORTBY',
        'UNIQUE':'_xlfn.UNIQUE','SEQUENCE':'_xlfn.SEQUENCE'}
APPENDABLE={4,5,6,7,9}
IDS={
    '整改复核':('执照号',), '版本复核':('观察季',),
    '分部发稿复核':('披露期间','范围'), '披露对勾':('披露期间',),
    '付款复核':('合同号',), '月度交接':('月份',),
}
ALIASES={
    '执照号':{'执照','license','license number','license #'}, '观察季':{'季度','观察季度'},
    '披露期间':{'期间','时期'}, '范围':{'分部','分部或合并范围'}, '合同号':{'合同编号','contract','contract id'},
    '月份':{'月','month'}, '自然日':{'日期','自然日日期'},
    '本期外部收入合并差':{'本期外部收入差','本期合并差','本期外部收入对勾'},
}


def key(value):
    return re.sub(r'[\s：:（）()%\-_/]+','',str(value or '').lower()).replace('usd','').replace('yyyymmdd','')


def heading(actual,expected):
    return key(actual) in {key(expected),*(key(x) for x in ALIASES.get(expected,()))}


def source_name_signature(book):
    def subset(items):
        return {name:(value.attr_text,bool(value.function),bool(value.vbProcedure),bool(value.xlm))
                for name,value in items.items() if name not in ('_xlnm.Print_Area','_xlnm.Print_Titles','_xlnm._FilterDatabase')}
    return subset(book.defined_names),{s.title:subset(s.defined_names) for s in book if subset(s.defined_names)}


def formula_signature(value):
    try:
        calls=Tokenizer(value).items
    except Exception:
        return None
    tokens=[]
    for i,item in enumerate(calls):
        if item.type=='FUNC' and item.subtype=='OPEN' and item.value.upper() in ('TRUE(','FALSE('):
            if i+1<len(calls) and calls[i+1].type=='FUNC' and calls[i+1].subtype=='CLOSE':
                tokens.append((item.value[:-1].upper(),'OPERAND','LOGICAL'))
                continue
        if item.type=='FUNC' and item.subtype=='CLOSE' and i and calls[i-1].type=='FUNC' and calls[i-1].value.upper() in ('TRUE(','FALSE('):
            continue
        v=item.value.upper() if item.type=='FUNC' or item.subtype=='LOGICAL' else item.value
        tokens.append((v,item.type,item.subtype))
    return tuple(tokens)


def same_formula(before,after):
    if not (isinstance(before,str) and before.startswith('=') and isinstance(after,str) and after.startswith('=')):
        return False
    a,b=formula_signature(before),formula_signature(after)
    return a is not None and a==b


def chart_series(zipfile,part):
    chart=fromstring(zipfile.read(part))
    def tag(element):return element.tag.rsplit('}',1)[-1]
    series=[]
    for trace in chart.iter():
        if tag(trace)!='ser':continue
        fields={}
        for node in trace:
            if tag(node) in ('cat','val','xVal','yVal','bubbleSize'):
                refs=tuple(item.text for item in node.iter() if tag(item)=='f')
                if refs:fields[tag(node)]=refs
        series.append(fields)
    categories={r['cat'] for r in series if 'cat' in r}
    if len(categories)==1:
        for s in series:
            if 'val' in s:s.setdefault('cat',next(iter(categories)))
    return series


def nonempty_right(book):
    return {s.title:max((c for (r,c),item in s._cells.items() if item.value not in (None,'')),default=0) for s in book}


def layout_for(workbook,n,expected):
    result={}
    for name,cells in expected.items():
        if name not in workbook or name not in LABELS.get(n,{}) or n<=3:
            continue
        sheet=workbook[name]
        labels=LABELS[n][name]
        width=len(labels)
        # The prompt has one known header row. An empty row before a complete header is harmless.
        for r in (1,2):
            if r==2 and any(v.value not in (None,'') for v in sheet[1]):continue
            for k in (0,len(IDS.get(name,()))):
                if k and not all(heading(sheet.cell(r,i).value,l) for i,l in enumerate(IDS[name],1)):
                    continue
                matched=sum(heading(sheet.cell(r,c+k).value,label) for c,label in enumerate(labels,1))
                if matched<max(2,width-2):continue
                if r!=1 or k:
                    result[name]={'row_offset':r-1,'column_offset':k,'identified_by_headers':matched}
                break
            else:continue
            break
    return result


def inspect(original,answer,n,base,scope):
    a,b=[load_workbook(x,keep_links=False) for x in (original,answer)]
    layout=layout_for(b,n,base)
    limit=nonempty_right(a)
    named_equivalence=source_name_signature(a)==source_name_signature(b)
    keep=[]; accepted=Counter()
    with ZipFile(original) as src,ZipFile(answer) as output:
        for error in scope:
            rule=error['rule']
            if rule=='original_cell':
                if same_formula(error['expected'],error['actual']):
                    accepted['equivalent_formula_syntax']+=1
                    continue
                if n in APPENDABLE and error['expected'] in (None,'') and coordinate_to_tuple(error['cell'])[1]>limit[error['sheet']]:
                    accepted['helper_cells_outside_source_block']+=1
                    continue
            if rule=='original_defined_names' and named_equivalence:
                accepted['defined_name_metadata']+=1
                continue
            if rule=='original_chart_references' and chart_series(src,error['part'])==chart_series(output,error['part']):
                accepted['same_chart_series']+=1
                continue
            keep.append(error)
    a.close();b.close()
    return {'scope_errors':keep,'accepted':dict(accepted),'layout':layout}


def normalize_for_recalc(candidate,n,original):
    # Modern function namespaces are XLSX serialization, not business logic.
    # The source sheets keep exactly the formula bytes saved in the sealed answer.
    raw=load_workbook(original,read_only=True)
    original_tabs=set(raw.sheetnames)
    raw.close()
    count=0
    for s in candidate:
        if s.title in original_tabs and n>3:continue
        for cell in s._cells.values():
            if cell.data_type!='f' or not isinstance(cell.value,str):continue
            try:
                tokens=Tokenizer(cell.value).items
            except Exception:
                continue
            updated=False
            for t in tokens:
                if t.type!='FUNC' or t.subtype!='OPEN':continue
                tag=t.value[:-1].upper().removeprefix('_XLFN.').removeprefix('_XLWS.')
                if tag in MODERN and t.value!=MODERN[tag]+'(':
                    updated=True
                    t.value=MODERN[tag]+'('
            if updated:
                cell.value='='+''.join(token.value for token in tokens)
                count+=1
    return count


def is_amount(x):
    return type(x) in (int,float)


def value_matches(n,sheet,r,c,actual,want):
    if equivalent(n,sheet,(r,c),actual,want):return True
    if isinstance(want,str) and want in ACTION.values() and isinstance(actual,str):
        return ACTION.get(actual.strip().casefold())==want
    if n==5 and sheet=='版本复核':
        if want is None and c in (2,3,4,9,10,11) and actual=='#N/A':return True
        if isinstance(want,str) and c in (1,8):
            m=re.fullmatch(r'ROUTPUT(\d{2})M(\d{1,2})',want)
            if m and (is_amount(actual) or isinstance(actual,str) and actual.isdigit()):
                value=int(actual) if isinstance(actual,str) else actual
                return value==200000+int(m[1])*100+int(m[2])
    if n==6 and sheet=='分部发稿复核' and c in (3,6) and is_amount(actual) and is_amount(want):
        return abs(float(Decimal(str(actual)).quantize(Decimal('.1'),rounding=ROUND_HALF_UP))-want)<1e-8
    if n==8 and type(want) is int and want in range(2026,2040) and isinstance(actual,str):
        if (sheet=='底稿核对' and c==1) or (sheet=='逐年放行' and c==3):return actual.strip().upper()==f'FY{want}'
    date_fields={'整改复核':(2,4,7),'付款复核':(3,), '每日审批':(1,), '分红月度审批':(1,), '季度交接':(1,)}
    if isinstance(actual,str) and type(want) is int and c in date_fields.get(sheet,()) and re.fullmatch(r'\d{4}-\d{2}-\d{2}',actual.strip()):
        return int(actual.replace('-',''))==want
    return False


def identity_error(workbook,tab,row,row_shift,count):
    if not count:return None
    def read(name,r,c):return workbook[name].cell(r,c).value if name in workbook else None
    expected={
        '整改复核':lambda:[read('整改批次',row,1)],
        '版本复核':lambda:[read('工单',row,1)],
        '分部发稿复核':lambda:[read('候发台账',row,i) for i in (1,2)],
        '披露对勾':lambda:list(dict.fromkeys(x[0] for x in workbook['分部原报'].iter_rows(min_row=2,max_col=1,values_only=True) if x[0]))[row-2:row-1],
        '付款复核':lambda:[read('待审合同',row,1)],
        '月度交接':lambda:[row-1],
    }.get(tab,lambda:[])()
    actual=[read(tab,row+row_shift,i) for i in range(1,count+1)]
    if len(expected)!=count:return {'rule':'identifier_source_unavailable','sheet':tab,'row':row}
    if not all(str(x).strip()==str(y).strip() for x,y in zip(expected,actual)):
        return {'rule':'wrong_row_identifier','sheet':tab,'row':row,'expected':expected,'actual':actual}
    return None


def decision_value(n,name,r,c,want):
    return isinstance(want,str) and (want in ACTION.values() or n==8 and name=='方案审批' and r==5 and c==2)


def check(workbook,expected,n,layout):
    failures=[]; cells=0; decisions=0; decision_errors=0
    for name,values in expected.items():
        cells+=len(values)
        if name not in workbook:
            failures.append({'rule':'missing_sheet','sheet':name})
            continue
        row_shift=layout.get(name,{}).get('row_offset',0)
        col_shift=layout.get(name,{}).get('column_offset',0)
        rows=list(workbook[name].iter_rows(max_row=max(r for r,c in values)+row_shift,
                                         max_col=max(c for r,c in values)+col_shift,values_only=True))
        if col_shift:
            for r in sorted({r for r,c in values}):
                issue=identity_error(workbook,name,r,row_shift,col_shift)
                if issue:failures.append(issue)
        for (r,c),want in values.items():
            ar,ac=r+row_shift,c+col_shift
            got=rows[ar-1][ac-1] if ar<=len(rows) and ac<=len(rows[ar-1]) else None
            ok=value_matches(n,name,r,c,got,want)
            if decision_value(n,name,r,c,want):
                decisions+=1
                decision_errors+=not ok
            if not ok:failures.append({'rule':'result','sheet':name,'row':r,'column':c,'expected':want,'actual':got})
    return {'checked':cells,'failures':failures,'decisions':decisions,'decision_errors':decision_errors}


def decimal_tolerance(n,name,r,c,want):
    if name in ('工单','审批输入'):
        return 1e-8
    if n==1 and c==9 or n==3 and c==6:
        return .00501
    if n==6 and name=='分部发稿复核' and c in (4,5):
        return .00501
    if n==7 and name=='付款复核' and c in (4,5,6) or n==7 and name=='批次汇总' and c==4:
        return .00501
    if n==9 and name=='月度交接' and c==5 or n in (8,10):
        return .00501
    return .00005


def equivalent(n,name,coord,got,want):
    r,c=coord
    if want is None:
        return got is None or got==''
    if type(want) in (int,float):
        date_columns={'整改复核':{2,4,7},'付款复核':{3},'每日审批':{1},'季度交接':{1},'分红月度审批':{1}}
        if isinstance(got,(date,datetime)) and c in date_columns.get(name,set()):
            got=int(got.strftime('%Y%m%d'))
        return type(got) in (float,int) and abs(got-want)<=decimal_tolerance(n,name,r,c,want)
    return got==want

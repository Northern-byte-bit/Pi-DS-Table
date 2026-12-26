"""Recalculation on temporary copies and original-workbook checks."""

from datetime import date, datetime
import hashlib
import math
import re
import subprocess
from xml.etree.ElementTree import fromstring
from zipfile import ZipFile

from openpyxl import load_workbook


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def equal(value, expected, tolerance):
    if type(expected) in (float,int):
        return type(value) in (float,int) and math.isclose(value,expected,rel_tol=1e-11,abs_tol=tolerance)
    if isinstance(expected,str) and isinstance(value,(date,datetime)):
        value = value.isoformat()[:10]
    return (value is None or value == '') if expected is None else value == expected


def protected(original, candidate, number, editable=None, *, editable_sheet='复核', chart_style_optional=False):
    a,b = (load_workbook(x,read_only=False,keep_links=False) for x in (original,candidate))
    errors = []
    try:
        source_sheets = a.sheetnames
        if [x for x in b.sheetnames if x in source_sheets] != source_sheets:
            errors.append({'rule':'original_sheet_order'})
        if number<=3 and b.sheetnames!=source_sheets:
            errors.append({'rule':'localized_edit_only'})
        edit_cols = (5,6) if number<3 else (3,4)
        permitted = editable if editable is not None else (
            {(row,col) for row in range(2,5) for col in edit_cols} if number<=3 else set())
        for name in source_sheets:
            if name not in b:
                continue
            left,right = a[name],b[name]
            if (left.sheet_state!=right.sheet_state or set(map(str,left.merged_cells.ranges))!=set(map(str,right.merged_cells.ranges))
                    or set(left.tables)!=set(right.tables)):
                errors.append({'rule':'original_sheet_structure','sheet':name})
            cells = left._cells.keys() | right._cells.keys()
            for address in sorted(cells):
                if name==editable_sheet and address in permitted:
                    continue
                before,after = left.cell(*address),right.cell(*address)
                v,w = before.value,after.value
                if before.data_type=='f' and hasattr(v,'text'):
                    v = (v.text,str(v.ref))
                if after.data_type=='f' and hasattr(w,'text'):
                    w = (w.text,str(w.ref))
                if not equal(w,v,.0000001):
                    errors.append({'rule':'original_cell','sheet':name,'cell':before.coordinate,'expected':v,'actual':w})
        if {key:str(value) for key,value in a.defined_names.items()} != {key:str(value) for key,value in b.defined_names.items()}:
            errors.append({'rule':'original_defined_names'})
        native = ('xl/charts/','xl/drawings/','xl/pivotTables/','xl/pivotCache/','xl/externalLinks/')
        with ZipFile(original) as x,ZipFile(candidate) as y:
            missing = {part for part in x.namelist() if part.startswith(native)}-set(y.namelist())
            if chart_style_optional:
                decoration=r'xl/charts/(?:style\d+\.xml|colors\d+\.xml|_rels/chart\d+\.xml\.rels)'
                missing={name for name in missing if not re.fullmatch(decoration,name)}
                charts=[part for part in x.namelist() if re.fullmatch(r'xl/charts/chart\d+\.xml',part)]
                for part in charts:
                    if part not in y.namelist():
                        continue
                    def references(file):
                        return [cell.text for cell in fromstring(file.read(part)).iter() if cell.tag.endswith('}f')]
                    if references(x)!=references(y):
                        errors.append({'rule':'original_chart_references','part':part})
            if missing:
                errors.append({'rule':'original_native_parts','missing':sorted(missing)})
    finally:
        a.close()
        b.close()
    return errors


def change(book, edits):
    for sheet,cells in edits.items():
        for address,value in cells.items():
            book[sheet][address] = value


def run_recalc(folder, probes, image, log):
    if not probes:
        return
    docker = ['docker','run','--rm','--label','llm2026.project=llm2026',
              '--label','llm2026.experiment=handover-final-replay','--network','none','--read-only','--cap-drop','ALL',
              '--security-opt','no-new-privileges','--pids-limit','128','--memory','1g','--cpus','1',
              '--env','HOME=/tmp','--tmpfs','/tmp:rw,mode=1777,size=256m',
              '--mount',f'type=bind,src={folder / "in"},dst=/job/in,readonly',
              '--mount',f'type=bind,src={folder / "out"},dst=/job/out',
              '--entrypoint','soffice',image,
              '-env:UserInstallation=file:///tmp/lo-profile','--headless','--norestore','--convert-to','xlsx',
              '--outdir','/job/out',*[f'/job/in/{case}-{scenario}.xlsx' for case,scenario in sorted(probes)]]
    with log.open('wb') as output:
        try:
            subprocess.run(docker,stdout=output,stderr=subprocess.STDOUT,timeout=360,check=True)
        except (subprocess.TimeoutExpired, subprocess.CalledProcessError) as error:
            raise RuntimeError(f'LibreOffice 复算未完成，请查看 {log}') from error

"""Grade V5-R1 decisions from independent source calculations and three scenes."""

from pathlib import Path
from tempfile import TemporaryDirectory

from openpyxl import load_workbook
from openpyxl.utils import coordinate_to_tuple, get_column_letter
from openpyxl.workbook.properties import CalcProperties

from protocol import read, require
from . import v5_validity as rules
from .v5_oracle import Evidence, ORACLES, cpi, project
from .v5_schema import RETAINED, fixture, road_controls
from .v5_semantic import decision_value
from .workbook import change, protected, run_recalc, sha


LOCAL_EDITS={1:'开票底稿',2:'复核',3:'承诺清单'}


def fixture_sheets(n,assets):
    if n==5:
        return {'工单':{f'{get_column_letter(c)}{r}':v for r,row in enumerate(fixture(n,assets),2)
                       for c,v in enumerate(row,1)}}
    if n==8:
        return {'审批输入':{k:v for k,v in road_controls().items()
                            if k[0]!='A' or int(k[1:])>=9}}
    if n==10:
        return {'审批输入':{f'B{r}':v for r,v in enumerate(fixture(n,assets),2)}}
    return {}


def results(n,original,assets,edit):
    declared=fixture_sheets(n,assets)
    controls={sheet:{**values,**edit.get(sheet,{})} for sheet,values in declared.items()}
    raw=load_workbook(original,data_only=True,keep_links=False)
    try:
        change(raw,{k:v for k,v in edit.items() if k not in controls})
        if n==5:
            data=[[controls['工单'][f'{c}{r}'] for c in 'ABC'] for r in range(2,32)]
        elif n==10:
            data=tuple(controls['审批输入'][f'B{r}'] for r in range(2,7))
        else:
            data=None
        if n==8:
            outcome=project(raw,controls)
        elif n==2:
            outcome=cpi(raw)
        else:
            outcome=ORACLES[n](Evidence(raw),data)
    finally:
        raw.close()
    return {**outcome,**{s:{coordinate_to_tuple(a):v for a,v in cells.items()} for s,cells in controls.items()}}


def probes(n):
    first=read(Path(__file__).with_name('v5_scenarios.json')).get(f'SBD{n:02d}',{})
    if n==2:
        # Vary both the lookup key and the observations at the original keys.
        return [{'复核': {'E3': -.5, 'D5': '2024-10'}},
                {'复核': {'Q7': -.1, 'P7': 2.7, 'O9': 1.0, 'Q3': 3.3,
                        'L5': .4, 'P11': .6, 'Q6': 4.0}}]
    if n==8:
        return [{'审批输入':{'B2':.1}},{'审批输入':{'B2':22}}]
    other={1:{'开票底稿':{'E19':4.32}},3:{'承诺清单':{'E4':None}},
           4:{'审阅参数':{'B4':20240320}},5:{'工单':{'B15':202008},'routput':{'WV280':16827}},
           6:{'候发台账':{'C3':24.3}},7:{'审批参数':{'B2':20231231}},
           9:{'操作公告':{'D2':20240103}},10:{'审批输入':{'B2':50}}}
    require(bool(first),'任务缺少首项扰动')
    return [first,other[n]]


def prepare_recalc(workbook):
    workbook.calculation=workbook.calculation or CalcProperties()
    workbook.calculation.calcMode='auto'
    workbook.calculation.fullCalcOnLoad=True
    workbook.calculation.forceFullCalc=True


def checkpoint_counts(expected,n,report,layout):
    missing={f['sheet'] for f in report['failures'] if f['rule']=='missing_sheet'}
    wrong={(f['sheet'],f['row'],f['column']) for f in report['failures'] if f['rule']=='result'}
    counts={name:{'checked':0,'passed':0} for name in ('values','actions')}
    for name, values in expected.items():
        for (row,column),want in values.items():
            group=counts['actions' if decision_value(n,name,row,column,want) else 'values']
            group['checked']+=1
            group['passed']+=name not in missing and (name,row,column) not in wrong
    ident=sum(len({r for r,c in cells}) for name,cells in expected.items()
              if name not in missing and layout.get(name,{}).get('column_offset'))
    bad_ident=sum(f['rule'] in {'wrong_row_identifier','identifier_source_unavailable'}
                  for f in report['failures'])
    headers=max(0,report['checked']-sum(len(cells) for cells in expected.values()))
    bad_headers=sum(f['rule']=='output_header' for f in report['failures'])
    if n==8 and missing and headers:
        bad_headers+=sum(len(labels) for name,labels in RETAINED[8].items() if name in missing)
        bad_headers+=int('方案审批' in missing)
    counts['identifiers']={'checked':ident,'passed':ident-bad_ident}
    counts['headers']={'checked':headers,'passed':headers-bad_headers}
    return counts


def grade(answers,tasks,image,log):
    report={}; expected={}; arrangements={}
    road_sources={}
    with TemporaryDirectory(prefix='pids-v5-grade-',dir='/tmp') as tmp:
        folder=Path(tmp)
        inbox=folder/'in'
        source_folder=folder/'source'
        inbox.mkdir()
        (folder/'out').mkdir(mode=0o777)
        (folder/'out').chmod(0o777)
        originals=folder/'originals'
        originals.mkdir()
        for case, answer in answers.items():
            n=int(case[-2:])
            _, assets=tasks[case]
            original=originals/f'{case}.xlsx'
            original.write_bytes(assets['input.xlsx'])
            tab=LOCAL_EDITS.get(n,'复核')
            base=results(n,original,assets,{})
            scope=protected(original,answer,n,editable=set(base.get(tab,{})) if n in LOCAL_EDITS else set(),
                            editable_sheet=tab,chart_style_optional=n==10)
            report[case]={'artifact_sha256':sha(answer),'scope_errors':scope,'worlds':{}}
            disposition=rules.inspect(original,answer,n,base,scope)
            arrangements[case]=disposition['layout']
            scope[:]=disposition['scope_errors']
            report[case]['semantic']={'layout':disposition['layout'],'equivalent_source_diffs':disposition['accepted'],
                                      'normalized_formula_functions':0}
            with_answer=load_workbook(answer,read_only=True,keep_links=False)
            available=set(with_answer.sheetnames)
            missing=set(fixture_sheets(n,assets))-available
            with_answer.close()
            if missing:
                scope.append({'rule':'required_input_sheets','missing':sorted(missing)})
                continue
            variants=[{},*probes(n)]
            road_probe=n==8
            snapshot=rules.snapshot_source_probe(n,original)
            if road_probe:
                variants[2]=rules.road_source_probe(original)
            if snapshot is not None:
                snapshot_world,snapshot_edit,_=snapshot
                variants[snapshot_world]=snapshot_edit
            report[case]['scenario_operations']={
                world:{'input_cells':sum(len(cells) for cells in edit.values()),'input_sheets':sorted(edit)}
                for world,edit in enumerate(variants)
            }
            for world,edit in enumerate(variants):
                missing=set(edit)-available
                if missing:
                    report[case]['worlds'][world]={'checked':0,'decision_errors':0,
                        'failures':[{'rule':'missing_scenario_input_sheets','missing':sorted(missing)}]}
                    continue
                if world==2 and road_probe:
                    source_inbox=source_folder/'in'
                    source_inbox.mkdir(parents=True,exist_ok=True)
                    source=load_workbook(original,keep_links=False)
                    try:
                        change(source,edit)
                        prepare_recalc(source)
                        source.save(source_inbox/f'{case}-{world}.xlsx')
                    finally:
                        source.close()
                    road_sources[case,world]=assets
                    report[case]['source_probe']={'world':world,'edit':edit,
                                                 'original_recommendation':base['方案审批'][5,2]}
                else:
                    expected[case,world]=base if world==0 else results(n,original,assets,edit)
                    if snapshot is not None and world==snapshot_world:
                        _,_,(sheet,r,c,before,after)=snapshot
                        require((base[sheet][r,c],expected[case,world][sheet][r,c])==(before,after),
                                f'{case} 源值扰动未产生预期动作变化')
                        report[case]['source_probe']={'world':world,'edit':edit,'sheet':sheet,'row':r,'column':c,
                                                     'original_decision':before,'recalculated_decision':after}
                candidate=load_workbook(answer,keep_links=False)
                change(candidate,edit)
                prepare_recalc(candidate)
                count=rules.normalize_for_recalc(candidate,n,original)
                if world==0:
                    report[case]['semantic']['normalized_formula_functions']=count
                candidate.save(inbox/f'{case}-{world}.xlsx')
                candidate.close()
        if road_sources:
            source_outbox=source_folder/'out'
            source_outbox.mkdir(mode=0o777)
            source_outbox.chmod(0o777)
            run_recalc(source_folder,road_sources,image,log.with_stem(f'{log.stem}-source'))
            for (case,world),assets in road_sources.items():
                recalculated_source=source_outbox/f'{case}-{world}.xlsx'
                require(recalculated_source.is_file(),'SBD08 源簿复算未产出')
                want=results(8,recalculated_source,assets,{})
                probe=report[case]['source_probe']
                probe['recalculated_recommendation']=want['方案审批'][5,2]
                require(probe['recalculated_recommendation']!=probe['original_recommendation'],
                        'SBD08 源簿扰动未改变推荐动作')
                expected[case,world]=want
        run_recalc(folder,expected,image,log)
        for (case,world),want in expected.items():
            path=folder/'out'/f'{case}-{world}.xlsx'
            if not path.is_file():
                report[case]['worlds'][world]={'recalculation_failure':True}
                continue
            workbook=load_workbook(path,data_only=True,read_only=True)
            n=int(case[-2:])
            layout=arrangements[case]
            if (case,world) in road_sources:
                source_path=source_folder/'out'/f'{case}-{world}.xlsx'
                layout={**layout,'no_debt_funds':rules.no_debt_funds(source_path,want)}
            outcome=rules.check(workbook,want,n,layout)
            outcome['checkpoints']=checkpoint_counts(want,n,outcome,layout)
            report[case]['worlds'][world]=outcome
            workbook.close()
    for case,item in report.items():
        require(sha(answers[case])==item['artifact_sha256'],'封存答卷改变 '+case)
        item['passed']=(not item['scope_errors'] and len(item['worlds'])==3
                        and all(not w.get('failures') and not w.get('recalculation_failure') for w in item['worlds'].values()))
    return report

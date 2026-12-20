"""Independent result calculation and source-coverage accounting for edition five."""

from bisect import bisect_right
from collections import Counter, defaultdict
from datetime import date, timedelta
import re

from decimal import Decimal, ROUND_HALF_UP


def datekey(text):
    return int(text[:10].replace('-', '')) if text else None


def round_to(value, places=2):
    return float(Decimal(str(value)).quantize(Decimal(10)**-places,rounding=ROUND_HALF_UP))


def iso(value):
    x=str(int(value))
    return date.fromisoformat(f'{x[:4]}-{x[4:6]}-{x[6:8]}')


class Evidence:
    def __init__(self, workbook):
        self.book=workbook
        self.used=defaultdict(set)

    def get(self, name, row, col):
        value=self.book[name].cell(row,col).value
        if value not in (None,''):
            self.used[name].add((row,col))
        return value

    def rows(self, name, columns):
        return [tuple(self.get(name,r,c) for c in columns) for r in range(2,self.book[name].max_row+1)
                if self.book[name].cell(r,columns[0]).value not in (None,'')]

    def summary(self):
        return {sheet:{'nonempty_used':len(coords),'rows':len({r for r,c in coords}),
                       'numeric_or_date':sum(isinstance(self.book[sheet].cell(r,c).value,(int,float,date)) for r,c in coords)}
                for sheet,coords in self.used.items()}


def range_values(values, first_row=2, first_col=1):
    return {(r,c):v for r,row in enumerate(values,first_row) for c,v in enumerate(row,first_col)}


def action(ok):
    return 'release' if ok else 'return'


def retail(e, fixture):
    batches=defaultdict(list)
    for invoice,qty,price in e.rows('开票底稿',(1,4,5)):
        batches[invoice].append((qty,price))
    output=[]
    for (invoice,) in e.rows('开票底稿',(7,)):
        lines=batches[invoice]
        count=sum(qty<=0 or price<=0 for qty,price in lines)
        output.append([len(lines),round_to(sum(qty*price for qty,price in lines)),count,
                       'hold' if invoice.upper().startswith('C') else action(count==0)])
    return {'开票底稿':range_values(output,2,8)}


def commitments(e, fixture):
    output=[]
    for _,revision,value in e.rows('承诺清单',(1,2,5)):
        if value is None:
            output.append([None,'unknown','hold'])
        elif value<0:
            output.append([0,'credit','return'])
        elif value==0:
            output.append([0,'no_change','hold'])
        else:
            output.append([value,'initial' if revision==0 else 'increase','release'])
    return {'承诺清单':range_values(output,2,6)}


def food(e, fixture):
    first,last,as_of,required=(e.get('审阅参数',r,2) for r in range(2,6))
    checks,terms=defaultdict(list),defaultdict(list)
    for key,lic,when,result in e.rows('检查事件',(1,2,3,5)):
        if when<=as_of:
            checks[lic].append((when,key,result))
    for key,lic,kind,start,end,issued in e.rows('发证记录',(1,2,3,4,5,6)):
        if kind==required and issued and start and end and issued<=as_of and start<=as_of<=end:
            terms[lic].append((start,issued,key,end))
    output=[]
    for (lic,) in e.rows('整改批次',(1,)):
        events=checks[lic]
        trigger=min((x for x in events if first<=x[0]<=last and x[2] in ('Fail','Pass w/ Conditions')),default=None)
        follow=max((x for x in events if trigger and x[:2]>=trigger[:2]),default=None)
        term=max(terms[lic],default=None)
        if follow and follow[2] in ('Fail','Out of Business'):
            verdict='return'
        elif not follow or not term:
            verdict='hold'
        else:
            verdict='release' if follow[2]=='Pass' else 'hold'
        output.append([trigger[1] if trigger else None,trigger[0] if trigger else None,
                       follow[1] if follow else None,follow[0] if follow else None,follow[2] if follow else None,
                       term[2] if term else None,term[3] if term else None,verdict])
    c=Counter(row[-1] for row in output)
    return {'整改复核':range_values(output),'审批汇总':range_values([[c[k] for k in ('release','hold','return')]])}


def gdp(e, fixture):
    raw=e.book['routput']
    archive={}
    for col in range(2,raw.max_column+1):
        label=raw.cell(1,col).value
        m=re.fullmatch(r'ROUTPUT(\d{2})M(\d{1,2})',str(label))
        if m and int(m[1])<60:
            archive[200000+100*int(m[1])+int(m[2])]=(e.get('routput',1,col),col)
    ordered=sorted(archive)
    period={e.get('routput',r,1):r for r in range(2,raw.max_row+1)}
    selected=set()
    output=[]
    for quarter,at_review,comparison in fixture:
        values=[]
        for cutoff in (at_review,comparison):
            offset=bisect_right(ordered,cutoff)-1
            label,col=archive[ordered[offset]] if offset>=0 else (None,None)
            coords=[(i,col) for i in range(period[quarter]-2,period[quarter]+1)] if col else []
            levels=[]
            for r,c in coords:
                v=e.get('routput',r,c)
                levels.append(v if type(v) in (int,float) else None)
                if type(v) in (int,float):
                    selected.add((r,c))
            if not levels:
                levels=[None,None,None]
            rates=[100*((b/a)**4-1) if a and b is not None else None for a,b in zip(levels,levels[1:])]
            state='不足' if None in rates else '双负' if max(rates)<0 else '非双负'
            values.extend([label,*levels,*rates,state])
        verdict='hold' if '不足' in (values[6],values[13]) else action(values[6]==values[13])
        output.append(values+[verdict])
    e.gdp_cells=len(selected)
    c=Counter(r[-1] for r in output)
    return {'版本复核':range_values(output),'编辑汇总':range_values([[c[x] for x in ('release','hold','return')]])}


def coke(e, fixture):
    amounts={(p,s):(a,b,c,d) for p,s,a,b,c,d in e.rows('分部原报',(1,2,3,4,5,6))}
    internal={(p,s):(a,b) for p,s,a,b in e.rows('内部交易脚注',(1,2,3,4))}
    records,results={},[]
    for p,s,claim_growth,claim_delta in e.rows('候发台账',(1,2,3,4)):
        a,b,c,d=amounts[p,s]
        ia,ib=internal.get((p,s),(0,0))
        ext_a,ext_b=a-ia,b-ib
        actual_growth=round_to(100*(ext_a/ext_b-1),1) if ext_b else None
        m1=100*c/ext_a if ext_a and c is not None else None
        m0=100*d/ext_b if ext_b and d is not None else None
        delta=round_to(m1-m0,1) if m1 is not None and m0 is not None else None
        verdict='hold' if actual_growth is None or delta is None else action((actual_growth,delta)==(claim_growth,claim_delta))
        records[p,s]=(ext_a,ext_b,c,d)
        results.append([ext_a,ext_b,actual_growth,m1,m0,delta,verdict])
    rec=[]
    for p in dict.fromkeys(p for p,_ in records):
        keys=[(p,s) for pp,s in records if pp==p and s!='TOTAL']
        combined=records[p,'TOTAL']
        diffs=[sum(records[k][i] or 0 for k in keys)-combined[i] for i in range(4)]
        elim=amounts[p,'ELIM'][:2]
        diffs.extend([sum(internal.get(k,(0,0))[i] for k in keys)+elim[i] for i in range(2)])
        rec.append(diffs)
    return {'分部发稿复核':range_values(results),'披露对勾':range_values(rec)}


def contracts(e, fixture):
    cutoff=e.get('审批参数',2,2)
    requested=e.get('审批参数',3,2)
    amendments,payments=defaultdict(list),defaultdict(list)
    for key,rev,when,amount,starts,ends in e.rows('批准历史',(1,2,3,5,6,7)):
        if when and when<=cutoff:
            amendments[key].append((rev,when,amount,starts,ends))
    for key,year,amount in e.rows('年度付款',(1,2,3)):
        if year<=cutoff//10000:
            payments[key].append(amount)
    result=[]
    for (key,) in e.rows('待审合同',(1,)):
        signed=amendments[key]
        identified=[item for item in signed if item[0] is not None]
        last=max(identified,key=lambda item:(item[1],item[0]),default=None)
        amounts_complete=all(type(item[2]) in (int,float) for item in signed)
        paid=round_to(sum(payments[key])) if payments[key] else None
        cap=round_to(sum(item[2] for item in identified)) if identified and amounts_complete else None
        remaining=round_to(cap-paid) if cap is not None and paid is not None else None
        if cap is None or len(identified)!=len(signed) or not payments[key] or not any(item[0]==0 for item in identified) or cap<=0:
            status='hold'
        elif (last[3] is not None and cutoff<last[3]) or (last[4] is not None and cutoff>last[4]):
            status='return'
        elif last[3] is None or last[4] is None:
            status='hold'
        else:
            status=action(remaining>=requested)
        result.append([len(signed),last[0] if last else None,last[4] if last else None,cap,paid,remaining,status])
    decisions=Counter(r[-1] for r in result)
    return {'付款复核':range_values(result),'批次汇总':range_values([[decisions['release'],decisions['hold'],decisions['return'],
                                                                    requested*decisions['release']]])}


def repo(e, fixture):
    first,last,limit,spread_limit=(e.get('审批参数',r,2) for r in range(2,6))
    start,stop=iso(first),iso(last)
    ops={key:(side,iso(a),iso(z),amount) for key,side,a,z,amount in e.rows('操作公告',(1,2,3,4,5))}
    rates={iso(k):v for k,v in e.rows('SOFR观察',(1,2))}
    days=sorted(rates)
    entries=defaultdict(list)
    for key,amt,rate in e.rows('抵押券成交',(1,3,4)):
        side,a,z,_=ops[key]
        index=bisect_right(days,a)-1
        benchmark=rates[days[index]] if index>=0 else None
        delta=100*(rate-benchmark) if benchmark is not None else None
        dated_cash=amt*rate/36000
        status='hold' if delta is None else action(abs(delta)<=spread_limit+1e-9)
        entries[key].append((amt,dated_cash,status))
    daily=[]
    month_cash=Counter(); blocked=Counter()
    for i in range((stop-start).days+1):
        day=start+timedelta(days=i)
        amount=Counter(); cash=Counter(); exceptions=0
        for key,(side,a,z,_) in ops.items():
            if a<=day<z:
                for principal,daily_interest,stat in entries[key]:
                    amount[side]+=principal
                    cash[side]+=daily_interest
                    exceptions+=(stat!='release')
        rr,rp=amount['Reverse Repo'],amount['Repo']
        decision=action(max(rr,rp)<=limit and exceptions==0)
        daily.append([int(day.strftime('%Y%m%d')),rp,rr,exceptions,decision])
        month_cash[day.month]+=cash['Reverse Repo']-cash['Repo']
        blocked[day.month]+=decision!='release'
    months=[]
    for month in range(1,13):
        settled=[key for key,(_,a,_,_) in ops.items() if a.year==start.year and a.month==month]
        public_total=sum(ops[key][3] for key in settled)
        detail_total=sum(x[0] for key in settled for x in entries[key])
        anomalous=sum(x[2]!='release' for key in settled for x in entries[key])
        months.append([public_total,detail_total,public_total-detail_total,anomalous,round_to(month_cash[month]),
                       action(public_total==detail_total and blocked[month]==0)])
    return {'每日审批':range_values(daily),'月度交接':range_values(months),
            '全年结论':range_values([[max(r[1] for r in daily),max(r[2] for r in daily),
                                     sum(r[-1]!='release' for r in daily)]])}


def estate(e, fixture):
    liquidity,floor,lag_share,lookahead,request=fixture
    name='Cashflow (Monthly)'
    sources=[(datekey(e.get(name,4,c).isoformat()),*[e.get(name,r,c) for r in (19,24,35,48,53,60,61,62,70,71,74,87,88)])
             for c in range(10,47)]
    quarters={'base':[],'delayed':[]}
    balance={k:liquidity for k in quarters}
    output=[]; checks=[]; month=0
    prior=0
    for i,(when,land,permit,hard,soft,land_share,units,other,carpark,draw,repay,net,regular,balloon) in enumerate(sources):
        pre=land+permit+hard+soft+land_share
        sold=units+other+carpark
        reference=sold-pre+draw+repay
        capex_next=sum(sum(s[1:6])-s[10] for s in sources[i+1:i+1+int(lookahead)])
        required=floor+capex_next
        proposed=request if regular+balloon>0 else 0
        item=[when,pre,sold,draw,repay,reference,reference-net,regular+balloon,required,proposed]
        for scenario,receipts in [('base',sold),('delayed',sold-lag_share*units+lag_share*prior)]:
            available=balance[scenario]+receipts-pre+draw+repay
            maximum=max(0,available-required)
            decision='none' if proposed==0 else 'release' if maximum>=proposed else 'hold'
            payout=proposed if decision=='release' else 0
            balance[scenario]=available-payout
            item.extend([receipts,available,maximum,payout,balance[scenario],decision])
            quarters[scenario].append((payout,balance[scenario]))
        prior=units
        output.append(item)
        if when//100%100 in (3,6,9,12):
            base=quarters['base'][month:i+1];delay=quarters['delayed'][month:i+1]
            checks.append([when,sum(x[0] for x in base),sum(x[0] for x in delay),
                           min(x[1] for x in base),min(x[1] for x in delay),base[-1][1],delay[-1][1]])
            month=i+1
    return {'分红月度审批':range_values(output),'季度交接':range_values(checks)}


ORACLES={1:retail,3:commitments,4:food,5:gdp,6:coke,7:contracts,9:repo,10:estate}


def put(sheet, row, values):
    sheet.update({(row,col):value for col,value in enumerate(values,1)})


def project(book, setup_values):
    controls=setup_values['审批输入']
    amount,floor,normal,waiver,delay=(controls[f'B{i}'] for i in range(2,7))
    cash,coverage=book['Cash Flow'],book['DSCR']
    cash_cols={c.value:c.column for c in cash[5] if type(c.value)==int}
    dscr_cols={c.value:c.column for c in coverage[28] if type(c.value)==int}
    source={}
    base, annual, result = {}, {}, {}
    for r,year in enumerate(range(2026,2040),2):
        c=cash_cols[year]
        close=cash.cell(32,c).value
        flow_debt=-(cash.cell(24,c).value+cash.cell(25,c).value)
        if year in dscr_cols:
            col=dscr_cols[year]
            funds,accrued,interest,principal=(coverage.cell(i,col).value for i in (29,9,33,34))
        else:
            funds,accrued,interest,principal=None,None,0,0
        debt=interest+principal
        source[year]=(close,funds,accrued,interest,principal,debt)
        put(base,r,(year,close,funds,accrued,interest,principal,debt,flow_debt,debt-flow_debt))
    splits={label:{} for label in ('A','B')}
    for r in range(9,12):
        splits[controls[f'A{r}']][controls[f'B{r}']]=controls[f'C{r}']
    outcomes={}
    out=2
    for stress in (False,True):
        for option, schedule in splits.items():
            cap=[]
            cash_values=[]
            ratios=[]
            passes=[]
            cumulative=0
            no_room=False
            for year,(cash,funds,_,_,_,debt) in source.items():
                fraction=schedule.get(year,0)
                cumulative+=fraction
                adjusted_base=cash-(delay if stress and year==2032 else 0)
                threshold=(waiver if year==2032 else normal) if debt else None
                adjusted_funds=None if funds is None else funds+(delay if stress and year==2033 else -delay if stress and year==2032 else 0)
                payment=fraction*amount
                closing=adjusted_base-cumulative*amount
                cads=None if adjusted_funds is None else adjusted_funds-payment
                ratio=cads/debt if debt else None
                cash_values.append(closing)
                if ratio is not None:
                    ratios.append(ratio)
                passes.append(closing>=floor and (ratio is None or ratio>=threshold))
                cash_headroom=adjusted_base-floor
                coverage_headroom=adjusted_funds-threshold*debt if debt else None
                no_room |= cash_headroom < 0 or (coverage_headroom is not None and coverage_headroom<0)
                if cumulative:
                    cap.append(cash_headroom/cumulative)
                if debt and fraction:
                    cap.append(coverage_headroom/fraction)
                put(annual,out,('压力' if stress else '基准',option,year,payment,cumulative*amount,closing,cads,debt,
                                ratio,floor,threshold,closing-floor,'release' if passes[-1] else 'hold'))
                out+=1
            outcomes[option,stress]=(min(cash_values),min(ratios),0 if no_room else max(0,min(cap)),all(passes))
    passed = {}
    for i,option in enumerate(splits,2):
        base_cash,_,base_bound,base_ok=outcomes[option,False]
        pressure_cash,pressure_dscr,pressure_bound,pressure_ok=outcomes[option,True]
        passed[option]=base_ok and pressure_ok
        put(result,i,(option,base_cash,pressure_cash,pressure_dscr,min(base_bound,pressure_bound),
                     'release' if passed[option] else 'hold'))
    result[5,2]=next((option for option in ('A','B') if passed[option]),'hold')
    return {'底稿核对':base,'逐年放行':annual,'方案审批':result}


def cpi(book):
    grid = list(book['复核'].values)
    headings = [(grid[0][c], grid[1][c]) for c in range(9, 17)]
    source = {row[8]: row[9:] for row in grid[2:] if row[8] is not None}
    result = {}
    for i, (_, series, basis, period, draft, *_) in enumerate(grid[2:9], 3):
        expected = source[series][headings.index((basis, period))]
        result[i, 6] = expected
        result[i, 7] = 'release' if expected == draft else 'return'
    return {'复核': result}

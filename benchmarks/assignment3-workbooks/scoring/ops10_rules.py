"""Ops10 independent numeric rules and scenario inputs."""

"""Independent numeric rules. Source columns follow each Raw sheet."""
from decimal import Decimal, ROUND_HALF_UP

def amounts(code, values, p):
    a, b, *tail = values
    if code == "E01":
        gross = sum(values)
        fee = gross * p[0]
        return gross, min(p[1], fee), max(0, fee-p[1])
    if code == "E02":
        heat, cool = a*p[0], b*p[1]
        return heat, cool, heat+cool
    if code == "E03":
        low, high = int(a < p[0]), int(b > p[1])
        return low, high, p[2]+(p[3] if low or high else 0)
    c = tail[0]
    if code == "M01":
        eligible = b+c if a == p[0] else 0
        rebate = eligible*p[2]+max(0,eligible-p[1])*(p[3]-p[2])
        return eligible, rebate, min(rebate,p[4])
    if code == "M02":
        wall = a if c <= p[0] else 0
        roof = b*p[2]
        total = wall*p[1]+roof
        return wall, roof, total if total >= p[3] else 0
    if code == "M03":
        distance = float(Decimal(str(abs(a-p[0]))).quantize(Decimal("0.0001"),rounding=ROUND_HALF_UP))
        risk = int(distance > p[1]) + int(b >= p[2])
        return distance, risk, 3 if risk == 2 else int(risk == 1 and c < p[3])
    if code == "M04":
        peak = max(a,b)
        limit = p[1]+(p[2] if c >= p[0] else 0)
        return peak, limit, p[3]*max(0,peak-limit)
    if code == "H01":
        eligible = b+c if a == p[0] else 0
        return eligible, max(0,eligible-p[1])*p[2], 0
    if code == "H02":
        request = 2*int(a < p[0])+int(b > p[1] or c > p[2])
        return request, 0, 0
    if code == "H03":
        saved = max(0,p[0]-a-b)
        paid = saved*p[1]
        return saved, paid, (saved*p[2] if c <= p[3] else 0)-paid
    raise ValueError(code)


def expected(wb,code):
    policy = {row[0]:row[1:] for row in list(wb['Policy'].values)[3:]}
    result = {}
    available = 0
    for index, group in enumerate(sorted(policy),4):
        p = policy[group]
        records = list(wb['Raw'+group].values)[3:]
        rows = [amounts(code,row[1:],p) for row in records]
        if code == "H01":
            total = sum(row[1] for row in rows)
            factor = p[3]/total if total > p[3] else 1
            rows = [(x,y,y*factor) for x,y,_ in rows]
        if code == "H02":
            available += p[3]
            for i,(demand,_,_) in enumerate(rows):
                paid = min(demand,available)
                available -= paid
                rows[i] = demand,paid,demand-paid
        for i,row in enumerate(rows,4):
            for col,value in zip("BCD",row):
                result["Calc"+group,col+str(i)] = value
        for col,values in zip("BCD",zip(*rows)):
            result["Summary",col+str(index)] = sum(values)
    if code == 'H03':
        net = sum(result['Summary','D'+str(i)] for i in range(4,10))
        result['Summary','D11'] = net*(1-wb['Policy']['F4'].value) if net>0 else net
    return result


def change(wb,code,scenario):
    if scenario == 'guarantee_reference':
        if code != 'H03':
            raise ValueError(f'invalid guarantee scenario for {code}')
        change(wb,code,'parameters')
        # Only Policy!F4 supplies the portfolio guarantee rate.
        wb['Policy']['F9']=0.6
        return
    if scenario == "base":
        return
    for index in range(4,wb['Policy'].max_row+1):
        group = wb['Policy']['A'+str(index)].value
        raw = wb['Raw'+group]
        if scenario == "exhausted":
            wb['Policy']['E'+str(index)] = 0
            for i in range(4, raw.max_row+1):
                raw['B'+str(i)] = 4
                raw['C'+str(i)] = 0.8
        elif scenario == "observations":
            for i in range(4,raw.max_row+1):
                raw['B'+str(i)].value,raw['C'+str(i)].value = (
                    {'E01':(100+i,200+i),'E02':(15+i,23+i),'E03':(7,12),
                     'M01':(2,14000+i),'M02':(320+i,160+i),'M03':(3.5,9),
                     'M04':(27+i,23),'H01':(1,32000+i),'H02':(4,0.8),
                     'H03':(10,15)}[code])
                if code=='H03':
                    raw['D'+str(i)]=0
        else:
            parameters = batch_parameters(code, group)
            for j,value in enumerate(parameters,2):
                wb['Policy'].cell(index,j).value=value


def batch_parameters(code, group):
    """Change policy by batch key, irrespective of worksheet row order."""
    i = 'ABCDEF'.index(group)
    return {
        'E01': [round(.013 + .003*i, 4), 310 + 20*i],
        'E02': [round(.8 + .06*i, 2), round(.5 + .04*i, 2)],
        'E03': [5+i, 10+i, 22+i, 10+2*i],
        'M01': [2 if i == 0 else 1, 2300+250*i, round(.015+.002*i, 3), round(.09+.005*i, 3), 150+15*i],
        'M02': [round(.4-.05*i, 2), 9+i, 3+2*i, 3000+180*i],
        'M03': [(3.0, 3.30, 3.10, 3.45, 3.22, 3.36)[i], round(.17+.01*i, 2), 5+i, 6+i%3],
        'M04': [7+i, 17+i, 4+i, 15+i],
        'H01': [1+(i+2)%3, 200+100*i, round(.05+.005*i, 3), 500+80*i],
        'H02': [6+i, round(.2+.05*i, 2), round(.05+.005*i, 3), 155 if i == 0 else 15],
        'H03': [43+3*i, 3+.1*i, 8+.5*i, round(.4+.005*i, 3), .2],
    }[code]

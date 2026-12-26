"""Independent numerical checks computed from Maintenance10's public workbooks."""

from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP

from openpyxl.utils import coordinate_to_tuple, get_column_letter


def rounded(value, digits=2):
    return float(Decimal(str(value)).quantize(Decimal(1).scaleb(-digits), rounding=ROUND_HALF_UP))


def approved(rows, version=2):
    """The key consists of all columns between the source ID and version."""
    selected = {}
    for row in rows:
        key = tuple(row[1:version])
        if row[version+1] == '通过' and (key not in selected or row[version] > selected[key][version]):
            selected[key] = row
    return selected


class Reference:
    """A new scenario starts from the public source, never the submitted values."""

    def __init__(self, source, changes):
        self.source = source
        self.tables = {name: [list(row) for row in rows] for name, rows in source.items()}
        self.constants = {}
        self.results = {}
        self.audit = {}
        self.changes = changes
        for key, value in changes.items():
            sheet, address = key.split('!')
            row, col = coordinate_to_tuple(address)
            self.tables[sheet][row-1][col-1] = value

    def rows(self, sheet):
        return enumerate(self.tables[sheet][1:], 2)

    def fill(self, sheet, row, start, *values, formula=False):
        targets = self.results if formula else self.constants
        for col, value in enumerate(values, start):
            key = f'{sheet}!{get_column_letter(col)}{row}'
            targets[key] = value
            # A scenario may override a value that was initially copied from 增量.
            self.tables[sheet][row-1][col-1] = self.changes.get(key, value)

    def calculate(self, sheet, row, start, *values):
        self.fill(sheet, row, start, *values, formula=True)


def weather(ref, updates):
    by_date = {row[1]: row for row in updates}
    for i, row in ref.rows('观测2015'):
        if row[0] in by_date:
            source = by_date[row[0]]
            ref.fill('观测2015', i, 2, *source[2:])
            ref.calculate('观测2015', i, 7, rounded(row[2]-row[3], 1))
            ref.audit[row[0]] = source[0], '补登'
    for i, (year, *_) in ref.rows('季报'):
        quarter = [r for _, r in ref.rows(f'观测{year}') if r[0][5:] >= '10-01']
        ref.calculate('季报', i, 2, rounded(sum(r[1] for r in quarter), 1), max(r[6] for r in quarter))


def bikes(ref, updates):
    reports = approved(updates, 3)
    capacity = [v for _, (_, v) in ref.rows('运力')]
    for i, row in ref.rows('骑行12'):
        key = row[1], row[2]
        if key not in reports:
            continue
        uid, day, hour, version, _, casual, member = reports[key]
        ref.fill('骑行12', i, 9, casual, member)
        total = row[8]+row[9]
        ref.calculate('骑行12', i, 11, total, max(0, total-capacity[0 if row[3] else 1]))
        ref.audit[f'{day}/{hour:02}'] = uid, '首报' if version == 1 else '替换'
    running = 0
    for i, (month, *_) in ref.rows('年报'):
        rows = ref.tables[f'骑行{month:02}'][1:]
        members, total, excess = [sum(row[c] for row in rows) for c in (9, 10, 11)]
        running += total
        ref.calculate('年报', i, 2, total, excess, rounded(members/total, 4), running)


def demographics(ref, updates):
    published = {r[1]: r for r in updates if r[2:4] == [2007, '发布']}
    groups = defaultdict(list)
    for i, row in ref.rows('年2007'):
        name, continent = row[:2]
        source = published[name]
        ref.fill('年2007', i, 3, *source[4:])
        history = [ref.tables[f'年{year}'][i-1][3] for year in range(1952, 2007, 5)]
        high = max(history)
        gain = rounded(row[3]-history[-1], 3)
        record = int(row[3] > high)
        ref.calculate('年2007', i, 6, high, gain, record)
        groups[continent].append((row[2], record, gain))
        ref.audit[name] = source[0], '新高' if record else '未超'
    for i, (name, *_) in ref.rows('总览'):
        people, records, gains = zip(*groups[name])
        avg = sum(Decimal(str(g)) for g in gains)/len(gains)
        ref.calculate('总览', i, 2, sum(people), sum(records), rounded(avg, 3))


def flights(ref, updates):
    reports = approved(updates)
    exemptions = dict(ref.tables['豁免'][1:])
    terms = {(carrier, dest): rates for name in ref.tables if name.startswith('合约')
             for _, (carrier, dest, *rates) in ref.rows(name)}
    all_flights, pending = defaultdict(int), defaultdict(int)
    for i, row in ref.rows('航段'):
        key, carrier, origin, dest = row[0], row[3], row[5], row[6]
        if row[8] == '待结':
            uid, _, _, _, event, minutes = reports[key,]
            ref.fill('航段', i, 10, event, minutes or 0)
            start, rate, cap, cancelled = terms[carrier, dest]
            waived = exemptions.get(key) == '免计'
            amount = cancelled if row[9] == '撤销' else min(cap, max(0, row[10]-start)*rate)
            ref.calculate('航段', i, 12, 0 if waived else amount)
            pending[origin] += row[11]
            ref.audit[key] = uid, '免计' if waived else event
        all_flights[origin] += row[11]
    for i, (origin, *_) in ref.rows('结算'):
        ref.calculate('结算', i, 2, all_flights[origin], pending[origin])


def observations(ref, updates):
    corrections = {r[1]: r for r in updates}
    depth_limit, station_limit = [r[1] for _, r in ref.rows('参数')]
    stations = selected = 0
    for i, row in ref.rows('目录'):
        if row[0] in corrections:
            uid, key, depth, count = corrections[row[0]]
            ref.fill('目录', i, 5, depth, count)
            ref.calculate('目录', i, 7, int(row[4] >= depth_limit and row[5] >= station_limit))
            ref.audit[key] = uid, '更正'
        stations += row[5]
        selected += row[6]
    ref.calculate('复核', 2, 2, stations)
    ref.calculate('复核', 3, 2, selected)


def diamonds(ref, updates):
    quotes = approved(updates)
    rates = {name: terms for _, (name, *terms) in ref.rows('折让')}
    for i, (cut, *_) in ref.rows('总览'):
        threshold, ordinary, large = rates[cut]
        gross = net = 0
        for j, row in ref.rows(cut):
            key = row[0]
            if (key,) in quotes:
                source = quotes[key,]
                locked = row[6] == '已锁'
                ref.audit[key] = source[0], '锁定' if locked else '改价'
                if not locked:
                    ref.fill(cut, j, 8, source[4])
                    discount = large if row[7] >= threshold else ordinary
                    ref.calculate(cut, j, 9, rounded(row[7]*(1-Decimal(str(discount)))))
            gross += row[7]
            net += row[8]
        ref.calculate('总览', i, 2, gross, rounded(net), rounded(gross-net))


def receipts(ref, updates):
    events = approved(updates, 3)
    original_due = defaultdict(int)
    due = defaultdict(int)
    by_day = defaultdict(list)
    for sheet in ref.tables:
        if sheet.startswith('明细'):
            # The posting decision is fixed at handover. Subsequent edits to
            # item quantities affect the receivable, not the approved posting.
            for order, _, quantity, price, *_ in ref.source[sheet][1:]:
                original_due[order] += quantity * round(price*100)
            for _, (order, _, quantity, price, *_) in ref.rows(sheet):
                due[order] += quantity * round(price*100)
    for i, row in ref.rows('结算'):
        order, day, previous = row[:3]
        pair = [events[order, event] for event in 'XY']
        cents = sum(round(e[6]*100) for e in pair if e[5] == '入账')
        blocked = not 0 <= round(previous*100)+cents <= original_due[order]
        withdrawn = any(e[5] == '撤回' for e in pair)
        decision = '挂起' if blocked else '有撤回' if withdrawn else '正常'
        ref.audit[order] = '/'.join(e[0] for e in pair), decision
        ref.fill('结算', i, 4, 0 if blocked else cents/100)
        received = round(previous*100) + round(row[3]*100)
        ref.calculate('结算', i, 5, due[order]/100, received/100, (due[order]-received)/100)
        by_day[day].append((row[3], row[4], row[6]))
    for i, (day, *_) in ref.rows('复核'):
        rows = by_day[day] if day != '合计' else [r for group in by_day.values() for r in group]
        ref.calculate('复核', i, 2, *(rounded(sum(values)) for values in zip(*rows)))


def fire(ref, updates):
    limits = {r[1]: r for r in updates}
    total = 0
    for i, row in ref.rows('筛选'):
        month = row[0]
        uid, _, isi, wind = limits[month]
        ref.fill('筛选', i, 2, isi, wind)
        ref.audit[month] = uid, '启用'
        count = 0
        for j, sample in ref.rows(month):
            keep = int(sample[4] >= row[1] and sample[5] >= row[2])
            ref.calculate(month, j, 8, keep)
            count += keep
        ref.calculate('总览', i, 2, count)
        total += count
    ref.calculate('总览', 14, 2, total)


def electricity(ref, updates):
    rates = {day: prices for _, (day, *prices) in ref.rows('电价')}
    schedule = approved(updates)
    hours = ref.tables['电器'][0][1:]
    peak = [i for i, t in enumerate(hours, 1) if '08:00' <= t < '12:00' or '17:00' <= t < '21:00']
    bills = {}
    for i, row in ref.rows('排班'):
        day = row[0]
        uid, _, version, _, kind = schedule[day,]
        ref.fill('排班', i, 3, kind)
        ref.audit[day] = uid, '原班' if version == 1 else '调班'
        meters = [ref.tables[name][i-1] for name in ('电器', '照明')]
        high = sum(m[c] for m in meters for c in peak)
        low = sum(sum(m[1:]) for m in meters)-high
        a, b = rates[row[2]]
        charge = (high*Decimal(str(a)) + low*Decimal(str(b))) / 1000
        bills[day] = high, low, rounded(charge)
    for i, (month, *_) in ref.rows('总览'):
        daily = []
        if month == '合计':
            daily = list(bills.values())
        else:
            sheet = f'账单{month:02}'
            for j, (day, *_) in ref.rows(sheet):
                ref.calculate(sheet, j, 2, *bills[day])
                daily.append(bills[day])
        ref.calculate('总览', i, 2, *(rounded(sum(values)) for values in zip(*daily)))


def wine(ref, updates):
    notices = approved(updates)
    rules, samples = {}, defaultdict(list)
    for i, row in ref.rows('细则'):
        warehouse = row[0]
        uid, _, version, _, *terms = notices[warehouse,]
        ref.fill('细则', i, 2, *terms)
        ref.audit[warehouse] = uid, '新版' if version == 2 else '沿用首版'
        rules[warehouse] = row[1:]
        for _, item in ref.rows(warehouse):
            samples[warehouse, item[0]].append(item)
    groups = defaultdict(list)
    for i, (lot, color, warehouse, size, *_) in ref.rows('分配'):
        records = samples[warehouse, lot]
        quality, alcohol = [rounded(sum(Decimal(str(r[k])) for r in records)/len(records), 3)
                            for k in (6, 5)]
        minimum, strength, factor = rules[warehouse]
        weight = size*factor if quality >= minimum and alcohol >= strength else 0
        ref.calculate('分配', i, 5, quality, alcohol, weight)
        groups[color].append((i, weight))
    pools = dict(ref.tables['预算'][1:])
    for i, (color, *_) in ref.rows('总览'):
        pool = pools[color]
        lots = groups[color]
        total = sum(weight for _, weight in lots)
        shares = {j: pool*weight//total if total else 0 for j, weight in lots}
        last = max((j for j, weight in lots if weight > 0), default=None)
        remainder = pool-sum(shares.values())
        for j, _ in lots:
            extra = remainder if j == last else 0
            ref.calculate('分配', j, 8, shares[j], extra, shares[j]+extra)
        ref.calculate('总览', i, 2, total, pool if total else 0, 0 if total else pool)


RULES = {'M11': weather, 'M12': bikes, 'M13': demographics, 'M14': flights, 'M15': observations,
         'M16': diamonds, 'M17': receipts, 'M18': fire, 'M19': electricity, 'M20': wine}


def expected(case, source, changes):
    ref = Reference(source, changes)
    RULES[case](ref, ref.tables['增量'][1:])
    for i, (key, *_) in ref.rows('交接'):
        ref.fill('交接', i, 2, *ref.audit[key])
    return ref.constants, ref.results

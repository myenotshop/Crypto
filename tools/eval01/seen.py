"""Видели ли это окно раньше.

python3 seen.py BTCUSDT 2026-07-01 2026-10-01      начало включено, конец исключён, UTC
python3 seen.py --overlap HQ-ZEC-TEST BT-LEVEL-02   общие монеты и общее время двух записей
python3 seen.py --map BTC ETH LINK                  по месяцам: И исход, Ц цена, к полнота, · нет записи

Ответа «чисто» нет. Сильнее всего бывает «ещё не наступило на дату реестра»."""
import csv, datetime as dt, json, re, sys
from pathlib import Path

HERE = Path(__file__).parent
ASOF = '2027-01-01'      # реестр знает о работе до этого момента; дальше записи надо добавлять
NEAR_DAYS = 30        # самый длинный прогрев, записанный в проекте: BT-STAGE1.md, ветка hq-rdn-sim
LEVELS = ('исход', 'цена', 'качество', 'неизвестно')
UTC = dt.timezone.utc

def when(s):
    if not re.fullmatch(r'\d{4}-\d\d-\d\d(T\d\d:\d\d)?', s): raise ValueError(f'Время не в виде 2026-07-01 или 2026-07-01T08:00: {s}')
    return dt.datetime.fromisoformat(s).replace(tzinfo=UTC)

def plain(s):
    """Имя монеты без множителя: 1000PEPE и PEPE — одна цена."""
    s = s.strip().upper()
    if not re.fullmatch(r'[A-Z0-9]+', s): raise ValueError(f'Не похоже на монету: {s!r}')
    return re.sub(r'^(1000000|10000|1000|1M)(?=[A-Z]{2})', '', s)

def coin(s):
    """BTCUSDT, BTC/USDT, BTCUSDT.P и BTC — одна монета: спот и фьючерс ходят вместе."""
    s = re.sub(r'\.P$', '', s.strip().upper()).replace('/', '').replace('-', '')
    if len(s) > 4 and s[-4:] in ('USDT', 'USDC'): s = s[:-4]
    elif len(s) > 3 and s.endswith('USD'): raise ValueError(f'Напиши пару к USDT, например BTCUSDT: {s}')
    return plain(s)

def load(path=HERE / 'registry.csv', lists=HERE / 'lists.json'):
    lists = json.loads(Path(lists).read_text(encoding='utf8'))
    out, ids = [], set()
    with open(path, encoding='utf8', newline='') as f: table = list(csv.DictReader(f))
    for n, r in enumerate(table, 2):
        if r['id'] in ids: raise ValueError(f'Строка {n}: повтор {r["id"]}')
        ids.add(r['id'])
        if r['level'] not in LEVELS: raise ValueError(f'Строка {n}: видели = {r["level"]!r}')
        if not r['source'] or not r['symbols']: raise ValueError(f'Строка {n}: нет источника или монет')
        s = r['symbols']
        r['coins'] = None if s == '*' else frozenset(plain(x) for x in (lists[s[1:]] if s[0] == '@' else s.split()))
        r['a'], r['b'] = (when(r[k]) if r[k] else None for k in ('start', 'end'))
        if r['a'] and r['b'] and r['a'] >= r['b']: raise ValueError(f'Строка {n}: конец не позже начала')
        out.append(r)
    return out

def has(r, c): return r['coins'] is None or c in r['coins']

def ask(rows, symbol, start, end, asof=ASOF):
    """Ответ и записи, на которых он держится. Порядок — от сильного к слабому."""
    c, a, b, asof = coin(symbol), when(start), when(end), when(asof)
    if a >= b: raise ValueError('Конец окна не позже начала')
    seen, near, vague, other = [], [], [], []
    for r in rows:
        if not r['a'] or not r['b']:                       # границы не хватает
            open_hit = (not r['a'] or r['a'] < b) and (not r['b'] or a < r['b'])
            if open_hit: (vague if has(r, c) else other).append((r, None))
        elif r['a'] < b and a < r['b']: (seen if has(r, c) else other).append((r, None))
        elif has(r, c): near.append((r, (a - r['b'] if r['b'] <= a else r['a'] - b).total_seconds() / 86400))
    seen.sort(key=lambda x: LEVELS.index(x[0]['level']))
    near.sort(key=lambda x: x[1])
    if a >= asof: verdict = 'ещё не наступило'
    elif seen: verdict = 'видели'
    elif near and near[0][1] < NEAR_DAYS: verdict = 'видели соседнее'
    elif vague: verdict = 'возможно видели, даты неизвестны'
    elif other: verdict = 'видели другую монету за это время'
    else: verdict = 'нет записи'
    level = seen[0][0]['level'] if verdict == 'видели' else None      # самое сильное из виденного
    return dict(verdict=verdict, level=level, clean=False, seen=seen, near=near, vague=vague, other=other, future=b > asof)

def overlap(rows, x, y):
    by = {r['id']: r for r in rows}
    p, q = by[x], by[y]
    if None in (p['a'], p['b'], q['a'], q['b']): return dict(coins=None, start=None, end=None)
    both = q['coins'] if p['coins'] is None else p['coins'] if q['coins'] is None else p['coins'] & q['coins']
    a, b = max(p['a'], q['a']), min(p['b'], q['b'])
    gap = max(0, (a - b).total_seconds() / 86400)
    return dict(coins=None if both is None else sorted(both), start=a if a < b else None, end=b if a < b else None, gap=gap)

def month_map(rows, symbol):
    out = {}
    for y in range(2020, int(ASOF[:4])):
        edge = [f'{y}-{m:02d}-01' for m in range(1, 13)] + [f'{y + 1}-01-01']
        out[y] = ''.join({'исход': 'И', 'цена': 'Ц', 'качество': 'к'}.get(ask(rows, symbol, a, b)['level'], '·') for a, b in zip(edge, edge[1:]))
    return out

def line(r, gap=None):
    span = f"{r['start'] or 'неизвестно'} … {r['end'] or 'неизвестно'}"
    return f"  {r['id']} · {r['who']} · {r['series']} · {span} · {r['level']} · {r['source']}" + ('' if gap is None else f' · в {gap:.1f} дн.')

def report(symbol, start, end, res):
    out = [f'{coin(symbol)} {start} … {end}: {res["verdict"]}' + (f' · {res["level"]}' if res['level'] else '')]
    if res['verdict'] == 'ещё не наступило':
        out.append(f'  Реестр составлен по {ASOF}. С этого дня каждое новое чтение надо записывать, иначе ответ устареет.')
    else:
        for name, key, n in (('Видели', 'seen', 99), ('Ближайшее виденное той же монеты', 'near', 2), ('Даты неизвестны', 'vague', 9)):
            if res[key]: out += [name + ':'] + [line(*x) for x in res[key][:n]]
        if res['other']: out.append(f"Другие монеты за это же время: {len(res['other'])} записей. Рынок общий, независимым окно не считать.")
        if res['future']: out.append(f'Часть окна позже {ASOF}: её реестр не описывает.')
        if res['verdict'] != 'видели': out.append('Чистота не доказана: отсутствие записи не означает, что не смотрели.')
    return '\n'.join(out)

def main(a):
    rows = load()
    if len(a) == 3 and a[0] == '--overlap':
        o = overlap(rows, a[1], a[2]); coins = 'неизвестно' if o['coins'] is None else ' '.join(o['coins']) or 'нет'
        print(f"Общие монеты: {coins}\nОбщее время:", f"{o['start']:%Y-%m-%d %H:%M} … {o['end']:%Y-%m-%d %H:%M}" if o['start'] else f"нет, между окнами {o.get('gap', 0):.1f} дн.")
    elif len(a) > 1 and a[0] == '--map':
        for c in a[1:]: print(coin(c).ljust(9), ' '.join(f'{y} {v}' for y, v in month_map(rows, c).items()))
        print('И исход · Ц цена · к полнота · точка — нет записи, чистота не доказана')
    elif len(a) == 3: print(report(*a, ask(rows, *a)))
    else: raise SystemExit(__doc__)

if __name__ == '__main__':
    try: main(sys.argv[1:])
    except (ValueError, KeyError) as e: raise SystemExit(f'Отказ: {e}')

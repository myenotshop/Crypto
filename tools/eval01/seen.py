"""Видели ли это окно раньше.

python3 seen.py BTCUSDT 2026-07-01 2026-10-01      начало включено, конец исключён, UTC
python3 seen.py --overlap HQ-ZEC-TEST BT-LEVEL-02   общие монеты и общее время двух записей
python3 seen.py --map BTC ETH LINK                  по месяцам: И исход, Ц цена, к полнота, ? неизвестно, · дат нет

В окно включай прогрев и ведение сделки, не только входы.
Ответа «чисто» нет. Сильнее всего бывает «ещё не наступило»."""
import csv, datetime as dt, json, math, re, sys
from pathlib import Path

HERE = Path(__file__).parent
ASOF = '2027-01-01'      # реестр знает о работе до этого момента; добавляешь записи — сдвинь
NEAR_DAYS = 30           # самый длинный прогрев, записанный в проекте: BT-STAGE1.md, ветка hq-rdn-sim
LEVELS = ('исход', 'цена', 'качество', 'неизвестно')
# Одна монета под двумя именами, основания в IDENTITY.md. Слияние (AGIX и OCEAN в FET, NU и KEEP в T) тоже здесь: лишнее «видели» безопаснее пропущенного.
RENAMED = {'MATIC': 'POL', 'RNDR': 'RENDER', 'FTM': 'S', 'EOS': 'A', 'KLAY': 'KAIA', 'GAL': 'G', 'TOMO': 'VIC', 'MKR': 'SKY', 'BNX': 'FORM', 'DAR': 'D',
           'OMNI': 'NOM', 'OM': 'MANTRA', 'FXS': 'FRAX', 'COCOS': 'COMBO', 'AGIX': 'FET', 'OCEAN': 'FET', 'NU': 'T', 'KEEP': 'T', 'LEND': 'AAVE', 'BTT': 'BTTC',
           'POLY': 'POLYX', 'DODOX': 'DODO', 'RAYSOL': 'RAY'}
MAYBE = {'LUNA': {'LUNC', 'LUNA2'}}      # до 05.2022 это LUNC, спот после 05.2022 — LUNA2; между собой они разные
OTHER = {'1000000BOB', 'NEIROETH', 'PUMPBTC'}       # не BOB с множителем и не пара к ETH, а отдельные монеты
CROSS = ('BTC', 'ETH', 'BNB', 'EUR', 'TRY', 'BRL', 'DAI')
UTC = dt.timezone.utc

def when(s):
    if not isinstance(s, str) or not re.fullmatch(r'\d{4}-\d\d-\d\d(T\d\d:\d\d)?', s):
        raise ValueError(f'Время не в виде 2026-07-01 или 2026-07-01T08:00: {s}')
    return dt.datetime.fromisoformat(s).replace(tzinfo=UTC)

def plain(s):
    """Имя монеты без множителя и под нынешним именем: 1000PEPE и PEPE — одна цена."""
    s = s.strip().upper()
    if not re.fullmatch(r'[A-Z0-9]+', s): raise ValueError(f'Не похоже на монету: {s!r}')
    if len(s) > 4 and s[-4:] in ('USDT', 'USDC', 'PERP'): raise ValueError(f'Нужна монета, а не пара: {s}')
    if s in OTHER: return s
    s = re.sub(r'^(1000000|10000|1000|1M)(?=[A-Z])', '', s)
    return RENAMED.get(s, s)

def coin(s):
    """BTCUSDT, BTC/USDT, BTCUSDT.P и BTC — одна монета: спот и фьючерс ходят вместе."""
    s = str(s).strip().upper()
    m = re.fullmatch(r'([A-Z0-9]+)(?:[/-](USDT|USDC))?(?:\.P)?', s)
    if not m: raise ValueError(f'Понимаю монету или пару к USDT и USDC: {s!r}')
    s = m[1]
    if m[2]: return plain(s)
    if len(s) > 4 and s[-4:] in ('USDT', 'USDC'): s = s[:-4]
    elif len(s) > 3 and s.endswith('USD'): raise ValueError(f'Напиши пару к USDT, например BTCUSDT: {s}')
    return plain(s)

def load(path=HERE / 'registry.csv', lists=HERE / 'lists.json', asof=ASOF):
    lists = json.loads(Path(lists).read_text(encoding='utf8'))
    out, ids = [], set()
    with open(path, encoding='utf8', newline='') as f: table = list(csv.DictReader(f))
    for n, r in enumerate(table, 2):
        if r['id'] in ids: raise ValueError(f'Строка {n}: повтор {r["id"]}')
        ids.add(r['id'])
        if r['level'] not in LEVELS: raise ValueError(f'Строка {n}: видели = {r["level"]!r}')
        s = r['symbols'].strip()
        names = lists.get(s[1:]) if s[:1] == '@' else s.split()
        if not isinstance(names, list) or not names: raise ValueError(f'Строка {n}: нет монет или списка {s!r}')
        if not r['source'].strip(): raise ValueError(f'Строка {n}: нет источника')
        r['coins'] = None if s == '*' else frozenset(map(plain, names))
        r['a'], r['b'] = (when(r[k]) if r[k] else None for k in ('start', 'end'))
        if r['a'] and r['b'] and r['a'] >= r['b']: raise ValueError(f'Строка {n}: конец не позже начала')
        if max(x for x in (r['a'], r['b'], when('0001-01-01')) if x) > when(asof): raise ValueError(f'Строка {n}: запись позже {asof}, сдвинь ASOF в seen.py')
        out.append(r)
    return out

def same(x, y): return x == y or y in MAYBE.get(x, ()) or x in MAYBE.get(y, ())

def has(r, c): return r['coins'] is None or any(same(c, x) for x in ({c} | MAYBE.get(c, set()) | MAYBE.keys()) & r['coins'])

def days(x): return x.total_seconds() / 86400

def ask(rows, symbol, start, end, asof=ASOF, now=None):
    """Ответ и записи, на которых он держится. Неизвестный конец записи не позже даты реестра."""
    c, a, b, asof = coin(symbol), when(start), when(end), when(asof)
    if a >= b: raise ValueError('Конец окна не позже начала')
    now = when(now) if now else dt.datetime.now(UTC)
    seen, near, vague, other = [], [], [], []
    for r in rows:
        x, y = r['a'], r['b']
        known = bool(x and y)
        meets = (not x or x < b) and a < (y or asof)
        if meets: (seen if known and has(r, c) else vague if has(r, c) else other if known else []).append((r, None))
        elif has(r, c): near.append((r, days(a - (y or asof) if a >= (y or asof) else x - b)))
    seen.sort(key=lambda x: LEVELS.index(x[0]['level']))
    near.sort(key=lambda x: x[1])
    if seen: verdict = 'видели'
    elif a >= asof: verdict = 'реестр устарел' if a < now else 'ещё не наступило'
    elif vague: verdict = 'возможно видели, даты неизвестны'
    elif near and near[0][1] < NEAR_DAYS: verdict = 'видели соседнее'
    elif other: verdict = 'видели другую монету за это время'
    else: verdict = 'нет записи'
    level = seen[0][0]['level'] if seen else None      # самое сильное из виденного
    known = lambda c: any(r['coins'] and has(r, c) for r in rows)
    named = known(c)
    if not named and c not in OTHER and any(c.endswith(q) and len(c) > len(q) + 1 and known(c[:-len(q)]) for q in CROSS): raise ValueError(f'Похоже на пару {c}, а нужна монета к USDT')
    return dict(verdict=verdict, level=level, clean=False, seen=seen, near=near, vague=vague, other=other, future=b > asof, named=named)

def overlap(rows, x, y):
    """maybe — общее время возможно, но граница неизвестна."""
    by = {r['id']: r for r in rows}
    for i in (x, y):
        if i not in by: raise ValueError(f'Нет такой записи: {i}')
    p, q = by[x], by[y]
    both = q['coins'] if p['coins'] is None else p['coins'] if q['coins'] is None else {c for c in p['coins'] if has(q, c)} | {c for c in q['coins'] if has(p, c)}
    out = dict(coins=None if both is None else sorted(both), start=None, end=None, gap=None, maybe=False)
    apart = [s - e for s, e in ((p['a'], q['b']), (q['a'], p['b'])) if s and e and s >= e]
    if apart: out['gap'] = days(max(apart))
    elif None in (p['a'], p['b'], q['a'], q['b']): out['maybe'] = True
    else: out['start'], out['end'] = max(p['a'], q['a']), min(p['b'], q['b'])
    return out

def month_map(rows, symbol):
    out, first = {}, min([2020] + [r['a'].year for r in rows if r['a']])
    for y in range(first, int(ASOF[:4])):
        edge = [f'{y}-{m:02d}-01' for m in range(1, 13)] + [f'{y + 1}-01-01']
        out[y] = ''.join({'исход': 'И', 'цена': 'Ц', 'качество': 'к', 'неизвестно': '?'}.get(ask(rows, symbol, a, b)['level'], '·') for a, b in zip(edge, edge[1:]))
    return out

def line(r, gap=None):
    span = f"{r['start'] or 'неизвестно'} … {r['end'] or 'неизвестно'}"
    # Вниз, а не до ближайшего: 29,96 дня не должны выглядеть как 30.
    return f"  {r['id']} · {r['who']} · {r['series']} · {span} · {r['level']} · {r['source']}" + ('' if gap is None else f' · в {math.floor(gap * 10) / 10:.1f} дн.' if r['start'] and r['end'] else ' · граница неизвестна')

def report(symbol, start, end, res):
    out = [f'{coin(symbol)} {start} … {end}: {res["verdict"]}' + (f' · {res["level"]}' if res['level'] else '')]
    for r, _ in res['seen']:
        if r.get('role', '').startswith('закрыто'): out.append(f"НЕ ОТКРЫВАТЬ: {r['role']}, {r['id']}, {r['source']}")
    if not res['named']: out.append('Такой монеты нет ни в одном списке реестра. Проверь написание.')
    for name, key, n in (('Видели', 'seen', 99), ('Даты неизвестны', 'vague', 9), ('Ближайшее виденное той же монеты', 'near', 4)):
        if res[key]:
            out += [name + ':'] + [line(*x) for x in res[key][:n]]
            if len(res[key]) > n: out.append(f'  и ещё {len(res[key]) - n}')
    if res['other']: out.append(f"Другие монеты за это же время: {len(res['other'])} записей. Рынок общий, независимым окно не считать.")
    if res['verdict'] == 'ещё не наступило': out.append(f'Реестр составлен по {ASOF}. С этого дня каждое новое чтение надо записывать, иначе ответ устареет.')
    elif res['verdict'] == 'реестр устарел': out.append(f'Реестр кончается {ASOF}, а окно уже началось. Дополни реестр и сдвинь ASOF.')
    elif res['future']: out.append(f'Часть окна позже {ASOF}: её реестр не описывает.')
    if res['verdict'] not in ('видели', 'ещё не наступило'): out.append('Чистота не доказана: отсутствие записи не означает, что не смотрели.')
    return '\n'.join(out)

def main(a):
    if not a or (a[0][:1] == '-' and a[0] not in ('--overlap', '--map')) or (a[0] != '--map' and len(a) != 3) or len(a) < 2: raise SystemExit(__doc__)
    rows = load()
    if a[0] == '--overlap':
        o = overlap(rows, a[1], a[2]); coins = 'любые' if o['coins'] is None else ' '.join(o['coins']) or 'нет'
        time = 'возможно есть, граница неизвестна' if o['maybe'] else f"нет, между окнами {o['gap']:.1f} дн." if o['gap'] is not None else f"{o['start']:%Y-%m-%d %H:%M} … {o['end']:%Y-%m-%d %H:%M}"
        print(f'Общие монеты: {coins}\nОбщее время: {time}')
    elif a[0] == '--map':
        for c in a[1:]: print(coin(c).ljust(9), ' '.join(f'{y} {v}' for y, v in month_map(rows, c).items()))
        print('И исход · Ц цена · к полнота · ? неизвестно · точка — записи с датами нет, чистота не доказана')
    else: print(report(*a, ask(rows, *a)))

if __name__ == '__main__':
    try: main(sys.argv[1:])
    except (ValueError, OSError) as e: raise SystemExit(f'Отказ: {e}')

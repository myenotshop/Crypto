# HQ-LINK-14-PAPER-M1-RESULT · answered

25.12.2026 · Светочка · [Запрос №51](https://github.com/myenotshop/Crypto/pull/51) · база `800d0da6fa90025a01eebc053b97ab39869de0f4`, `screener/radar/radar.js` (SHA-256 `c0295789311f54bbb7fd07b0e869aaaec73d01490532a6d91c6edab5d5a1abf2`). Только синтетика и временная копия. Код базы и правило не менялись.

**Итог.** Адаптер `paper_m1_result.py` готов, все критерии запроса покрыты тестами, 16 из 16 прошли. Строки для тестов создаёт настоящий `Paper.step` через `Radar.series`. На 300 случайных long и short расчёт адаптера совпал с Paper. Ошибок в арифметике Paper на этих примерах не найдено. **К журналу пока не подключать напрямую:** Paper не сохраняет план отдельной записью, конверт для него нужно добавить (см. «Что нужно для подключения»).

## Ответы адаптера

| `verdict` | Когда | P&L |
|---|---|---|
| `confirmed` | План сохранён до минуты входа, все его поля совпали, обе свечи найдены точно, пересчёт сошёлся | да |
| `error` | Доказанное противоречие: изменён план, неверная цена или сумма, статус раньше срока, противоречивый дубль | `null` |
| `unprovable` | Не хватает доказательства: нет свечи, плана, ссылки на него или результата, сделка не закрыта, `gap`, план historical или сохранён поздно | `null` |
| `no_trade` | `skip` или `stale` без торговых полей. Обоснованность самого пропуска не проверяется | `null` |

Если есть и ошибка, и пробел, итог `error`, в `reasons` видны обе причины. Испорченная запись попадает в `rejected` с кодом причины, без цитаты данных, и не останавливает остальные.

## Проверка критериев

| Критерий | Результат |
|---|---|
| Long, 100.37 → 101.93 | `confirmed`, net +1,41316% |
| Short, 0.08516 → 0.08575 | `confirmed`, net −0,83330%. Все четыре числа сошлись с таблицей отчёта HQ-PAPER-01 |
| `skip`, `stale` | `no_trade`. Даже `net: 0` в такой строке даёт `error` |
| Обрыв и восстановление | Планы, закрытые на T+10 и T+98, дают `confirmed`. Цепочка planned → entered → closed считается одной попыткой |
| Нет минуты входа или выхода | `unprovable`, хотя соседние минуты есть. Цена соседней минуты в результате даёт `error` |
| Другая пара | В свечах: `unprovable`. В результате: `error` |
| Изменены сторона, вход, срок выхода или другое поле плана | `error` с именем поля. Ценовой цели в Paper нет, лишнее поле `target` тоже `error` |
| Повтор | Та же строка: `confirmed`, `copies: 2`, `distinct: 1`. Другая: `error`, `conflicting_results` |
| Ручная карточка | `manual_link` всегда `null`. Без явного `plan_sha256` результат не привязывается даже при совпадении пары и времени |

Дополнительно внесла по одной 29 намеренных ошибок: 19 в адаптер, 10 в копию `radar.js` (комиссии, проскальзывание, знак, сдвиг минуты, сроки). Тесты поймали все 29. В первом прогоне четыре прошли незамеченными, после этого тесты дополнены.

## Как считает

- `entryAt` и `exitAt` означают границу минуты. Нужна свеча, которая **открылась на минуту раньше** и закрылась за 1 мс до границы. Проверяются `open_time`, `close_time` и получение после закрытия.
- `r = exit / entry`, `gross = 100·side·(r−1)`, комиссии `0,05·(1+r)`, проскальзывание `0,02·(1+r)`, `net = gross − fees − slip`. Всё в процентах от суммы входа.
- Пересчёт в точных дробях из строк цен. Допуск 1e-9 процентного пункта, только на погрешность чисел JavaScript. Цены сравниваются без допуска.

## Что нужно для подключения

1. В момент появления `planned` сохранить `{journal, saved_at, row}` отдельно и вычислить `digest(row)`. Сейчас Paper перезаписывает строку плана результатом. Восстановление плана из готового результата не доказывает, что он был раньше.
2. К результату приложить `{journal, plan_sha256, recorded_at, last, row}`, где `last` — это `state.last` журнала.
3. Свечи передавать как `{symbol, open_time, close_time, close, received_at}`, `close` исходной строкой.

## Ограничения

- `saved_at`, `recorded_at` и `received_at` принимаются на веру. Проверяется порядок, а не подлинность. Доказательство давности требует внешней отметки, например коммита до входа. Все времена должны идти по одним часам: у Paper `now` поправлен по серверу Binance, `saved_at` нужно брать оттуда же.
- `confirmed` означает верную арифметику и привязку. Не доказывает, что сделку можно было исполнить по этим ценам, что комиссии и проскальзывание реалистичны, что выбор пары верен или что правило прибыльно.
- `gap` остаётся без P&L, даже если свечи позже нашлись.
- Адаптер привязан к PAPER-01 этой версии. При смене сроков, ставок или полей он даст отказ или ошибку, его нужно обновить вместе с правилом.
- Не проверялись реальный экспорт, браузер, Windows, соединение с реестром HQ-LINK-13. Остаток лимита подписки отсюда не виден; признаков достижения 90% не было.

## Запуск

Python 3.13.18, Node v22.24.0, без установок. Тесты самого радара `test.js` на этой базе: 49 из 49.

```
RADAR_JS=<база>/screener/radar/radar.js python3 -m unittest -v test_paper_m1_result
python3 paper_m1_result.py plans.json closes.json results.json
```

Код выхода: 0 — ошибок нет (возможны `unprovable`), 1 — есть `error` или `rejected`, 2 — вход не прочитан.

SHA-256 файлов (UTF-8, LF, один перевод строки в конце):

- `paper_m1_result.py` — `561f37d840733e2b449067492c543a81c439b1f0801b1d2574e96ad99505e0f2`
- `test_paper_m1_result.py` — `438979bdd4d459e80513674c17d45cb809436261ad9078d8c03e3ae8e0dcd864`

### paper_m1_result.py

```python
"""Independent offline check of Paper M1 outcomes (radar.js PAPER-01). No network, no writes.

verdicts: confirmed | error | unprovable | no_trade. P&L is returned only for confirmed.
"""
import hashlib, json, re, sys
from fractions import Fraction

M = 60000
FEE, SLIP = Fraction(5, 10000), Fraction(2, 10000)   # per side, of that side's notional
TOL = Fraction(1, 10**9)                             # percentage points, float noise only
PLAN = {'T', 'now', 'historical', 'checked', 'eligible', 'symbol', 'spread', 'side',
        'score', 'band', 'drift', 'q15', 'entryAt', 'exitAt', 'status'}
FIXED = PLAN - {'status'}
PNL = ('gross', 'fees', 'slip', 'net')
FIELDS = {'planned': PLAN, 'entered': PLAN | {'entry'}, 'closed': PLAN | {'entry', 'exit', *PNL}}
SKIP = {'T', 'now', 'historical', 'checked', 'eligible', 'status'}
ID = re.compile(r'[A-Za-z0-9._-]{1,64}')
PRICE = re.compile(r'[0-9]{1,20}(\.[0-9]{1,20})?')


class Bad(ValueError):
    """Message is always a fixed code, never input data."""


def need(ok, code):
    if not ok:
        raise Bad(code)


def ms(x):
    return type(x) is int and 0 < x < 2**53


def num(x):
    return type(x) in (int, float) and abs(x) < 1e300     # excludes bool, NaN, inf


def pair(s):
    return (type(s) is str and 4 < len(s) <= 40 and s.endswith('USDT') and s != 'BTCUSDT' and
            all(c == '_' or c in '0123456789' or c.isalpha() for c in s))


def same(a, b):
    return type(a) is type(b) and a == b or num(a) and num(b) and a == b


def digest(row):
    """Hash of a planned row. Numbers are normalised, so 1 and 1.0 agree."""
    norm = {k: float(v) if num(v) else v for k, v in row.items()}
    return hashlib.sha256(json.dumps(norm, sort_keys=True, ensure_ascii=False,
                                     separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def check_plan(p):
    need(type(p) is dict and set(p) == {'journal', 'saved_at', 'row'}, 'plan_envelope')
    need(type(p['journal']) is str and ID.fullmatch(p['journal']), 'plan_journal')
    r = p['row']
    need(type(r) is dict and set(r) == PLAN and r['status'] == 'planned', 'plan_fields')
    need(ms(r['T']) and r['T'] % M == 0 and ms(p['saved_at']) and num(r['now']), 'plan_time')
    need(r['T'] <= r['now'] < r['T'] + M, 'plan_time')
    need(p['saved_at'] >= r['now'], 'plan_saved_before_scan')
    need(pair(r['symbol']), 'plan_symbol')
    need(type(r['side']) is int and r['side'] in (1, -1), 'plan_side')
    need(same(r['entryAt'], r['T'] + 2 * M) and same(r['exitAt'], r['T'] + 5 * M), 'plan_schedule')
    need(type(r['historical']) is bool, 'plan_fields')
    need(all(num(r[k]) for k in ('checked', 'eligible', 'score', 'band', 'drift', 'q15')), 'plan_fields')
    need(1 <= r['eligible'] <= r['checked'], 'plan_fields')
    need(r['spread'] is None if r['historical'] else
         num(r['spread']) and 0 <= r['spread'] <= .05, 'plan_spread')
    need(r['drift'] * r['side'] > 0, 'plan_side')
    return digest(r)


def check_close(c):
    """One finished M1 candle, Binance field meaning; close is the source string."""
    need(type(c) is dict and set(c) == {'symbol', 'open_time', 'close_time', 'close', 'received_at'},
         'close_fields')
    need(pair(c['symbol']), 'close_symbol')
    need(ms(c['open_time']) and c['open_time'] % M == 0 and
         same(c['close_time'], c['open_time'] + M - 1), 'close_minute')
    need(ms(c['received_at']) and c['received_at'] > c['close_time'], 'close_premature')
    need(type(c['close']) is str and PRICE.fullmatch(c['close']) and Fraction(c['close']) > 0, 'close_price')
    return c['symbol'], c['open_time'] + M


def check_result(r):
    need(type(r) is dict and set(r) == {'journal', 'plan_sha256', 'recorded_at', 'last', 'row'},
         'result_envelope')
    need(type(r['journal']) is str and ID.fullmatch(r['journal']), 'result_journal')
    need(r['plan_sha256'] is None or type(r['plan_sha256']) is str and
         re.fullmatch('[0-9a-f]{64}', r['plan_sha256']), 'result_plan_ref')
    row = r['row']
    need(type(row) is dict and ms(row.get('T')) and row['T'] % M == 0, 'result_time')
    need(ms(r['last']) and r['last'] % M == 0 and ms(r['recorded_at']) and
         row['T'] <= r['last'] <= r['recorded_at'], 'result_time')
    need(row.get('status') in ('planned', 'entered', 'closed', 'gap', 'skip', 'stale'), 'result_status')


def money(side, entry, exit_):
    """Percent of entry notional, exact arithmetic."""
    ratio = exit_ / entry
    gross, fees, slip = 100 * side * (ratio - 1), 100 * FEE * (1 + ratio), 100 * SLIP * (1 + ratio)
    return dict(zip(PNL, (gross, fees, slip, gross - fees - slip)))


def pnl_errors(row, want):
    return ['arithmetic_' + k for k in PNL
            if not num(row[k]) or abs(Fraction(row[k]) - want[k]) > TOL]


def no_trade(r):
    row, st = r['row'], r['row']['status']
    if set(row) != ({'T', 'now', 'status'} if st == 'stale' else SKIP):
        return ['no_trade_with_trade_fields']
    now = row['now']
    if not num(now) or not (now >= row['T'] + M if st == 'stale' else row['T'] <= now < row['T'] + M):
        return ['no_trade_time']
    if st == 'skip' and not (same(row['eligible'], 0) and num(row['checked']) and
                             row['checked'] >= 0 and type(row['historical']) is bool):
        return ['skip_fields']
    return []


def judge(plan, closes, r):
    """-> (errors, missing proof, exact P&L or None)."""
    p, row, st = plan['row'], r['row'], r['row']['status']
    err, gap = [], []
    if st in ('skip', 'stale'):
        return ['status_contradicts_plan'], gap, None
    err += ['plan_changed_' + k for k in sorted(FIXED) if k not in row or not same(row[k], p[k])]
    names = set(row)
    if not (names == FIELDS[st] if st != 'gap' else names - {'entry'} == PLAN):
        err.append('result_fields')
    if p['historical']:
        gap.append('historical_plan')
    if plan['saved_at'] >= p['entryAt']:
        gap.append('plan_saved_after_entry')
    due = {'entered': p['entryAt'], 'closed': p['exitAt'],
           'gap': (p['exitAt'] if 'entry' in row else p['entryAt']) + 95 * M}.get(st, p['T'])
    if r['last'] < due:
        err.append('status_too_early')
    price = {}
    for k, at in (('entry', p['entryAt']), ('exit', p['exitAt'])):
        if k not in row:
            continue
        if not num(row[k]) or row[k] <= 0:
            err.append('bad_' + k)
            continue
        seen = closes.get((p['symbol'], at), set())       # exact pair and minute, no neighbour
        if len(seen) > 1:
            gap.append('conflicting_close_' + k)
        elif not seen:
            gap.append('missing_close_' + k)
        else:
            price[k] = next(iter(seen))
            if float(price[k]) != row[k]:
                err.append('wrong_' + k)
    if st != 'closed':
        return err, gap + ['status_' + st], None
    if 'result_fields' in err or 'bad_entry' in err or 'bad_exit' in err:
        return err, gap, None
    # Without candles the row must still agree with its own prices and the planned side.
    own = [Fraction(repr(row[k])) for k in ('entry', 'exit')]
    err += pnl_errors(row, money(p['side'], *own))
    return err, gap, money(p['side'], price['entry'], price['exit']) if len(price) == 2 else None


def reconcile(plans, closes, results):
    need(all(type(x) is list for x in (plans, closes, results)), 'input_not_lists')
    rejected, book, clash, bars, groups = [], {}, set(), {}, {}

    def reject(kind, i, e):
        rejected.append({'input': kind, 'index': i, 'reason': str(e)})

    slot = {}
    for i, p in enumerate(plans):
        try:
            sha = check_plan(p)
        except Bad as e:
            reject('plan', i, e)
            continue
        key = (p['journal'], sha)
        if key not in book or p['saved_at'] < book[key]['saved_at']:
            book[key] = p
        slot.setdefault((p['journal'], p['row']['T']), set()).add(key)
    for keys in slot.values():
        if len(keys) > 1:
            clash |= keys
    for i, c in enumerate(closes):
        try:
            bars.setdefault(check_close(c), set()).add(Fraction(c['close']))
        except Bad as e:
            reject('close', i, e)
    for i, r in enumerate(results):
        try:
            check_result(r)
        except Bad as e:
            reject('result', i, e)
            continue
        key = (r['journal'], r['plan_sha256'] if r['plan_sha256'] else r['row']['T'])
        groups.setdefault(key, []).append(r)

    out = []

    def add(journal, ref, plan, verdict, reasons, n=0, distinct=0, status=None, pnl=None):
        out.append({'journal': journal, 'ref': ref, 'symbol': plan and plan['row']['symbol'],
                    'side': plan and plan['row']['side'], 'status': status, 'verdict': verdict,
                    'reasons': sorted(set(reasons)), 'copies': n, 'distinct': distinct,
                    'pnl': pnl and {k: float(v) for k, v in pnl.items()}, 'manual_link': None})

    for (journal, ref), rs in groups.items():
        uniq = []
        for r in rs:
            if not any(u['row'].keys() == r['row'].keys() and
                       all(same(u['row'][k], r['row'][k]) for k in u['row']) for u in uniq):
                uniq.append(r)
        n, d, states = len(rs), len(uniq), {r['row']['status'] for r in rs}
        status = next(s for s in ('closed', 'gap', 'entered', 'planned', 'skip', 'stale') if s in states)
        if type(ref) is int:                               # no plan reference
            if states <= {'skip', 'stale'}:
                err = [e for r in uniq for e in no_trade(r)]
                err += ['conflicting_results'] * (d > 1)
                err += ['no_trade_but_plan_exists'] * ((journal, ref) in slot)
                add(journal, ref, None, 'error' if err else 'no_trade', err or [status], n, d, status)
            else:
                add(journal, ref, None, 'unprovable', ['no_plan_reference'], n, d, status)
            continue
        plan = book.get((journal, ref))
        if not plan:
            other = any(s == ref for _, s in book)
            add(journal, ref, None, 'error' if other else 'unprovable',
                ['plan_from_other_journal' if other else 'plan_not_found'], n, d, status)
            continue
        err, gap, pnl = [], [], None
        for r in uniq:
            e, g, v = judge(plan, bars, r)
            err += e
            if r['row']['status'] == status:
                gap, pnl = g, v
        final = [r for r in rs if r['row']['status'] in ('closed', 'gap')]
        steps = [r['row']['status'] for r in uniq]
        if len(steps) != len(set(steps)) or {'closed', 'gap'} <= states:
            err.append('conflicting_results')
        rank = {'planned': 0, 'entered': 1, 'closed': 2, 'gap': 2}
        if any(rank.get(a['row']['status'], 0) < rank.get(b['row']['status'], 0) and a['last'] >= b['last']
               for a in rs for b in rs):
            err.append('status_regressed')
        entries = [r['row']['entry'] for r in uniq if 'entry' in r['row']]
        if any(not same(x, entries[0]) for x in entries):
            err.append('conflicting_results')
        if final and any(r['row']['status'] == 'gap' and 'entry' not in r['row'] for r in final) and entries:
            err.append('entry_lost')
        if (journal, ref) in clash:
            err.append('conflicting_plans')
        verdict = 'error' if err else 'unprovable' if gap or pnl is None else 'confirmed'
        add(journal, ref, plan, verdict, err + gap, n, d, status, pnl if verdict == 'confirmed' else None)

    for (journal, sha), plan in book.items():
        if (journal, sha) not in groups:
            bad = (journal, sha) in clash
            add(journal, sha, plan, 'error' if bad else 'unprovable',
                ['no_result'] + ['conflicting_plans'] * bad)
    count = {v: sum(x['verdict'] == v for x in out) for v in ('confirmed', 'error', 'unprovable', 'no_trade')}
    return {'scope': 'arithmetic_and_binding_only', 'counts': count, 'rejected': rejected, 'items': out}


def load(path):
    def pairs(items):
        need(len({k for k, _ in items}) == len(items), 'duplicate_key')
        return dict(items)

    def constant(_):
        raise Bad('not_finite')
    try:
        with open(path, 'rb') as f:
            return json.loads(f.read().decode('utf-8'), object_pairs_hook=pairs, parse_constant=constant)
    except Bad:
        raise
    except (OSError, ValueError, RecursionError):
        raise Bad('unreadable_input') from None


def main(argv):
    try:
        need(len(argv) == 3, 'usage_plans_closes_results')
        rep = reconcile(*map(load, argv))
    except Bad as e:
        print(json.dumps({'fatal': str(e)}))
        return 2
    print(json.dumps(rep, ensure_ascii=False, indent=1))
    return 1 if rep['counts']['error'] or rep['rejected'] else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
```

### test_paper_m1_result.py

```python
"""RADAR_JS=<base>/screener/radar/radar.js python3 -m unittest -v test_paper_m1_result"""
import copy, json, os, random, subprocess, sys, tempfile, unittest
import paper_m1_result as A

M, T0 = 60000, 1766664000000
JS = r"""
const fs=require('fs'),vm=require('vm');
const {Radar,Paper}=vm.runInNewContext(fs.readFileSync(process.env.RADAR_JS,'utf8')+'\n;({Radar,Paper})');
const jobs=JSON.parse(fs.readFileSync(0,'utf8'));
console.log(JSON.stringify(jobs.map(job=>{
  let st=Paper.fresh();const states=[];
  for(const s of job){
    const res=s.rows.map(([sym,k])=>[sym,Radar.series(k,s.T)]);
    const books=new Map(s.rows.map(([sym])=>[sym,{bidPrice:99.99,askPrice:100.01,time:s.now-2}]));
    st=JSON.parse(JSON.stringify(Paper.step(st,{T:s.T,now:s.now,res,books},s.historical)));
    states.push(st);
  }
  return states;})));
"""


def market(sign, tail):
    """Close by boundary minute n (T0+n*M). Minutes up to 0 make a trend, then `tail`."""
    def close(n):
        return tail.get(n, '100') if n > 0 else f'{100 + sign * .14 * max(0, 15 + n):.2f}'
    return close


def snap(n, rows, late=2222, historical=False):
    T = T0 + n * M
    return {'T': T, 'now': T + late, 'historical': historical, 'rows': [
        [s, [[T - (95 - i) * M, '0', '0', '0', f(n - 94 + i), '0', T - (94 - i) * M - 1, '30000']
             for i in range(95)]] for s, f in rows]}


def paper(*jobs):
    p = subprocess.run(['node', '-e', JS], input=json.dumps(jobs), capture_output=True, text=True, check=True)
    return json.loads(p.stdout)


def bar(f, n, sym='ETHUSDT', wait=500):
    t = T0 + n * M
    return {'symbol': sym, 'open_time': t - M, 'close_time': t - 1, 'close': f(n), 'received_at': t + wait}


def plan(state, journal='qa'):
    row = copy.deepcopy(state['log'][0])
    return {'journal': journal, 'saved_at': int(row['now']) + 100, 'row': row}


def result(state, p, i=0, journal='qa'):
    return {'journal': journal, 'plan_sha256': p and A.digest(p['row']),
            'recorded_at': state['last'] + 3000, 'last': state['last'], 'row': copy.deepcopy(state['log'][i])}


class Case(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        L = market(1, {2: '100.37', 3: '55', 4: '66', 5: '101.93', 6: '77'})
        S = market(-1, {2: '0.08516', 3: '0.05', 4: '0.06', 5: '0.08575', 6: '0.07'})
        e = 'ETHUSDT'
        cls.L, cls.S = staticmethod(L), staticmethod(S)
        (cls.long, cls.short, cls.restore, cls.skip, cls.stale, cls.gap, cls.gap2, cls.hist, cls.far) = paper(
            [snap(n, [(e, L)]) for n in (0, 2, 5)],
            [snap(n, [(e, S)]) for n in (0, 2, 5)],
            [snap(0, [(e, L)]), snap(6, [('SOLUSDT', L)]), snap(10, [(e, L)])],
            [snap(0, [(e, lambda n: '100')])],
            [snap(0, [(e, L)], late=M)],
            [snap(0, [(e, L)]), snap(97, [(e, L)])],
            [snap(0, [(e, L)]), snap(2, [(e, L)]), snap(100, [(e, L)])],
            [snap(n, [(e, L)], historical=True) for n in (0, 2, 5)],
            [snap(n, [(e, L)]) for n in (0, 2, 98)])

    def setUp(self):
        self.p = plan(self.long[0])
        self.r = result(self.long[2], self.p)
        self.c = [bar(self.L, n) for n in range(1, 7)]

    def one(self, p=None, c=None, r=None):
        rep = A.reconcile([self.p] if p is None else p, self.c if c is None else c,
                          [self.r] if r is None else r)
        self.assertEqual(rep['rejected'], [])
        self.assertEqual(len(rep['items']), 1)
        return rep['items'][0]

    def expect(self, item, verdict, *reasons):
        self.assertEqual((item['verdict'], item['reasons']), (verdict, sorted(reasons)))
        if verdict != 'confirmed':
            self.assertIsNone(item['pnl'])

    def test_long_and_short_different_prices(self):
        x = self.one()
        self.expect(x, 'confirmed')
        self.assertEqual((x['side'], self.r['row']['entry'], self.r['row']['exit']), (1, 100.37, 101.93))
        self.assertAlmostEqual(x['pnl']['net'], 1.413161303178, 9)      # 100(r-1)-0.07(1+r)
        p = plan(self.short[0])
        y = self.one([p], [bar(self.S, n) for n in (2, 5)], [result(self.short[2], p)])
        self.expect(y, 'confirmed')
        self.assertEqual(y['side'], -1)
        # Same prices as the published HQ-PAPER-01 table
        for k, v in dict(gross=-.69281, fees=.10035, slip=.04014, net=-.83330).items():
            self.assertAlmostEqual(y['pnl'][k], v, 5)

    def test_skip_and_stale_have_no_pnl(self):
        for st in (self.skip, self.stale):
            r = result(st[0], None)
            self.expect(self.one([], [], [r]), 'no_trade', r['row']['status'])
            other = copy.deepcopy(r)
            other['row']['now'] += 1
            self.expect(self.one([], [], [r, other]), 'error', 'conflicting_results')
            r['row']['net'] = 0
            self.expect(self.one([], [], [r]), 'error', 'no_trade_with_trade_fields')
        r = result(self.skip[0], None)
        rep = A.reconcile([self.p], self.c, [r])
        self.assertIn('no_trade_but_plan_exists', rep['items'][0]['reasons'])
        r['plan_sha256'] = A.digest(self.p['row'])
        self.expect(self.one(r=[r]), 'error', 'status_contradicts_plan')

    def test_break_and_restore(self):
        self.assertEqual([s['log'][0]['status'] for s in self.restore], ['planned', 'planned', 'closed'])
        x = self.one(r=[result(s, self.p) for s in self.restore])
        self.expect(x, 'confirmed')
        self.assertEqual(x['pnl'], self.one()['pnl'])
        x = self.one(r=[result(s, self.p) for s in self.long])       # planned, entered, closed
        self.expect(x, 'confirmed')
        self.assertEqual((x['copies'], x['distinct']), (3, 3))
        self.expect(self.one(r=[result(self.far[2], self.p)]), 'confirmed')  # entry left the window, exit has not

    def test_unfinished_and_gap(self):
        self.expect(self.one(r=[result(self.long[0], self.p)]), 'unprovable', 'status_planned')
        self.expect(self.one(r=[result(self.long[1], self.p)]), 'unprovable', 'status_entered')
        self.expect(self.one(r=[]), 'unprovable', 'no_result')
        for st in (self.gap[1], self.gap2[2]):
            r = result(st, self.p)
            self.assertEqual(r['row']['status'], 'gap')
            self.expect(self.one(r=[r]), 'unprovable', 'status_gap')  # candles exist, still no P&L
            r['last'] -= M
            self.expect(self.one(r=[r]), 'error', 'status_gap', 'status_too_early')

    def test_lost_entry_and_boolean_side(self):
        x = self.one(r=[result(self.long[1], self.p), result(self.gap[1], self.p)])
        self.expect(x, 'error', 'entry_lost', 'status_gap')
        self.p['row']['side'] = True
        rep = A.reconcile([self.p], [], [])
        self.assertEqual(rep['rejected'][0]['reason'], 'plan_side')

    def test_missing_minute_is_not_replaced(self):
        for n, k in ((2, 'entry'), (5, 'exit')):
            c = [b for b in self.c if b['open_time'] != T0 + (n - 1) * M]
            self.assertEqual(len(c), 5)
            self.expect(self.one(c=c), 'unprovable', 'missing_close_' + k)
        r = copy.deepcopy(self.r)
        r['row']['exit'] = 66                                         # neighbour minute
        x = self.one(r=[r])
        self.assertEqual(x['verdict'], 'error')
        self.assertIn('wrong_exit', x['reasons'])

    def test_wrong_pair(self):
        self.expect(self.one(c=[bar(self.L, n, 'SOLUSDT') for n in (2, 5)]), 'unprovable',
                    'missing_close_entry', 'missing_close_exit')
        self.r['row']['symbol'] = 'SOLUSDT'
        self.expect(self.one(), 'error', 'plan_changed_symbol')

    def test_changed_target_or_schedule(self):
        for k, v in (('exitAt', T0 + 6 * M), ('entryAt', T0 + 3 * M), ('side', -1), ('score', 1),
                     ('now', T0 + 1), ('historical', True), ('eligible', True)):
            r = copy.deepcopy(self.r)
            r['row'][k] = v
            x = self.one(r=[r])
            self.assertEqual(x['verdict'], 'error', k)
            self.assertIn('plan_changed_' + k, x['reasons'])
        self.r['row']['target'] = 105
        self.expect(self.one(), 'error', 'result_fields')
        self.p['row']['exitAt'] += M                                  # plan itself breaks the rule
        rep = A.reconcile([self.p], self.c, [])
        self.assertEqual(rep['rejected'], [{'input': 'plan', 'index': 0, 'reason': 'plan_schedule'}])

    def test_each_number_is_checked(self):
        for k in ('gross', 'fees', 'slip', 'net'):
            for c in (self.c, []):
                r = copy.deepcopy(self.r)
                r['row'][k] += 1e-6
                x = self.one(c=c, r=[r])
                self.assertEqual(x['verdict'], 'error')
                self.assertIn('arithmetic_' + k, x['reasons'])
        self.r['row']['entry'] = 100.38
        self.assertIn('wrong_entry', self.one()['reasons'])

    def test_repeat_and_contradiction(self):
        later = copy.deepcopy(self.r)
        later['recorded_at'] += M
        x = self.one(r=[self.r, later])
        self.expect(x, 'confirmed')
        self.assertEqual((x['copies'], x['distinct']), (2, 1))
        later['row']['net'] += .5
        self.expect(self.one(r=[self.r, later]), 'error', 'arithmetic_net', 'conflicting_results')
        gap = result(self.gap[1], self.p)
        x = self.one(r=[self.r, gap])
        self.assertEqual(x['verdict'], 'error')
        self.assertIn('conflicting_results', x['reasons'])
        back = result(self.long[1], self.p)
        back['last'] = self.r['last'] + M
        back['recorded_at'] += 9 * M
        self.expect(self.one(r=[self.r, back]), 'error', 'status_regressed')

    def test_binding_is_explicit(self):
        self.r['plan_sha256'] = None                                  # same pair and time is not enough
        rep = A.reconcile([self.p], self.c, [self.r])
        self.assertEqual([(x['verdict'], x['reasons']) for x in rep['items']],
                         [('unprovable', ['no_plan_reference']), ('unprovable', ['no_result'])])
        self.assertTrue(all(x['manual_link'] is None for x in rep['items']))
        self.r['plan_sha256'] = '0' * 64
        self.assertEqual(A.reconcile([self.p], self.c, [self.r])['items'][0]['reasons'], ['plan_not_found'])
        self.r['plan_sha256'], self.r['journal'] = A.digest(self.p['row']), 'other'
        self.assertEqual(A.reconcile([self.p], self.c, [self.r])['items'][0]['reasons'],
                         ['plan_from_other_journal'])
        self.r['manual_id'] = 'card-1'
        self.assertEqual(A.reconcile([self.p], self.c, [self.r])['rejected'][0]['reason'], 'result_envelope')

    def test_plan_must_precede_entry(self):
        late = dict(self.p, saved_at=self.p['row']['entryAt'])
        self.expect(self.one([late]), 'unprovable', 'plan_saved_after_entry')
        self.expect(self.one([late, self.p]), 'confirmed')            # first saved copy counts
        p = plan(self.hist[0])
        self.expect(self.one([p], r=[result(self.hist[2], p)]), 'unprovable', 'historical_plan')
        q = copy.deepcopy(self.p)
        q['row']['score'] += 1
        rep = A.reconcile([self.p, q], self.c, [self.r])
        self.assertEqual(rep['counts']['error'], 2)

    def test_candle_evidence(self):
        self.expect(self.one(c=self.c + self.c), 'confirmed')
        self.expect(self.one(c=self.c + [dict(self.c[4], close='101.94')]), 'unprovable', 'conflicting_close_exit')
        for k, v, why in (('received_at', self.c[4]['close_time'], 'close_premature'),
                          ('close_time', self.c[4]['close_time'] + 1, 'close_minute'),
                          ('close', 101.93, 'close_price'), ('close', '0', 'close_price'),
                          ('symbol', '<img>USDT', 'close_symbol')):
            rep = A.reconcile([self.p], self.c[:4] + [dict(self.c[4], **{k: v})], [self.r])
            self.assertEqual(rep['rejected'][0]['reason'], why)
            self.assertEqual(rep['items'][0]['reasons'], ['missing_close_exit'])

    def test_bad_records_do_not_stop_the_rest_or_leak(self):
        secret = 'SECRET-TEXT'
        rep = A.reconcile([None, {'journal': secret}, self.p], self.c, [[], secret, {'row': secret}, self.r])
        self.assertEqual((rep['counts']['confirmed'], len(rep['rejected'])), (1, 5))
        self.assertNotIn(secret, json.dumps(rep))
        for v in (float('nan'), float('inf'), 10**400, None, True, '1', [], {}):
            r = copy.deepcopy(self.r)
            r['row']['net'] = v
            self.assertEqual(self.one(r=[r])['verdict'], 'error')

    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            def run(*blobs):
                names = []
                for i, b in enumerate(blobs):
                    names.append(os.path.join(d, str(i)))
                    with open(names[-1], 'wb') as f:
                        f.write(b if type(b) is bytes else json.dumps(b).encode())
                p = subprocess.run([sys.executable, A.__file__, *names], capture_output=True, text=True)
                self.assertEqual(p.stderr, '')
                return p.returncode, json.loads(p.stdout)
            self.assertEqual(run([self.p], self.c, [self.r])[0], 0)
            self.assertEqual(run([self.p], self.c, [dict(self.r, journal='x')])[0], 1)
            for bad in (b'\xff', b'[' * 200000, b'[NaN]', b'[{"a":1,"a":2}]', b'{}'):
                code, out = run(bad, [], [])
                self.assertEqual((code, list(out)), (2, ['fatal']))

    def test_random_against_real_paper(self):
        rnd, jobs, want = random.Random(14), [], []
        for i in range(300):
            sign, dec = rnd.choice((1, -1)), rnd.randint(0, 8)
            base = 10 ** rnd.uniform(-dec / 2, 5)
            tail = {n: f'{max(base * rnd.uniform(.7, 1.4), 10**-dec):.{dec}f}' for n in range(1, 13)}
            f = market(sign, tail)
            stops = rnd.choice(((0, 2, 5), (0, 5), (0, 3, 7), (0, 12)))
            jobs.append([snap(n, [('ETHUSDT', f)]) for n in stops])
            want.append((sign, f))
        for (sign, f), states in zip(want, paper(*jobs)):
            p = plan(states[0])
            x = self.one([p], [bar(f, n) for n in range(1, 13)], [result(s, p) for s in states])
            self.expect(x, 'confirmed')
            self.assertEqual(x['side'], sign)


if __name__ == '__main__':
    unittest.main()
```

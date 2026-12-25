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
EXCLUSIONS = {'seriesConflicts', 'quoteConflicts'}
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


def valid_counts(row):
    if not EXCLUSIONS.intersection(row):
        return True  # Original plans retain their exact schema and digest.
    return (all(type(row.get(k)) is int and 0 <= row[k] < 2**53
                for k in ('checked','eligible',*EXCLUSIONS)) and
            row['quoteConflicts'] <= row['checked'] - row['eligible'] and
            (not row.get('historical') or row['quoteConflicts'] == 0))


def check_plan(p):
    need(type(p) is dict and set(p) == {'journal', 'saved_at', 'row'}, 'plan_envelope')
    need(type(p['journal']) is str and ID.fullmatch(p['journal']), 'plan_journal')
    r = p['row']
    need(type(r) is dict and set(r)-EXCLUSIONS == PLAN and valid_counts(r)
         and r['status'] == 'planned', 'plan_fields')
    need(ms(r['T']) and r['T'] % M == 0 and ms(p['saved_at']) and num(r['now']), 'plan_time')
    need(r['T'] <= r['now'] < r['T'] + M, 'plan_time')
    need(p['saved_at'] >= r['now'], 'plan_saved_before_scan')
    need(pair(r['symbol']), 'plan_symbol')
    need(type(r['side']) is int and r['side'] in (1, -1), 'plan_side')
    need(same(r['entryAt'], r['T'] + 2 * M) and same(r['exitAt'], r['T'] + 5 * M), 'plan_schedule')
    need(type(r['historical']) is bool, 'plan_fields')
    need(all(type(r[k]) is int for k in ('checked','eligible')), 'plan_fields')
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
    if not (set(row) == {'T','now','status'} if st == 'stale' else
            set(row)-EXCLUSIONS == SKIP and valid_counts(row)):
        return ['no_trade_with_trade_fields']
    now = row['now']
    if not num(now) or now > r['recorded_at'] or not (now >= row['T'] + M if st == 'stale' else row['T'] <= now < row['T'] + M):
        return ['no_trade_time']
    if st == 'skip' and not (same(row['eligible'], 0) and type(row['checked']) is int and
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
    if not valid_counts(row) or any(row.get(k) != p.get(k) for k in EXCLUSIONS):
        err.append('plan_changed_exclusions')
    names = set(row)-EXCLUSIONS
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
        seen = closes.get((p['symbol'], at), {})       # price -> first receipt on this clock
        if len(seen) > 1:
            gap.append('conflicting_close_' + k)
        elif not seen:
            gap.append('missing_close_' + k)
        else:
            price[k] = next(iter(seen))
            if seen[price[k]] > r['recorded_at']:
                gap.append('late_close_' + k)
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
            series = bars.setdefault(check_close(c), {})
            value = Fraction(c['close'])
            series[value] = min(series.get(value, c['received_at']), c['received_at'])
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
                err = [e for r in rs for e in no_trade(r)]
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
        # Duplicate rows still have independent observation and recording times.
        for r in rs:
            e, g, v = judge(plan, bars, r)
            err += e
            if r['recorded_at'] < plan['saved_at']:
                err.append('result_before_plan')
            gap += [x for x in g if x.startswith('late_close_')]
            if r['row']['status'] == status:
                gap += g
                pnl = v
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
        if any(x['row']['status'] in ('skip','stale') for x in groups.get((journal,plan['row']['T']),[])):
            err.append('plan_but_no_trade')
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

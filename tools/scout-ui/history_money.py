"""Read-only cost detail of confirmed results. Laboratory tool, not in the ZIP.

python3 -I -B history_money.py --closed PROFILE SHA=KIT [SHA=KIT ...]

The catalog runs unchanged except that its ONE verified read also hands over the
account rows it has just recomputed. Numbers appear only for a result confirmed by
exactly one supplied kit, and only after an independent recalculation here.
Exit code 0: answer. 2: refusal with no episodes and no numbers.
"""
import contextlib, io, json, sys
from hashlib import sha256
from pathlib import Path

CONTRACT = 'enot-scout-cost-detail/1'
CATALOG = '0a6207d19f1cf72ab62b40d08952ec59dda0037bf38dbd1eeebe6faa1336c30e'
INITIAL, FEE = 101, 1        # the only registered fixture rules; anything else is refused
ROLES = ('local', 'A', 'B')  # separate accounts, alternatives of one decision
KNOWN = ('closed', 'pass', 'capital', 'denied')
UNKNOWN = ('missing_exit', 'withheld')
FITS = {'совместимый план': 'plan', 'проверенный результат': 'result', 'проверенный отказ': 'refusal'}
UNITS = dict(money='synthetic_integer_unit', quantity='one_synthetic_unit', real_currency=None)
NOT_MODELLED = dict(funding=None, spread=None, slippage=None, state='not_modelled')
LIMIT = ('Синтетический учебный пример, не рыночные данные и не сделки. local, A и B — отдельные варианты одного '
         'решения со своим счётом, их нельзя складывать. net учитывает только комиссии примера: funding, спред и '
         'проскальзывание не моделировались и неизвестны. Все попытки используют один и тот же пример, поэтому '
         'повторы не являются независимыми наблюдениями, а число раскрытой попытки подсказывает исход нераскрытой')

ANCHOR = "    out['read'] = 'result' if store.read(name)[1] else 'plan'\n"
PROBE = r'''    checked = store.read(name)
    out['read'] = 'result' if checked[1] else 'plan'
    if checked[1]:
        report = checked[3]
        single = report['single_case']
        variants = report['entry_round']['variants'] if single else []
        out['money'] = dict(
            basis=report['ledger_basis'], initial=app.case.linked.INITIAL, fee=app.case.linked.FEE,
            roles=single and {role: dict(
                state=v['state'], net=v['net'], fees=v['fees'],
                rows=[{k: r[k] for k in ('key', 'action', 'before', 'after', 'locked', 'fee', 'net')} for r in v['ledger']],
                reserve=[s and dict(net=s['net'], fees=s['fees'],
                    rows=[{k: r[k] for k in ('key', 'action', 'before', 'after', 'locked', 'fee', 'net')}
                          for r in s['ledger'] if r['action'] in ('enter', 'exit')])
                    for s in (x['accounts'][role]['settled'] for x in variants)])
                for role, v in single['values'].items()})
'''


class Refused(Exception):
    pass


def need(ok, reason):
    if not ok:
        raise Refused(reason)


def catalog():
    """A private module made from exactly the pinned bytes, with one extended read."""
    path = Path(__file__).with_name('history_catalog.py')
    raw = path.read_bytes()
    need(sha256(raw).hexdigest() == CATALOG, 'Каталог не совпадает с закреплённым SHA-256')
    space = {'__name__': 'history_catalog', '__file__': str(path)}
    exec(compile(raw, str(path), 'exec'), space)
    need(space['CHILD'].count(ANCHOR) == 1, 'В каталоге нет ожидаемой точки чтения')
    space['CHILD'] = space['CHILD'].replace(ANCHOR, PROBE)
    return space


def whole(*values):
    return all(type(x) is int for x in values)


def blank(state):
    return dict(state=state, entry=None, exit=None, gross=None, fees=None, other_costs=None, net=None)


def account(role):
    """Recalculate one account from its rows. An unknown outcome carries no numbers at all."""
    need(type(role) is dict and role['state'] in KNOWN + UNKNOWN, 'Незнакомое состояние счёта')
    state, rows = role['state'], role['rows']
    if state in UNKNOWN:
        need(role['net'] is None, 'Неизвестный исход содержит итог')
        return blank(state)
    need(whole(role['net'], role['fees']), 'Итог или комиссии не целые')
    cash, price = INITIAL, dict(enter=None, exit=None)
    held, key, postings = 0, None, []
    fees = dict(enter=0, exit=0)
    for r in rows:
        need(whole(r['before'], r['after'], r['locked'], r['fee']) and r['before'] == cash
             and min(r['before'], r['after'], r['locked'], r['fee']) >= 0, 'Разрыв остатка счёта')
        need(type(r['key']) is list and len(r['key']) == 2
             and all(type(x) is str and x for x in r['key']), 'Неверный ключ сделки')
        cash, action = r['after'], r['action']
        if action == 'skip':
            need(r['fee'] == 0 and r['after'] == r['before'] and r['locked'] == held
                 and whole(r['net']) and r['net'] == 0, 'Пропуск изменил счёт')
            continue
        need(action in price and price[action] is None and r['fee'] == FEE, 'Неожиданная проводка или комиссия')
        if action == 'enter':
            need(price['exit'] is None, 'Вход после выхода')
            paid = r['before'] - r['after'] - r['fee']
            need(paid > 0 and r['locked'] == paid and r['net'] is None, 'Цена входа не сходится')
            held, key = paid, r['key']
        else:
            paid = r['after'] - r['before'] + r['fee']
            need(price['enter'] is not None and paid > 0 and r['locked'] == 0 and r['key'] == key
                 and whole(r['net']) and r['net'] == role['net'],
                 'Цена выхода не сходится')
            held = 0
        price[action], fees[action] = paid, r['fee']
        postings.append(r)
    traded = price['enter'] is not None
    need(traded == (price['exit'] is not None) == (state == 'closed'), 'Состояние не следует из проводок')
    gross = price['exit'] - price['enter'] if traded else 0
    total = sum(fees.values())
    need(total == role['fees'] and gross - total == role['net'] == cash - INITIAL, 'Расчёт итога не сходится')
    # The same decision settled with an entry reserve must agree, or the number is a choice of method.
    need(type(role['reserve']) is list, 'Нет варианта с резервом')
    expected = dict(net=role['net'], fees=role['fees'], rows=postings)
    # Equal totals alone are not evidence of the same execution: e.g. 60→68 and 70→78.
    # Canonical JSON also distinguishes bool from int in a reserve posting.
    def exact(x):
        return json.dumps(x, ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(',', ':'))
    if not role['reserve'] or any(exact(x) != exact(expected) for x in role['reserve']):
        return blank('basis_dependent')
    return dict(state=state, entry=price['enter'], exit=price['exit'], gross=gross,
                fees=dict(entry=fees['enter'], exit=fees['exit'], total=total),
                other_costs=dict(NOT_MODELLED), net=role['net'])


def detail(money):
    need(type(money) is dict and money['basis'] == 'retrospective'
         and whole(money['initial'], money['fee']) and (money['initial'], money['fee']) == (INITIAL, FEE),
         'Незнакомые правила примера')
    roles = money['roles']
    if roles is None:
        return {role: blank('outcome_unproven') for role in ROLES}
    need(type(roles) is dict and set(roles) == set(ROLES), 'Незнакомый набор счетов')
    return {role: account(roles[role]) for role in ROLES}


def episode(row):
    """Only one confirming kit and a result open the numbers; nothing else leaves this function."""
    need(all(k['state'] != 'комплект не опознан' for k in row['kits']), 'Комплект не опознан')
    fits = [k for k in row['kits'] if k['state'] in FITS]
    kind = 'ambiguous' if len(fits) > 1 else FITS[fits[0]['state']] if fits else 'unconfirmed'
    out = dict(id=row['id'], evidence=kind, kit=None, detail='not_applicable', accounts=None)
    if kind in ('ambiguous', 'unconfirmed'):
        return out
    need(row['fit'] == fits[0]['sha'], 'Выбор комплекта противоречив')
    out['kit'] = row['fit']
    if kind == 'result':
        try:
            out.update(accounts=detail(fits[0]['raw']['money']), detail='recalculated')
        except (Refused, LookupError, TypeError):
            out['detail'] = 'not_reconciled'
    return out


def run(home, specs):
    space = catalog()
    load = space['load_kit']
    def checked(spec):
        sha, data = load(spec)
        need(data is not None, 'Нужны только опознанные комплекты SHA=KIT')
        return sha, data
    need(bool(specs), 'Нужны только опознанные комплекты SHA=KIT')
    for spec in specs:
        checked(spec)
    # The catalog reloads kits during inspection; fail even when there are zero IDs.
    space['load_kit'] = checked
    stream = io.StringIO()
    with contextlib.redirect_stdout(stream):
        code = space['main'](home, specs, closed=True)
    answer = json.loads(stream.getvalue())
    need(code == 0 and answer['observed_same'] is True, 'Каталог отказал: источник недоступен или изменился')
    return dict(precondition=answer['precondition'], episodes=[episode(r) for r in answer['episodes']])


def main(args):
    def emit(code, **values):
        print(json.dumps(dict(contract=CONTRACT, synthetic=True, **values), ensure_ascii=False, indent=1))
        return code

    if len(args) < 3 or args[0] != '--closed' or any(not x.strip() or x.startswith('-') for x in args[1:]):
        return emit(2, episodes=[], error='usage: history_money.py --closed PROFILE SHA=KIT [SHA=KIT ...]')
    try:
        return emit(0, units=UNITS, basis='retrospective', limit=LIMIT, **run(args[1], args[2:]))
    except Refused as error:
        reason = str(error)
    except (OSError, ValueError, LookupError, TypeError, RecursionError):
        reason = 'Источник или ответ каталога не подходит для безопасного чтения'
    return emit(2, episodes=[], error=reason)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='backslashreplace')
    if not sys.flags.isolated:
        print('{"contract": "%s", "synthetic": true, "episodes": [], "error": "Run with: python3 -I -B"}' % CONTRACT)
        raise SystemExit(2)
    raise SystemExit(main(sys.argv[1:]))

"""One readable page: every visible attempt, and money only where it is proven.

py -3 -I -B history_cost_report.py --out NEW.html --closed PROFILE SHA=KIT [SHA=KIT ...]

Run from the unpacked ZIP: its manifest must name exactly the pinned programs. history_page.py checks
the destination and publishes; NEW.html appears complete or not at all.
One catalog run feeds both the counts and the cost detail: one snapshot, one read per ID and kit.
Exit code 0: report written. 2: refused, no file. 3: writing failed, no file.
Laboratory form, page on stdout and no manifest check: the same without --out NEW.html.
There 2 is a refusal page and 3 an incomplete one; keep a redirected file outside PROFILE.
Integrity only: this file is the trust root, a replaced copy of it is not detected.
"""
import sys

if __name__ == '__main__' and not sys.flags.isolated:
    # Without -I a stray json.py beside this file would run before any check.
    sys.stderr and sys.stderr.write('Отчёт не создан. Нужен запуск с ключами -I -B\n')
    raise SystemExit(2)

import contextlib, io, json, types
from hashlib import sha256
from pathlib import Path

PINNED = {
    'history_money.py': '531a4b5928f0a0cbe3df36b2ab062f8feb5b41a5166284ece4611b5e57ee31d4',   # pins the catalog
    'history_report.py': 'b74cc0240ea75aa2cd45977b13b138610a0d265b58ad896824bcb276a128815c',
    'history_page.py': 'bb58423f29c2be7fd90f53821b3dc4abf53fcc81f64747863125ccdc50cac085'}
SAVE_USAGE = 'Формат команды: history_cost_report.py --out НОВЫЙ.html --closed PROFILE SHA=KIT [SHA=KIT ...]'
USAGE = 'Формат команды: history_cost_report.py --closed PROFILE SHA=KIT [SHA=KIT ...]'
CONTRACT = 'enot-scout-cost-detail/1'
UNITS = dict(money='synthetic_integer_unit', quantity='one_synthetic_unit', real_currency=None)
OTHER = dict(funding=None, spread=None, slippage=None, state='not_modelled')
ROLES = {'local': 'Енот', 'A': 'Лидер оборота', 'B': 'Полный отказ'}
TRADED = {'closed': 'Позиция закрыта'}
IDLE = {'pass': 'Без покупки', 'capital': 'Не хватило свободных денег, покупки не было',
        'denied': 'Вход не разрешён, покупки не было'}
UNKNOWN = {'missing_exit': 'нет подтверждённой цены выхода', 'withheld': 'выход запрещён, позиция могла остаться',
           'outcome_unproven': 'исход не доказан', 'basis_dependent': 'итог зависит от способа расчёта'}


class Refused(Exception):
    pass


def need(ok, reason):
    if not ok:
        raise Refused(reason)


def pinned(name, **given):
    """A private module made from exactly the checked bytes."""
    path = Path(__file__).resolve().with_name(name)
    raw = path.read_bytes()
    need(sha256(raw).hexdigest() == PINNED[name], f'Файл программы изменён: {name}')
    made = types.ModuleType(name[:-3])
    made.__dict__.update(given, __file__=str(path))
    exec(compile(raw, str(path), 'exec'), made.__dict__)
    return made


def observe(home, specs):
    """Run the catalog once. Return its rules, its exact answer and the cost detail made from that same answer."""
    money = pinned('history_money.py')
    space, seen = money.catalog(), []
    real = space['main']

    def once(*args, **kwargs):
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            code = real(*args, **kwargs)
        seen.append(stream.getvalue())
        sys.stdout.write(seen[-1])      # history_money parses the very same text
        return code

    space['main'] = once
    money.catalog = lambda: space
    try:
        cost = dict(contract=money.CONTRACT, synthetic=True, units=money.UNITS, basis='retrospective',
                    limit=money.LIMIT, **money.run(home, specs))
    except money.Refused as error:
        raise Refused(str(error)) from None
    need(len(seen) == 1, 'Каталог должен был выполниться ровно один раз')
    return types.SimpleNamespace(**space), seen[0], cost


def shape(value, keys):
    need(type(value) is dict and value.keys() == set(keys.split()), 'Детализация расходов: состав полей не по схеме')
    return value


def same(value, expected):
    """Equality that also tells 0 from False and 1 from 1.0."""
    return json.dumps(value, sort_keys=True) == json.dumps(expected, sort_keys=True)


def account(a):
    """Check one account of the contract again. A contradiction refuses the whole page."""
    shape(a, 'state entry exit gross fees other_costs net')
    state, numbers = a['state'], [a[k] for k in ('entry', 'exit', 'gross', 'fees', 'other_costs', 'net')]
    need(type(state) is str and state in {**TRADED, **IDLE, **UNKNOWN}, 'Детализация расходов: незнакомое состояние счёта')
    if state in UNKNOWN:
        need(numbers == [None] * 6, 'Детализация расходов: неизвестный исход содержит числа')
        return
    fees = shape(a['fees'], 'entry exit total')
    need(same(a['other_costs'], OTHER), 'Детализация расходов: незнакомые прочие расходы')
    traded = [a['entry'], a['exit']] if state in TRADED else []
    need(all(type(x) is int for x in (*traded, a['gross'], a['net'], *fees.values())),
         'Детализация расходов: число не целое')
    if traded:
        right = min(traded) > 0 and min(fees['entry'], fees['exit']) > 0 and a['gross'] == a['exit'] - a['entry']
    else:
        right = a['entry'] is a['exit'] is None and a['gross'] == fees['entry'] == fees['exit'] == 0
    need(right and fees['total'] == fees['entry'] + fees['exit'] and a['net'] == a['gross'] - fees['total'],
         'Детализация расходов: числа противоречат друг другу')


def join(report, answer, cost):
    """Return (answer, rows, counts, accounts by ID) or refuse. Both inputs come from one catalog run."""
    out = json.loads(answer, object_pairs_hook=report.unique, parse_constant=report.constant)
    for row in out.get('episodes', []):
        for kit in row['kits']:
            need(kit['raw'] is not None, 'Программа чтения не ответила по части записей')
            need(kit['raw'].pop('money', None) is None or kit['raw']['read'] == 'result',
                 'Проводки есть там, где нет прочитанного результата')
    out, rows, counts = report.check(json.dumps(out, ensure_ascii=False).encode('utf-8'))

    shape(cost, 'contract synthetic units basis limit precondition episodes')
    need(cost['contract'] == CONTRACT and cost['synthetic'] is True and same(cost['units'], UNITS)
         and cost['basis'] == 'retrospective' and cost['precondition'] == out['precondition']
         and type(cost['limit']) is str and type(cost['episodes']) is list,
         'Детализация расходов: незнакомый договор или единица')
    need(len(cost['episodes']) == len(rows), 'Детализация расходов относится к другому списку записей')
    # Recalculate from the exact in-memory catalog answer, not a second scan.
    # The category renderer needed a money-free copy, so parse the same bytes again.
    money = pinned('history_money.py')
    source = json.loads(answer, object_pairs_hook=report.unique, parse_constant=report.constant)
    accounts = {}
    for (row, kind, _), e, raw in zip(rows, cost['episodes'], source['episodes']):
        shape(e, 'id evidence kit detail accounts')
        need((e['id'], e['evidence'], e['kit']) == (row['id'], kind, row['fit']),
             'Детализация расходов не совпадает с записью каталога')
        need(e['detail'] in (('recalculated', 'not_reconciled') if kind == 'result' else ('not_applicable',))
             and (e['accounts'] is not None) == (e['detail'] == 'recalculated'),
             'Детализация расходов противоречит статусу записи')
        if e['accounts'] is not None:
            for a in shape(e['accounts'], ' '.join(ROLES)).values():
                account(a)
            accounts[row['id']] = e['accounts']
        try:
            expected = money.episode(raw)
        except money.Refused as error:
            raise Refused(f'Детализация расходов: {error}') from None
        need(same(e, expected), 'Детализация расходов не следует из проводок того же ответа каталога')
    return out, rows, counts, accounts


LINES = ('Цена входа', 'Цена выхода', 'До комиссий', 'Комиссия входа', 'Комиссия выхода', 'Комиссии вместе', 'После комиссий')
STYLE = '''.money{margin-top:8px}.money th,.money td{padding:6px 8px}.money caption{padding:4px 0}.money tr:last-child{font-weight:700}
@media(max-width:600px){.list,.list>caption,.list>tbody,.list>tbody>tr,.list>tbody>tr>*{display:block;width:auto}.list>thead{display:none}
.list>tbody>tr{margin-bottom:12px}.money,.folders{font-size:12px}}'''


def column(a):
    """State and seven amounts of one account. An unknown outcome has a word in every cell, never a digit."""
    state = a['state']
    if state in UNKNOWN:
        return [f'<b>Неизвестно</b>: {UNKNOWN[state]}. Это не ноль.'] + ['неизвестно'] * 7
    fees = a['fees']
    prices = [a['entry'], a['exit']] if state in TRADED else ['не было'] * 2
    return [{**TRADED, **IDLE}[state], *prices, a['gross'], fees['entry'], fees['exit'], fees['total'], a['net']]


def money_table(accounts):
    head = ''.join(f'<th scope="col">{role} · {name}</th>' for role, name in ROLES.items())
    columns = [column(accounts[role]) for role in ROLES]
    body = ''.join(f'<tr><th scope="row">{label}</th>' + ''.join(f'<td>{x}</td>' for x in cells) + '</tr>\n'
                   for label, *cells in zip(('Состояние', *LINES), *columns))
    return ('<table class="money"><caption>Условные учебные единицы. Три отдельных счёта, их нельзя складывать.</caption>'
            f'<thead><tr><th scope="col">Вариант</th>{head}</tr></thead><tbody>\n{body}</tbody></table>')


def page(report, out, rows, counts, accounts, limit):
    text, acc = report.text, out['accounting']
    tiles = ''.join(f'<div><dt>{report.KINDS[k][0]}</dt><dd>{n}</dd></div>' for k, n in counts.items())
    folders = ''.join(f'<tr><th scope="row">{name}</th><td>{text(s["state"])}</td><td>{s["ids"]}</td>'
                      f'<td>{s["other"]}</td><td>{s["system"]}</td></tr>' for name, s in acc['sections'].items())
    reasons = ''.join(f'<li>{text(x)}</li>' for x in acc['reasons'])
    body = ''
    for row, kind, fits in rows:
        meaning = report.KINDS[kind][2]
        cash = '<p>Деньги не показаны.</p>'
        if kind == 'result':
            meaning = 'Запись с результатом подтверждена.'
            cash = (money_table(accounts[row['id']]) if row['id'] in accounts else
                    '<p><b>Деньги неизвестны.</b> Проводки не сошлись при пересчёте, числа скрыты. Это не ноль.</p>')
        shas = ''.join(f"<p>Подходит <code>{k['sha']}</code></p>" for k in fits)
        body += (f'<tr class="{kind}"><th scope="row"><code>{row["id"]}</code></th>'
                 f'<td><b>{report.KINDS[kind][1]}</b><p>{meaning}</p></td>'
                 f'<td>{report.basis(row, kind, fits)}{shas}{cash}</td></tr>\n')
    table = f'''<table class="list"><caption>Каждый видимый ID показан один раз, в порядке каталога.</caption>
<thead><tr><th scope="col" class="id">ID попытки</th><th scope="col" class="id">Статус</th><th scope="col">Основание и деньги</th></tr></thead>
<tbody>
{body}</tbody></table>''' if rows else '<p class="box warn">Видимых записей нет. Это не доказывает, что попыток не было.</p>'
    return f'''<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>История попыток и расходы · Енот «Разведчик»</title>
<style>{report.STYLE}
{STYLE}</style></head>
<body><main>
<h1>История попыток и расходы</h1>
<p class="muted">Учебный контур Разведчика. Синтетический пример, не рынок и не сделки.</p>
<p>Видимых ID: <b>{len(rows)}</b>. Каждый входит ровно в одно из пяти чисел. <a href="#list">Перейти к списку</a></p>
<dl>{tiles}</dl>
<div class="box warn"><p><b>Что значат деньги.</b> {text(limit)}.</p>
<p>Общей суммы по попыткам нет намеренно. Числа показаны, только если запись подтвердила ровно одна версия программы и пересчёт сошёлся.</p></div>
<div class="box warn"><p><b>Чего отчёт не доказывает.</b> {text(acc['limit'])}.</p>
<p>Количества и деньги получены за один проход по одной копии папки. Папку сверили до и после и не увидели разницы, но это не мгновенный снимок. Что в неё никто не писал, подтверждает только тот, кто запускал отчёт. Сохранённая страница сама ничего не доказывает.</p></div>
<h2>Состояние папок</h2>
<div class="box"><p><b>{text(acc['status'][0].upper() + acc['status'][1:])}.</b> Это только о папках. Записи подтверждает программа, её ответы в списке ниже.</p>{f'<ul>{reasons}</ul>' if reasons else ''}
<table class="folders"><caption>Посторонние объекты посчитаны, но не проверялись. В корне папки их {acc['other_in_root']}.</caption>
<thead><tr><th scope="col">Раздел</th><th scope="col">Состояние</th><th scope="col">ID</th><th scope="col">Посторонние</th><th scope="col">Системные</th></tr></thead>
<tbody>{folders}</tbody></table></div>
<h2 id="list" tabindex="-1">Список попыток</h2>
{table}
</main></body></html>
'''


def build(args):
    """Return (0, complete page) or raise Refused."""
    need(len(args) >= 3 and args[0] == '--closed'
         and all(x.strip() and not x.startswith('-') for x in args[1:]), USAGE)
    rules, answer, cost = observe(args[1], args[2:])
    report = pinned('history_report.py', c=rules)
    try:
        return 0, page(report, *join(report, answer, cost), cost['limit'])
    except report.Refused as error:
        raise Refused(str(error)) from None
    except (ValueError, TypeError, LookupError, AttributeError, RecursionError):
        raise Refused('Ответ каталога не соответствует схеме') from None


def package(writer, before=None):
    """Verify one release; the second verification must see the exact first manifest and root."""
    home = Path(__file__).resolve().parent
    manifest = home / 'manifest.json'
    root = home / 'history_cost_report.py'
    def stamp():
        need(not manifest.is_symlink() and manifest.is_file(), 'Комплект не прошёл сверку: манифест отсутствует или является ссылкой')
        need(not root.is_symlink() and root.is_file(), 'Комплект не прошёл сверку: файл отчёта отсутствует или является ссылкой')
        return manifest.read_bytes(), sha256(root.read_bytes()).hexdigest()

    try:
        identity = stamp()
        need(before is None or identity == before, 'Комплект изменился между начальной и заключительной сверками')
        files = writer.program(home)    # pinned bytes only, nothing is run yet
        pins = {**writer.PINNED, **PINNED, 'history_cost_report.py': identity[1]}
        entries = writer.module('manifest_check', files['manifest_check.py']).verify_manifest(home)
        # Check that the verified mapping described the bytes held at both ends
        # of this verification, rather than a different (also valid) manifest.
        need(identity == stamp() and entries == json.loads(identity[0]),
             'Комплект изменился во время сверки')
    except (OSError, ValueError, RecursionError) as error:
        raise Refused(f'Комплект не прошёл сверку: {error}') from None
    for name, digest in pins.items():
        need(entries.get(name) == digest, f'Манифест не совпадает с закреплённым SHA-256: {name}')
    return identity


def main(args):
    # history_page.py already knows how to publish one new file, or to write one page completely.
    writer = pinned('history_page.py')
    writer.Refused, writer.SAVE_USAGE = Refused, SAVE_USAGE
    if args[:1] != ['--out']:
        writer.build = build
        return writer.main(args if args[:1] == ['--closed'] else [])

    def whole(given, own):
        made = build(given[2:])         # without --package HOME: the pins are already here
        package(writer, initial)        # the same release, not just any valid release
        return made

    writer.build = whole
    try:
        writer.gate(args, '--out', SAVE_USAGE)
        initial = package(writer)       # before any look at the profile, the kits or the destination
    except Refused as error:
        writer.say('stderr', f'Отчёт не создан. {error}')
        return 2
    except (Exception, KeyboardInterrupt) as error:
        writer.say('stderr', f'Отчёт не создан. Проверка прервана ошибкой {type(error).__name__}')
        return 2
    return writer.main(args)


if __name__ == '__main__':
    if sys.stdout is None and sys.argv[1:2] != ['--out']:
        raise SystemExit(3)
    try:
        raise SystemExit(main(sys.argv[1:]))
    except (Refused, OSError) as error:
        sys.stderr and sys.stderr.write(f'Отчёт не создан. {error}\n')
        raise SystemExit(2)

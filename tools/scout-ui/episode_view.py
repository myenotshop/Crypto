"""One saved screen of one confirmed episode: its plan, or separately its outcome.

py -3 -I -B tools/scout-ui/episode_view.py --out NEW.html --id ID --phase plan|outcome --closed PROFILE SHA=KIT [SHA=KIT ...]

The catalog copies the closed profile and lets the matching build read that ID. That reader draws the
screen again from the journal and compares it byte for byte with the saved one; only then are the saved
bytes taken from the same private copy. NEW.html is those bytes plus one marked notice, nothing else.
With --phase plan no part of the outcome is written or printed, only whether one is saved.
Exit code 0: page written. 2: refused, no file. 3: writing failed.
Developer tool, not in the ZIP. This file is the trust root, a replaced copy of it is not detected.
"""
import sys

if __name__ == '__main__' and not sys.flags.isolated:
    # Without -I a stray json.py beside this file would run before any check.
    sys.stderr and sys.stderr.write('Экран не создан. Нужен запуск с ключами -I -B\n')
    raise SystemExit(2)

import contextlib, io, json, os, re, types
from hashlib import sha256
from html import escape
from html.parser import HTMLParser
from pathlib import Path

HERE = Path(__file__).resolve().parent
PINNED = {'history_money.py': '531a4b5928f0a0cbe3df36b2ab062f8feb5b41a5166284ece4611b5e57ee31d4',    # pins the catalog
          'history_page.py': '5357fb37e375eae674b0fa0df1dc9c103f5d821d2746cc270e8af0dd70db78ad'}     # pins manifest_check
USAGE = 'Формат команды: episode_view.py --out НОВЫЙ.html --id ID --phase plan|outcome --closed PROFILE SHA=KIT [SHA=KIT ...]'
BEGIN, END = '<!--enot-view-->', '<!--/enot-view-->\n'
ANCHOR = '<main>\n<header>'
CSP = "default-src 'none'; style-src 'unsafe-inline'"
TAGS = set('''html meta title style main header div h1 h2 h3 strong b br section p small article footer span ul li
table caption thead tbody tr th td svg g path polyline circle text rect line'''.split())
ATTRS = set('''lang charset name content http-equiv class viewbox role aria-label scope colspan d stroke stroke-width
stroke-dasharray stroke-linejoin stroke-linecap fill points cx cy r x y x1 x2 y1 y2 rx width height transform opacity
font-family font-size font-weight text-anchor data-symbol data-count data-seq data-qty data-ms'''.split())

# Added to the pinned child after store.read(name) succeeded. A plan request replaces the money probe
# altogether, so the outcome never leaves the reader's process.
SHOWN = r'''
    def shown(step, file):
        screen = folder / step / 'screen'
        raw, receipt = (screen / file).read_bytes(), json.loads((screen / 'receipts.json').read_bytes())
        if receipt['files'][file] != app.digest(raw) or receipt['decision'] != checked[0]:
            raise Blocked('screen')
        return raw.decode('utf-8')
    out['plan'] = shown('plan', 'before.html')
'''
PLAN = "    checked = store.read(name)\n    out['read'] = 'result' if checked[1] else 'plan'\n" + SHOWN
OUTCOME = SHOWN + r'''
    if checked[1]:
        out.update(outcome=shown('outcome', 'after.html'), pin=checked[0], result=checked[1])
'''


class Refused(Exception):
    pass


def need(ok, reason):
    if not ok:
        raise Refused(reason)


def load(name):
    """A private module made from exactly the checked bytes."""
    path = HERE / name
    try:
        raw = None if path.is_symlink() or not path.is_file() else path.read_bytes()
    except OSError:
        raw = None
    need(raw is not None and sha256(raw).hexdigest() == PINNED[name], f'Файл программы отсутствует или изменён: {name}')
    made = types.ModuleType(name[:-3])
    made.__file__ = str(path)
    exec(compile(raw, str(path), 'exec'), made.__dict__)
    made.Refused = Refused
    return made


def parse(args):
    need(len(args) >= 9 and args[0:7:2] == ['--out', '--id', '--phase', '--closed'], USAGE)
    # --closed has no value: PROFILE follows it.
    out, name, phase, home, specs = args[1], args[3], args[5], args[7], args[8:]
    need(all(x.strip() and not x.startswith('-') for x in (out, home, *specs)), USAGE)
    need(phase in ('plan', 'outcome'), 'Фаза должна быть plan или outcome')
    return out, name, phase, home, specs


def inside(path, roots):
    """Is this folder one of the roots or below one? Compared by identity, not by spelling."""
    return any(os.path.samestat(os.stat(p), os.stat(root)) for p in (path, *path.parents) for root in roots)


def protected(path):
    """Do not write in a recognised profile or sample, even when only a child is being read."""
    return any(p.name.casefold() == 'enot-m1-v01' or os.path.lexists(p / 'SAMPLE.json')
               or sum(os.path.lexists(p / part) for part in ('sessions', 'receipts', 'disclosures')) >= 2
               for p in (path, *path.parents))


def place(page, catalog, checker, name, sources, base):
    """A new .html name in an existing, link-free folder outside everything that is read."""
    path = Path(name)
    try:
        parent = catalog.checked_root(path.parent)
        need(not inside(parent, [*sources, base]), 'Экран нельзя сохранять внутри профиля, комплекта или папки программы')
    except (OSError, ValueError):
        raise Refused('Папка назначения недоступна или путь к ней проходит через ссылку') from None
    need(not protected(parent),
         'Экран нельзя сохранять в рабочей папке Enot-M1-v01, профиле или внутри учебного образца')
    return page.destination(str(parent / path.name), sources, checker.html_name)


def observe(money, space, name, phase, home, specs):
    """One catalog run in which only the wanted episode is read. Return its row, or None."""
    source = space['CHILD']
    need(source.count(money.PROBE) == 1, 'В каталоге нет ожидаемой точки чтения')
    space['CHILD'] = source.replace(money.PROBE, PLAN if phase == 'plan' else money.PROBE + OUTCOME)
    read, load_kit = space['ask'], space['load_kit']

    def known(spec):
        sha, data = load_kit(spec)
        need(data is not None, 'Нужны только опознанные комплекты SHA=KIT')
        return sha, data

    for spec in specs:
        known(spec)
    space['load_kit'] = known
    space['ask'] = lambda code, copy, other: read(code, copy, other) if other == name else None
    stream = io.StringIO()
    with contextlib.redirect_stdout(stream):
        code = space['main'](home, specs, closed=True)
    answer = json.loads(stream.getvalue())
    need(code == 0 and answer['observed_same'] is True, 'Каталог отказал: профиль недоступен или изменился')
    return next((row for row in answer['episodes'] if row['id'] == name), None)


NOT_ZERO = 'Экран и суммы не показаны. Это не ноль и не вывод о результате'
RECORDS = {'неполная': 'запись неполная, например раскрытие прервано', 'повреждённая': 'запись не совпадает со своими квитанциями',
           'целая': 'папки целы, но указанные версии программы её не подтвердили', 'неизвестно': 'вид записи не распознан'}


def confirmed(money, row, phase):
    """The answer of the only build that confirmed the record, or the reason why there is none."""
    need(row is not None, 'Такого ID в этой папке нет. Это не доказывает, что попытки не было')
    found = money.episode(row)
    kind, fits = found['evidence'], [k for k in row['kits'] if k['state'] in money.FITS]
    need(kind != 'ambiguous', 'Запись подтверждают сразу несколько указанных версий, выбрать одну нельзя: '
         + ', '.join(k['sha'] for k in fits) + f'. {NOT_ZERO}')
    # A timeout or blocked reader is not proof of incompatibility. In particular,
    # a missing answer from a byte-identical twin must not resolve ambiguity.
    need(all(k['raw'] is not None and not k['raw']['future'] and not k['raw']['writes']
             for k in row['kits']), f'Не все указанные программы чтения ответили без блокировки. {NOT_ZERO}')
    if kind == 'unconfirmed':
        raise Refused(f'Неизвестно: {RECORDS[row["record"]]}. {NOT_ZERO}')
    got = fits[0]['raw']
    need(kind != 'refusal', f'Это проверенный отказ ({got["refusal"]}), подтверждённой пары «план и исход» у него нет. '
         f'{NOT_ZERO}')
    need(phase == 'plan' or kind == 'result', f'План подтверждён, исход ещё не раскрыт. {NOT_ZERO}')
    if phase == 'outcome':
        need(found['detail'] == 'recalculated', f'Проводки не сошлись при пересчёте. {NOT_ZERO}')
        need(not {'basis_dependent', 'outcome_unproven'} & {a['state'] for a in found['accounts'].values()},
             f'Исход не доказан или зависит от способа расчёта. {NOT_ZERO}')
    return got, found


# Newer builds say on the card why a known total is zero.
ZERO = {'closed': '0 · сделка', 'pass': '0 · без входа', 'capital': '0 · мало средств', 'denied': '0 · вход запрещён'}


class Static(HTMLParser):
    """A second barrier: even confirmed bytes are shown only if they are plain static markup."""
    def __init__(self, text):
        super().__init__()
        self.ok, self.policy = True, []
        self.feed(text)
        self.close()

    def handle_starttag(self, tag, attrs):
        given = dict(attrs)
        self.ok &= tag in TAGS and given.keys() <= ATTRS and len(given) == len(attrs)
        if 'http-equiv' in given:
            self.policy.append((given['http-equiv'], given.get('content')))


def screen(got, found, phase):
    """The saved text, checked again here: static, of the right phase, and with the recalculated totals."""
    text = got[phase]
    checked = Static(text)
    need(checked.ok and checked.policy == [('Content-Security-Policy', CSP)] and text.count(ANCHOR) == 1
         and BEGIN not in text and END not in text, 'Сохранённый экран содержит непредусмотренную разметку')
    ending = 'Исход не раскрыт' if phase == 'plan' else f'Срез {got["pin"]}<br>Исход {got["result"]}'
    need(text.count(f'<br>{ending}<br>') == 1, 'Сохранённый экран относится к другой фазе или записи')
    if phase == 'outcome':
        totals = re.findall(r'<p class="(?:good|bad)?"><strong>([^<]*)</strong></p>', text)
        need(len(totals) == 3, 'На сохранённом экране нет трёх итогов')
        for role, total in zip(('local', 'A', 'B'), totals):
            state, net = (found['accounts'][role][k] for k in ('state', 'net'))
            need(total in (('Итог неизвестен',) if net is None else (f'{net:+d} чистыми',) if net
                           else ('0 чистыми', ZERO.get(state))), 'Итог на сохранённом экране не совпал с пересчётом')
    return text


def notice(name, sha, phase, got):
    plan = sha256(got['plan'].encode()).hexdigest()
    rows = [f'Эпизод <b>{escape(name)}</b>. Учебные придуманные цены, не рынок и не сделки.']
    if phase == 'plan':
        title = 'Просмотр сохранённого плана'
        rows += ['Это экран, записанный до исхода. '
                 + ('Исход этого эпизода сохранён, но в этот файл не входит. Откройте его отдельно.'
                    if got['read'] == 'result' else 'Исход этого эпизода ещё не раскрыт.'),
                 f'SHA-256 экрана плана: {plan}']
    else:
        title = 'Просмотр сохранённого исхода'
        rows += ['План и исход подтверждены как одна запись. «Итог неизвестен» не означает ноль.',
                 f'SHA-256 экрана плана этого эпизода: {plan}',
                 f'SHA-256 экрана исхода: {sha256(got["outcome"].encode()).hexdigest()}']
    rows += [f'Подтвердила версия программы {escape(sha)}.',
             'Ниже сохранённая страница без изменений. Команды и кнопки, которые в ней названы, здесь выполнять не нужно. '
             'Сам этот файл ничего не доказывает: проверка была только в момент его создания.']
    return (f'{BEGIN}<section class="alert" style="margin-bottom:12px"><h2>{title}</h2>'
            + ''.join(f'<p style="overflow-wrap:anywhere">{x}</p>' for x in rows) + f'</section>{END}')


def main(args):
    say = lambda stream, text: getattr(sys, stream) and getattr(sys, stream).write(text + '\n')
    writing = False
    try:
        out, name, phase, home, specs = parse(args)
        money, page = load('history_money.py'), load('history_page.py')
        say = page.say
        checker = page.module('manifest_check', page.checked(HERE / 'manifest_check.py', page.PINNED['manifest_check.py']))
        space = money.catalog()
        catalog = types.SimpleNamespace(**space)
        need(catalog.EPISODE.fullmatch(name), 'ID записан неверно, нужен вид 20260101-120000-0123456789')
        base = HERE.parent.parent if HERE.parts[-2:] == ('tools', 'scout-ui') else HERE
        try:
            root = catalog.checked_root(home)
            sources = [root, HERE, *(catalog.checked_root(x.partition('=')[2]) for x in specs)]
            temp = catalog.temp_workspace(root)
            need(not inside(temp, [*sources, base]) and not protected(temp),
                 'Папка временных файлов лежит внутри профиля, образца, комплекта или папки программы')
        except (OSError, ValueError):
            raise Refused('Профиль, комплект или папка временных файлов недоступны либо путь к ним проходит через ссылку') from None
        where = page, catalog, checker, out, sources, base
        target = place(*where)
        got, found = confirmed(money, observe(money, space, name, phase, str(root), specs), phase)
        text = screen(got, found, phase)
        note = notice(name, found['kit'], phase, got)
        data = text.replace(ANCHOR, '<main>\n' + note + '<header>').encode('utf-8')
        need(place(*where) == target, 'Путь назначения изменился во время проверки')
        writing = True
        page.publish(target, data)
    except Refused as error:
        say('stderr', f'Экран не создан. {error}.')
        return 2
    except (Exception, KeyboardInterrupt) as error:
        say('stderr', f'Экран не {"записан" if writing else "создан"}. Прервано ошибкой {type(error).__name__}.')
        return 3 if writing else 2
    say('stdout', f'Экран создан: {target}\nID: {name}\nФаза: {phase}\nВерсия программы: {found["kit"]}\n'
                  f'SHA-256 сохранённого экрана: {sha256(text.encode()).hexdigest()}\nSHA-256 файла: {sha256(data).hexdigest()}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))

"""Developer tool: one new folder with a clearly synthetic training history for trying the cost report.

py -3 -I -B tools/scout-ui/sample_kit.py --kit SHA FOLDER --kit SHA FOLDER --out NEW_FOLDER

Each FOLDER holds tools/enot-eval and tools/brain02 of a known build; one must be OLD, the other a newer one.
Every episode is created, revealed and saved by that build's own Episodes class, run from a private copy of
the checked bytes. This tool only picks which registered fixture variant the class receives; the two deliberate
exceptions (attempt 4 and the counterexample) are named in ATTEMPTS and in the answers sheet.
NEW_FOLDER must not exist. SAMPLE.json is put there last: a folder without it is unfinished.
Exit code 0: folder ready. 2: refused, nothing at that path. 3: writing failed or was not confirmed.
Ids, clock readings and receipts differ between runs; the scenario fingerprint does not.
"""
import sys

if __name__ == '__main__' and not sys.flags.isolated:
    # Without -I a stray json.py beside this file would run before any check.
    sys.stderr and sys.stderr.write('Образец не создан. Нужен запуск с ключами -I -B\n')
    raise SystemExit(2)

import json, os, re, subprocess, tempfile, time, types
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
PINNED = {'bundle_kit.py': 'bb9c5e4ebacb6f9ca56a426c42ae9add1ae2dd4da9f504ecaba30b795a3a8c59',      # pins reader_kit.py and, through it, the catalog
          'history_money.py': '531a4b5928f0a0cbe3df36b2ab062f8feb5b41a5166284ece4611b5e57ee31d4'}
OLD = '1c77623a80fd95cccd00ab8ef4e0e7ec901e5157'
USAGE = 'Формат команды: sample_kit.py --kit SHA ПАПКА --kit SHA ПАПКА --out НОВАЯ_ПАПКА'
HISTORY, COUNTER, TASK, ANSWERS, MANIFEST = 'Учебная история', 'Контрпример', 'Задание.txt', 'Ответы.txt', 'SAMPLE.json'

# Runs inside a private copy of one build. new(), reveal() and every receipt are the build's own.
MAKE = r'''
import sys
code, home, variant = sys.argv[1:]
sys.path.insert(0, code + '/tools/enot-eval')
import case_desktop as d
store, reveal, obs = d.Episodes(home), d.case.reveal, d.case.fx.obs
class Stopped(Exception): pass
def world(journal, pin, _):
    if variant == 'stopped':
        raise Stopped
    return reveal(journal, pin, variant)        # a registered fixture name; the window always passes "demo"
d.case.reveal = world
if variant == 'quote':                          # the second price reading of TEST-A says 61 instead of 60
    d.case.fx.obs = lambda v, at, *a, **k: obs(61 if (v, at) == (60, d.case.T + 1100) else v, at, *a, **k)
name = None
try:
    name = store.new()
    if variant != 'plan':
        store.reveal(name)
except Stopped:
    pass
except getattr(d, 'QuoteMismatch', Stopped) as refusal:
    if variant != 'quote':
        raise
    name = refusal.name
print(name)
'''


def closed(entry, out, net):
    return dict(state='closed', entry=entry, exit=out, gross=out - entry, fees=dict(entry=1, exit=1, total=2),
                other_costs=dict(funding=None, spread=None, slippage=None, state='not_modelled'), net=net)


# Worked out by hand from the fixture's price lists, not taken from a reader's answer.
# Start 101, one unit, fee 1 per side. TEST-A 60: 101-60-1 = 40 left, TEST-B needs 70+1 = 71, so it is skipped.
IDLE = dict(state='pass', entry=None, exit=None, gross=0, fees=dict(entry=0, exit=0, total=0),
            other_costs=dict(funding=None, spread=None, slippage=None, state='not_modelled'), net=0)
LOST = dict(state='missing_exit', entry=None, exit=None, gross=None, fees=None, other_costs=None, net=None)
ATTEMPTS = (    # build role, variant, evidence, accounts of local and A; B never buys
    ('old', 'plan', 'plan', None),
    ('old', 'demo', 'result', (closed(60, 68, 6), closed(70, 65, -7))),
    ('new', 'reverse', 'result', (closed(60, 53, -9), closed(70, 82, 10))),
    ('new', 'quote', 'refusal', None),
    ('new', 'gap', 'result', (LOST, closed(70, 65, -7))))
STOPPED = ('new', 'stopped', 'unconfirmed', None)

TASK_TEXT = '''УЧЕБНЫЙ ОБРАЗЕЦ. Все цены придуманы. Это не рынок, не сделки и не проверка пригодности к торговле.

Зачем: попробовать отчёт расходов и пройти путь «план — исход — деньги», не имея своей истории.
Ничего не покупается, интернет не нужен.

До начала
- Ничего не переносите в свою папку Enot-M1-v01 и не открывайте этот образец окном «Разведчика»:
  окно всегда работает только со своей папкой. Здесь нужны браузер и «Отчёт расходов.cmd».
- Файлы образца не меняйте. Отчёты сохраняйте в другую папку.
- Файл «{answers}» откройте в самом конце.

Попытки (номер, ID)
{ids}

Шаг 1. План до исхода
Откройте в браузере:
{plan}
Запишите:
1) какие инструменты были в исходном списке и какой оборот M1 у каждого;
2) какой из них отсеян и почему;
3) что выбрал Енот, а что правило «лидер оборота»;
4) почему Енот не купил оба;
5) виден ли на этой странице исход.

Шаг 2. Отчёт
Из набора «Разведчика» откройте «Отчёт расходов.cmd».
- Учебная папка: «{history}» из этого образца, не весь образец.
- Папка чтения для каждого точного SHA:
{kits}
- Новый файл отчёта: вне образца, вне набора и вне комплектов чтения.
Подтвердите, что все программы закрыты, создайте отчёт и откройте его сами.
По каждой попытке 1–5 запишите статус, итог Енота после комиссий и итог лидера оборота после комиссий.
Где чисел нет, запишите словами, что именно написано в отчёте.

Шаг 3. Подумайте
1) В какой попытке деньги неизвестны и чем это отличается от нуля?
2) В какой попытке входа не было и что послужило причиной?
3) У варианта «Полный отказ» стоит 0. Это неизвестность или доказанный пропуск?
4) Можно ли сложить итоги трёх вариантов или пяти попыток?

Шаг 4. Возврат к прежней версии
1) Создайте второй отчёт под новым именем, указав только папку для
   {new}
   Что стало с попытками 1 и 2?
2) Создайте третий отчёт снова с обеими папками. Вернулись ли прежние ID, статусы и числа?

Шаг 5. Отдельно: намеренный контрпример
Папка «{counter}» специально испорчена: раскрытие прервано на середине. Штатным примером она не является.
Создайте по ней отдельный отчёт с обеими папками чтения. Что написано о записи и о деньгах?

Теперь сверьтесь с файлом «{answers}».
Проверка на настоящей Windows пока не проводилась. Если окно не открылось или ответ другой, ничего
не исправляйте: сохраните отчёт и покажите его вместе с файлом {manifest}.
'''

ANSWERS_TEXT = '''ОТВЕТЫ К УЧЕБНОМУ ОБРАЗЦУ. Все цены придуманы, выводов о рынке отсюда делать нельзя.
Числа посчитаны вручную по придуманным ценам, а не взяты из ответа программы.

Шаг 1
1) Оборот M1 — сумма «цена × количество», количество везде 1. Порог 150.
   TEST-A#1: 55+58+57+60 = 230
   TEST-B#1: 75+70+72+70 = 287
   TEST-C#1: 24+25+25+24 = 98
2) Отсеян TEST-C#1: 98 меньше 150.
3) Енот выбрал TEST-A#1: открытый интерес 900 против 700. Лидер оборота — TEST-B#1.
4) На счёте 101. После покупки за 60 и комиссии 1 осталось 40, а на TEST-B#1 нужно 70+1 = 71.
5) Нет. План сохранён, исход ещё не раскрыт.

Шаг 2
Ожидаемые числа вверху отчёта: планы 1, результаты 3, отказы 1, неоднозначные 0, не подтверждены 0.

№1  проверенный план. Денег нет: план не сделка.
№2  проверенный результат.
    Енот   60 -> 68: +8, комиссии 1+1, итог +6
    Лидер  70 -> 65: -5, комиссии 1+1, итог -7
№3  проверенный результат, другой исход того же плана.
    Енот   60 -> 53: -7, комиссии 1+1, итог -9
    Лидер  70 -> 82: +12, комиссии 1+1, итог +10
№4  проверенный отказ, QuoteMismatch. Перед планом цена TEST-A#1 читалась дважды: 60 и 61. Цены
    не совпали, программа отказалась записать план, покупки не было. Исход не раскрывался.
    Второе чтение изменено намеренно, отказ записала сама программа.
№5  проверенный результат, но неполный.
    Енот   вход был, подтверждённой цены выхода нет: «неизвестно» во всех строках
    Лидер  70 -> 65: -5, комиссии 1+1, итог -7
Вариант «Полный отказ» в №2, №3 и №5: покупки не было, 0.

Шаг 3
1) В №5 у Енота. Позиция могла остаться открытой, поэтому итог неизвестен. Ноль означал бы известный итог.
2) В №4: два чтения одной цены разошлись. В №1 исход просто ещё не раскрыт, это не отказ.
3) Доказанный пропуск: решение не покупать записано заранее.
4) Нет. Это варианты одного решения с отдельными счетами. Все попытки построены на одном и том же
   примере и не являются независимыми наблюдениями. Funding, спред и проскальзывание не считались.

Шаг 4
1) Обе стали «Неизвестно», денег нет: их создала другая версия программы. №3, №4 и №5 не изменились.
   Счётчики: планы 0, результаты 2, отказы 1, неоднозначные 0, не подтверждены 2.
2) Да, ID, статусы и числа те же, что на шаге 2. Чтение ничего не меняет в папке.

Шаг 5
Одна запись «Неизвестно», денег нет. Раскрытие началось, результата нет. Это не отказ и не ноль.
Счётчики: планы 0, результаты 0, отказы 0, неоднозначные 0, не подтверждены 1.
{twins}'''
TWINS = '''
Версии с одинаковыми файлами
{new}
не отличить по файлам от:
{names}
Для этого образца выбран первый SHA. Если указать в отчёте оба, попытки 3, 4 и 5 станут неоднозначными,
без денег. Попытки 1 и 2 не изменятся.
'''


def checked(name):
    """The exact bytes that were checked, or None."""
    path = HERE / name
    try:
        raw = None if path.is_symlink() or not path.is_file() else path.read_bytes()
    except OSError:
        raw = None
    return raw if raw is not None and sha256(raw).hexdigest() == PINNED[name] else None


def load(name):
    raw = checked(name)
    if raw is None:
        raise Refused(f'Файл программы отсутствует или изменён: {name}')
    made = types.ModuleType(name[:-3])
    made.__file__ = str(HERE / name)
    exec(compile(raw, made.__file__, 'exec'), made.__dict__)
    return made


class Refused(Exception):
    pass


def need(ok, reason):
    if not ok:
        raise Refused(reason)


def parse(args):
    kits, out, rest = [], [], list(args)
    while rest:
        n = {'--kit': 2, '--out': 1}.get(rest[0])
        need(n, USAGE)
        values = rest[1:n + 1]
        need(len(values) == n and all(x.strip() and not x.startswith('-') for x in values), USAGE)
        (kits if n == 2 else out).append(values)
        rest = rest[n + 1:]
    need((len(kits), len(out)) == (2, 1), USAGE)
    return kits, out[0][0]


def place(tools, name, sources):
    """The rules already used for archives, plus those that matter for a folder."""
    bundle, kit, page, catalog, checker = tools
    path = Path(name)
    need(checker.html_name(path.name + '.html') and path.name[-1] not in '. ', 'Нужно обычное имя новой папки')
    need(not os.path.lexists(path), 'По этому пути уже что-то есть, оно не изменено')
    probe = str(path.parent / (path.name + '.zip'))     # the shared rule judges the parent and wants .zip
    parent = bundle.place(kit, page, catalog, checker, probe, []).parent
    for source in sources:
        kit.place(page, catalog, checker, probe, source)
    need(not any(p.name.casefold() == 'enot-m1-v01' or os.path.lexists(p / MANIFEST)
                 for p in (parent / path.name, parent, *parent.parents)),
         'Нельзя создавать образец на месте рабочей папки Enot-M1-v01, внутри неё или внутри другого образца')
    return parent / path.name


def listing(folder):
    """Every file with its SHA-256 and every folder with null, SAMPLE.json itself excluded."""
    return {p.relative_to(folder).as_posix(): None if p.is_dir() else sha256(p.read_bytes()).hexdigest()
            for p in sorted(folder.rglob('*')) if p != folder / MANIFEST}


def make(code, home, variant, temp):
    """One episode in a new process. Its id carries the creation second, so a new second keeps the order."""
    second = int(time.time())
    while int(time.time()) == second:
        time.sleep(.02)
    env = {**os.environ, **dict.fromkeys(('TMPDIR', 'TEMP', 'TMP'), str(temp))}
    done = subprocess.run([sys.executable, '-I', '-B', '-c', MAKE, str(code), str(home), variant],
                          capture_output=True, text=True, timeout=120, cwd=code, env=env)
    need(done.returncode == 0, 'Штатная программа не создала учебную запись: '
         + (done.stderr.strip().splitlines() or ['без пояснения'])[-1])
    return done.stdout.strip()


def expected(rows, names, shas):
    out = []
    for (role, _, evidence, accounts), name in zip(rows, names, strict=True):
        out.append(dict(id=name, evidence=evidence, kit=None if evidence == 'unconfirmed' else shas[role],
                        detail='recalculated' if accounts else 'not_applicable',
                        accounts=accounts and dict(local=accounts[0], A=accounts[1], B=IDLE)))
    return out


def verify(money, home, specs, answer, temp):
    """The usual reader answers in new processes; it must agree with the hand-written numbers."""
    keep = {k: os.environ.get(k) for k in ('TMPDIR', 'TEMP', 'TMP')}
    os.environ.update(dict.fromkeys(keep, str(temp)))
    try:
        got = money.run(str(home), specs)['episodes']
    except money.Refused as error:
        raise Refused(f'Проверка образца: {error}') from None
    finally:
        for k, v in keep.items():
            os.environ.pop(k) if v is None else os.environ.__setitem__(k, v)
    exact = lambda x: json.dumps(x, sort_keys=True)
    need(exact(got) == exact(answer), 'Ответ штатной программы разошёлся с записанным заранее ожиданием')


def scenario(home, names):
    """Every file of each episode without what an honest second run changes: ids, clock readings of the role
    answers and the SHA-256 chain built on them (whole, or its first 12 signs on the pages)."""
    def plain(raw):
        raw = re.sub(rb'"(began|ended)_ns":[0-9]+', rb'"\1_ns":0', raw)
        return re.sub(rb'\b(?:[0-9a-f]{64}|[0-9a-f]{12})\b', b'#', raw)
    rows = []
    for n, name in enumerate(names, 1):
        root = home / 'sessions' / name
        rows += [[n, path, digest and sha256(plain((root / path).read_bytes())).hexdigest()]
                 for path, digest in listing(root).items()]
    return sha256(json.dumps(rows, separators=(',', ':')).encode()).hexdigest()


def assemble(tools, money, data, shas, temp):
    """The complete sample in a private folder. Returns that folder and its manifest."""
    catalog, sample = tools[3], temp / 'sample'
    code = {}
    for role, files in data.items():
        code[role] = temp / role
        for name, raw in files.items():
            (code[role] / name).parent.mkdir(parents=True, exist_ok=True)
            (code[role] / name).write_bytes(raw)
    specs = [f'{shas[role]}={code[role]}' for role in ('old', 'new')]
    sample.mkdir()
    names = {}
    for folder, rows in ((HISTORY, ATTEMPTS), (COUNTER, (STOPPED,))):
        names[folder] = [make(code[role], sample / folder, variant, temp) for role, variant, _, _ in rows]
        need(sorted(set(names[folder])) == names[folder], 'Часы сдвинулись во время создания, порядок записей нарушен')
        verify(money, sample / folder, specs, expected(rows, names[folder], shas), temp)
    ids = names[HISTORY]
    twins = [x for x, d in catalog.TRUSTED.items() if x != shas['new'] and d == catalog.TRUSTED[shas['new']]]
    text = {TASK: TASK_TEXT.format(
                answers=ANSWERS, history=HISTORY, counter=COUNTER, manifest=MANIFEST, new=shas['new'],
                ids='\n'.join(f'  №{n}  {x}' for n, x in enumerate(ids, 1)),
                plan='\\'.join((HISTORY, 'sessions', ids[0], 'plan', 'screen', 'before.html')),
                kits='\n'.join(f'  {shas[r]}' for r in ('old', 'new'))),
            ANSWERS: ANSWERS_TEXT.format(
                twins=TWINS.format(new=shas['new'], names='\n'.join(twins)) if twins else '')}
    for name, value in text.items():
        (sample / name).write_bytes(value.replace('\n', '\r\n').encode('utf-8-sig'))
    manifest = dict(
        format='enot-scout-sample/1', synthetic=True, market_data=False,
        note='Придуманные цены. Сверка байтов, не подпись. SHA комплектов выбрал человек.',
        kits=[dict(sha=shas[r], reader_digest=catalog.TRUSTED[shas[r]]) for r in ('old', 'new')], same_bytes=twins,
        attempts=[dict(n=n, id=x, kit=shas[row[0]]) for n, (row, x) in enumerate(zip(ATTEMPTS, ids), 1)],
        counterexample=dict(id=names[COUNTER][0], kit=shas[STOPPED[0]]),
        scenario=scenario(sample / HISTORY, ids), counter_scenario=scenario(sample / COUNTER, names[COUNTER]),
        files=listing(sample))
    (sample / MANIFEST).write_bytes((json.dumps(manifest, ensure_ascii=False, indent=1) + '\n').encode())
    return sample, manifest


def identity(path):
    st = path.lstat()
    return st.st_dev, st.st_ino, st.st_mode, st.st_size, st.st_mtime_ns


def install(source, target, made):
    """Publish exclusively. A link never replaces a competing file, even after a check."""
    if source.is_dir():
        target.mkdir()
        made.append((target, identity(target), True))
        for child in sorted(source.iterdir()):
            install(child, target / child.name, made)
    else:
        stamp = identity(source)
        os.link(source, target, follow_symlinks=False)
        made.append((target, stamp, False))


def rollback(made):
    """Keep competing names and altered files; never recursively delete a destination."""
    for target, stamp, directory in reversed(made):
        try:
            current = identity(target)
            if directory and current[:3] == stamp[:3]:
                target.rmdir()  # a foreign child makes this fail
            elif not directory and current == stamp:
                target.unlink()
        except OSError:
            pass


def publish(sample, target):
    """Claim the folder, exclusively install its contents, put SAMPLE.json last.

    A filesystem without hard-link support fails closed. A hostile concurrent rename
    of ancestor directories is not supported; use a private, idle destination parent.
    """
    made = []
    try:
        target.mkdir()
        made.append((target, identity(target), True))
        for name in (HISTORY, COUNTER, TASK, ANSWERS, MANIFEST):
            install(sample / name, target / name, made)
    except BaseException:
        rollback(made)
        raise


def main(args):
    say = lambda stream, text: getattr(sys, stream) and getattr(sys, stream).write(text + '\n')
    writing = False
    try:
        kits, out = parse(args)
        bundle, money = load('bundle_kit.py'), load('history_money.py')
        bundle.Refused = Refused
        tools = bundle, *bundle.trusted()
        _, kit, page, catalog, _ = tools
        say = page.say
        need(all(sha in catalog.TRUSTED for sha, _ in kits), 'Неизвестный SHA комплекта, нужен один из полных известных SHA')
        shas = {'old' if sha == OLD else 'new': sha for sha, _ in kits}
        need(len(shas) == 2, f'Нужны две разные сборки: {OLD} и одна более новая')
        sources = {}
        for sha, folder in kits:
            try:
                sources['old' if sha == OLD else 'new'] = catalog.checked_root(folder)
            except (OSError, ValueError):
                raise Refused('Папка комплекта недоступна или путь к ней проходит через ссылку') from None
        where = tools, out, list(sources.values())
        target = place(*where)
        seen = {role: kit.observe(catalog, shas[role], source) for role, source in sources.items()}
        with tempfile.TemporaryDirectory(prefix='enot-sample-', dir=target.parent) as tmp:
            sample, manifest = assemble(tools, money, {r: x[0] for r, x in seen.items()}, shas, Path(tmp).resolve())
            need({r: kit.observe(catalog, shas[r], s) for r, s in sources.items()} == seen, 'Комплект изменился во время сборки')
            need(place(*where) == target, 'Путь назначения изменился во время сборки')
            seal = sha256((sample / MANIFEST).read_bytes()).hexdigest()
            writing = True
            publish(sample, target)
            need(listing(target) == manifest['files']
                 and sha256((target / MANIFEST).read_bytes()).hexdigest() == seal, 'Записанные файлы отличаются')
    except Refused as error:
        say('stderr', f'Образец не {"подтверждён" if writing else "создан"}. {error}')
        return 3 if writing else 2
    except (Exception, KeyboardInterrupt) as error:
        say('stderr', f'Образец не {"записан" if writing else "создан"}. Прервано ошибкой {type(error).__name__}')
        return 3 if writing else 2
    say('stdout', f'Образец создан: {target}\nSHA-256 {MANIFEST}: {seal}\n'
                  f'Отпечаток сценария: {manifest["scenario"]}\nОтпечаток контрпримера: {manifest["counter_scenario"]}')
    for row in manifest['attempts']:
        say('stdout', f'№{row["n"]} {row["id"]} {row["kit"]}')
    for twin in manifest['same_bytes']:
        say('stdout', f'Выбран {shas["new"]}. Те же байты у SHA {twin}, он не назначен.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))

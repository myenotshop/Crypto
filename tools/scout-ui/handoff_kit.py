"""Developer tool: one offline training handoff, the accepted bundle of version 2 plus the synthetic sample.

py -3 -I -B handoff_kit.py --bundle BUNDLE.zip SHA256 --sample FOLDER SHA256_OF_SAMPLE.json --out NEW.zip
py -3 -I -B handoff_kit.py --check HANDOFF.zip SHA256
py -3 -I -B handoff_kit.py --check-unpacked HANDOFF.zip SHA256 MAIN_DIR SHA=READER_DIR SHA=READER_DIR SAMPLE_DIR

The bundle goes in byte for byte and is judged by selector_bundle.py. The sample is judged by what is pinned
here, not by its own SAMPLE.json: the scenario of sample_kit.py, the whole tree without what an honest second
run changes, the sheets written again from their templates, and the answers of the two readers of the bundle.
Nothing from the sample is executed; only the reader files already pinned by the catalog are, on a private copy.
Exit code 0: archive written, or the check passed. 2: refused. 3: writing failed or was not confirmed.
Integrity only: this file is the trust root, a replaced copy of it is not detected. Get the SHA-256 of the
handoff separately from the file. Another honest run of sample_kit.py is accepted as well: only that SHA tells
two instances apart.
"""
import sys

if __name__ == '__main__' and not sys.flags.isolated:
    # Without -I a stray json.py beside this file would run before any check.
    sys.stderr and sys.stderr.write('Комплект не создан и не проверен. Нужен запуск с ключами -I -B\n')
    raise SystemExit(2)

import io, json, os, re, stat, tempfile, types, zipfile
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
OWN = 'handoff_kit.py'
TOOLS = {       # everything the checks need; travels in the handoff beside this file
    'selector_bundle.py': '84d0b120ff45cbd65476d8f605dfd012d07d0fda9b3d0ea4e07bc2c713b573f3',
    'bundle_kit.py': 'bb9c5e4ebacb6f9ca56a426c42ae9add1ae2dd4da9f504ecaba30b795a3a8c59',
    'reader_kit.py': 'dedcc8aeb736aea82c5ddb895fd2dc251c66c1d81d355b9c7fdf134faad46fcd',
    'sample_kit.py': '9ea65cfa050c92aedfcd83c32152ecd2965c3d76f843b429f63348b136188abb',
    'history_money.py': '531a4b5928f0a0cbe3df36b2ab062f8feb5b41a5166284ece4611b5e57ee31d4',
    'history_page.py': '5357fb37e375eae674b0fa0df1dc9c103f5d821d2746cc270e8af0dd70db78ad',
    'history_catalog.py': '0a6207d19f1cf72ab62b40d08952ec59dda0037bf38dbd1eeebe6faa1336c30e',
    'history_report.py': 'b74cc0240ea75aa2cd45977b13b138610a0d265b58ad896824bcb276a128815c',
    'manifest_check.py': '13f5782a11b823c83363f3ffbeb32d51305118584d69042cc82089da11f7f5d5',
    'catalog_launch.py': '8f08b4ac2e77afa27218f6ab20a7b3a5bd3e6f908dc59b627988666396b4c3c8'}
READERS = {'old': '1c77623a80fd95cccd00ab8ef4e0e7ec901e5157', 'new': '8e65772b36f8008a801cc556d2917a1040e536ba'}
# Published with the accepted sample of e3e3aa63c084ae1fb8473ddd66a5d452d03b2612, see its scenario().
SCENARIO = 'cf23c1c09a686c9c408cfd1b4f9a9051209482974e087670b8cc345a2191a4f3'
COUNTER_SCENARIO = '350d302863d93599d1579dc1ba397bd73a4bf522f58613b96398f67a9be5a371'
# scenario() does not look at receipts, disclosures and empty folders. This covers every name, see shape().
SHAPE = '022f5fc46f02bf51d32ba965ba4a3dc8e3ff7d6ee5015774f4846d08d38bd310'
FORMAT = 'enot-scout-handoff/1'
BUNDLE, SAMPLE, CHECKS = '1 Набор версии 2.zip', '2 Учебный образец.zip', 'Проверка'
GUIDE, MANIFEST = 'Начните с этого файла.txt', 'HANDOFF.json'
USAGE = ('Формат команды: handoff_kit.py --bundle НАБОР.zip SHA256 --sample ОБРАЗЕЦ SHA256_SAMPLE.json --out НОВЫЙ.zip, '
         'или --check КОМПЛЕКТ.zip SHA256, или --check-unpacked КОМПЛЕКТ.zip SHA256 РАЗВЕДЧИК SHA=ПАПКА SHA=ПАПКА ОБРАЗЕЦ')
NOTE = ('Сверка байтов, не подпись. Подменённый целиком комплект вместе с программой проверки изнутри не отличить, '
        'поэтому SHA-256 всего архива нужно получить отдельно от него.')
TEXT = '''УЧЕБНЫЙ КОМПЛЕКТ «ЕНОТ v0.1». Все цены придуманы. Это не рынок, не сделки и не допуск к торговле.
Сам он ничего не запускает и не устанавливает, интернет не нужен. Нужен Python 3.10 или новее, для окна ещё Tk.
Настоящая Windows и окно не проверялись.

ШАГ 1. Проверить архив, пока ничего не запущено
Создайте короткую новую папку, например C:\\Enot, и положите архив в неё под именем kit.zip.
certutil -hashfile C:\\Enot\\kit.zip SHA256
Сравните с числом, присланным отдельно от архива. Не совпало или сравнить не с чем — остановитесь.

ШАГ 2. Распаковать
Путь нужен короткий: внутри образца есть имена длиной до {longest} знаков.
Не распаковывайте в свою папку Enot-M1-v01 и не переносите туда ничего из комплекта.
  C:\\Enot\\k        этот архив
  C:\\Enot\\b        «{bundle}» из папки k
  C:\\Enot\\main     «{main}» из папки b
  C:\\Enot\\old      «{old_zip}» из папки b
  C:\\Enot\\new      «{new_zip}» из папки b
  C:\\Enot\\sample   «{sample}» из папки k
  C:\\Enot\\out      пустая папка для ваших файлов
Если распаковщик добавил лишнюю вложенную папку, указывайте ту, где файлы видны сразу.

ШАГ 3. Проверить распакованное до первого запуска
Откройте командную строку в C:\\Enot\\k\\{checks}. SHA256 — число из шага 1.
py -3 -I -B {own} --check C:\\Enot\\kit.zip SHA256
py -3 -I -B {own} --check-unpacked C:\\Enot\\kit.zip SHA256 C:\\Enot\\main {old}=C:\\Enot\\old {new}=C:\\Enot\\new C:\\Enot\\sample
Обе команды должны ответить «принят». При отказе ничего не исправляйте, распакуйте заново в новую папку.
Проверка действует на момент запуска. После добавления своих файлов в эти папки она откажет, так и задумано.

ШАГ 4. Подготовить отчёт, но не открывать
В C:\\Enot\\main откройте «Отчёт расходов.cmd».
- Учебная папка: C:\\Enot\\sample\\{history}
- {old}: C:\\Enot\\old
- {new}: C:\\Enot\\new
- Новый файл: C:\\Enot\\out\\report.html
В отчёте сразу видны итоги всех попыток. Поэтому пока не открывайте его.
Файл «{answers}» и папки outcome внутри образца тоже не открывайте.

ШАГ 5. Один план
На вкладке «Просмотр эпизода» выберите один ID и сохраните план в новый файл в C:\\Enot\\out. Откройте его и
запишите, что выбрал Енот и почему. Исхода в этом файле нет, указано лишь, сохранён ли он.
Номера и ID попыток:
{ids}
№1 остаётся только планом: его исход не раскрывался, не ищите его и не считайте нулём. У №4 просмотр откажет:
это не поломка, причина будет в отчёте.

ШАГ 6. Исход по отдельному выбору
Для №2, №3 или №5 отдельно сохраните исход, в другой новый файл. Сравните со своей записью.

ШАГ 7. Все пять попыток и расходы
Теперь откройте report.html, затем выполните «{task}» из образца. Неизвестно и ноль — разные ответы.

ШАГ 8. Контрпример
Папка C:\\Enot\\sample\\{counter} испорчена намеренно. Сделайте по ней отдельный отчёт в новый файл.
Последним откройте «{answers}».

ЧТО ЭТО И ЧЕМ НЕ ЯВЛЯЕТСЯ
Пять попыток — заранее раскрытые архивные примеры на одних придуманных ценах. Исходы и ответы лежат в самом
комплекте. Это показ работы программы, а не проверка умения решать, не зная будущего, и не статистика.
Настоящее обучение идёт отдельно, в своей папке. Ничего из образца туда не копируйте.

Чему доверять
{note}
SHA-256 вложений перечислены в {manifest}.
'''


class Refused(Exception):
    pass


def need(ok, reason):
    if not ok:
        raise Refused(reason)


def digest(raw):
    return sha256(raw).hexdigest()


class Kit:
    """The accepted programs, each made from exactly the bytes checked here."""
    def __init__(self):
        self.files = {}
        for name in (OWN, *TOOLS):
            path = HERE / name
            try:
                raw = None if path.is_symlink() or not path.is_file() else path.read_bytes()
            except OSError:
                raw = None
            need(raw is not None and TOOLS.get(name) in (None, digest(raw)), f'Файл программы отсутствует или изменён: {name}')
            self.files[name] = raw
        self.selector, self.samples, self.money = (self.module(x) for x in ('selector_bundle.py', 'sample_kit.py', 'history_money.py'))
        self.bundle = self.selector.versioned()
        need(self.bundle is not None, 'Файл программы отсутствует или изменён: bundle_kit.py')
        self.bundle.Refused = self.samples.Refused = Refused
        self.kit, self.page, self.catalog, self.checker = self.bundle.trusted()

    def module(self, name):
        made = types.ModuleType(name[:-3])
        made.__file__ = str(HERE / name)
        exec(compile(self.files[name], made.__file__, 'exec'), made.__dict__)
        return made


def pack_sample(files):
    """Like reader_kit.pack, and with folders: one folder of the sample is empty and is part of its contract."""
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_STORED) as z:
        for name in sorted(files):
            raw = files[name]
            info = zipfile.ZipInfo(name + '/' if raw is None else name)
            info.create_system = 3
            info.external_attr = (stat.S_IFDIR | 0o755) << 16 | 0x10 if raw is None else (stat.S_IFREG | 0o644) << 16
            z.writestr(info, raw or b'')
    return out.getvalue()


def unpack(raw, pack, reason):
    """Contents of a stored ZIP, only if writing them again gives the same bytes: no other reading is possible."""
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            infos = z.infolist()
            need(len(infos) <= 1024 and all(x.compress_type == zipfile.ZIP_STORED for x in infos)
                 and sum(x.file_size for x in infos) <= len(raw), reason)
            files = {x.filename.rstrip('/'): None if x.is_dir() else z.read(x) for x in infos}
        need(len(files) == len(infos) and pack(files) == raw, reason)
    except (zipfile.BadZipFile, zipfile.LargeZipFile, EOFError, ValueError, NotImplementedError, RuntimeError, OSError):
        raise Refused(reason) from None
    return files


def names(t, files):
    """The five ids in order and the id of the counterexample, from the folders themselves."""
    s = t.samples
    found = [sorted(x.split('/')[2] for x in files if x.startswith(f'{part}/sessions/') and x.count('/') == 2)
             for part in (s.HISTORY, s.COUNTER)]
    need([len(x) for x in found] == [5, 1] and len({*found[0], *found[1]}) == 6
         and all(t.catalog.EPISODE.fullmatch(x) for x in found[0] + found[1]), 'В образце не пять попыток и один контрпример')
    return found[0], found[1][0]


def shape(files, ids, counter):
    """Every name and every byte, without what an honest second run changes: ids, clock readings, SHA-256 chain."""
    known = {x.encode(): str(n).encode() for n, x in enumerate((*ids, counter), 1)}
    one = re.compile(b'|'.join(known))
    def plain(raw):
        raw = one.sub(lambda m: b'<' + known[m[0]] + b'>', raw)
        raw = re.sub(rb'"(began|ended)_ns":[0-9]+', rb'"\1_ns":0', raw)
        return re.sub(rb'\b(?:[0-9a-f]{64}|[0-9a-f]{12})\b', b'#', raw)
    rows = sorted([one.sub(lambda m: b'<' + known[m[0]] + b'>', name.encode()).decode(), None if raw is None else digest(plain(raw))]
                  for name, raw in files.items())
    return digest(json.dumps(rows, ensure_ascii=False, separators=(',', ':')).encode())


def check_sample(t, files):
    """Bytes only. SAMPLE.json and both sheets must be what sample_kit.py writes for these episodes."""
    s, catalog = t.samples, t.catalog
    own = {s.TASK, s.ANSWERS, s.MANIFEST}
    need(own <= files.keys() and all(files[x] is not None for x in own), 'Состав учебного образца не соответствует штатному')
    ids, counter = names(t, files)
    need(shape({k: v for k, v in files.items() if k not in own}, ids, counter) == SHAPE,
         'Учебные записи не соответствуют принятому образцу')
    twins = [x for x, d in catalog.TRUSTED.items() if x != READERS['new'] and d == catalog.TRUSTED[READERS['new']]]
    sheets = {s.TASK: s.TASK_TEXT.format(
                  answers=s.ANSWERS, history=s.HISTORY, counter=s.COUNTER, manifest=s.MANIFEST, new=READERS['new'],
                  ids='\n'.join(f'  №{n}  {x}' for n, x in enumerate(ids, 1)),
                  plan='\\'.join((s.HISTORY, 'sessions', ids[0], 'plan', 'screen', 'before.html')),
                  kits='\n'.join(f'  {x}' for x in READERS.values())),
              s.ANSWERS: s.ANSWERS_TEXT.format(
                  twins=s.TWINS.format(new=READERS['new'], names='\n'.join(twins)) if twins else '')}
    need(all(files[k] == v.replace('\n', '\r\n').encode('utf-8-sig') for k, v in sheets.items()),
         'Задание или ответы образца изменены')
    # Reproduce the entire sample manifest, including its non-trading labels and the
    # same-bytes ambiguity. A self-consistent file map does not authenticate metadata.
    listed = {k: None if v is None else digest(v) for k, v in sorted(files.items()) if k != s.MANIFEST}
    expected = dict(
        format='enot-scout-sample/1', synthetic=True, market_data=False,
        note='Придуманные цены. Сверка байтов, не подпись. SHA комплектов выбрал человек.',
        kits=[dict(sha=x, reader_digest=catalog.TRUSTED[x]) for x in READERS.values()], same_bytes=twins,
        attempts=[dict(n=n, id=x, kit=READERS[row[0]]) for n, (row, x) in enumerate(zip(s.ATTEMPTS, ids), 1)],
        counterexample=dict(id=counter, kit=READERS[s.STOPPED[0]]),
        scenario=SCENARIO, counter_scenario=COUNTER_SCENARIO, files=listed)
    need(files[s.MANIFEST] == (json.dumps(expected, ensure_ascii=False, indent=1) + '\n').encode(),
         'SAMPLE.json не соответствует штатному описанию и файлам образца')
    return ids, counter


def write(folder, files):
    folder.mkdir()
    for name in sorted(files):          # a folder sorts before what is inside it
        path = folder / name
        if files[name] is None:
            path.mkdir()
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(files[name])


def read_sample(t, files, ids, counter, readers, temp):
    """The hash chain cannot be pinned, so the two readers of the bundle recompute it on a private copy."""
    s, home, specs = t.samples, temp / 'sample', []
    write(home, files)
    for role, sha in READERS.items():
        write(temp / role, readers[sha])
        specs.append(f'{sha}={temp / role}')
    need((s.scenario(home / s.HISTORY, ids), s.scenario(home / s.COUNTER, [counter])) == (SCENARIO, COUNTER_SCENARIO),
         'Отпечаток сценария образца другой')
    s.verify(t.money, home / s.HISTORY, specs, s.expected(s.ATTEMPTS, ids, READERS), temp)
    s.verify(t.money, home / s.COUNTER, specs, s.expected((s.STOPPED,), [counter], READERS), temp)
    # An interrupted record is only «unknown» to a reader, whatever is in it. So its plan is read as if the
    # reveal had not begun, and what the interrupted reveal left must follow from that plan.
    base, step = f'{s.COUNTER}/', f'{s.COUNTER}/sessions/{counter}/'
    need(all(raw == files.get(f'{step}plan/{k[len(step) + 8:]}', b'?') for k, raw in files.items() if k.startswith(f'{step}outcome/')),
         'Прерванная копия контрпримера расходится с его планом')
    started = f'{base}receipts/{counter}/started'
    need(files[started] == t.catalog.canon([counter, json.loads(files[f'{base}receipts/{counter}/plan'])[0]]),
         'Отметка раскрытия контрпримера расходится с его планом')
    write(temp / 'before', {k[len(base):]: v for k, v in files.items() if k.startswith(base) and k != started
                            and not (k + '/').startswith((f'{step}outcome/', f'{base}disclosures/'))})
    s.verify(t.money, temp / 'before', specs, s.expected((('new', 'plan', 'plan', None),), [counter], READERS), temp)


def contents(t, bundle, files, ids):
    """All outer files. They depend on the bundle and the sample only."""
    s, inner, sample = t.samples, t.bundle.entries(bundle), pack_sample(files)
    zips = {role: next(x for x in inner if x[1:] == f' Чтение {sha[:8]}.zip') for role, sha in READERS.items()}
    text = TEXT.format(longest=max(map(len, files)), bundle=BUNDLE, main=t.bundle.MAIN_NAME, old_zip=zips['old'], new_zip=zips['new'],
                       sample=SAMPLE, checks=CHECKS, own=OWN, **READERS, history=s.HISTORY, counter=s.COUNTER, task=s.TASK,
                       answers=s.ANSWERS, note=NOTE, manifest=MANIFEST, ids='\n'.join(f'  №{n}  {x}' for n, x in enumerate(ids, 1)))
    outer = {GUIDE: text.replace('\n', '\r\n').encode('utf-8-sig'), BUNDLE: bundle, SAMPLE: sample,
             **{f'{CHECKS}/{name}': raw for name, raw in t.files.items()}}
    info = dict(format=FORMAT, synthetic=True, market_data=False, bundle_format=t.selector.FORMAT, readers=list(READERS.values()),
                sample=dict(manifest_sha256=digest(files[s.MANIFEST]), scenario=SCENARIO, counter_scenario=COUNTER_SCENARIO, shape=SHAPE),
                files={name: digest(raw) for name, raw in outer.items()}, note=NOTE)
    return {**outer, MANIFEST: (json.dumps(info, ensure_ascii=False, indent=1) + '\n').encode()}


def judge_bundle(t, path, number, folders=()):
    code, text = t.selector.check(t.bundle, [str(path), number, *folders], unpacked=bool(folders))
    need(code == 0, text)


def accept(t, raw, temp, folders=()):
    """The whole judgement of a finished handoff. Returns the files of the sample."""
    outer = unpack(raw, t.kit.pack, 'Архив комплекта повреждён или записан не штатным сборщиком')
    need(outer.keys() == {GUIDE, BUNDLE, SAMPLE, MANIFEST, *(f'{CHECKS}/{x}' for x in t.files)}, 'Состав комплекта не соответствует штатному')
    need(all(outer[f'{CHECKS}/{x}'] == own for x, own in t.files.items()), 'Программы проверки в архиве отличаются от запущенных')
    bundle = outer[BUNDLE]
    (temp / 'bundle.zip').write_bytes(bundle)
    judge_bundle(t, temp / 'bundle.zip', digest(bundle), folders)
    inner = t.bundle.entries(bundle)
    readers = {sha: t.bundle.entries(inner[x]) for sha in READERS.values() for x in inner if x[1:] == f' Чтение {sha[:8]}.zip'}
    need(readers.keys() == set(READERS.values()), 'В наборе другие комплекты чтения, образцу они не подходят')
    files = unpack(outer[SAMPLE], pack_sample, 'Архив образца повреждён или записан не штатным сборщиком')
    ids, counter = check_sample(t, files)
    need(t.kit.pack(contents(t, bundle, files, ids)) == raw, 'Комплект отличается от того, что пишет этот сборщик')
    read_sample(t, files, ids, counter, readers, temp)
    return files


def take(t, folder, copy):
    """Files of a real sample folder through a bounded private copy; links are refused by the catalog."""
    try:
        seen = t.catalog.snapshot_scan(folder, copy)
    except (OSError, ValueError):
        raise Refused('Папка образца недоступна, содержит ссылку или изменилась во время чтения') from None
    return {p.relative_to(copy).as_posix(): None if p.is_dir() else p.read_bytes() for p in copy.rglob('*')}, seen


def same(t, folder, seen):
    try:
        return t.catalog.snapshot_scan(folder) == seen
    except (OSError, ValueError):
        return False


def root(t, name):
    try:
        return t.catalog.checked_root(name)
    except (OSError, ValueError):
        raise Refused('Папка недоступна или путь к ней проходит через ссылку') from None


def place(t, out, inputs, sample):
    target = t.bundle.place(t.kit, t.page, t.catalog, t.checker, out, inputs)
    need(sample != target.parent and sample not in target.parent.parents
         and not any(os.path.lexists(p / t.samples.MANIFEST) for p in (target.parent, *target.parent.parents)),
         'Комплект нельзя сохранять внутри учебного образца')
    return target


def build(t, bundle, number, folder, seal, out):
    given = bundle, number
    raw, seen = t.bundle.observe(t.catalog, *given)
    sample = root(t, folder)
    target = place(t, out, [seen], sample)
    with tempfile.TemporaryDirectory(prefix='enot-handoff-', dir=target.parent) as tmp:
        temp = Path(tmp).resolve()
        judge_bundle(t, bundle, number)
        files, stamp = take(t, sample, temp / 'taken')
        need(digest(files.get(t.samples.MANIFEST) or b'') == seal, 'Заявленный SHA-256 не совпал с фактическим: SAMPLE.json')
        archive = t.kit.pack(contents(t, raw, files, check_sample(t, files)[0]))
        accept(t, archive, temp)
    need(t.bundle.observe(t.catalog, *given) == (raw, seen) and same(t, sample, stamp), 'Вход изменился во время сборки')
    need(place(t, out, [seen], sample) == target, 'Путь назначения изменился во время сборки')
    return target, archive


def check(t, archive, number, folders):
    seen = t.bundle.observe(t.catalog, archive, number)
    roots = [root(t, x) for x in (*folders[:1], *(x.partition('=')[2] for x in folders[1:3]), *folders[3:])]
    need(not any(roots[3] in (x, *x.parents) or x in roots[3].parents for x in roots[:3]) if roots else True,
         'Распакуйте образец отдельно от остальных папок')
    try:
        where = t.catalog.temp_workspace(seen[1][0])
        need(not any(x in (where, *where.parents) for x in (*roots, HERE)),
             'Папка временных файлов лежит внутри проверяемой или программы проверки')
        # The inner selector checks its three trees at its own earlier instant. Bind
        # all four roots to this longer operation as well, including sample readback.
        stamps = [t.catalog.snapshot_scan(x) for x in roots]
    except (OSError, ValueError):
        raise Refused('Папка временных файлов или проверяемая папка недоступна, содержит ссылку либо изменилась') from None
    with tempfile.TemporaryDirectory(prefix='enot-handoff-', dir=where) as tmp:
        temp = Path(tmp).resolve()
        files = accept(t, seen[0], temp, folders[:3])
        if folders:
            found, stamp = take(t, roots[3], temp / 'taken')
            for name in sorted(files.keys() | found.keys()):
                need(name in files, f'Лишний файл или папка в образце: {name}')
                need(name in found, f'В распакованном образце отсутствует: {name}')
                need(found[name] == files[name], f'Распакованный образец изменён: {name}')
            need(same(t, roots[3], stamp), 'Распакованный образец изменился во время проверки')
    need(all(same(t, x, stamp) for x, stamp in zip(roots, stamps)),
         'Распакованный комплект изменился во время общей проверки')
    need(t.bundle.observe(t.catalog, archive, number) == seen, 'Вход изменился во время проверки')


def main(args):
    say = lambda stream, text: getattr(sys, stream) and getattr(sys, stream).write(text + '\n')
    mode, rest = (args[0], args[1:]) if args else ('', [])
    making = mode not in ('--check', '--check-unpacked')
    no = 'Комплект не создан.' if making else 'Комплект не принят.'
    try:
        if making:
            need(len(args) == 8 and (args[0], args[3], args[6]) == ('--bundle', '--sample', '--out'), USAGE)
            rest = [args[i] for i in (1, 2, 4, 5, 7)]
        need(len(rest) == (5 if making else 6 if mode == '--check-unpacked' else 2)
             and all(x.strip() and not x.startswith('-') for x in rest), USAGE)
        need(all(re.fullmatch('[0-9a-f]{64}', x) for x in (rest[1], *rest[3:4 * making])), 'SHA-256 нужен целиком: 64 знака 0-9 a-f')
        t = Kit()
        say = t.page.say
        if making:
            target, archive = build(t, *rest)
        else:
            check(t, *rest[:2], rest[2:])
    except Refused as error:
        say('stderr', f'{no} {error}')
        return 2
    except (Exception, KeyboardInterrupt) as error:
        say('stderr', f'{no} Прервано ошибкой {type(error).__name__}')
        return 2
    if not making:
        say('stdout', 'Комплект принят' + ('; распакованные папки сверены' if len(rest) > 2 else '')
            + f': {FORMAT}\nSHA-256: {rest[1]}\nПять попыток и контрпример подтверждены программами чтения')
        return 0
    try:
        t.page.publish(target, archive)
    except (Exception, KeyboardInterrupt) as error:
        say('stderr', f'Комплект не записан: {type(error).__name__}')
        return 3
    if not t.kit.confirmed(target, archive):
        say('stderr', f'Комплект не подтверждён: по этому пути другие байты. Не используйте его: {target}')
        return 3
    say('stdout', f'Комплект создан: {target}\nSHA-256: {digest(archive)}\n{OWN}: {digest(t.files[OWN])}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))

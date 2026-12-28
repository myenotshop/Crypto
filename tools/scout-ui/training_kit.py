"""Developer tool: a separate offline training kit. The unchanged engine, training_start.py and a checked start.

py -3 -I -B training_kit.py --out NEW.zip
py -3 -I -B training_kit.py --check KIT.zip SHA256
py -3 -I -B training_kit.py --check-unpacked KIT.zip SHA256 FOLDER

Version 2 of the bundle and the handoff of sample and bundle stay as they are; this is a third, separate archive.
The kit holds the 35 pinned engine modules, the two helpers pinned by training_start.py, training_start.py itself,
a start (Тренировка.cmd and training.pyw), a guide, TRAINING.json and a copy of this file. Nothing from a checked
archive or folder is executed here; only names, sizes and bytes are compared.
training.pyw compares every other file of its folder with digests written into it and reconstructs TRAINING.json before training code runs,
protects the folder that holds the unpacked kit (the delivery root) and only then calls training_start.main
with that root. There is no fallback to the usual start, the usual profile or another folder.
Exit code 0: archive written, or the check passed. 2: refused. 3: writing failed or was not confirmed.
Integrity only: this file is the trust root, a replaced copy of it is not detected. Get its SHA-256 and that of
the kit separately from the files.
"""
import sys

if __name__ == '__main__' and not sys.flags.isolated:
    # Without -I a stray json.py beside this file would run before any check.
    sys.stderr and sys.stderr.write('Учебный комплект не создан и не проверен. Нужен запуск с ключами -I -B\n')
    raise SystemExit(2)

import io, json, os, re, stat, zipfile
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
OWN = 'training_kit.py'
FORMAT = 'enot-scout-training-kit/1'
START = 'e544308169e812017f12ba764610679790e861d86009d008b57bca0b75d28d32'     # training_start.py, blob d9e5ee5c
HELPERS = {'manifest_check.py': '13f5782a11b823c83363f3ffbeb32d51305118584d69042cc82089da11f7f5d5',
           'history_catalog.py': '0a6207d19f1cf72ab62b40d08952ec59dda0037bf38dbd1eeebe6faa1336c30e'}
ENGINE = 'c0d2e925d0c8dfe9ea95052560dd6fc4c431e5ac3116b0c0b700f8b87f34ffde'    # the same pin as in training_start.py
MODULES = tuple(f'tools/brain02/{x}.py' for x in ('fixture', 'focus_session', 'journal', 'link_m1', 'review')) + tuple(
    f'tools/enot-eval/{x}.py' for x in (
        'audit_schedule', 'capital', 'case_desktop', 'case_export', 'case_pairs', 'case_screen', 'costs', 'efficiency',
        'entry_eligibility', 'equity_grid', 'exit_eligibility', 'filter_evidence', 'linked', 'listing_radar', 'm1_horizon',
        'm1_turnover', 'memory', 'minute_chart', 'paired_order', 'panel', 'partial_results', 'radar_rehearsal', 'test_intent',
        'test_listing_radar', 'test_m1_turnover', 'test_trial', 'test_verified_radar', 'tick_horizon', 'trial', 'volume_scan'))
LAUNCH, CMD, GUIDE, MANIFEST, CHECKS = 'training.pyw', 'Тренировка.cmd', 'Начните с этого файла.txt', 'TRAINING.json', 'Проверка'
FIXED = ('training_start.py', *HELPERS, *MODULES)
NAMES = frozenset((*FIXED, LAUNCH, CMD, GUIDE, MANIFEST, f'{CHECKS}/{OWN}'))
MAX_FILE, MAX_TOTAL = 1 << 20, 8 << 20
USAGE = ('Формат команды: training_kit.py --out НОВЫЙ.zip, или --check КОМПЛЕКТ.zip SHA256, '
         'или --check-unpacked КОМПЛЕКТ.zip SHA256 ПАПКА')
NOTE = ('Сверка байтов, не подпись. Подменённый целиком комплект вместе с программой проверки изнутри не отличить, '
        'поэтому SHA-256 архива и training_kit.py нужно получить отдельно от него.')

LAUNCHER = '''"""Учебная тренировка «Енот». Сначала сверяет все файлы своей папки, потом открывает только тренировку.

Запуск: Тренировка.cmd или py -3 -I -B training.pyw. Без -I ничего не запускается.
Защищается папка, в которой лежит эта распакованная папка: корень передачи со всеми её частями.
Папку тренировки нужно выбирать вне него. Обычный профиль и обычный старт не открываются никогда.
Код выхода как у training_start.py: 0 окно показано, 1 отменено, 2 отказ.
"""
import sys

if __name__ == '__main__' and not sys.flags.isolated:
    sys.stderr and sys.stderr.write('Тренировка не открыта. Нужен запуск с ключами -I -B: откройте Тренировка.cmd\\n')
    raise SystemExit(2)

import json, os, stat, types
from hashlib import sha256
from pathlib import Path

OWN = 'training.pyw'
FILES = __FILES__
META = __META__
NAMES = frozenset((*FILES, OWN, 'TRAINING.json'))
DIRS = frozenset(p.as_posix() for name in NAMES for p in Path(name).parents if str(p) != '.')


class Refused(Exception):
    pass


def need(ok, reason):
    if not ok:
        raise Refused(reason)


def linked(path, st):
    return stat.S_ISLNK(st.st_mode) or bool(getattr(st, 'st_file_attributes', 0) & 0x400)


def place(file):
    """The real folder of this file. A path through a link would protect another place than the one shown."""
    named = Path(os.path.abspath(file)).parent
    real = Path(os.path.realpath(named))
    need(os.path.normcase(str(named)) == os.path.normcase(str(real)), 'Папка тренировки открыта через ссылку или сокращённое имя')
    return real


def scan(here):
    """Every name below here without following links. Returns {relative name: bytes}."""
    root_stat = here.lstat()
    need(not linked(here, root_stat) and stat.S_ISDIR(root_stat.st_mode) and not os.path.ismount(here),
         'Папка тренировки не является обычной папкой')
    found, pending = {}, [here]
    while pending:
        folder = pending.pop()
        for item in sorted(folder.iterdir()):
            st = item.lstat()
            name = item.relative_to(here).as_posix()
            need(not linked(item, st) and st.st_dev == root_stat.st_dev, f'В папке тренировки ссылка или другой том: {name}')
            if stat.S_ISDIR(st.st_mode):
                need(name in DIRS and not os.path.ismount(item), f'Лишняя папка или точка монтирования: {name}')
                pending.append(item)
            elif stat.S_ISREG(st.st_mode):
                need(name in NAMES, f'Лишний файл в папке тренировки: {name}')
                need(st.st_nlink == 1, f'Файл тренировки связан с другим: {name}')
                need(st.st_size <= 1 << 20, f'Файл тренировки слишком велик: {name}')
                found[name] = item.read_bytes()
            else:
                raise Refused(f'В папке тренировки особый файл: {name}')
    need(sum(map(len, found.values())) <= 8 << 20, 'Папка тренировки слишком велика')
    need('TRAINING.json' in found and OWN in found, 'В папке тренировки нет TRAINING.json или training.pyw')
    for name in sorted(FILES):
        need(name in found, f'В папке тренировки нет файла: {name}')
        need(sha256(found[name]).hexdigest() == FILES[name], f'Файл тренировки изменён: {name}')
    hashes = {name: sha256(found[name]).hexdigest() for name in sorted(NAMES - {'TRAINING.json'})}
    expected = (json.dumps(dict(META, files=hashes), ensure_ascii=False, indent=1) + '\\n').encode()
    need(found['TRAINING.json'] == expected, 'Список TRAINING.json или training.pyw изменён')
    return found


def delivery(here):
    """The folder that holds this kit and, by the guide, all other unpacked parts. It must be an ordinary folder."""
    root = here.parent
    # The accepted handoff layout has Архив/HANDOFF.json. Only existence is
    # examined, never the contents. A nested extraction there is ambiguous.
    need(not any(os.path.lexists(p / 'Архив' / 'HANDOFF.json') for p in root.parents),
         'Не распаковывайте вложенно: нужна папка тренировки непосредственно в корне передачи')
    need(len(root.parts) > 1 and root != Path(root.anchor), 'Распакуйте комплект в отдельную папку, например C:\\\\Enot\\\\train, не в корень диска')
    try:
        home = Path(os.path.realpath(Path.home()))
    except RuntimeError:
        raise Refused('Не удалось определить домашнюю папку') from None
    need(root != home and root not in home.parents, 'Распакуйте комплект в отдельную папку, например C:\\\\Enot\\\\train, не прямо в домашнюю')
    return root


def start(file, ask=None, say=None):
    say = say or (lambda text: sys.stderr and sys.stderr.write(text + '\\n'))
    try:
        sys.dont_write_bytecode = True
        here = place(file)
        files = scan(here)
        root = delivery(here)
        raw = files['training_start.py']
        made = types.ModuleType('training_start')
        made.__file__ = str(here / 'training_start.py')
        exec(compile(raw, made.__file__, 'exec'), made.__dict__)
    except (Refused, OSError, ValueError) as error:
        text = f'Тренировка не открыта. {error if isinstance(error, Refused) else "Папка недоступна: " + type(error).__name__}'
        say(text)
        try:
            if ask:
                ask.refuse(text)
            elif sys.platform == 'win32':
                import ctypes
                ctypes.windll.user32.MessageBoxW(0, text, 'Енот · тренировка', 16)
        except Exception:
            pass
        return 2
    say(f'Файлы тренировки сверены: {len(files)}. Защищена папка передачи: {root}')
    return made.main(ask, protect=[root])


if __name__ == '__main__':
    raise SystemExit(start(__file__))
'''

CMD_TEXT = ('@echo off\nsetlocal\nset "NoDefaultCurrentDirectoryInExePath=1"\ncd /d "%SystemRoot%\\System32" || exit /b 2\nwhere py >nul 2>nul\nif not errorlevel 1 (\n  py -3 -I -B "%~dp0training.pyw"\n) else (\n'
            '  python -I -B "%~dp0training.pyw"\n)\nif errorlevel 1 pause\n')

TEXT = '''УЧЕБНАЯ ТРЕНИРОВКА «ЕНОТ v0.1». Все цены придуманы. Это не рынок, не сделки и не допуск к торговле.
Ничего не устанавливает, интернет не нужен. Нужен Python 3.10 или новее с Tk.
Настоящая Windows, окно Tk, NTFS, junction и короткие имена 8.3 не проверялись.

Это отдельная поставка. Набор версии 2 и учебный комплект с образцом не меняются и проверяются прежними программами.

ШАГ 1. Проверить архив
Положите архив рядом с прежними папками передачи, например C:\\Enot\\train.zip.
certutil -hashfile C:\\Enot\\train.zip SHA256
Сравните с числом, присланным отдельно. Не совпало или сравнить не с чем — остановитесь.

ШАГ 2. Распаковать в новую папку внутри той же папки передачи
  C:\\Enot\\train
Если распаковщик добавил лишнюю вложенную папку, распакуйте заново: {cmd} должен лежать непосредственно в C:\\Enot\\train.
Защита всего комплекта вне этой папки не угадывает его местоположение; не переносите тренировку в другую папку.
Вся папка C:\\Enot будет защищена: ни тренировку, ни её папку нельзя будет создать внутри неё.

ШАГ 3. Проверить распакованное до первого запуска
Сначала отдельно сверьте SHA-256 программы проверки, не запускайте её до совпадения:
certutil -hashfile C:\\Enot\\train\\{checks}\\{own} SHA256
Откройте командную строку вне распакованных папок, с доверенным установленным Python. SHA256 — число из шага 1.
py -3 -I -B C:\\Enot\\train\\{checks}\\{own} --check C:\\Enot\\train.zip SHA256
py -3 -I -B C:\\Enot\\train\\{checks}\\{own} --check-unpacked C:\\Enot\\train.zip SHA256 C:\\Enot\\train
Обе команды должны ответить «принят»; иначе не запускайте комплект.

ШАГ 4. Тренировка
Откройте {cmd} только после шага 3, из доверенной Windows с установленным Python. Он сам сверит все файлы папки и только потом спросит, создать новую тренировку или открыть
прежнюю. Новую создавайте вне C:\\Enot и вне своей папки Enot-M1-v01, например C:\\Training\\t1.
Обычный «Разведчик» и папка Enot-M1-v01 при этом не открываются. При любом отказе окно не появится.

Чему доверять
{note}
SHA-256 файлов перечислены в {manifest}.
'''


class Refused(Exception):
    pass


def need(ok, reason):
    if not ok:
        raise Refused(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def engine_digest(files):
    return digest(json.dumps([[x, digest(files[x])] for x in sorted(MODULES)]).encode())


def dos(text, encoding='utf-8-sig'):
    return text.replace('\r\n', '\n').replace('\n', '\r\n').encode(encoding)


def judge(fixed):
    """The pinned part: training_start.py, its two helpers and the 35 modules it pins."""
    need(set(fixed) == set(FIXED), 'Состав программ тренировки не соответствует штатному')
    need(digest(fixed['training_start.py']) == START, 'Файл программы отсутствует или изменён: training_start.py')
    for name, pin in HELPERS.items():
        need(digest(fixed[name]) == pin, f'Файл программы отсутствует или изменён: {name}')
    need(engine_digest(fixed) == ENGINE, 'Файлы «Разведчика» отсутствуют или другой версии')


def contents(fixed, own):
    """All files of the kit. They depend on the pinned files and on this tool only."""
    judge(fixed)
    files = {**fixed, CMD: dos(CMD_TEXT, 'ascii'), f'{CHECKS}/{OWN}': own,
             GUIDE: dos(TEXT.format(cmd=CMD, checks=CHECKS, own=OWN, note=NOTE, manifest=MANIFEST))}
    # The launcher pins every other file and derives the exact manifest from
    # the checked bytes, including its own file: no circular embedded digest.
    header = dict(format=FORMAT, synthetic=True, market_data=False, training_start=START, engine=ENGINE,
                  start=[CMD, LAUNCH], protects='папка, в которой лежит распакованный комплект', note=NOTE)
    files[LAUNCH] = dos(LAUNCHER.replace('__FILES__', '{\n' + ''.join(
        f'    {name!r}: {digest(raw)!r},\n' for name, raw in sorted(files.items())) + '}').replace('__META__', repr(header)), 'utf-8')
    info = dict(header, files={name: digest(raw) for name, raw in sorted(files.items())})
    files[MANIFEST] = (json.dumps(info, ensure_ascii=False, indent=1) + '\n').encode()
    need(set(files) == NAMES, 'Состав комплекта тренировки не соответствует штатному')
    return files


def pack(files):
    """Stored, sorted, fixed times and modes: the same files always give the same bytes."""
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_STORED) as z:
        for name in sorted(files):
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            info.flag_bits |= 0x800
            z.writestr(info, files[name])
    return out.getvalue()


def unpack(raw):
    reason = 'Архив тренировки повреждён или записан не штатным сборщиком'
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            infos = z.infolist()
            need(len(infos) <= 2 * len(NAMES) and all(x.compress_type == zipfile.ZIP_STORED and not x.is_dir() for x in infos)
                 and all(x.file_size <= MAX_FILE for x in infos) and sum(x.file_size for x in infos) <= MAX_TOTAL, reason)
            files = {x.filename: z.read(x) for x in infos}
    except (zipfile.BadZipFile, zipfile.LargeZipFile, EOFError, ValueError, NotImplementedError, RuntimeError, OSError):
        raise Refused(reason) from None
    need(len(files) == len(infos) and set(files) == NAMES, 'Состав комплекта тренировки не соответствует штатному')
    return files


def own_bytes():
    path = HERE / OWN
    try:
        need(not path.is_symlink() and path.is_file(), 'Не удалось прочитать программу проверки')
        return path.read_bytes()
    except OSError:
        raise Refused('Не удалось прочитать программу проверки') from None


def accept(raw):
    """The whole judgement of an archive: it must be exactly what this tool writes."""
    files = unpack(raw)
    own = own_bytes()
    need(files[f'{CHECKS}/{OWN}'] == own, 'Программа проверки в архиве отличается от запущенной')
    need(pack(contents({x: files[x] for x in FIXED}, own)) == raw, 'Комплект отличается от того, что пишет этот сборщик')
    return files


def linked(st):
    return stat.S_ISLNK(st.st_mode) or bool(getattr(st, 'st_file_attributes', 0) & 0x400)


def observe(name, number):
    need(re.fullmatch('[0-9a-f]{64}', number or ''), 'SHA-256 нужен целиком: 64 знака 0-9 a-f')
    path = Path(name)
    try:
        st = path.lstat()
        need(not linked(st) and stat.S_ISREG(st.st_mode) and st.st_size <= MAX_TOTAL + (1 << 20), 'Архив недоступен, это ссылка или не файл')
        raw = path.read_bytes()
    except OSError:
        raise Refused('Архив недоступен') from None
    need(digest(raw) == number, 'Заявленный SHA-256 не совпал с фактическим')
    return raw


def tree(folder):
    """Every name below folder, without following links: {relative name: bytes}. Read-only."""
    root = Path(folder)
    allowed_dirs = {p.as_posix() for name in NAMES for p in Path(name).parents if str(p) != '.'}
    try:
        st = root.lstat()
        need(root.is_absolute() and not linked(st) and stat.S_ISDIR(st.st_mode)
             and os.path.normcase(os.path.realpath(root)) == os.path.normcase(str(root)),
             'Нужен прямой полный путь к распакованной папке, без ссылок и сокращённых имён')
        need(not os.path.ismount(root) and not any(os.path.lexists(p / 'Архив' / 'HANDOFF.json') for p in root.parent.parents),
             'Не распаковывайте вложенно: нужна папка тренировки непосредственно в корне передачи')
        device = st.st_dev
        found, pending = {}, [root]
        while pending:
            here = pending.pop()
            for item in sorted(here.iterdir()):
                st, name = item.lstat(), item.relative_to(root).as_posix()
                need(not linked(st) and st.st_dev == device, f'В распакованной папке ссылка или другой том: {name}')
                if stat.S_ISDIR(st.st_mode):
                    need(name in allowed_dirs and not os.path.ismount(item), f'Лишняя папка или точка монтирования: {name}')
                    pending.append(item)
                elif stat.S_ISREG(st.st_mode):
                    need(name in NAMES, f'Лишний файл в распакованной папке: {name}')
                    need(st.st_nlink == 1, f'Файл распакованной папки связан с другим: {name}')
                    need(st.st_size <= MAX_FILE, f'Распакованный файл слишком велик: {name}')
                    found[name] = item.read_bytes()
                else:
                    raise Refused(f'В распакованной папке особый файл: {name}')
    except OSError:
        raise Refused('Распакованная папка недоступна или изменилась во время чтения') from None
    need(sum(map(len, found.values())) <= MAX_TOTAL, 'Распакованная папка слишком велика')
    return found


def check(archive, number, folder=None):
    raw = observe(archive, number)
    files = accept(raw)
    if folder is not None:
        found = tree(folder)
        for name in sorted(NAMES):
            need(name in found, f'В распакованной папке отсутствует: {name}')
            need(found[name] == files[name], f'Распакованный файл изменён: {name}')
        need(tree(folder) == found, 'Распакованная папка изменилась во время проверки')
    need(observe(archive, number) == raw, 'Архив изменился во время проверки')


def build(out):
    """From the repository this file lives in. Every pinned file is judged before anything is written."""
    target = Path(out)
    need(target.is_absolute() and target.suffix.lower() == '.zip', 'Нужен полный путь к новому файлу .zip')
    need(not os.path.lexists(target), 'По этому пути уже что-то есть. Нужен новый файл')
    try:
        parent = target.parent
        need(parent.is_dir() and os.path.normcase(os.path.realpath(parent)) == os.path.normcase(str(parent)),
             'Папка назначения недоступна или путь к ней проходит через ссылку')
        repo = HERE.parent.parent
        fixed = {}
        for name in FIXED:
            path = HERE / name if '/' not in name else repo / name
            need(not path.is_symlink() and path.is_file(), f'Файл программы отсутствует: {name}')
            fixed[name] = path.read_bytes()
    except OSError:
        raise Refused('Файлы программы недоступны') from None
    need(not (target.parent == HERE or HERE in target.parents or repo in target.parents),
         'Комплект нельзя сохранять внутри программы')
    archive = pack(contents(fixed, own_bytes()))
    accept(archive)
    return target, archive


def publish(target, archive):
    with open(target, 'xb') as f:
        f.write(archive)
        f.flush()
        os.fsync(f.fileno())
    return target.read_bytes() == archive


def main(args):
    say = lambda stream, text: getattr(sys, stream) and getattr(sys, stream).write(text + '\n')
    mode = args[0] if args else ''
    making = mode == '--out'
    no = 'Комплект тренировки не создан.' if making else 'Комплект тренировки не принят.'
    try:
        need((len(args), mode) in ((2, '--out'), (3, '--check'), (4, '--check-unpacked'))
             and all(x.strip() and not x.startswith('-') for x in args[1:]), USAGE)
        if making:
            target, archive = build(args[1])
        else:
            check(*args[1:])
    except Refused as error:
        say('stderr', f'{no} {error}')
        return 2
    except (Exception, KeyboardInterrupt) as error:
        say('stderr', f'{no} Прервано ошибкой {type(error).__name__}')
        return 2
    if not making:
        say('stdout', f'Комплект тренировки принят' + ('; распакованная папка сверена' if mode == '--check-unpacked' else '')
            + f': {FORMAT}\nSHA-256: {args[2]}')
        return 0
    try:
        ok = publish(target, archive)
    except (Exception, KeyboardInterrupt) as error:
        say('stderr', f'Комплект тренировки не записан: {type(error).__name__}')
        return 3
    if not ok:
        say('stderr', f'Комплект тренировки не подтверждён: по этому пути другие байты. Не используйте его: {target}')
        return 3
    say('stdout', f'Комплект тренировки создан: {target}\nSHA-256: {digest(archive)}\n{OWN}: {digest(own_bytes())}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))

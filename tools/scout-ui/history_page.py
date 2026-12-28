"""One command: verified closed catalog run -> readable HTML page in a new file.

py -3 -I -B history_page.py --out NEW.html --closed PROFILE SHA=KIT [SHA=KIT ...]

Run from the unpacked ZIP. Its catalog_launch.py runs once, unchanged, and history_report.py
renders exactly the bytes it printed. NEW.html appears complete or not at all.
Exit code 0: overview written. 2: refused, no file. 3: writing failed, no file.
Laboratory form, page on stdout: --package PACKAGE instead of --out NEW.html.
There 2 is a refusal page and 3 an incomplete one.
Integrity only: this file is the trust root, a replaced copy of it is not detected.
"""
import sys

REFUSAL = '''<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><title>Отчёт не составлен · Енот «Разведчик»</title></head>
<body><main><h1>Отчёт не составлен</h1>
<p role="alert"><b>Причина.</b> %s.</p>
<p>Количества и список попыток не показаны. Это не значит, что попыток не было.</p>
<p>Прежний отчёт, если он сохранился, к этому запуску не относится.</p>
<p>Учебный контур Разведчика.</p></main></body></html>
'''
SAVING = sys.argv[1:2] == ['--out']
if __name__ == '__main__' and sys.stdout is None and not SAVING:
    raise SystemExit(3)
if __name__ == '__main__' and not sys.flags.isolated:
    # Without -I a stray json.py beside this file would run before any check.
    if SAVING:
        sys.stderr and sys.stderr.write('Отчёт не создан. Нужен запуск с ключами -I -B\n')
    else:
        sys.stdout.buffer.write((REFUSAL % 'Нужен запуск с ключами -I -B').encode('utf-8'))
    raise SystemExit(2)

import json, os, re, stat, subprocess, tempfile, types
from hashlib import sha256
from html import escape, unescape
from pathlib import Path

# Everything executed here, besides the 35 kit modules that the catalog pins itself.
PINNED = {
    'catalog_launch.py': '8f08b4ac2e77afa27218f6ab20a7b3a5bd3e6f908dc59b627988666396b4c3c8',
    'manifest_check.py': '13f5782a11b823c83363f3ffbeb32d51305118584d69042cc82089da11f7f5d5',
    'history_catalog.py': '0a6207d19f1cf72ab62b40d08952ec59dda0037bf38dbd1eeebe6faa1336c30e'}
REPORT = 'b74cc0240ea75aa2cd45977b13b138610a0d265b58ad896824bcb276a128815c'
USAGE = 'Формат команды: history_page.py --package PACKAGE --closed PROFILE SHA=KIT [SHA=KIT ...]'
SAVE_USAGE = 'Формат команды: history_page.py --out НОВЫЙ.html --closed PROFILE SHA=KIT [SHA=KIT ...]'
# Match the catalog's per-source inventory limits, including non-directory entries.
MAX_DEST_ENTRIES = 25000
MAX_DEST_DEPTH = 80
# The child executes the checked launcher bytes; the launcher file is not reopened to run it.
BOOT = ('import sys, json; raw = sys.stdin.buffer.read(); '
        'pins = json.loads(sys.argv[1]); sys.argv = sys.argv[2:]; '
        'exec(compile(raw, sys.argv[0], "exec"), {"__name__": "__main__", '
        '"__file__": sys.argv[0], "ENOT_EXPECTED_PINS": pins})')


class Refused(Exception):
    pass


def need(ok, reason):
    if not ok:
        raise Refused(reason)


def checked(path, digest):
    try:
        raw = None if path.is_symlink() or not path.is_file() else path.read_bytes()
    except OSError:
        raw = None
    need(raw is not None and sha256(raw).hexdigest() == digest, f'Файл программы отсутствует или изменён: {path.name}')
    return raw


def program(package):
    files = {name: checked(package / name, digest) for name, digest in PINNED.items()}
    files['history_report.py'] = checked(Path(__file__).resolve().with_name('history_report.py'), REPORT)
    return files


def module(name, raw, **given):
    made = types.ModuleType(name)
    made.__dict__.update(given)
    exec(compile(raw, name + '.py', 'exec'), made.__dict__)
    return made


def gate(args, first, usage):
    """Arguments only, before any path lookup. The launcher repeats its own full gate."""
    need(len(args) >= 5 and args[0] == first, usage)
    need(args[2] == '--closed', 'Требуется --closed: все писатели остановлены или источник неизменяем')
    need(all(x.strip() and not x.startswith('-') for x in (args[1], *args[3:]))
         and all(all(part.strip() for part in x.partition('=')) for x in args[4:]), usage)


def build(args, own=None):
    """Return (code, page). Any doubt raises; a partial page is never returned."""
    gate(args, '--package', USAGE)
    package = Path(args[1]).resolve()
    files = program(package)
    catalog = module('history_catalog', files['history_catalog.py'])
    report = module('history_report', files['history_report.py'], c=catalog)
    need(all(catalog.load_kit(spec)[1] for spec in args[4:]), 'Нужны только опознанные комплекты SHA=KIT')

    # The manifest read by the child must name these very programs before it runs any of them.
    pins = {**PINNED, 'history_report.py': REPORT, **(own or {})}
    done = subprocess.run([sys.executable, '-I', '-B', '-c', BOOT, json.dumps(pins), str(package / 'catalog_launch.py'), *args[2:]],
                          input=files['catalog_launch.py'], stdout=subprocess.PIPE)
    program(package)    # the same pins again: a program lost or changed during the run voids it
    need(done.returncode in (0, 2), f'Каталог завершился с непредусмотренным кодом {done.returncode}')
    need(done.stdout, 'Каталог ничего не ответил')
    code, page = report.render(done.stdout)
    need(code == 2 or done.returncode == 0, 'Код завершения каталога противоречит его ответу')
    if code == 0:
        kits = [k for row in json.loads(done.stdout)['episodes'] for k in row['kits']]
        need(all(k['state'] != report.UNKNOWN_KIT for k in kits), 'Комплект изменился во время проверки')
        # A crashed or timed out reader is a failed run, not a finding about the record.
        need(all(k['raw'] is not None for k in kits), 'Программа чтения не ответила по части записей')
    return code, page


def send(page, out, start):
    """Write everything or raise. A cut overview must not remain in a regular file."""
    data = memoryview(page.encode('utf-8'))
    try:
        while data:
            wrote = out.write(data)
            if not wrote:
                raise OSError('Output is not writable')
            data = data[wrote:]
    except OSError:
        if start is not None:
            os.ftruncate(out.fileno(), start)
            os.lseek(out.fileno(), start, os.SEEK_SET)
        raise


def destination(name, sources, html_name):
    """Resolved new path in an existing folder that is not one of the source folders."""
    path = Path(name)
    need(html_name(path.name), 'Имя отчёта должно быть обычным и оканчиваться на .html')
    try:
        parent = path.parent.resolve(strict=True)
        need(parent.is_dir(), 'Папка для отчёта недоступна')
        place = os.stat(parent)
    except (OSError, RuntimeError):
        raise Refused('Папка для отчёта недоступна') from None

    try:
        # Compare folder identities (including bind aliases), with bounded read-only
        # traversal before any catalog/reader process. Do not follow directory links.
        for source in sources:
            root = Path(source).resolve(strict=True)
            need(root.is_dir(), 'Папка профиля или комплекта недоступна')
            pending = [(root, 0)]
            entries = 1
            while pending:
                folder, depth = pending.pop()
                need(not os.path.samestat(os.stat(folder), place), 'Отчёт нельзя сохранять внутри профиля или комплекта')
                with os.scandir(folder) as children:
                    for child in children:
                        entries += 1
                        need(entries <= MAX_DEST_ENTRIES and depth + 1 <= MAX_DEST_DEPTH,
                             'Превышен предел проверки папки назначения')
                        if child.is_dir(follow_symlinks=False) and not getattr(child, 'is_junction', lambda: False)():
                            pending.append((Path(child.path), depth + 1))
    except (OSError, RuntimeError):
        raise Refused('Папка профиля или комплекта недоступна') from None
    need(not os.path.lexists(parent / path.name), 'Файл с таким именем уже есть, он не изменён')
    return parent / path.name


def publish(target, data):
    """Complete new file or none. A hard link never replaces an existing name."""
    fd, temp = tempfile.mkstemp(prefix='.enot-report-', suffix='.tmp', dir=target.parent)
    ready = False
    try:
        with open(fd, 'wb') as out:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
        if Path(temp).read_bytes() != data:
            raise OSError('Written bytes differ')
        ready = True
        os.link(temp, target)
    except (OSError, KeyboardInterrupt):
        # Python may deliver an interrupt after the kernel committed the link.
        # Never delete the destination: if it is the verified temp inode, the
        # complete report already exists; otherwise preserve the original error.
        if not ready:
            raise
        try:
            original, final = os.lstat(temp), os.lstat(target)
            committed = stat.S_ISREG(final.st_mode) and os.path.samestat(original, final)
        except OSError:
            committed = False
        if not committed:
            raise
    finally:
        try:
            os.unlink(temp)
        except (OSError, KeyboardInterrupt):
            # Cleanup is not the publication decision; a complete HTML file
            # remains valid even if the temporary name could not be removed.
            say('stderr', f'Не удалось удалить временный файл: {temp}')


def say(stream, message):
    """A closed or full console must not change the exit code."""
    try:
        out = getattr(sys, stream)
        if out is not None:
            out.reconfigure(errors='backslashreplace')
            out.write(message + '\n')
            out.flush()
    except OSError:
        setattr(sys, stream, None)


def save(args):
    try:
        gate(args, '--out', SAVE_USAGE)
        home = Path(__file__).resolve().parent
        own = {'history_page.py': sha256(Path(__file__).resolve().read_bytes()).hexdigest()}
        files = program(home)
        checker = module('manifest_check', files['manifest_check.py'])
        catalog = module('history_catalog', files['history_catalog.py'])
        need(all(spec.partition('=')[0] in catalog.TRUSTED for spec in args[4:]),
             'Нужны только опознанные комплекты SHA=KIT')
        where = args[1], [home, args[3], *(x.partition('=')[2] for x in args[4:])], checker.html_name
        destination(*where)
        code, page = build(['--package', str(home), *args[2:]], own)
        if code:
            reason = re.search(r'<b>Причина\.</b> (.*?)</p>', page, re.S)
            raise Refused(unescape(reason[1]) if reason else 'Каталог отказал')
        target = destination(*where)
    except Refused as error:
        say('stderr', f'Отчёт не создан. {error}')
        return 2
    except (Exception, KeyboardInterrupt) as error:
        say('stderr', f'Отчёт не создан. Проверка прервана ошибкой {type(error).__name__}')
        return 2
    data = page.encode('utf-8')
    try:
        publish(target, data)
    except (Exception, KeyboardInterrupt) as error:
        say('stderr', f'Отчёт не записан: {type(error).__name__}')
        return 3
    say('stdout', f'Отчёт создан: {target}\nSHA-256: {sha256(data).hexdigest()}')
    return 0


def main(args):
    if args[:1] == ['--out']:
        return save(args)
    # Unbuffered: a failed write is seen here and nothing is retried at interpreter exit.
    out = open(sys.stdout.fileno(), 'wb', buffering=0, closefd=False)
    info = os.fstat(out.fileno())
    start = info.st_size if stat.S_ISREG(info.st_mode) else None
    try:
        code, page = build(args)
    except Refused as error:
        code, page = 2, REFUSAL % escape(str(error))
    except (Exception, KeyboardInterrupt) as error:
        code, page = 2, REFUSAL % f'Проверка прервана ошибкой {type(error).__name__}'
    try:
        send(page, out, start)
        return code
    except OSError as error:
        sys.stderr and sys.stderr.write(f'Report was not written completely: {type(error).__name__}\n')
    if start is not None and code == 0:
        try:
            send(REFUSAL % 'Страница не поместилась или не записалась целиком', out, start)
        except OSError:
            pass
    return 3


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))

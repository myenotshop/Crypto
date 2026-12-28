"""One command: verified closed catalog run -> readable HTML page on stdout.

python3 -I -B history_page.py --package PACKAGE --closed PROFILE SHA=KIT [SHA=KIT ...] > report.html

PACKAGE is the unpacked ZIP with manifest.json. Its catalog_launch.py runs once, unchanged, and
history_report.py renders exactly the bytes it printed. Laboratory tool, not in the ZIP.
Exit code 0: overview. 2: refusal page. 3: the page could not be written completely.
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
if __name__ == '__main__' and sys.stdout is None:
    raise SystemExit(3)
if __name__ == '__main__' and not sys.flags.isolated:
    # Without -I a stray json.py beside this file would run before any check.
    sys.stdout.buffer.write((REFUSAL % 'Нужен запуск с ключами -I -B').encode('utf-8'))
    raise SystemExit(2)

import json, os, stat, subprocess, types
from hashlib import sha256
from html import escape
from pathlib import Path

# Everything executed here, besides the 35 kit modules that the catalog pins itself.
PINNED = {
    'catalog_launch.py': 'cebad383b56a459bfcfb5b5f4bbd810dea37f2af976b289f74b7f882cc03e6d6',
    'manifest_check.py': '753780d667a8eabe7b4b83dfce6082694dc548f1951bbd6b81d0a0eb15a4a175',
    'history_catalog.py': '0a6207d19f1cf72ab62b40d08952ec59dda0037bf38dbd1eeebe6faa1336c30e'}
REPORT = 'b74cc0240ea75aa2cd45977b13b138610a0d265b58ad896824bcb276a128815c'
USAGE = 'Формат команды: history_page.py --package PACKAGE --closed PROFILE SHA=KIT [SHA=KIT ...]'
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


def build(args):
    """Return (code, page). Any doubt raises; a partial page is never returned."""
    # Gate before any path lookup. The launcher repeats its own full gate.
    need(len(args) >= 5 and args[0] == '--package', USAGE)
    need(args[2] == '--closed', 'Требуется --closed: все писатели остановлены или источник неизменяем')
    need(all(x.strip() and not x.startswith('-') for x in (args[1], *args[3:]))
         and all(all(part.strip() for part in x.partition('=')) for x in args[4:]), USAGE)
    package = Path(args[1]).resolve()
    files = program(package)
    catalog = module('history_catalog', files['history_catalog.py'])
    report = module('history_report', files['history_report.py'], c=catalog)
    need(all(catalog.load_kit(spec)[1] for spec in args[4:]), 'Нужны только опознанные комплекты SHA=KIT')

    done = subprocess.run([sys.executable, '-I', '-B', '-c', BOOT, json.dumps(PINNED), str(package / 'catalog_launch.py'), *args[2:]],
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


def main(args):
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

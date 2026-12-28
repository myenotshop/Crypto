"""Developer tool: version 2 of the offline bundle, for the main ZIP with the «Просмотр эпизода» tab.

py -3 -I -B tools/scout-ui/selector_bundle.py --main MAIN.zip SHA256 --reader SHA READER.zip SHA256
    --reader SHA READER.zip SHA256 --out NEW.zip
py -3 -I -B tools/scout-ui/selector_bundle.py --check BUNDLE.zip SHA256
py -3 -I -B tools/scout-ui/selector_bundle.py --check-unpacked BUNDLE.zip SHA256 MAIN_DIR SHA=READER_DIR SHA=READER_DIR

Version 1 stays with bundle_kit.py, unchanged; neither tool accepts the main ZIP of the other. All rules of
archives, readers, places and publication are those of bundle_kit.py, run from its pinned bytes.
What is new: episode_view.py is a required file of the main ZIP. manifest.json inside that ZIP does not list it,
so the fingerprint below covers it and BUNDLE.json lists every file of the main ZIP, manifest.json included.
Exit code 0: archive written, or the checked bundle is exactly what this tool writes. 2: refused.
3: writing failed or was not confirmed.
Integrity only: this file is the trust root, a replaced copy of it is not detected. Get its SHA-256 and that of
the bundle separately from the files.
"""
import sys

if __name__ == '__main__' and not sys.flags.isolated:
    # Without -I a stray json.py beside this file would run before any check.
    sys.stderr and sys.stderr.write('Набор не создан. Нужен запуск с ключами -I -B\n')
    raise SystemExit(2)

import json, os, re, stat, types
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
BUNDLE = 'bb9c5e4ebacb6f9ca56a426c42ae9add1ae2dd4da9f504ecaba30b795a3a8c59'     # bundle_kit.py, it pins the rest
# The accepted commit whose sources are packed, and the fingerprint of its 52 files (all but manifest.json).
BASE = 'd9bd2a197ec04c2a90f4d178c870538e5025030b'
MAIN = '7bd8bdbb360f3095e41a511ef7e88818e41ce43340daa6807516d192991d8acd'
FORMAT, VIEW = 'enot-scout-bundle/2', 'episode_view.py'
OTHER = 'Основной ZIP другой версии: в нём нет просмотра эпизода. Прежний набор собирает bundle_kit.py'
USAGE = ('Формат команды: selector_bundle.py --main ОСНОВНОЙ.zip SHA256 --reader SHA ЧТЕНИЕ.zip SHA256 '
         '--reader SHA ЧТЕНИЕ.zip SHA256 --out НОВЫЙ.zip или selector_bundle.py --check НАБОР.zip SHA256 '
         'или selector_bundle.py --check-unpacked НАБОР.zip SHA256 РАЗВЕДЧИК SHA=ПАПКА SHA=ПАПКА')
STEP = '''8. Вкладка «Просмотр эпизода» открывает по одному ID из этого отчёта. План и исход сохраняются отдельно,
   каждый в свой новый файл и со своей галочкой. Если подходят сразу два комплекта, просмотр откажет.
{twins}'''


def say(stream, text):
    out = getattr(sys, stream)
    if out:
        out.reconfigure(errors='backslashreplace')
        out.write(text + '\n')


def versioned():
    """bundle_kit.py from its pinned bytes, with version 2 in place of the names that define version 1."""
    path = HERE / 'bundle_kit.py'
    try:
        raw = None if path.is_symlink() or not path.is_file() else path.read_bytes()
    except OSError:
        raw = None
    if raw is None or sha256(raw).hexdigest() != BUNDLE:
        return None
    b = types.ModuleType('bundle_kit')
    b.__file__ = str(path)
    exec(compile(raw, str(path), 'exec'), b.__dict__)
    first_contents = b.contents

    def check_main(catalog, checker, raw):
        files = b.entries(raw)
        need, required = b.need, checker.module_paths() | checker.ROOT_FILES | {'manifest.json'}
        need(VIEW in files or not required <= files.keys(), OTHER)
        extra = files.keys() - required - {VIEW}
        need(required | {VIEW} <= files.keys() and len(extra) == 1 and checker.html_name(next(iter(extra))),
             'Состав основного ZIP не соответствует штатному')
        listed = {k: b.digest(v) for k, v in files.items() if k not in ('manifest.json', VIEW)}
        need(files['manifest.json'] == json.dumps(listed, ensure_ascii=False, indent=2).encode(),
             'Манифест основного ZIP не соответствует файлам')
        # The fingerprint normalizes six synthetic IDs, not their uniqueness.
        ids = re.findall(rb'"id":"([0-9a-f]{64})"', files[next(iter(extra))])
        need(len(ids) == b.HTML_IDS, 'Учебная страница основного ZIP не опознана')
        need(len(set(ids)) == len(ids), 'Учебные ID основного ZIP повторяются')
        # Everything but manifest.json, the viewer included.
        need(b.fingerprint(catalog, files, next(iter(extra))) == MAIN, 'Основной ZIP собран не из принятой базы')
        return files

    def contents(catalog, main, readers):
        outer, rows = first_contents(catalog, main, readers)
        info = json.loads(outer[b.MANIFEST])
        info['format'] = FORMAT
        info['main']['files'] = {name: b.digest(main[1][name]) for name in sorted(main[1])}
        outer[b.MANIFEST] = (json.dumps(info, ensure_ascii=False, indent=1) + '\n').encode()
        return outer, rows

    b.BASE, b.MAIN, b.USAGE, b.check_main, b.contents = BASE, MAIN, USAGE, check_main, contents
    b.MAIN_NAME = '1 Разведчик с просмотром эпизода.zip'
    b.TEXT = b.TEXT.replace('Набор «Разведчика» для проверки отчёта расходов.',
                            'Набор «Разведчика», версия 2: отчёт расходов и просмотр эпизода.').replace('{twins}', STEP)
    return b


def folder_stamp(b, catalog, root, files):
    """Read only the exact expected archive inventory; do not follow links or execute files."""
    root = catalog.checked_root(root)
    children = {'.': set()}
    for name in files:
        parts = name.split('/')
        for i, part in enumerate(parts):
            parent = '/'.join(parts[:i]) or '.'
            children.setdefault(parent, set()).add(part)
            if i < len(parts) - 1:
                children.setdefault('/'.join(parts[:i+1]), set())
    rows = []
    def visit(p, name):
        b.need(not catalog.linked(p), 'Ссылка в распакованном наборе: ' + name)
        before = p.lstat()
        token = catalog.identity(before)
        if name in children:
            b.need(stat.S_ISDIR(before.st_mode), 'Вместо папки распакован файл: ' + name)
            remaining = set(children[name])
            with os.scandir(p) as it:
                for entry in it:
                    b.need(entry.name in remaining, 'Лишний файл или папка: ' + name + '/' + entry.name)
                    remaining.remove(entry.name)
            b.need(not remaining, 'В распакованном наборе отсутствуют файлы: ' + name)
            for part in sorted(children[name]):
                visit(p / part, part if name == '.' else name + '/' + part)
        else:
            expected = files[name]
            b.need(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_size == len(expected),
                   'Необычный или изменённый распакованный файл: ' + name)
            flags = os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0) | getattr(os, 'O_BINARY', 0)
            with os.fdopen(os.open(p, flags), 'rb') as f:
                b.need(catalog.identity(os.fstat(f.fileno())) == token, 'Распакованный файл изменился: ' + name)
                raw = f.read(len(expected)+1)
                b.need(raw == expected and catalog.identity(os.fstat(f.fileno())) == token,
                       'Распакованные байты отличаются: ' + name)
        b.need(catalog.identity(p.lstat()) == token, 'Распакованный набор изменился: ' + name)
        rows.append((name, token))
    visit(root, '.')
    b.need(catalog.checked_root(root) == root, 'Путь распакованного набора изменился')
    return root, tuple(rows)


def unpacked_stamp(b, catalog, args, main, readers):
    b.need(len(args) == 3 and all(x.strip() and not x.startswith('-') for x in args), USAGE)
    paths = {}
    for spec in args[1:]:
        sha, sep, path = spec.partition('=')
        b.need(sep and sha in readers and path and sha not in paths, 'Укажите ровно два SHA из набора и их папки')
        paths[sha] = path
    roots = [catalog.checked_root(args[0]), *(catalog.checked_root(paths[x]) for x in sorted(readers))]
    b.need(all(a != c and a not in c.parents and c not in a.parents for i, a in enumerate(roots) for c in roots[i+1:]),
           'Распакуйте три ZIP в отдельные папки')
    return tuple(folder_stamp(b, catalog, root, files) for root, files in zip(
        roots, (main[1], *(readers[x][1] for x in sorted(readers)))))


def check(b, args, unpacked=False):
    """A finished bundle must be, byte for byte, what this tool writes from the archives inside it."""
    try:
        b.need(len(args) == (5 if unpacked else 2) and all(x.strip() and not x.startswith('-') for x in args), USAGE)
        b.need(re.fullmatch('[0-9a-f]{64}', args[1]), 'SHA-256 входа нужен целиком: 64 знака 0-9 a-f')
        kit, page, catalog, checker = b.trusted()
        seen = b.observe(catalog, *args[:2])
        files = b.entries(seen[0])
        b.need(b'"format": "enot-scout-bundle/1"' not in files.get(b.MANIFEST, b''), 'Это набор прежней версии 1, здесь только 2')
        names = [x for x in files if x not in (b.MAIN_NAME, b.GUIDE, b.MANIFEST)]
        shas = [x for name in names for x in catalog.TRUSTED if name[1:] == f' Чтение {x[:8]}.zip']
        b.need(len(files) == 5 and len(names) == len(shas) == 2 and b.MAIN_NAME in files
               and len({catalog.TRUSTED[x] for x in shas}) == 2, 'Состав набора не соответствует штатному')
        main = files[b.MAIN_NAME], b.check_main(catalog, checker, files[b.MAIN_NAME])
        readers = {x: (files[name], b.check_reader(kit, catalog, x, files[name])) for x, name in zip(shas, names)}
        b.need(kit.pack(b.contents(catalog, main, readers)[0]) == seen[0], 'Набор отличается от того, что пишет этот сборщик')
        if unpacked:
            stamp = unpacked_stamp(b, catalog, args[2:], main, readers)
            b.need(unpacked_stamp(b, catalog, args[2:], main, readers) == stamp, 'Распакованный набор изменился во время проверки')
        b.need(b.observe(catalog, *args[:2]) == seen, 'Вход изменился во время проверки')
    except b.Refused as error:
        return 2, f'Набор не принят. {error}'
    except (Exception, KeyboardInterrupt) as error:
        return 2, f'Набор не принят. Проверка прервана ошибкой {type(error).__name__}'
    return 0, '\n'.join((f'Набор принят: {FORMAT}' + ('; распакованы и сверены все три комплекта' if unpacked else ''), f'SHA-256: {args[1]}', f'База основного ZIP: {BASE}',
                         f'Отпечаток основного ZIP: {MAIN}', *(f'Комплект чтения: {x}' for x in sorted(shas))))


def main(args):
    b = versioned()
    if b is None:
        say('stderr', 'Набор не создан. Файл программы отсутствует или изменён: bundle_kit.py')
        return 2
    if args[:1] not in (['--check'], ['--check-unpacked']):
        return b.main(args)
    code, text = check(b, args[1:], unpacked=args[0] == '--check-unpacked')
    say('stderr' if code else 'stdout', text)
    return code


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))

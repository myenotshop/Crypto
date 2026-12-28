"""Developer tool: put the 35 reader files of one known build into a new portable ZIP.

py -3 -I -B tools/scout-ui/reader_kit.py --sha SHA --source FOLDER --out NEW.zip

FOLDER holds tools/enot-eval and tools/brain02 of that build (git worktree or git archive). Only the
35 names are opened there, nothing from it is executed. NEW.zip appears complete or not at all.
The disposable proof folder uses only the explicitly checked external destination directory.
Exit code 0: archive written. 2: refused, no archive. 3: writing failed or was not confirmed.
The SHA is a choice of the caller: builds with equal reader bytes cannot be told apart.
Integrity only: this file is the trust root, a replaced copy of it is not detected.
"""
import sys

if __name__ == '__main__' and not sys.flags.isolated:
    # Without -I a stray json.py beside this file would run before any check.
    sys.stderr and sys.stderr.write('Архив не создан. Нужен запуск с ключами -I -B\n')
    raise SystemExit(2)

import io, json, os, stat, tempfile, types, zipfile
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAGE = '5357fb37e375eae674b0fa0df1dc9c103f5d821d2746cc270e8af0dd70db78ad'       # it pins the catalog and publishes
KEYS = ('--sha', '--source', '--out')
USAGE = 'Формат команды: reader_kit.py --sha SHA --source ПАПКА --out НОВЫЙ.zip'
MANIFEST, GUIDE = 'READER-KIT.json', 'Как использовать.txt'
NOTE = 'Сверка байтов, не доказательство происхождения. SHA выбран человеком при сборке.'
TEXT = '''Комплект программы чтения для отчётов «Разведчика». Сам по себе он ничего не запускает.

SHA комплекта:
{sha}

1. Распакуйте архив целиком в новую отдельную папку, не внутрь профиля или другого комплекта.
2. Откройте «Отчёт расходов.cmd» в основном комплекте «Разведчика».
3. В строке с этим точным SHA нажмите «Папка…» и укажите распакованную папку.
   В ней сразу должна быть видна папка tools.
{twins}
Файлы внутри не меняйте, иначе папка не подойдёт.
{note}
'''
TWINS = '''
Те же байты у других известных SHA:
{names}
По папке их не различить. Берите SHA, указанный выше, если нет причины выбрать другой.
Если выбрать оба, подходящие записи останутся неоднозначными, без денег.
'''


class Refused(Exception):
    pass


def need(ok, reason):
    if not ok:
        raise Refused(reason)


def trusted():
    """The already checked programs of this folder: publisher, name rule and reader catalog."""
    path = HERE / 'history_page.py'
    try:
        raw = None if path.is_symlink() or not path.is_file() else path.read_bytes()
    except OSError:
        raw = None
    need(raw is not None and sha256(raw).hexdigest() == PAGE, f'Файл программы отсутствует или изменён: {path.name}')
    page = types.ModuleType('history_page')
    page.__file__ = str(path)
    exec(compile(raw, str(path), 'exec'), page.__dict__)
    page.Refused = Refused
    files = page.program(HERE)
    return (page, page.module('history_catalog', files['history_catalog.py']),
            page.module('manifest_check', files['manifest_check.py']))


def observe(catalog, sha, source):
    """Checked bytes plus file identities, so that a change with a return is noticed as well."""
    try:
        before = [catalog.identity(os.lstat(source / name)) for name in catalog.FILES]
        data = catalog.load_kit(f'{sha}={source}')[1]
        after = [catalog.identity(os.lstat(source / name)) for name in catalog.FILES]
    except OSError:
        data = None
    need(data is not None and set(data) == set(catalog.FILES), 'Файлы источника не соответствуют выбранному SHA')
    need(before == after, 'Источник изменился во время чтения')
    return data, after


def place(page, catalog, checker, name, source):
    """New name in a real folder outside every reader kit, package and working copy."""
    path = Path(name)
    need(path.name.endswith('.zip') and checker.html_name(path.name[:-4] + '.html'),
         'Имя архива должно быть обычным и оканчиваться на .zip')
    try:
        parent = catalog.checked_root(path.parent)
    except (OSError, ValueError):
        raise Refused('Папка для архива недоступна или путь к ней проходит через ссылку') from None
    need(not any(p == source or os.path.lexists(p / 'tools/enot-eval') for p in (parent, *parent.parents)),
         'Архив нельзя сохранять внутри источника, комплекта или рабочей базы')
    # Folder identities as well: another path to a source folder is still the source.
    return page.destination(str(parent / path.name), [source, HERE], lambda _: True)


def contents(catalog, sha, data):
    twins = [x for x, digest in catalog.TRUSTED.items() if x != sha and digest == catalog.TRUSTED[sha]]
    manifest = dict(format='enot-scout-reader-kit/1', reader=sha, reader_digest=catalog.TRUSTED[sha],
                    same_bytes=twins, note=NOTE, files={name: catalog.digest(data[name]) for name in catalog.FILES})
    text = TEXT.format(sha=sha, note=NOTE, twins=TWINS.format(names='\n'.join(twins)) if twins else '')
    return twins, {**data, MANIFEST: (json.dumps(manifest, ensure_ascii=False, indent=1) + '\n').encode(),
                   GUIDE: text.replace('\n', '\r\n').encode('utf-8-sig')}


def pack(files):
    """Stored, with fixed times and modes: the same choice gives the same archive bytes everywhere."""
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_STORED) as z:
        for name, raw in files.items():
            info = zipfile.ZipInfo(name)
            info.create_system, info.external_attr = 3, (stat.S_IFREG | 0o644) << 16
            z.writestr(info, raw)
    return out.getvalue()


def prove(catalog, sha, archive, files, temp_root):
    """Unpack into a disposable folder and use it the way the report will."""
    with tempfile.TemporaryDirectory(prefix='enot-reader-', dir=temp_root) as tmp:
        kit = Path(tmp).resolve() / 'kit'
        with zipfile.ZipFile(io.BytesIO(archive)) as z:
            names = z.namelist()
            need(len(names) == len(files) and set(names) == set(files) and z.testzip() is None,
                 'Состав архива или CRC не совпали')
            z.extractall(kit)
        found = {p.relative_to(kit).as_posix(): p.read_bytes() for p in kit.rglob('*') if not p.is_dir()}
        need(found == files, 'Содержимое после распаковки отличается')
        need(catalog.load_kit(f'{sha}={kit}')[1] == {name: files[name] for name in catalog.FILES},
             'Распакованный комплект не опознан')


def confirmed(target, archive):
    try:
        return stat.S_ISREG(os.lstat(target).st_mode) and target.read_bytes() == archive
    except OSError:
        return False


def main(args):
    say = lambda stream, text: getattr(sys, stream) and getattr(sys, stream).write(text + '\n')
    try:
        given = dict(zip(args[::2], args[1::2]))
        need(len(args) == 6 and set(given) == set(KEYS)
             and all(x.strip() and not x.startswith('-') for x in given.values()), USAGE)
        page, catalog, checker = trusted()
        say = page.say
        sha = given['--sha']
        need(sha in catalog.TRUSTED, 'Неизвестный SHA комплекта, нужен один из полных известных SHA')
        try:
            source = catalog.checked_root(given['--source'])
        except (OSError, ValueError):
            raise Refused('Папка источника недоступна или путь к ней проходит через ссылку') from None
        where = page, catalog, checker, given['--out'], source
        target = place(*where)
        data, seen = observe(catalog, sha, source)
        twins, files = contents(catalog, sha, data)
        archive = pack(files)
        prove(catalog, sha, archive, files, target.parent)
        need(observe(catalog, sha, source) == (data, seen), 'Источник изменился во время сборки')
        need(place(*where) == target, 'Путь назначения изменился во время сборки')
    except Refused as error:
        say('stderr', f'Архив не создан. {error}')
        return 2
    except (Exception, KeyboardInterrupt) as error:
        say('stderr', f'Архив не создан. Проверка прервана ошибкой {type(error).__name__}')
        return 2
    try:
        page.publish(target, archive)
    except (Exception, KeyboardInterrupt) as error:
        say('stderr', f'Архив не записан: {type(error).__name__}')
        return 3
    if not confirmed(target, archive):
        say('stderr', f'Архив не подтверждён: по этому пути другие байты. Не используйте его: {target}')
        return 3
    say('stdout', f'Архив создан: {target}\nSHA-256: {sha256(archive).hexdigest()}\n'
                  f'Комплект: {sha}\nОтпечаток 35 файлов: {catalog.TRUSTED[sha]}')
    for twin in twins:
        say('stdout', f'Те же байты у SHA {twin}. По файлам их не различить, выбран указанный вами.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))

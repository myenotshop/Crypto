"""Developer tool: one offline ZIP with the main «Разведчик» ZIP, two reader ZIPs and a short guide.

py -3 -I -B tools/scout-ui/bundle_kit.py --main MAIN.zip SHA256 --reader SHA READER.zip SHA256
    --reader SHA READER.zip SHA256 --out NEW.zip

MAIN.zip comes from package.py, READER.zip from reader_kit.py. Every SHA is typed by the caller, none
is guessed. Nothing from the archives is executed. NEW.zip appears complete or not at all.
Exit code 0: archive written. 2: refused, no archive. 3: writing failed or was not confirmed.
Integrity only: this file is the trust root, a replaced copy of it is not detected.
"""
import sys

if __name__ == '__main__' and not sys.flags.isolated:
    # Without -I a stray json.py beside this file would run before any check.
    sys.stderr and sys.stderr.write('Набор не создан. Нужен запуск с ключами -I -B\n')
    raise SystemExit(2)

import io, json, os, re, stat, struct, tempfile, types, unicodedata, zipfile, zlib
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = 'dedcc8aeb736aea82c5ddb895fd2dc251c66c1d81d355b9c7fdf134faad46fcd'        # reader_kit.py, it pins the rest
# The one main build accepted here and the fingerprint of its 51 files, see fingerprint().
BASE = '297e30855f80cdd409f70c34210c0985894f3347'
MAIN = '4fc4222b481b1aa711c78ca7ef4c142fa125d78e174bd7b91e5e8afea8807ac1'
USAGE = ('Формат команды: bundle_kit.py --main ОСНОВНОЙ.zip SHA256 --reader SHA ЧТЕНИЕ.zip SHA256 '
         '--reader SHA ЧТЕНИЕ.zip SHA256 --out НОВЫЙ.zip')
HOWTO, HTML_IDS = 'Как открыть.txt', 6
MAX_ZIP, MAX_FILES, MAX_FILE, MAX_TOTAL = 4 << 20, 64, 1 << 20, 4 << 20
MAIN_NAME, MANIFEST, GUIDE = '1 Разведчик.zip', 'BUNDLE.json', 'Начните здесь.txt'
RESERVED = re.compile(r'(CON|PRN|AUX|NUL|COM[0-9¹²³]|LPT[0-9¹²³])', re.I)
NOTE = ('SHA-256 вложений заданы человеком и совпали с фактическими байтами. Файлы основного ZIP сверены с отпечатком '
        'базы в сборщике, комплекты чтения с его списком известных SHA. Это сверка байтов, не подпись и не '
        'доказательство происхождения: сборки с одинаковыми файлами различает только выбор человека.')
FREE = 'В основном ZIP не закреплены время файлов, имя HTML и шесть случайных номеров учебных примеров в нём.'
TEXT = '''Набор «Разведчика» для проверки отчёта расходов. Сам по себе он ничего не запускает, интернет не нужен.

Сначала сверьте SHA-256 всего полученного архива с числом, присланным отдельно:
certutil -hashfile "АРХИВ.zip" SHA256
Не совпало или сравнить не с чем — не продолжайте.

1. Создайте новую папку вне учебного профиля и вне прежних комплектов. Распакуйте в неё этот архив.
2. Распакуйте каждый из трёх вложенных ZIP в свою отдельную папку, не одну в другую:
{names}
3. В папке из «{main}» откройте «Отчёт расходов.cmd». Нужен Python 3.10 или новее с Tk.
4. Выберите закрытую учебную папку. Рабочую Enot-M1-v01 не указывайте.
5. В строке с точным SHA нажмите «Папка…» и укажите папку именно этого комплекта чтения:
{readers}
6. Выберите новый файл отчёта вне всех этих папок, подтвердите, что программы закрыты, и создайте отчёт.
7. Успех — только если окно показало путь и SHA-256 нового файла. Откройте этот файл сами.
{twins}
Чему доверять
{note}
{free}
SHA-256 вложений есть в BUNDLE.json. Настоящая Windows и окно этого набора не проверялись.
'''
TWINS = '''
Одинаковые байты
Комплект {sha} не отличить по файлам от:
{names}
В набор вложен только выбранный. Для второго SHA папку не назначайте: если указать оба,
подходящие записи станут неоднозначными и останутся без денег.
'''


class Refused(Exception):
    pass


def need(ok, reason):
    if not ok:
        raise Refused(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def trusted():
    """reader_kit.py is run from the very bytes that were checked; it checks its own neighbours."""
    path = HERE / 'reader_kit.py'
    try:
        raw = None if path.is_symlink() or not path.is_file() else path.read_bytes()
    except OSError:
        raw = None
    need(raw is not None and digest(raw) == KIT, f'Файл программы отсутствует или изменён: {path.name}')
    kit = types.ModuleType('reader_kit')
    kit.__file__ = str(path)
    exec(compile(raw, str(path), 'exec'), kit.__dict__)
    kit.Refused = Refused
    return (kit, *kit.trusted())


def parse(args):
    """Fixed shape, any order of options. Returns main, readers and the output name."""
    main, readers, out = [], [], []
    size = {'--main': (main, 2), '--reader': (readers, 3), '--out': (out, 1)}
    rest = list(args)
    while rest:
        need(rest[0] in size, USAGE)
        into, n = size[rest[0]]
        values, rest = rest[1:n + 1], rest[n + 1:]
        need(len(values) == n and all(x.strip() and not x.startswith('-') for x in values), USAGE)
        into.append(values)
    need((len(main), len(readers), len(out)) == (1, 2, 1), USAGE)
    need(all(re.fullmatch('[0-9a-f]{64}', x[-1]) for x in main + readers), 'SHA-256 входа нужен целиком: 64 знака 0-9 a-f')
    return main[0], readers, out[0][0]


def observe(catalog, name, declared):
    """Bytes of one ordinary file with the declared SHA-256, and the identity of what was read."""
    path = Path(name)
    try:
        path = catalog.checked_root(path.parent) / path.name
        before = os.lstat(path)
        need(stat.S_ISREG(before.st_mode) and not catalog.linked(path), f'Вход не обычный файл: {path.name}')
        need(before.st_size <= MAX_ZIP, f'Вход больше допустимого: {path.name}')
        with open(path, 'rb') as f:
            opened, raw = os.fstat(f.fileno()), f.read(MAX_ZIP + 1)
        after = os.lstat(path)
    except (OSError, ValueError):
        raise Refused(f'Вход недоступен или путь к нему проходит через ссылку: {path.name}') from None
    need(catalog.identity(before) == catalog.identity(after) and os.path.samestat(opened, after)
         and len(raw) == after.st_size, f'Вход изменился во время чтения: {path.name}')
    need(digest(raw) == declared, f'Заявленный SHA-256 не совпал с фактическим: {path.name}')
    return raw, (path, catalog.identity(after))


def safe(name):
    parts = name.split('/')
    return (all(parts) and unicodedata.normalize('NFC', name) == name
            and not any(c in '\\:*?"<>|' or ord(c) < 32 or ord(c) == 127 for c in name)
            and not any(p[-1] in '. ' or RESERVED.fullmatch(p.split('.')[0].rstrip()) for p in parts))


def entries(raw):
    """All files of a small plain ZIP. Names, kinds and sizes are judged before any content is read."""
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            infos = z.infolist()
            need(len(infos) <= MAX_FILES and all(x.file_size <= MAX_FILE for x in infos)
                 and sum(x.file_size for x in infos) <= MAX_TOTAL, 'Архив превышает допустимые размеры')
            need(all(safe(x.orig_filename) and x.orig_filename == x.filename for x in infos), 'Небезопасное имя в архиве')
            need(len({x.filename.casefold() for x in infos}) == len(infos), 'Повтор имени в архиве')
            names = {x.filename.casefold() for x in infos}
            need(not any('/'.join(n.split('/')[:i]) in names for n in names for i in range(1, n.count('/') + 1)),
                 'Имя в архиве занято и файлом, и папкой')
            need(all(stat.S_IFMT(x.external_attr >> 16) in (0, stat.S_IFREG) and not x.external_attr & 0x410
                     and x.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED) and not x.flag_bits & ~0x800
                     for x in infos), 'В архиве ссылка, папка или необычная запись')
            # Records follow each other from the first byte to the directory: nothing hidden in between or inside.
            at = 0
            for x in infos:
                need(raw[at:at + 4] == b'PK\3\4', 'В архиве есть неучтённые байты')
                version, flags, method, _, _, crc, packed, size, length, extra = struct.unpack(
                    '<5H3I2H', raw[at + 4:at + 30])
                need(not extra, 'В архиве есть неучтённые байты')
                # A central-directory reader can ignore contradictory local metadata.
                # Do not certify an archive that two readers could interpret differently.
                need(x.header_offset == at and x.volume == 0
                     and (version, flags, method, crc, packed, size) ==
                         (x.extract_version | (x.reserved << 8), x.flag_bits, x.compress_type,
                          x.CRC, x.compress_size, x.file_size), 'Заголовки ZIP не согласованы')
                body = raw[at + 30 + length:at + 30 + length + x.compress_size]
                size, whole = len(body), True
                if x.compress_type == zipfile.ZIP_DEFLATED:
                    stream = zlib.decompressobj(-15)
                    size = len(stream.decompress(body, MAX_FILE + 1))
                    whole = stream.eof and not stream.unused_data
                need(whole and size == x.file_size, 'В архиве есть неучтённые байты')
                at += 30 + length + x.compress_size
            need(at == z.start_dir and not any(x.comment or x.extra for x in infos)
                 and raw[-22:-18] == b'PK\5\6' and at + int.from_bytes(raw[-10:-6], 'little') == len(raw) - 22,
                 'В архиве есть неучтённые байты')
            _, disk, cd_disk, disk_count, count, cd_size, cd_offset, comment = struct.unpack(
                '<4s4H2IH', raw[-22:])
            need((disk, cd_disk, disk_count, count, cd_size, cd_offset, comment) ==
                 (0, 0, len(infos), len(infos), len(raw) - 22 - at, at, 0),
                 'Заголовки ZIP не согласованы')
            return {x.filename: z.read(x) for x in infos}       # read() checks every CRC
    except (zipfile.BadZipFile, zipfile.LargeZipFile, EOFError, ValueError, struct.error, NotImplementedError,
            zlib.error):
        raise Refused('Архив повреждён') from None


def fingerprint(catalog, files, html):
    """Main build without what differs between two honest builds: base SHA text, HTML name, random ids."""
    guide = files[HOWTO]
    need(guide.count(BASE.encode()) == 1 and guide.count(html.encode()) == 1, 'Основной ZIP собран не из принятой базы')
    page, ids = re.subn(rb'"id":"[0-9a-f]{64}"', b'"id":""', files[html].replace(b'\r\n', b'\n'))
    need(ids == HTML_IDS, 'Учебная страница основного ZIP не опознана')
    plain = {**files, HOWTO: guide.replace(BASE.encode(), b'BASE').replace(html.encode(), b'HTML'), '*.html': page}
    del plain[html], plain['manifest.json']
    return digest(catalog.canon([[name, digest(plain[name])] for name in sorted(plain)]))


def check_main(catalog, checker, raw):
    files = entries(raw)
    required = checker.module_paths() | checker.ROOT_FILES | {'manifest.json'}
    extra = files.keys() - required
    need(required <= files.keys() and len(extra) == 1 and checker.html_name(next(iter(extra))),
         'Состав основного ZIP не соответствует штатному')
    listed = json.dumps({k: digest(v) for k, v in files.items() if k != 'manifest.json'}, ensure_ascii=False, indent=2)
    need(files['manifest.json'] == listed.encode(), 'Манифест основного ZIP не соответствует файлам')
    need(fingerprint(catalog, files, next(iter(extra))) == MAIN, 'Основной ZIP собран не из принятой базы')
    return files


def check_reader(kit, catalog, sha, raw):
    """The archive must be, byte for byte, what reader_kit.py writes for this SHA."""
    files = entries(raw)
    need(set(catalog.FILES) <= files.keys(), 'Состав комплекта чтения не соответствует штатному')
    data = {name: files[name] for name in catalog.FILES}
    need(digest(catalog.canon([[f, digest(data[f])] for f in catalog.FILES])) == catalog.TRUSTED[sha],
         'Файлы комплекта чтения не соответствуют выбранному SHA')
    need(kit.pack(kit.contents(catalog, sha, data)[1]) == raw, 'Комплект чтения собран не штатной утилитой для этого SHA')
    return files


def contents(catalog, main, readers):
    """Outer files. Names do not depend on the names, places or order of the inputs."""
    own = digest(catalog.canon([[f, digest(main[1][f])] for f in catalog.FILES]))
    outer, rows, twins = {MAIN_NAME: main[0]}, [], ''
    for n, sha in enumerate(sorted(readers), 2):
        name, raw = f'{n} Чтение {sha[:8]}.zip', readers[sha][0]
        same = [x for x, d in catalog.TRUSTED.items() if x != sha and d == catalog.TRUSTED[sha]]
        outer[name] = raw
        rows.append(dict(file=name, sha256=digest(raw), reader=sha, reader_digest=catalog.TRUSTED[sha], same_bytes=same,
                         same_as_main=catalog.TRUSTED[sha] == own))
        if same:
            twins += TWINS.format(sha=sha, names='\n'.join(same))
    text = TEXT.format(names='\n'.join('   ' + x for x in outer), main=MAIN_NAME, twins=twins, note=NOTE, free=FREE,
                       readers='\n'.join(f'   {x["reader"]}\n   папка из «{x["file"]}»' for x in rows))
    outer[GUIDE] = text.replace('\n', '\r\n').encode('utf-8-sig')
    manifest = dict(format='enot-scout-bundle/1', base=BASE,
                    main=dict(file=MAIN_NAME, sha256=digest(main[0]), fingerprint=MAIN), readers=rows,
                    guide=dict(file=GUIDE, sha256=digest(outer[GUIDE])), note=NOTE, not_pinned=FREE)
    outer[MANIFEST] = (json.dumps(manifest, ensure_ascii=False, indent=1) + '\n').encode()
    return outer, rows


def place(kit, page, catalog, checker, name, inputs):
    """reader_kit's rule, and also outside a profile and not beside the inputs."""
    target = kit.place(page, catalog, checker, name, HERE)
    for p in (target.parent, *target.parent.parents):
        need(sum(os.path.lexists(p / x) for x in ('sessions', 'receipts', 'disclosures')) < 2 and p.name != 'Enot-M1-v01',
             'Набор нельзя сохранять внутри учебного профиля')
    need(not any(os.path.samefile(target.parent, path.parent) for path, _ in inputs),
         'Для набора нужна папка отдельно от исходных архивов')
    return target


def prove(catalog, checker, archive, outer, main, readers, temp_root):
    """Unpack the bundle and then each inner ZIP, as the guide says. Nothing is executed."""
    def unpack(raw, files, folder):
        need(entries(raw) == files, 'Состав набора не совпал')
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            z.extractall(folder)
        found = {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob('*') if not p.is_dir()}
        need(found == files, 'Содержимое после распаковки отличается')
    with tempfile.TemporaryDirectory(prefix='enot-bundle-', dir=temp_root) as tmp:
        root = Path(tmp).resolve()
        unpack(archive, outer, root / 'b')
        unpack((root / 'b' / MAIN_NAME).read_bytes(), main[1], root / 'm')
        checker.verify_manifest(root / 'm')
        for n, sha in enumerate(sorted(readers), 2):
            unpack((root / 'b' / f'{n} Чтение {sha[:8]}.zip').read_bytes(), readers[sha][1], root / str(n))
            need(catalog.load_kit(f'{sha}={root / str(n)}')[1] is not None, 'Распакованный комплект чтения не опознан')


def main(args):
    say = lambda stream, text: getattr(sys, stream) and getattr(sys, stream).write(text + '\n')
    try:
        first, chosen, out = parse(args)
        kit, page, catalog, checker = trusted()
        say = page.say
        need(all(x[0] in catalog.TRUSTED for x in chosen), 'Неизвестный SHA комплекта, нужен один из полных известных SHA')
        need(len({x[0] for x in chosen}) == 2, 'Один и тот же SHA комплекта указан дважды')
        need(len({catalog.TRUSTED[x[0]] for x in chosen}) == 2, 'У выбранных SHA одинаковые байты, по файлам их не различить. '
             'Оставьте один: с обоими подходящие записи отчёта будут неоднозначны, без денег')
        given = [first, *(x[1:] for x in chosen)]
        seen = [observe(catalog, *x) for x in given]
        inputs = [x[1] for x in seen]
        target = place(kit, page, catalog, checker, out, inputs)
        base = seen[0][0], check_main(catalog, checker, seen[0][0])
        readers = {x[0]: (raw, check_reader(kit, catalog, x[0], raw)) for x, (raw, _) in zip(chosen, seen[1:])}
        outer, rows = contents(catalog, base, readers)
        archive = kit.pack(outer)
        prove(catalog, checker, archive, outer, base, readers, target.parent)
        need([observe(catalog, *x) for x in given] == seen, 'Вход изменился во время сборки')
        need(place(kit, page, catalog, checker, out, inputs) == target, 'Путь назначения изменился во время сборки')
    except Refused as error:
        say('stderr', f'Набор не создан. {error}')
        return 2
    except (Exception, KeyboardInterrupt) as error:
        say('stderr', f'Набор не создан. Проверка прервана ошибкой {type(error).__name__}')
        return 2
    try:
        page.publish(target, archive)
    except (Exception, KeyboardInterrupt) as error:
        say('stderr', f'Набор не записан: {type(error).__name__}')
        return 3
    if not kit.confirmed(target, archive):
        say('stderr', f'Набор не подтверждён: по этому пути другие байты. Не используйте его: {target}')
        return 3
    say('stdout', f'Набор создан: {target}\nSHA-256: {digest(archive)}\nБаза основного ZIP: {BASE}')
    for name, raw in outer.items():
        say('stdout', f'{digest(raw)}  {name}')
    for row in rows:
        for twin in row['same_bytes']:
            say('stdout', f'Выбран {row["reader"]}. Те же байты у SHA {twin}, он не вложен и не назначен.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))

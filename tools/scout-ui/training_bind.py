"""Candidate: an explicit, checked binding of the training kit to its delivery root. Nothing is guessed from a path name.

py -3 -I -B training_bind.py --map   TRAINING.pyw ROOT HANDOFF_DIR HANDOFF.zip SHA256
py -3 -I -B training_bind.py --start TRAINING.pyw ROOT HANDOFF_DIR HANDOFF.zip SHA256

The operator states four things: the delivery root, the folder where the handoff was unpacked, the handoff archive
and its SHA-256 received separately. This file turns that statement into facts or refuses, before anything is written:
  - every path is absolute, direct (no link, junction, short name) and an ordinary folder or file;
  - the unpacked kit (the folder of training.pyw), the handoff folder and the archive are direct children of ROOT;
  - the archive has exactly that SHA-256, its HANDOFF.json (format enot-scout-handoff/1) equals the unpacked one
    byte for byte, and every file listed there is present in the handoff folder with that digest;
  - no other child of ROOT holds a HANDOFF.json, and ROOT or a folder above it holds no part, profile or nested Архив;
  - ROOT is not a drive root, the home folder or above it, and does not overlap the usual Enot-M1-v01.
The selected launcher is read as data and executed only after matching the separately pinned SHA-256 of the
previously tested version. This is a development tool; it is not a replacement for the old standalone launch.
The result is a map: ROOT is forbidden with all its descendants and ancestors, by real name and by identity, plus what
training_start.Gate already forbids. Everything else stays subject to that Gate. The map is checked again after the
operator agrees and right before the first folder is made; any difference refuses.

What the map does NOT prove: a part unpacked outside ROOT (for example the bundle moved to another drive) is not known
to it and not protected. Such a statement of the operator cannot be checked from here; the map says so in 'unproven'.
It proves that HANDOFF_DIR is the content of HANDOFF.zip, not that HANDOFF.zip is genuine: that is the SHA from step 1.
Exit code: 0 map shown / window shown, 1 cancelled, 2 refused. Linux imitation only: Windows, Tk, NTFS, junction and
8.3 names were not tested.
"""
import sys

if __name__ == '__main__' and not sys.flags.isolated:
    sys.stderr and sys.stderr.write('Тренировка не открыта. Нужен запуск с ключами -I -B\n')
    raise SystemExit(2)

import io, json, os, re, stat, types, unicodedata, zipfile
from hashlib import sha256
from pathlib import Path

FORMAT = 'enot-training-binding/1'
HANDOFF_FORMAT, MANIFEST = 'enot-scout-handoff/1', 'HANDOFF.json'
MAX_ARCHIVE, MAX_FILE = 256 << 20, 64 << 20
# Exact launcher from the independently reproduced 14b8e648 kit, not from the selected directory.
LAUNCHER_SHA256 = 'c5161698aa4b6f431ce258d8f2381323e39645a94be619dc1727c262b77496fb'
# The same signs as training_start.SIGNS, plus the mark and the nested layout refused by training_kit.
SIGNS = ('sessions', 'receipts', 'disclosures', 'SAMPLE.json', 'HANDOFF.json', 'BUNDLE.json', 'tools/enot-eval',
         'tools/brain02', 'ENOT-TRAINING.json', 'Архив/HANDOFF.json')
USAGE = 'Формат: training_bind.py --map|--start TRAINING.pyw КОРЕНЬ ПАПКА_КОМПЛЕКТА КОМПЛЕКТ.zip SHA256'


class Refused(Exception):
    pass


def need(ok, reason):
    if not ok:
        raise Refused(reason)


def linked(st):
    return stat.S_ISLNK(st.st_mode) or bool(getattr(st, 'st_file_attributes', 0) & 0x400)


def direct(name, kind):
    """An absolute path whose every component is real: the name shown is the place used."""
    need(isinstance(name, str) and name.strip() and '\0' not in name and not name.startswith(('//', '\\\\')),
         f'Привязка: нужен полный путь ({kind})')
    path = Path(name)
    need(path.is_absolute() and '..' not in path.parts and len(path.parts) > 1, f'Привязка: нужен полный путь ({kind})')
    for p in (*reversed(path.parents), path):
        st = p.lstat()
        need(not linked(st), f'Привязка: путь проходит через ссылку ({kind}): {p}')
    need(os.path.normcase(os.path.realpath(path)) == os.path.normcase(str(path)),
         f'Привязка: путь не прямой или сокращённый ({kind})')
    return path


def ident(path):
    st = path.lstat()
    return [st.st_dev, st.st_ino]


def child(root, path, kind):
    need(path.parent == root and ident(path.parent) == ident(root), f'Привязка: {kind} должен лежать прямо в корне передачи')


def regular(path, limit, kind):
    st = path.lstat()
    need(stat.S_ISREG(st.st_mode) and not linked(st) and st.st_nlink == 1 and st.st_size <= limit,
         f'Привязка: {kind} не обычный файл, связан с другим или слишком велик')
    raw = path.read_bytes()
    need(len(raw) == st.st_size, f'Привязка: размер изменился при чтении: {kind}')
    return raw


def safe_name(name):
    return (isinstance(name, str) and bool(name) and not any(c in name for c in '\\\0:')
            and all(part and part not in ('.', '..') and not part.endswith(('.', ' ')) for part in name.split('/')))


def handoff_manifest(archive):
    try:
        with zipfile.ZipFile(io.BytesIO(archive)) as z:
            infos = z.infolist()
            need(0 < len(infos) <= 256 and sum(x.file_size for x in infos) <= MAX_ARCHIVE,
                 'Привязка: архив слишком велик или пуст')
            names = [x.filename for x in infos]
            need(all(safe_name(x) for x in names) and len(set(names)) == len(names)
                 and len({unicodedata.normalize('NFKC', x).casefold() for x in names}) == len(names),
                 'Привязка: повторы или недопустимые имена в архиве')
            need(all(not x.is_dir() and x.create_system == 3 and stat.S_ISREG(x.external_attr >> 16)
                     and x.file_size <= MAX_FILE and x.compress_type == zipfile.ZIP_STORED for x in infos),
                 'Привязка: архив содержит нештатный файл')
            info = z.getinfo(MANIFEST)
            need(info.file_size < 1 << 20, 'Привязка: в архиве нет обычного HANDOFF.json')
            return z.read(info), {x.filename: sha256(z.read(x)).hexdigest() for x in infos if x.filename != MANIFEST}
    except (KeyError, zipfile.BadZipFile, zipfile.LargeZipFile, EOFError, ValueError, NotImplementedError, RuntimeError):
        raise Refused('Привязка: архив не является комплектом с HANDOFF.json') from None


def bind(kit, root, handoff, archive, number, usual=None):
    """Returns the map, or refuses. Read-only: names, identities and bytes; nothing is executed."""
    need(re.fullmatch('[0-9a-f]{64}', number or ''), 'Привязка: SHA-256 нужен целиком: 64 знака 0-9 a-f')
    try:
        root, handoff, archive, kit = (direct(x, k) for x, k in (
            (root, 'корень'), (handoff, 'папка комплекта'), (archive, 'архив комплекта'), (str(kit), 'папка тренировки')))
        need(stat.S_ISDIR(root.lstat().st_mode) and not os.path.ismount(root), 'Привязка: корень не обычная папка')
        need(root != Path(root.anchor), 'Привязка: корень передачи не может быть корнем диска')
        home = Path(os.path.realpath(Path.home()))
        need(root != home and root not in home.parents, 'Привязка: корень передачи не может быть домашней папкой или выше')
        own = Path(os.path.realpath(usual or home / 'Enot-M1-v01'))
        need(not (own == root or root in own.parents or own in root.parents), 'Привязка: корень пересекается с основной папкой')
        for path, kind in ((kit, 'папка тренировки'), (handoff, 'папка комплекта'), (archive, 'архив комплекта')):
            child(root, path, kind)
        need(kit != handoff, 'Привязка: папка тренировки и папка комплекта совпадают')
        need(stat.S_ISDIR(handoff.lstat().st_mode) and stat.S_ISDIR(kit.lstat().st_mode), 'Привязка: папка комплекта не обычная папка')
        raw = regular(archive, MAX_ARCHIVE, 'архив комплекта')
        need(sha256(raw).hexdigest() == number, 'Привязка: заявленный SHA-256 архива не совпал с фактическим')
        packed, archive_files = handoff_manifest(raw)
        unpacked = regular(handoff / MANIFEST, 1 << 20, 'HANDOFF.json')
        need(unpacked == packed, 'Привязка: HANDOFF.json папки не совпадает с архивом: это другой комплект')
        try:
            info = json.loads(packed)
        except ValueError:
            raise Refused('Привязка: HANDOFF.json не читается') from None
        need(isinstance(info, dict) and info.get('format') == HANDOFF_FORMAT and isinstance(info.get('files'), dict) and info['files'],
             'Привязка: HANDOFF.json не того формата')
        need(info['files'] == archive_files, 'Привязка: состав или хеши файлов архива не совпадают с HANDOFF.json')
        names = set(archive_files) | {MANIFEST}
        dirs = {p.as_posix() for name in names for p in Path(name).parents if str(p) != '.'}
        seen_files, seen_dirs, pending = set(), set(), [handoff]
        device = handoff.lstat().st_dev
        while pending:
            for item in pending.pop().iterdir():
                st = item.lstat()
                name = item.relative_to(handoff).as_posix()
                need(not linked(st) and st.st_dev == device, 'Привязка: ссылка или другой том в handoff')
                if stat.S_ISDIR(st.st_mode):
                    need(name in dirs and not os.path.ismount(item), 'Привязка: лишняя папка в handoff')
                    seen_dirs.add(name)
                    pending.append(item)
                else:
                    need(name in names and stat.S_ISREG(st.st_mode), 'Привязка: лишний или особый файл в handoff')
                    seen_files.add(name)
        need(seen_files == names and seen_dirs == dirs, 'Привязка: неполная распаковка handoff')
        for name, pin in sorted(info['files'].items()):
            need(isinstance(name, str) and isinstance(pin, str) and '..' not in Path(name).parts and not Path(name).is_absolute(),
                 'Привязка: в HANDOFF.json недопустимое имя')
            path = handoff / name
            for p in (*reversed(path.relative_to(handoff).parents), Path(name)):
                need(not linked((handoff / p).lstat()), f'Привязка: в папке комплекта ссылка: {name}')
            need(sha256(regular(path, MAX_FILE, name)).hexdigest() == pin, f'Привязка: в папке комплекта изменён файл: {name}')
        children = []
        for item in sorted(root.iterdir()):
            st = item.lstat()
            kind = 'link' if linked(st) else 'dir' if stat.S_ISDIR(st.st_mode) else 'file' if stat.S_ISREG(st.st_mode) else 'other'
            children.append([item.name, kind, st.st_dev, st.st_ino])
            need(kind != 'link', f'Привязка: в корне передачи ссылка: {item.name}')
            if item != handoff and kind == 'dir':
                need(not os.path.lexists(item / MANIFEST), f'Привязка: неоднозначно, второй комплект в корне: {item.name}')
        for p in (root, *root.parents):
            for sign in SIGNS:
                # The verified handoff may itself be the actual Архив child;
                # the same sign at any ancestor or in another child still refuses.
                if p == root and sign == 'Архив/HANDOFF.json' and handoff == root / 'Архив':
                    continue
                need(not os.path.lexists(p / sign), f'Привязка: корень вложен в часть передачи или тренировку: {p / sign}')
    except OSError:
        raise Refused('Привязка: путь недоступен') from None
    return dict(format=FORMAT, root=str(root), root_id=ident(root), ancestors=[[str(p), *ident(p)] for p in root.parents],
                kit=str(kit), handoff=str(handoff), archive=str(archive), archive_sha256=number,
                handoff_manifest_sha256=sha256(packed).hexdigest(), children=children,
                forbidden=['корень передачи и всё внутри него', 'любая папка выше корня', 'основная Enot-M1-v01',
                           'папки программы', 'то, что запрещает training_start.Gate'],
                allowed='новая папка вне запрещённого, затем проверки training_start.Gate',
                unproven='части передачи, распакованные вне корня, неизвестны этой карте и не защищены')


def load_launcher(launcher):
    path = direct(launcher, 'запуск тренировки')
    need(path.name == 'training.pyw', 'Привязка: нужен проверенный training.pyw')
    raw = regular(path, 1 << 20, 'training.pyw')
    need(sha256(raw).hexdigest() == LAUNCHER_SHA256, 'Привязка: запуск не совпадает с проверенной версией')
    made = types.ModuleType('training_launch')
    made.__file__ = str(path)
    exec(compile(raw, made.__file__, 'exec'), made.__dict__)       # __name__ is not __main__: only definitions
    return made


class Bound:
    """The operator's dialogs, with the binding checked again after the agreement and before the first write."""
    def __init__(self, ask, again):
        self.ask, self.again = ask, again

    def action(self):
        return self.ask.action()

    def folder(self, action):
        return self.ask.folder(action)

    def agree(self, text):
        if self.ask.agree(text) is not True:
            return False
        self.again()
        return True

    def show(self, *args):
        return self.ask.show(*args)

    def refuse(self, text):
        return self.ask.refuse(text)


def start(launcher, root, handoff, archive, number, ask=None, say=None, only_map=False):
    say = say or (lambda text: sys.stderr and sys.stderr.write(text + '\n'))
    try:
        sys.dont_write_bytecode = True
        launch = load_launcher(launcher)
        here = launch.place(launcher)
        files = launch.scan(here)          # the kit's own check of every file, unchanged
        need(sha256(files['training.pyw']).hexdigest() == LAUNCHER_SHA256, 'Привязка: запуск изменился при проверке')
        seen = bind(here, root, handoff, archive, number)
        say(json.dumps(seen, ensure_ascii=False, indent=1))
        if only_map:
            return 0
        made = types.ModuleType('training_start')
        made.__file__ = str(here / 'training_start.py')
        exec(compile(files['training_start.py'], made.__file__, 'exec'), made.__dict__)
    except Exception as error:            # Refused of this file or of the kit's launcher; anything else by its type only
        text = f'Тренировка не открыта. {error if type(error).__name__ == "Refused" else "Прервано ошибкой " + type(error).__name__}'
        say(text)
        try:
            ask and ask.refuse(text)
        except Exception:
            pass
        return 2

    def again():
        try:
            same = bind(here, root, handoff, archive, number) == seen and launch.scan(here) == files
        except Refused as error:
            raise made.Refused(str(error)) from None
        if not same:
            raise made.Refused('Привязка изменилась после согласия. Ничего не создано')
    return made.main(Bound(ask or made.Ask(), again), protect=[Path(seen['root'])])


def main(args):
    if len(args) != 6 or args[0] not in ('--map', '--start'):
        sys.stderr and sys.stderr.write(USAGE + '\n')
        return 2
    return start(*args[1:], only_map=args[0] == '--map')


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))

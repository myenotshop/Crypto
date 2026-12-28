"""Isolated start of the writing window: a separate training profile, never the usual one.

py -3 -I -B training_start.py            asks everything, nothing is guessed or remembered

A profile is a folder made here: ENOT-TRAINING.json, «История», the home of the engine's own Episodes, and Temp.
The engine's reveal uses the system temporary folder, which may lie anywhere; here it is always the profile's Temp.
A folder without a valid mark is refused before anything inside it is listed or read. There is no default folder
and no fallback: any cancel or refusal ends the program without opening the window.
The engine is not changed. Its bytes are pinned below; another engine needs another copy of this file.
Exit code 0: the window was shown. 1: cancelled by the person. 2: refused.
Not a defence against a hostile concurrent writer: the folder is checked around each action, not locked.
"""
import sys

if __name__ == '__main__' and not sys.flags.isolated:
    # Without -I a stray json.py beside this file would run before any check.
    sys.stderr and sys.stderr.write('Тренировка не открыта. Нужен запуск с ключами -I -B\n')
    raise SystemExit(2)

import json, os, re, stat, tempfile, types, unicodedata, uuid
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
PINNED = {'manifest_check.py': '13f5782a11b823c83363f3ffbeb32d51305118584d69042cc82089da11f7f5d5',
          'history_catalog.py': '0a6207d19f1cf72ab62b40d08952ec59dda0037bf38dbd1eeebe6faa1336c30e'}
ENGINE = 'c0d2e925d0c8dfe9ea95052560dd6fc4c431e5ac3116b0c0b700f8b87f34ffde'     # every module of the main package
FORMAT, MARK, HISTORY, TEMP, USUAL = 'enot-scout-training/1', 'ENOT-TRAINING.json', 'История', 'Temp', 'Enot-M1-v01'
SECTIONS = {'sessions', 'receipts', 'disclosures'}
SYSTEM = {'desktop.ini', 'thumbs.db', '.ds_store'}
# What a folder or any folder above it must not contain. Only presence is looked at, never contents.
SIGNS = {'sessions': 'записи Енота', 'receipts': 'записи Енота', 'disclosures': 'записи Енота',
         'SAMPLE.json': 'учебный образец', 'HANDOFF.json': 'распакованный комплект', 'BUNDLE.json': 'распакованный набор',
         'tools/enot-eval': 'программа или комплект чтения', 'tools/brain02': 'программа или комплект чтения'}
AGREE = '''УЧЕБНАЯ ТРЕНИРОВКА. Все цены придуманы, сделок нет.

{what}
{path}

Программа будет записывать планы и раскрытые исходы только сюда.
Основная папка Enot-M1-v01 и переносной образец не читаются и не меняются.
Продолжить?'''


class Refused(Exception):
    pass


def need(ok, reason):
    if not ok:
        raise Refused(reason)


def load(name):
    path = HERE / name
    raw = path.read_bytes() if path.is_file() and not path.is_symlink() else b''
    need(sha256(raw).hexdigest() == PINNED[name], f'Файл программы отсутствует или изменён: {name}')
    made = types.ModuleType(name[:-3])
    made.__file__ = str(path)
    exec(compile(raw, made.__file__, 'exec'), made.__dict__)
    return made


def engine():
    """The unchanged engine beside this file (package) or in the repository."""
    sys.dont_write_bytecode = True
    names = sorted(load('manifest_check.py').module_paths())
    root = next((x for x in (HERE, HERE.parent.parent) if (x / 'tools/enot-eval/case_desktop.py').is_file()), None)
    need(root, 'Рядом нет программы «Разведчик»')
    try:
        rows = [[x, sha256((root / x).read_bytes()).hexdigest()] for x in names]
    except OSError:
        rows = None
    need(sha256(json.dumps(rows).encode()).hexdigest() == ENGINE, 'Файлы «Разведчика» отсутствуют или другой версии')
    sys.path.insert(0, str(root / 'tools' / 'enot-eval'))
    import case_desktop
    need(Path(case_desktop.__file__).resolve() == (root / 'tools/enot-eval/case_desktop.py').resolve(), 'Загружена другая программа')
    return case_desktop


def usual():
    try:
        return Path.home().absolute() / USUAL
    except RuntimeError:
        raise Refused('Не удалось определить основную папку, поэтому отделить от неё тренировку нельзя') from None


def overlap(a, b):
    """Same folder or one inside the other, by name after links and by identity (another name of one folder)."""
    a, b = (Path(os.path.normcase(os.path.realpath(x))) for x in (a, b))
    if a == b or a in b.parents or b in a.parents:
        return True
    def ids(path):
        out = []
        for p in (path, *path.parents):
            try:
                st = p.stat()
                out.append((st.st_dev, st.st_ino))
            except FileNotFoundError:
                out.append(None)
        return out
    x, y = ids(a), ids(b)
    return x[0] is not None and x[0] in y or y[0] is not None and y[0] in x


def seal(path, number):
    """Bound to its place, so a mark copied into another folder does not turn that folder into a training one."""
    place = sha256(os.path.normcase(str(path)).encode()).hexdigest()
    return (json.dumps(dict(format=FORMAT, synthetic=True, id=number, place=place), indent=1) + '\n').encode()


class Gate:
    """Judges one named folder. Opens nothing outside it and nothing inside before its mark is accepted."""
    def __init__(self, protect=()):
        self.catalog = load('history_catalog.py')
        self.protect = [Path(x) for x in protect]

    def real(self, path):
        try:
            found = self.catalog.checked_root(path)
        except (OSError, ValueError):
            raise Refused('Папка недоступна или путь к ней проходит через ссылку') from None
        need(os.path.normcase(str(found)) == os.path.normcase(str(path)), 'Нужен прямой полный путь, без ссылок и сокращённых имён')
        return found

    def outside(self, name):
        """Rules for a new and for an existing profile alike."""
        need(isinstance(name, str) and name.strip() and '\0' not in name and not name.startswith(('//', '\\\\')), 'Нужен полный путь на этом компьютере')
        path = Path(name)
        need(path.is_absolute() and '..' not in path.parts and len(path.parts) > 1, 'Нужен полный путь на этом компьютере')
        for part in path.parts[1:]:
            need(part[-1] not in '. ' and ':' not in part, 'В пути есть имя, которое Windows понимает иначе')
            need(unicodedata.normalize('NFKC', part).casefold() != USUAL.casefold(), f'Это основная папка {USUAL} или место внутри неё')
        self.real(path.parent)
        try:
            for own in (usual(), HERE, *self.protect):
                need(not overlap(path, own), 'Папка совпадает с основной, программой или архивной либо вложена')
            for p in (path, *path.parents):
                for sign, what in SIGNS.items():
                    need(not os.path.lexists(p / sign), f'Здесь или выше уже лежит {what}')
            for p in path.parents:
                need(not os.path.lexists(p / MARK), 'Здесь или выше уже лежит другая тренировка')
        except OSError:
            raise Refused('Не удалось проверить соседние папки') from None
        return path

    def vacant(self, name):
        path = self.outside(name)
        need(not os.path.lexists(path), 'По этому пути уже что-то есть. Для новой тренировки нужно новое имя')
        return path

    def check_tree_links(self, path):
        """Metadata-only scan before admitting a profile or calling the engine.

        Do not descend through a reparse point. Regular files with links are
        permitted only when every link is accounted for within this profile,
        including an internal receipt left by interrupted publication. No file
        contents are used to infer ownership. This is not a filesystem lock.
        """
        device = path.lstat().st_dev
        folders, files = set(), {}
        pending = [path]
        while pending:
            item = pending.pop()
            st = item.lstat()
            key = (st.st_dev, st.st_ino)
            need(st.st_dev == device and not self.catalog.linked(item),
                 'Внутри тренировки есть ссылка или другой том')
            if stat.S_ISDIR(st.st_mode):
                need(key not in folders and (item == path or not os.path.ismount(item)),
                     'Внутри тренировки есть повторная папка или точка монтирования')
                folders.add(key)
                pending.extend(item.iterdir())
            elif stat.S_ISREG(st.st_mode):
                count, links = files.get(key, (0, st.st_nlink))
                need(links == st.st_nlink and links > 0, 'Изменились ссылки файла тренировки')
                files[key] = (count + 1, links)
            else:
                raise Refused('Внутри тренировки есть особый файл')
        need(all(seen == links for seen, links in files.values()),
             'Файл тренировки связан с файлом за пределами выбранной папки')

    def existing(self, name):
        """Returns (path, state). State must stay the same while the window is open."""
        path = self.real(self.outside(name))
        mark, home = path / MARK, path / HISTORY
        try:
            need(os.path.lexists(mark), 'Это не папка тренировки: нет отметки. Содержимое не читалось')
            st = mark.lstat()
            need(not self.catalog.linked(mark) and mark.is_file() and st.st_nlink == 1 and st.st_size < 1000, 'Отметка тренировки подменена')
            raw = mark.read_bytes()
            found = re.search(rb'"id": "([0-9a-f]{32})"', raw)
            need(found and raw == seal(path, found[1].decode()), 'Отметка тренировки изменена или перенесена из другой папки')
            self.real(home)
            self.real(path / TEMP)
            for folder, known in ((path, {MARK, HISTORY, TEMP}), (home, SECTIONS)):
                for item in folder.iterdir():
                    leftover = folder == home and item.name.startswith(('.probe-', '.receipt-')) and item.is_dir()
                    need(not self.catalog.linked(item) and (item.name in known or leftover or item.name.lower() in SYSTEM and item.is_file()),
                         'В папке тренировки есть посторонний файл или ссылка')
                    need(item.name not in SECTIONS or item.is_dir(), 'Вместо раздела тренировки лежит файл')
            self.check_tree_links(path)
            state = (raw, *((x.stat().st_dev, x.stat().st_ino) for x in (path, home, path / TEMP)))
        except OSError:
            raise Refused('Папка тренировки недоступна') from None
        return path, state

    def create(self, path):
        """Exclusive. The mark goes last: an interrupted folder is never accepted and never cleaned up here."""
        path = self.vacant(str(path))
        try:
            path.mkdir()
            self.real(path)
            (path / HISTORY).mkdir()
            (path / TEMP).mkdir()
            with (path / MARK).open('xb') as f:
                f.write(seal(path, uuid.uuid4().hex))
                f.flush()
                os.fsync(f.fileno())
        except OSError as error:
            raise Refused(f'Тренировка не создана: {type(error).__name__}. Выберите другое новое имя') from None
        return self.existing(str(path))


def store(app, gate, path, state):
    """The engine's own Episodes with the gate before and after every action."""
    def same():
        try:
            ok = gate.existing(str(path)) == (path, state)
        except Refused as error:
            raise ValueError(str(error)) from None      # the window hides the result on ValueError
        if not ok:
            raise ValueError('Training folder was replaced')

    class Training(app.Episodes):
        def names(self):
            return around(super().names)
        def new(self):
            return around(super().new)
        def read(self, name):
            return around(super().read, name)
        def reveal(self, name, *, expected_pin=None):
            return around(super().reveal, name, expected_pin=expected_pin)

    def around(action, *args, **named):
        same()
        keep, tempfile.tempdir = tempfile.tempdir, str(path / TEMP)
        try:
            return action(*args, **named)
        finally:
            tempfile.tempdir = keep
            same()
    return Training(path / HISTORY)


def window(app, path):
    """The same window; only its words about the usual folder and the comparison with another folder differ."""
    class Window(app.Window):
        def __init__(self, root, store):
            super().__init__(root, store)
            root.title(f'Енот v0.1 «Разведчик»  /  ТРЕНИРОВКА  /  {path}')

        def label(self, parent, value, *args, **named):
            return super().label(parent, value.replace(USUAL, path.name) if isinstance(value, str) else value, *args, **named)

        def compare_copy(self, name, pin, result):
            # The original asks for any folder and reads it, the usual one included.
            self.clear()
            self.label(self.body, 'В тренировке сверка с другой папкой отключена. Другие записи не читались.').pack(pady=20)
    return Window


class Ask:
    """Plain Tk dialogs. Every closed dialog is a cancel."""
    def __init__(self):
        import tkinter
        self.root = tkinter.Tk()
        self.root.withdraw()

    def action(self):
        from tkinter import messagebox
        got = messagebox.askyesnocancel('Енот · тренировка', 'Создать новую тренировку?\n\nДа — новая папка.\nНет — вернуться к прежней.',
                                        default='cancel', parent=self.root)
        return {True: 'new', False: 'open'}.get(got)

    def folder(self, action):
        from tkinter import filedialog, simpledialog
        title = 'Где создать папку тренировки' if action == 'new' else 'Выберите папку прежней тренировки'
        got = filedialog.askdirectory(title=title, mustexist=True, parent=self.root)
        if not got or action != 'new':
            return got or None
        name = simpledialog.askstring('Енот · тренировка', 'Имя новой папки', initialvalue='Enot-Training', parent=self.root)
        if not name:
            return None
        need(not set(name) & set('/\\:*?"<>|'), 'Нужно обычное имя новой папки')
        return str(Path(got) / name)

    def agree(self, text):
        from tkinter import messagebox
        return messagebox.askokcancel('Енот · тренировка', text, default='cancel', parent=self.root)

    def show(self, app, store, path):
        self.root.deiconify()
        window(app, path)(self.root, store)
        self.root.mainloop()

    def refuse(self, text):
        from tkinter import messagebox
        messagebox.showerror('Енот · тренировка', text, parent=self.root)


def main(ask=None, protect=()):
    say = lambda text: sys.stderr and sys.stderr.write(text + '\n')
    try:
        app, gate = engine(), Gate(protect)
        ask = ask or Ask()
        action = ask.action()
        name = ask.folder(action) if action in ('new', 'open') else None
        if name is None:
            say('Отменено. Ничего не создано и не открыто.')
            return 1
        path, state = (gate.vacant(name), None) if action == 'new' else gate.existing(name)
        what = 'Будет создана новая папка:' if action == 'new' else 'Будет открыта прежняя тренировка:'
        if ask.agree(AGREE.format(what=what, path=path)) is not True:
            say('Отменено. Ничего не создано и не открыто.')
            return 1
        if action == 'new':
            path, state = gate.create(path)
        else:
            need(gate.existing(str(path)) == (path, state), 'Папка тренировки подменена после согласия')
        ask.show(app, store(app, gate, path, state), path)
        return 0
    except (Exception, KeyboardInterrupt) as error:
        text = f'Тренировка не открыта. {error if isinstance(error, Refused) else "Прервано ошибкой " + type(error).__name__}'
        say(text)
        try:
            ask and ask.refuse(text)
        except Exception:
            pass
        return 2


if __name__ == '__main__':
    raise SystemExit(main())

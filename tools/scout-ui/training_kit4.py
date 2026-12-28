"""Developer tool, candidate: training kit 4 = kit 3 plus the choice of ONE paper variant already shown in the plan, before reveal.

py -3 -I -B training_kit4.py --out NEW.zip
py -3 -I -B training_kit4.py --check KIT4.zip SHA256
py -3 -I -B training_kit4.py --check-unpacked KIT4.zip SHA256 FOLDER

Kits 1, 2 and 3 (training_kit.py, training_kit2.py, training_kit3.py, their ZIPs) are kept as they were, as history.
Kit 4 differs from kit 3 only by training_paper.py in the runtime (pinned below) and by its launcher, which opens the
window through training_paper: profile format 3 with the section «Выбор»; reveal of a format-3 episode only after the
learner's receipt «вход по варианту local/A (из плана) / пропуск» for this profile, id, plan pin and that variant's
plan rows; after reveal the verified account of exactly that variant after fees, or «не подтверждён»; formats 1 and 2
read-only, not migrated, no variant attributed. No new store action: choose, choice are rechecked like the other four.
Kit 4 holds the same pinned files as kit 1 (training_start.py, two helpers, 35 engine modules), plus training_bind.py
unchanged, training_choice.py, training_paper.py, a new start (Тренировка с привязкой.cmd and training_bound.pyw), a guide, TRAINING.json and a copy of this
file. The pinned runtime is held as an inert nested ZIP rather than unpacked executable entrypoints.
Only the bound launcher is the supported writer; intentionally extracting and executing the payload is outside this contract:
  - training_bound.pyw compares every file of its folder with digests written into it (integrity, not trust);
  - asks the delivery root R, the folder of the unpacked handoff, the handoff archive and its SHA-256 received
    separately (four dialogs, or --map R H A SHA on the command line, which only prints the map);
  - training_bind.bind turns that into a map or refuses; any cancel or refusal ends before the first write;
  - shows the map (what is protected: R with all inside and above it; what is unknown: parts placed outside R)
    and asks for agreement; then training_start.main with protect=[R], the binding checked again after the profile
    agreement and right before the first folder is made;
  - after the window is open the same map, the kit folder and the private runtime copy are compared again on entry
    into every action of the window (list, new attempt and plan, reading, reveal); any difference stops that window
    for good before the action lists, writes or reveals anything, with the reason shown. No locking: a change made
    during an action, after its check, is not excluded. Runtime objects have pinned path, identity, kind and bounded bytes;
    cleanup is refused if the original tree is no longer at that pathname (no automatic finalizer).
Trust boundary, named here and in the guide: SHA-256 of the kit-4 ZIP, SHA-256 of Проверка/training_kit4.py and
SHA-256 of the handoff ZIP, all three received separately from the files. Inside them nothing is a trust root:
the launcher pins the other files, TRAINING.json is derived, this checker rebuilds the archive byte for byte;
no file pins the launcher and no circular digest exists.
Exit code 0: archive written, or the check passed. 2: refused. 3: writing failed or was not confirmed.
Linux imitation only: Windows, Tk, NTFS, junction and 8.3 names were not tested.
"""
import sys

if __name__ == '__main__' and not sys.flags.isolated:
    sys.stderr and sys.stderr.write('Учебный комплект 4 не создан и не проверен. Нужен запуск с ключами -I -B\n')
    raise SystemExit(2)

import io, json, os, re, stat, zipfile
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
OWN = 'training_kit4.py'
FORMAT = 'enot-scout-training-kit/4'
START = 'e544308169e812017f12ba764610679790e861d86009d008b57bca0b75d28d32'     # training_start.py, blob d9e5ee5c
BIND = 'bea0cf93cccabbcf5f6d9ac008bb9c3ae112532d367b291593bf2e9c0c6f3f70'      # training_bind.py, blob f2b85438
CHOICE = '5e2f909ab8d65915899e8592df9df55686d60cce97997ddf381813ac5b0f073f'    # training_choice.py
PAPER = '8fcb949ee273e212a04ac5e427b6e9d789599ff9eebfc278781fdde7a18f9fcd'     # training_paper.py
HELPERS = {'manifest_check.py': '13f5782a11b823c83363f3ffbeb32d51305118584d69042cc82089da11f7f5d5',
           'history_catalog.py': '0a6207d19f1cf72ab62b40d08952ec59dda0037bf38dbd1eeebe6faa1336c30e'}
ENGINE = 'c0d2e925d0c8dfe9ea95052560dd6fc4c431e5ac3116b0c0b700f8b87f34ffde'    # the same pin as in training_start.py
MODULES = tuple(f'tools/brain02/{x}.py' for x in ('fixture', 'focus_session', 'journal', 'link_m1', 'review')) + tuple(
    f'tools/enot-eval/{x}.py' for x in (
        'audit_schedule', 'capital', 'case_desktop', 'case_export', 'case_pairs', 'case_screen', 'costs', 'efficiency',
        'entry_eligibility', 'equity_grid', 'exit_eligibility', 'filter_evidence', 'linked', 'listing_radar', 'm1_horizon',
        'm1_turnover', 'memory', 'minute_chart', 'paired_order', 'panel', 'partial_results', 'radar_rehearsal', 'test_intent',
        'test_listing_radar', 'test_m1_turnover', 'test_trial', 'test_verified_radar', 'tick_horizon', 'trial', 'volume_scan'))
LAUNCH, CMD, GUIDE, MANIFEST, CHECKS = 'training_bound.pyw', 'Тренировка с привязкой.cmd', 'Начните с этого файла.txt', 'TRAINING.json', 'Проверка'
FIXED = ('training_start.py', 'training_bind.py', 'training_choice.py', 'training_paper.py', *HELPERS, *MODULES)
PAYLOAD = 'runtime.zip'
NAMES = frozenset((PAYLOAD, LAUNCH, CMD, GUIDE, MANIFEST, f'{CHECKS}/{OWN}'))
MAX_FILE, MAX_TOTAL = 1 << 20, 8 << 20
USAGE = ('Формат команды: training_kit4.py --out НОВЫЙ.zip, или --check КОМПЛЕКТ.zip SHA256, '
         'или --check-unpacked КОМПЛЕКТ.zip SHA256 ПАПКА')
NOTE = ('Сверка байтов, не подпись. Самопроверка папки при запуске — тоже только сверка: подменённый целиком комплект '
        'вместе с программой проверки изнутри не отличить. Граница доверия — три SHA-256, полученные отдельно от файлов: '
        'архива этого комплекта, программы Проверка/training_kit4.py и архива комплекта передачи.')
UNPROVEN = ('Защищается только явно указанный и проверенный корень передачи R со всем, что внутри, и папки выше него. '
            'Части передачи, вынесенные за пределы R, этой проверке неизвестны и не защищены.')

LAUNCHER = r'''"""Учебная тренировка «Енот», комплект 4 (кандидат: ваш вариант плана до раскрытия). Открывается только с явной проверенной привязкой к корню передачи.

Запуск: «Тренировка с привязкой.cmd» или py -3 -I -B training_bound.pyw. Без -I ничего не запускается.
Спросит четыре вещи: корень передачи R, папку распакованного комплекта передачи, его архив и SHA-256 архива,
полученный отдельно. Покажет карту до первой записи. Без привязки, при отмене или любом расхождении окно не появится
и ничего не будет записано; обычного старта, обычного профиля и запасного пути нет.
py -3 -I -B training_bound.pyw --map R ПАПКА_КОМПЛЕКТА КОМПЛЕКТ.zip SHA256 — только показать карту, ничего не записывая.
Код выхода: 0 окно или карта показаны, 1 отменено, 2 отказ.
"""
import sys

if __name__ == '__main__' and not sys.flags.isolated:
    sys.stderr and sys.stderr.write('Тренировка не открыта. Нужен запуск с ключами -I -B: откройте «Тренировка с привязкой.cmd»\n')
    raise SystemExit(2)

import io, json, os, shutil, stat, tempfile, types, zipfile
from hashlib import sha256
from pathlib import Path

OWN = 'training_bound.pyw'
FILES = __FILES__
META = __META__
RUNTIME = __RUNTIME__
NAMES = frozenset((*FILES, OWN, 'TRAINING.json'))
ACTIONS = (('names', 'список истории'), ('new', 'новая попытка и план'), ('read', 'чтение истории и результата'),
           ('reveal', 'раскрытие исхода'), ('choose', 'фиксация вашего выбора до раскрытия'), ('choice', 'чтение вашего выбора'))
DIRS = frozenset(p.as_posix() for name in NAMES for p in Path(name).parents if str(p) != '.')
NO_BINDING = ('Без привязки тренировка не открывается: нужны корень передачи, папка комплекта передачи, '
              'его архив и SHA-256 архива, полученный отдельно')


class Refused(Exception):
    pass


def need(ok, reason):
    if not ok:
        raise Refused(reason)


def linked(st):
    return stat.S_ISLNK(st.st_mode) or bool(getattr(st, 'st_file_attributes', 0) & 0x400)


def place(file):
    named = Path(os.path.abspath(file)).parent
    real = Path(os.path.realpath(named))
    need(os.path.normcase(str(named)) == os.path.normcase(str(real)), 'Папка тренировки открыта через ссылку или сокращённое имя')
    return real


def scan(here):
    """Every name below here without following links. Returns {relative name: bytes}. Integrity only."""
    root_stat = here.lstat()
    need(not linked(root_stat) and stat.S_ISDIR(root_stat.st_mode) and not os.path.ismount(here),
         'Папка тренировки не является обычной папкой')
    found, pending = {}, [here]
    while pending:
        folder = pending.pop()
        for item in sorted(folder.iterdir()):
            st = item.lstat()
            name = item.relative_to(here).as_posix()
            need(not linked(st) and st.st_dev == root_stat.st_dev, f'В папке тренировки ссылка или другой том: {name}')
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
    need('TRAINING.json' in found and OWN in found, 'В папке тренировки нет TRAINING.json или training_bound.pyw')
    for name in sorted(FILES):
        need(name in found, f'В папке тренировки нет файла: {name}')
        need(sha256(found[name]).hexdigest() == FILES[name], f'Файл тренировки изменён: {name}')
    hashes = {name: sha256(found[name]).hexdigest() for name in sorted(NAMES - {'TRAINING.json'})}
    expected = (json.dumps(dict(META, files=hashes), ensure_ascii=False, indent=1) + '\n').encode()
    need(found['TRAINING.json'] == expected, 'Список TRAINING.json или training_bound.pyw изменён')
    return found


def runtime(raw):
    # The archive is data: no extractall, only exact expected names and bounded bytes.
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos = z.infolist()
        names = [x.filename for x in infos]
        need(len(names) == len(RUNTIME) and set(names) == set(RUNTIME)
             and all(x.compress_type == zipfile.ZIP_STORED and not x.is_dir()
                     and stat.S_ISREG(x.external_attr >> 16) and x.file_size <= 1 << 20 for x in infos)
             and sum(x.file_size for x in infos) <= 8 << 20, 'Состав служебного архива изменён')
        found = {x.filename: z.read(x) for x in infos}
    need(all(sha256(found[x]).hexdigest() == RUNTIME[x] for x in RUNTIME), 'Служебные файлы изменены')
    return found


def runtime_state(folder, payload, saved=None, verify=True):
    """Exact owned tree: refuse other directories, links, volumes, identities, or sizes before reading.
    Metadata-only on cleanup; remove only the original exclusively materialized objects. No lock.
    """
    root = folder.lstat()
    need(stat.S_ISDIR(root.st_mode) and not linked(root) and not os.path.ismount(folder)
         and os.path.normcase(os.path.realpath(folder)) == os.path.normcase(str(folder)),
         'Служебная копия программы изменилась')
    # Ancestors are checked as well: do not descend through a renamed or linked home.
    ancestors = []
    for parent in folder.parents:
        st = parent.lstat()
        need(stat.S_ISDIR(st.st_mode) and not linked(st), 'Служебная копия программы изменилась')
        ancestors.append((str(parent), st.st_dev, st.st_ino))
    if saved is not None:
        need(tuple(ancestors) == saved[0], 'Служебная копия программы изменилась')
    dirs = {p.as_posix() for name in payload for p in Path(name).parents if str(p) != '.'}
    expected = set(payload) | dirs | {'.'}
    found, pending = {}, [(folder, root)]
    while pending:
        item, st = pending.pop()
        name = item.relative_to(folder).as_posix()
        key = (st.st_dev, st.st_ino, stat.S_IFMT(st.st_mode))
        need(name in expected and name not in found and not linked(st) and st.st_dev == root.st_dev,
             'Служебная копия программы изменилась')
        if saved is not None:
            need(saved[1].get(name) == key, 'Служебная копия программы изменилась')
        found[name] = key
        if name == '.' or name in dirs:
            need(stat.S_ISDIR(st.st_mode) and not os.path.ismount(item), 'Служебная копия программы изменилась')
            pending.extend((x, x.lstat()) for x in sorted(item.iterdir()))
        else:
            need(stat.S_ISREG(st.st_mode) and st.st_nlink == 1, 'Служебная копия программы изменилась')
            if verify:
                need(st.st_size == len(payload[name]), 'Служебная копия программы изменилась')
                # Bound the read to the pinned size + 1 even if a file grows after lstat.
                with item.open('rb') as src:
                    need(src.read(len(payload[name]) + 1) == payload[name], 'Служебная копия программы изменилась')
    need(set(found) == expected, 'Служебная копия программы изменилась')
    return tuple(ancestors), found


def hold(store, check):
    # The window's own store, with the binding checked on entry into each action, before it lists, writes or reveals.
    base, inside = type(store), []
    def guarded(name, kind):
        def call(self, *args, **named):
            if inside:                      # a nested call of the same action was already checked on entry
                return getattr(base, name)(self, *args, **named)
            check(kind)
            inside.append(name)
            try:
                return getattr(base, name)(self, *args, **named)
            finally:
                inside.pop()
        return call
    store.__class__ = type('Held', (base,), {x: guarded(x, kind) for x, kind in ACTIONS})
    return store


def materialize(folder, payload):
    for name, raw in sorted(payload.items()):
        target = folder / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as out:
            out.write(raw)


def runtime_home(binder, seen):
    # Use a new private directory directly below the real home, not TMPDIR/TEMP.
    # The binding already refuses a root at/above home. Reject a home that is a profile or part.
    home = binder.direct(str(Path.home()), 'дом для временных служебных файлов')
    need(home.is_dir() and Path(seen['root']) not in (home, *home.parents),
         'Нельзя безопасно разместить временные служебные файлы')
    for path in (home, *home.parents):
        need(path.name.casefold() != 'enot-m1-v01' and not any(os.path.lexists(path / x) for x in binder.SIGNS),
             'Дом для временных файлов пересекается с профилем или частью передачи')
    return home


def module(files, here, name):
    """Only bytes already compared by scan are executed, never a re-read file."""
    made = types.ModuleType(name[:-3])
    made.__file__ = str(here / name)
    exec(compile(files[name], made.__file__, 'exec'), made.__dict__)
    return made


def plan(seen):
    return (f"ПРИВЯЗКА ПРОВЕРЕНА. ЕЩЁ НИЧЕГО НЕ ЗАПИСАНО.\n\n"
            f"Корень передачи R: {seen['root']}\nКомплект передачи: {seen['handoff']}\nАрхив: {seen['archive']}\n"
            f"SHA-256 архива: {seen['archive_sha256']}\nВ корне R: {', '.join(x[0] for x in seen['children'])}\n\n"
            f"Запрещено для тренировки: {'; '.join(seen['forbidden'])}.\n"
            f"Не доказано: {META['unproven']}\n{META['note']}\n\nПродолжить?")


def asking(made):
    class Ask(made.Ask):
        def binding(self):
            from tkinter import filedialog, simpledialog
            root = filedialog.askdirectory(title='1/4 Корень передачи R: папка со всеми распакованными частями', mustexist=True, parent=self.root)
            handoff = root and filedialog.askdirectory(title='2/4 Папка распакованного комплекта передачи (с HANDOFF.json)',
                                                        initialdir=root, mustexist=True, parent=self.root)
            archive = handoff and filedialog.askopenfilename(title='3/4 Архив комплекта передачи', initialdir=root,
                                                              filetypes=[('ZIP', '*.zip')], parent=self.root)
            number = archive and simpledialog.askstring('Енот · тренировка', '4/4 SHA-256 архива комплекта, полученный отдельно',
                                                        parent=self.root)
            if not number:
                return None
            return [os.path.normpath(x) for x in (root, handoff, archive)] + [number.replace(' ', '').strip().lower()]
    return Ask


def start(file, ask=None, say=None, only_map=None):
    say = say or (lambda text: sys.stderr and sys.stderr.write(text + '\n'))
    try:
        sys.dont_write_bytecode = True
        here = place(file)
        files = scan(here)
        payload = runtime(files['runtime.zip'])
        binder = module(payload, here, 'training_bind.py')
        made = module(payload, here, 'training_start.py')
        chooser = module(payload, here, 'training_choice.py').layer(made)
        paper = module(payload, here, 'training_paper.py').layer(made, chooser)
        if only_map is None:
            ask = ask or asking(made)()
            given = ask.binding()
        else:
            given = only_map
        need(isinstance(given, (list, tuple)) and len(given) == 4 and all(isinstance(x, str) and x.strip() for x in given), NO_BINDING)
        root, handoff, archive, number = given
        seen = binder.bind(here, root, handoff, archive, number)
        say(json.dumps(seen, ensure_ascii=False, indent=1))
        if only_map is not None:
            return 0
        if ask.agree(plan(seen)) is not True:
            say('Отменено. Ничего не создано и не открыто.')
            return 1
        if binder.bind(here, root, handoff, archive, number) != seen or scan(here) != files:
            raise Refused('Привязка изменилась после согласия с картой. Ничего не создано')
        home = runtime_home(binder, seen)
    except Exception as error:
        text = f'Тренировка не открыта. {error if type(error).__name__ == "Refused" else "Прервано ошибкой " + type(error).__name__}'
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

    def again():
        try:
            same = binder.bind(here, root, handoff, archive, number) == seen and scan(here) == files
        except Exception as error:
            raise made.Refused(str(error) if type(error).__name__ == 'Refused' else 'Привязка недоступна') from None
        if not same:
            raise made.Refused('Привязка изменилась после согласия. Ничего не создано')

    stopped, folder, owned = [], None, None
    def current(kind):
        # The consent was given to this exact map; any later difference stops this window for good, before the action.
        if stopped:
            raise ValueError(stopped[0])
        try:
            again()
            need(folder is not None and owned is not None, 'Служебная копия программы изменилась')
            runtime_state(folder, payload, owned)
        except Exception as error:
            reason = str(error) if type(error).__name__ == 'Refused' else 'Привязка недоступна: ' + type(error).__name__
            stopped.append(f'Учебное окно остановлено. Привязка изменилась после открытия, действие «{kind}» не выполнено, '
                           f'ничего не записано и не раскрыто. {reason}. Закройте окно, восстановите раскладку '
                           'и откройте тренировку заново')
            say(stopped[0])
            try:
                ask.refuse(stopped[0])
            except Exception:
                pass
            raise ValueError(stopped[0]) from None

    class Held(binder.Bound):
        def show(self, app, store, path):
            return self.ask.show(app, hold(store, current), path)
    say(f'Файлы тренировки сверены: {len(files)}. Защищён корень передачи: {seen["root"]}')
    try:
        # Only now create a private disposable runtime; no executable engine files in the unpacked kit.
        folder = Path(tempfile.mkdtemp(prefix='enot-training-runtime-', dir=home))
        # mkdtemp has no finalizer that could remove a different tree substituted at this pathname.
        answer = 2
        try:
            materialize(folder, payload)
            owned = runtime_state(folder, payload)
            made.HERE = folder
            made.__file__ = str(folder / 'training_start.py')
            answer = paper.main(Held(ask, again), protect=[Path(seen['root'])])
        finally:
            try:
                need(owned is not None, 'Служебная копия не подтверждена')
                runtime_state(folder, payload, owned, verify=False)
                shutil.rmtree(folder)
            except (Exception, KeyboardInterrupt):
                # Never chase a moved original or delete a replacement/foreign entry.
                # Keep the path for manual inspection; a normal unchanged runtime still disappears.
                say(f'Служебная папка сохранена: {folder}. Автоматическая уборка не подтверждена; не запускайте её.')
                answer = 2
        return answer
    except (Exception, KeyboardInterrupt) as error:
        text = 'Тренировка не открыта. Служебная копия недоступна: ' + type(error).__name__
        say(text)
        try:
            ask.refuse(text)
        except Exception:
            pass
        return 2


if __name__ == '__main__':
    if len(sys.argv) == 6 and sys.argv[1] == '--map':
        raise SystemExit(start(__file__, only_map=sys.argv[2:]))
    if len(sys.argv) != 1:
        sys.stderr and sys.stderr.write('Формат: training_bound.pyw, или --map КОРЕНЬ ПАПКА_КОМПЛЕКТА КОМПЛЕКТ.zip SHA256\n')
        raise SystemExit(2)
    raise SystemExit(start(__file__))
'''

CMD_TEXT = ('@echo off\nsetlocal\nset "NoDefaultCurrentDirectoryInExePath=1"\ncd /d "%SystemRoot%\\System32" || exit /b 2\nwhere py >nul 2>nul\nif not errorlevel 1 (\n  py -3 -I -B "%~dp0training_bound.pyw"\n) else (\n'
            '  python -I -B "%~dp0training_bound.pyw"\n)\nset "RC=%errorlevel%"\nif not "%RC%"=="0" pause\nexit /b %RC%\n')

TEXT = '''УЧЕБНАЯ ТРЕНИРОВКА «ЕНОТ v0.1», КОМПЛЕКТ 4 — С ПРИВЯЗКОЙ И ВАШИМ ВАРИАНТОМ ПЛАНА ДО РАСКРЫТИЯ. КАНДИДАТ. Все цены придуманы. Не рынок, не сделки, не допуск к торговле.
Ничего не устанавливает, интернет не нужен. Нужен Python 3.10 или новее с Tk.
Настоящая Windows, окно Tk, NTFS, junction и короткие имена 8.3 не проверялись.

Это новая отдельная поставка. Прежние учебные комплекты 1, 2 и 3 сохраняются как история и продолжают работать сами по себе.

ВАШ ВАРИАНТ ДО РАСКРЫТИЯ
План показывает бумажные заявки каждого сценария. После плана выберите сами одну кнопку
«Мой выбор: вход как «…»» — только среди сценариев, у которых в плане есть заявка, — или «Мой выбор: пропуск».
Сценарий без входа по плану вариантом входа не является. Выбор бумажный: ордеров нет. Программа за вас не выбирает.
Выбор сохраняется квитанцией в папке тренировки «Выбор» с номером эпизода, отпечатком плана и отпечатком заявок
выбранного сценария и не меняется. Перед раскрытием отдельно сохраняется отпечаток этой квитанции.
При потере или изменении квитанции выбор после раскрытия не подтверждается и личный итог не показывается. Это не цифровая подпись.
«Раскрыть» доступно только после сохранённого выбора. Отказ в допуске — не пропуск: выбор там невозможен.
После раскрытия окно показывает отдельно: ваш выбор; при пропуске исполнение 0; при входе — итог именно
выбранного варианта в проверенной имитации после комиссий, а если он не подтверждён (удержание, неизвестный
выход) — «не подтверждён», без подставленных цен и нулей. Лучший вариант после исхода не подставляется;
остальные сценарии local/A/B — расчёт модели, не ваш результат.
Новые тренировки комплекта 4 имеют формат 3. Прежние тренировки (формат 1 и формат 2 комплекта 3) открываются только
для чтения: новая попытка, выбор и раскрытие в них недоступны, они не переделываются, прежнему выбору «вход»
конкретный вариант не приписывается. Прежние комплекты новую тренировку не откроют.
Набор версии 2 и комплект передачи с образцом не меняются и проверяются прежними программами.

ШАГ 1. Проверить архив
Положите архив в корень передачи, туда же, где лежат архив и распакованная папка комплекта передачи, например C:\\Enot\\train4.zip.
certutil -hashfile C:\\Enot\\train4.zip SHA256
Сравните с числом, присланным отдельно. Не совпало или сравнить не с чем — остановитесь.

ШАГ 2. Распаковать в новую папку прямо в корне передачи
  C:\\Enot\\train4
{cmd} должен лежать непосредственно в C:\\Enot\\train4. Распакованный комплект передачи тоже должен лежать прямо в C:\\Enot,
например C:\\Enot\\Архив, а его архив — например C:\\Enot\\kit.zip.

ШАГ 3. Проверить распакованное до первого запуска
Сначала отдельно сверьте SHA-256 программы проверки с числом, присланным отдельно, и не запускайте её до совпадения:
certutil -hashfile C:\\Enot\\train4\\{checks}\\{own} SHA256
Из командной строки вне распакованных папок, с доверенным установленным Python:
py -3 -I -B C:\\Enot\\train4\\{checks}\\{own} --check C:\\Enot\\train4.zip SHA256
py -3 -I -B C:\\Enot\\train4\\{checks}\\{own} --check-unpacked C:\\Enot\\train4.zip SHA256 C:\\Enot\\train4
Обе команды должны ответить «принят»; иначе не запускайте комплект.

ШАГ 4. Тренировка с привязкой
Откройте {cmd}. Он сверит файлы своей папки и спросит четыре вещи:
  1) корень передачи: C:\\Enot;  2) папку распакованного комплекта передачи: C:\\Enot\\Архив;
  3) архив комплекта передачи: C:\\Enot\\kit.zip;  4) SHA-256 этого архива, полученный отдельно.
Затем покажет карту: что защищено и что не доказано. Ничего ещё не записано. Только после согласия спросит,
создать новую тренировку или открыть прежнюю. Новую создавайте вне C:\\Enot и вне своей Enot-M1-v01, например C:\\Training\\t1.
Без привязки, при отмене или любом расхождении окно тренировки не появится. Запасного пользовательского входа нет.
Служебные исходники содержатся в runtime.zip, отдельно их не распаковывайте и не запускайте.
После согласия с картой программа создаёт новую временную служебную копию в домашней папке, вне R и профилей;
при обычном завершении удаляет только подтверждённые исходные объекты копии. Если дерево или его идентичность подменены,
уборка не выполняется, путь сообщается и код выхода 2. При аварии или неподтверждённой уборке копия может остаться; не запускайте её.
Это не песочница против намеренного извлечения исходников или параллельной враждебной подмены.

Что защищено и что нет
{unproven}
Не переносите части передачи за пределы корня: перенесённая часть станет неизвестной.
Пока окно открыто, перед каждым действием (список, новая попытка, чтение, раскрытие) карта, папка комплекта и служебная копия
сверяются заново. Если что-то переименовано, перемещено, подменено или изменено, окно останавливается до действия: ничего не
записано и не раскрыто. Закройте его, восстановите раскладку и откройте тренировку заново; то же окно не продолжит.
Между проверкой и записью папки сверяются заново, но не блокируются: одновременную подмену другой программой это не исключает.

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
    need(set(fixed) == set(FIXED), 'Состав программ тренировки не соответствует штатному')
    need(digest(fixed['training_start.py']) == START, 'Файл программы отсутствует или изменён: training_start.py')
    need(digest(fixed['training_bind.py']) == BIND, 'Файл программы отсутствует или изменён: training_bind.py')
    need(digest(fixed['training_choice.py']) == CHOICE, 'Файл программы отсутствует или изменён: training_choice.py')
    need(digest(fixed['training_paper.py']) == PAPER, 'Файл программы отсутствует или изменён: training_paper.py')
    for name, pin in HELPERS.items():
        need(digest(fixed[name]) == pin, f'Файл программы отсутствует или изменён: {name}')
    need(engine_digest(fixed) == ENGINE, 'Файлы «Разведчика» отсутствуют или другой версии')


def contents(fixed, own):
    judge(fixed)
    files = {PAYLOAD: pack(fixed), CMD: dos(CMD_TEXT, 'ascii'), f'{CHECKS}/{OWN}': own,
             GUIDE: dos(TEXT.format(cmd=CMD, checks=CHECKS, own=OWN, note=NOTE, manifest=MANIFEST, unproven=UNPROVEN))}
    header = dict(format=FORMAT, synthetic=True, market_data=False, training_start=START, training_bind=BIND, training_choice=CHOICE, training_paper=PAPER, engine=ENGINE,
                  start=[CMD, LAUNCH], runtime=PAYLOAD, runtime_files={x: digest(fixed[x]) for x in sorted(fixed)}, binding='обязательна: корень, папка комплекта передачи, его архив и SHA-256',
                  protects='явно указанный и проверенный корень передачи',
                  actions='карта, комплект и служебная копия сверяются перед каждым действием окна',
                  cleanup='только исходное дерево служебной копии; при подмене сохраняется', unproven=UNPROVEN, note=NOTE,
                  choice='ваш выбор: вход по одному показанному варианту плана или пропуск, квитанцией до раскрытия; профиль enot-scout-training/3',
                  result='после раскрытия — проверенный итог именно выбранного варианта после комиссий или «не подтверждён»; пропуск — 0',
                  compatibility='профили enot-scout-training/1 и /2 открываются только для чтения и не мигрируют, вариант им не приписывается; комплекты 1–3 профиль 3 не открывают',
                  history='enot-scout-training-kit/1, /2 и /3 сохраняются отдельно и защищённым входом не являются')
    files[LAUNCH] = dos(LAUNCHER.replace('__FILES__', '{\n' + ''.join(
        f'    {name!r}: {digest(raw)!r},\n' for name, raw in sorted(files.items())) + '}').replace('__META__', repr(header)).replace('__RUNTIME__', repr(header['runtime_files'])), 'utf-8')
    info = dict(header, files={name: digest(raw) for name, raw in sorted(files.items())})
    files[MANIFEST] = (json.dumps(info, ensure_ascii=False, indent=1) + '\n').encode()
    need(set(files) == NAMES, 'Состав комплекта тренировки не соответствует штатному')
    return files


def pack(files):
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_STORED) as z:
        for name in sorted(files):
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            info.flag_bits |= 0x800
            z.writestr(info, files[name])
    return out.getvalue()


def unpack(raw, expected=NAMES):
    reason = 'Архив тренировки повреждён или записан не штатным сборщиком'
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            infos = z.infolist()
            need(len(infos) <= 2 * len(expected) and all(x.compress_type == zipfile.ZIP_STORED and not x.is_dir() for x in infos)
                 and all(x.file_size <= MAX_FILE for x in infos) and sum(x.file_size for x in infos) <= MAX_TOTAL, reason)
            files = {x.filename: z.read(x) for x in infos}
    except (zipfile.BadZipFile, zipfile.LargeZipFile, EOFError, ValueError, NotImplementedError, RuntimeError, OSError):
        raise Refused(reason) from None
    need(len(files) == len(infos) and set(files) == set(expected), 'Состав комплекта тренировки не соответствует штатному')
    return files


def own_bytes():
    path = HERE / OWN
    try:
        need(not path.is_symlink() and path.is_file(), 'Не удалось прочитать программу проверки')
        return path.read_bytes()
    except OSError:
        raise Refused('Не удалось прочитать программу проверки') from None


def accept(raw):
    files = unpack(raw)
    own = own_bytes()
    need(files[f'{CHECKS}/{OWN}'] == own, 'Программа проверки в архиве отличается от запущенной')
    fixed = unpack(files[PAYLOAD], FIXED)
    need(pack(contents(fixed, own)) == raw, 'Комплект отличается от того, что пишет этот сборщик')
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
    root = Path(folder)
    allowed_dirs = {p.as_posix() for name in NAMES for p in Path(name).parents if str(p) != '.'}
    try:
        st = root.lstat()
        need(root.is_absolute() and not linked(st) and stat.S_ISDIR(st.st_mode)
             and os.path.normcase(os.path.realpath(root)) == os.path.normcase(str(root)),
             'Нужен прямой полный путь к распакованной папке, без ссылок и сокращённых имён')
        need(not os.path.ismount(root), 'Распакованная папка — точка монтирования')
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
    no = 'Комплект тренировки 4 не создан.' if making else 'Комплект тренировки 4 не принят.'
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
        say('stdout', 'Комплект тренировки 4 принят' + ('; распакованная папка сверена' if mode == '--check-unpacked' else '')
            + f': {FORMAT}\nSHA-256: {args[2]}')
        return 0
    try:
        ok = publish(target, archive)
    except (Exception, KeyboardInterrupt) as error:
        say('stderr', f'Комплект тренировки 4 не записан: {type(error).__name__}')
        return 3
    if not ok:
        say('stderr', f'Комплект тренировки 4 не подтверждён: по этому пути другие байты. Не используйте его: {target}')
        return 3
    say('stdout', f'Комплект тренировки 4 создан: {target}\nSHA-256: {digest(archive)}\n{OWN}: {digest(own_bytes())}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))

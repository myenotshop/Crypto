"""Manual window: pick closed folders and one new file, then run history_cost_report.py once.
Second tab: pick one ID of that report, then separately save its plan or its saved outcome by episode_view.py.

py -3 -I -B history_cost_dialog.py          (or Отчёт расходов.cmd)

The window computes nothing and never opens the report. It checks this package against the SHA-256
pinned here, starts the checked command as a plain argument list, and shows success only when exit
code, printed path, printed SHA-256 and the new file all agree.
Integrity only: this file is the trust root, a replaced copy of it is not detected.
"""
import sys

if __name__ == '__main__' and not sys.flags.isolated:
    # Without -I a stray json.py beside this file would run before any check.
    sys.stderr and sys.stderr.write('Окно не открыто. Нужен запуск с ключами -I -B\n')
    raise SystemExit(2)

import locale, os, re, stat, subprocess, tempfile, types
from hashlib import sha256
from pathlib import Path

REPORT = 'history_cost_report.py'
PINNED = '79ffec5c365d8bfefd4490619196b55da66675e82ae346544f08cd5dda41b2a9'      # it pins every other program
VIEW = 'episode_view.py'          # not in the manifest, so it is pinned here; the report works without it
VIEW_PINNED = '47bd23fc01224a5dc78bfff8ca0b7cd9a37a363bc1daf8bc49dd0fa369b4ebda'
VIEW_LIMIT = 600                  # seconds; each of its readers has 120 of its own
# phase: word on screen, heading of the notice, line of the notice with the digest of the shown screen
PHASES = {'plan': ('плана', 'Просмотр сохранённого плана', 'SHA-256 экрана плана'),
          'outcome': ('исхода', 'Просмотр сохранённого исхода', 'SHA-256 экрана исхода')}
NO_REPORT = 'Сначала создайте отчёт на первой вкладке. Список ID берётся только из него.'
NOT_YET = 'Экран ещё не создавался для этого выбора.'
TITLE = 'Отчёт расходов · Енот «Разведчик»'
CLOSED = 'Я закрыл все программы, которые пишут в этот профиль'
LIMIT = ('Галочка — только ваше обещание. Окно не может проверить, что другой процесс не пишет в папку. '
         'После любого изменения выбора её нужно поставить снова.')


class Refused(Exception):
    pass


def need(ok, reason):
    if not ok:
        raise Refused(reason)


class Release:
    """The unpacked package seen when the window opened. Only bytes pinned above are executed."""
    def __init__(self, home):
        self.home = Path(home).resolve()
        self.report = self.load(REPORT, PINNED)
        self.identity = None
        self.identity = self.check()
        need(self.identity[1] == PINNED, f'Файл программы изменён: {REPORT}')
        files = self.guard(self.writer.program, self.home)
        self.catalog = self.writer.module('history_catalog', files['history_catalog.py'])
        self.html_name = self.writer.module('manifest_check', files['manifest_check.py']).html_name

    def load(self, name, digest):
        """A private module made from exactly the pinned bytes."""
        path = self.home / name
        try:
            raw = None if path.is_symlink() or not path.is_file() else path.read_bytes()
        except OSError:
            raw = None
        need(raw is not None and sha256(raw).hexdigest() == digest, f'Файл программы отсутствует или изменён: {name}')
        made = types.ModuleType(name[:-3])
        made.__file__ = str(path)
        exec(compile(raw, str(path), 'exec'), made.__dict__)
        return made

    def guard(self, call, *args):
        try:
            return call(*args)
        except self.report.Refused as error:
            raise Refused(str(error)) from None
        except OSError as error:
            raise Refused(f'Комплект недоступен: {type(error).__name__}') from None

    def check(self):
        """Whole manifest and pins; later calls must see the very same release."""
        self.writer = self.guard(self.report.pinned, 'history_page.py')
        self.writer.Refused = self.report.Refused
        return self.guard(self.report.package, self.writer, self.identity)

    def twins(self, sha):
        """Other known SHA with the same reader bytes: a folder cannot tell them apart."""
        known = self.catalog.TRUSTED
        return [x for x in known if x != sha and known[x] == known[sha]]

    def stamp(self, profile):
        """Names, bytes, times and identities of the whole profile, or None. Read only."""
        try:
            return self.catalog.snapshot_scan(profile)
        except (OSError, ValueError, RecursionError):
            return None

    def kit_stamp(self, kits):
        """Observe the selected reader roots and exactly the pinned files; ignore unrelated contents."""
        try:
            rows = []
            for sha, folder in kits.items():
                root = self.catalog.checked_root(folder)

                def identities():
                    paths = [root, *(root / f for f in self.catalog.FILES)]
                    if any(self.catalog.linked(p) for p in paths):
                        raise ValueError('Linked reader')
                    for p in paths[1:]:
                        self.catalog.checked_root(p.parent)
                    return tuple(self.catalog.identity(p.lstat()) for p in paths)

                before = identities()
                if self.catalog.load_kit(f'{sha}={root}')[1] is None or identities() != before:
                    return None
                rows.append((sha, str(root), before))
            return tuple(rows)
        except (OSError, ValueError, RecursionError):
            return None

    def view_place(self, name, profile, kits):
        """The destination rule of episode_view.py itself, asked before anything is created there."""
        view = self.load(VIEW, VIEW_PINNED)
        view.Refused = self.report.Refused
        try:
            sources = [self.home, *(self.catalog.checked_root(x) for x in (profile, *kits))]
        except (OSError, ValueError):
            raise Refused('Профиль или комплект недоступен либо путь к нему проходит через ссылку') from None
        rule = types.SimpleNamespace(html_name=self.html_name)
        return view, self.guard(view.place, self.writer, self.catalog, rule, name, sources, self.home)


class Controller:
    """Every decision of the window, without Tk. `ask` supplies the dialogs; an empty answer is a cancel."""
    def __init__(self, release, ask):
        self.release, self.ask = release, ask
        self.profile = self.out = None
        self.kits = {}              # exact SHA -> confirmed folder
        self.closed = self.busy = False
        self.status = 'Отчёт ещё не создавался.'
        self.forget()

    def forget(self, listed=None, view=NO_REPORT):
        """`listed` ties the IDs of one confirmed report to its folders and to the profile it saw."""
        self.listed, self.picked, self.view = listed, None, view
        self.found = None, NO_REPORT        # set by the worker, taken over by finish()

    def change(self):
        need(not self.busy, 'Отчёт или экран создаётся, выбор менять нельзя')

    def changed(self):
        # A receipt certifies one completed job, not a newly edited selection.
        self.closed = False
        self.status = 'Отчёт ещё не создавался для текущего выбора.'
        self.forget()

    def folder(self, title):
        self.change()
        name = self.ask.folder(title)
        if not name:
            return None
        need(os.path.isabs(name) and os.path.isdir(name), 'Нужна существующая папка с полным путём')
        return str(Path(name))

    def choose_profile(self):
        path = self.folder('Закрытый учебный профиль')
        if path and self.ask.confirm(f'Профиль для чтения:\n{path}\n\nЭто учебная папка, не рабочая?'):
            self.profile = path
            self.changed()

    def add_kit(self, sha):
        self.change()
        need(sha in self.release.catalog.TRUSTED, 'Неизвестный SHA комплекта')
        need(sha not in self.kits, f'Для этого SHA папка уже выбрана, сначала уберите её:\n{sha}\n{self.kits.get(sha)}')
        path = self.folder(f'Комплект {sha}')
        if not path:
            return
        need(self.release.catalog.load_kit(f'{sha}={path}')[1] is not None,
             f'Файлы в папке не соответствуют выбранному SHA:\n{sha}\n{path}')
        text = f'SHA комплекта:\n{sha}\n\nПапка:\n{path}'
        for twin in self.release.twins(sha):
            text += f'\n\nНеоднозначность: те же файлы у SHA\n{twin}\nПо папке их не различить. SHA выбираете вы.'
            if twin in self.kits:
                text += '\nОн тоже выбран. Записи, которые подходят обоим, останутся в отчёте неоднозначными, без денег.'
        if self.ask.confirm(text + '\n\nИспользовать?'):
            self.kits[sha] = path
            self.changed()

    def drop_kit(self, sha):
        self.change()
        if self.kits.pop(sha, None):
            self.changed()

    def choose_out(self):
        self.change()
        name = self.ask.new_file()
        if not name:
            return
        need(os.path.isabs(name), 'Нужен полный путь нового файла')
        # The command repeats this check itself; here it only answers early.
        sources = [self.release.home, *filter(None, [self.profile]), *self.kits.values()]
        target = self.release.guard(self.release.writer.destination, name, sources, self.release.html_name)
        self.out = str(target)
        self.changed()

    def attest(self, value):
        self.change()
        self.closed = bool(value)

    def ready(self):
        return bool(self.profile and self.kits and self.out and self.closed and not self.busy)

    def begin(self):
        """Take the only run, or None. Called in the window thread, so a second click finds `busy`."""
        if not self.ready():
            return None
        self.busy, self.status = True, 'Отчёт создаётся. Не закрывайте окно и не меняйте папки.'
        self.forget()
        return self.out, ['--out', self.out, '--closed', self.profile, *(f'{k}={v}' for k, v in self.kits.items())]

    def work(self, job):
        """Return the status text. Runs outside the window thread and touches no window state."""
        target, args = job
        return self.told(self.run, Path(target), args)

    def told(self, run, target, *args):
        try:
            return run(target, *args)
        except Refused as error:
            reason = str(error)
        except Exception as error:
            reason = f'Запуск прерван ошибкой {type(error).__name__}'
        left = '\nПо этому пути есть файл. Он не подтверждён, не считайте его отчётом.' if os.path.lexists(target) else ''
        return f'Успех не подтверждён. {reason}{left}'

    def child(self, script, args, limit=None):
        """Run one pinned program once. Return its raw stdout, its remark and the pipe encoding."""
        done = subprocess.run([sys.executable, '-I', '-B', str(self.release.home / script), *args],
                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=limit)
        # The child writes to a pipe in the locale encoding and escapes what does not fit.
        code = locale.getpreferredencoding(False)
        said = done.stderr.decode(code, 'replace').strip()
        meaning = {2: 'Отказ, код 2.', 3: 'Запись не удалась, код 3.'}
        need(done.returncode == 0, f'{meaning.get(done.returncode, f"Непредусмотренный код {done.returncode}.")} {said}')
        return done.stdout, said, code

    def run(self, target, args):
        self.release.check()
        need(not os.path.lexists(target), 'Файл с таким именем уже есть, запуска не было')
        before = self.release.stamp(args[3])
        kits = dict(x.split('=', 1) for x in args[4:])
        before_kits = self.release.kit_stamp(kits)
        out, said, code = self.child(REPORT, args)
        lines = out.splitlines()
        receipt = re.fullmatch(rb'SHA-256: ([0-9a-f]{64})', lines[1]) if len(lines) == 2 else None
        need(receipt and lines[0] == f'Отчёт создан: {target}'.encode(code, 'backslashreplace'),
             'Код 0, но ответ программы не по форме')
        try:
            regular = stat.S_ISREG(os.lstat(target).st_mode)
            data = target.read_bytes() if regular else None
        except OSError:
            data = None
        digest = None if data is None else sha256(data).hexdigest()
        need(digest == receipt[1].decode(), 'Код 0, но файла нет или его SHA-256 другой')
        self.release.check()
        self.found = self.listing(args, before, data.decode('utf-8', 'replace'), before_kits)
        return f'Отчёт создан.\n{target}\nSHA-256: {digest}' + (f'\nЗамечание программы: {said}' if said else '')

    def listing(self, args, before, page, before_kits):
        """IDs and per-ID reader evidence from the very bytes whose SHA-256 was confirmed."""
        header = r'<tr class="(\w+)"><th scope="row"><code>([^<]*)</code></th><td><b>([^<]*)</b>'
        parts = re.split(r'(?=<tr class="\w+"><th scope="row"><code>)', page)[1:]
        rows, found = {}, {}
        kits = dict(x.split('=', 1) for x in args[4:])
        for part in parts:
            match = re.match(header, part)
            if not match:
                break
            kind, name, label = match.groups()
            fits = tuple(re.findall(r'<p>Подходит <code>([0-9a-f]{40})</code></p>', part))
            if (name in rows or not self.release.catalog.EPISODE.fullmatch(name)
                    or len(set(fits)) != len(fits) or not set(fits) <= kits.keys()
                    or kind not in ('plan', 'result', 'refusal', 'ambiguous', 'unconfirmed')
                    or (len(fits) != 1 if kind in ('plan', 'result', 'refusal') else
                        len(fits) < 2 if kind == 'ambiguous' else bool(fits))):
                break
            rows[name], found[name] = label, (kind, fits)
        if (len(rows) != len(parts) or re.findall(r'Видимых ID: <b>(\d+)</b>', page) != [str(len(rows))]):
            return None, 'Просмотр недоступен: список ID в отчёте не распознан.'
        if not rows:
            return None, 'Просмотр недоступен: в отчёте нет видимых записей.'
        if before is None or self.release.stamp(args[3]) != before:
            return None, 'Просмотр недоступен: профиль изменился во время отчёта или не поддаётся сверке.'
        if before_kits is None or self.release.kit_stamp(kits) != before_kits:
            return None, 'Просмотр недоступен: комплект чтения изменился во время отчёта или не поддаётся сверке.'
        return types.SimpleNamespace(profile=args[3], kits=kits, kit_stamp=before_kits,
                                     stamp=before, rows=rows, evidence=found), 'Выберите ID в списке.'

    def finish(self, status):
        """One attestation covers one run."""
        self.busy = self.closed = False
        self.status = status
        self.forget(*self.found)

    def pick(self, name):
        self.change()
        if name and name == self.picked:
            return
        self.picked, self.view, self.closed = None, NOT_YET if self.listed else NO_REPORT, False
        need(self.listed and name in self.listed.rows, 'Нужен один точный ID из списка последнего отчёта')
        self.picked = name

    def clear_pick(self):
        self.change()
        self.picked, self.view, self.closed = None, NOT_YET if self.listed else NO_REPORT, False

    def ready_view(self):
        return bool(self.listed and self.picked and self.closed and not self.busy)

    def begin_view(self, phase):
        """Ask for a new file and take the only run, or None. The plan and the outcome are two separate calls."""
        need(phase in PHASES, 'Фаза должна быть plan или outcome')
        if not self.ready_view():
            return None
        chosen = self.listed, self.picked
        name = self.ask.new_file(f'Новый файл для экрана {PHASES[phase][0]}')
        if not name:
            return None
        self.view = NOT_YET
        need(self.ready_view() and (self.listed, self.picked) == chosen, 'Выбор изменился, повторите')
        need(os.path.isabs(name), 'Нужен полный путь нового файла')
        target = self.release.view_place(name, self.listed.profile, self.listed.kits.values())[1]
        self.busy, self.view = True, f'Экран {PHASES[phase][0]} проверяется. Не закрывайте окно и не меняйте папки.'
        return target, phase, self.picked, self.listed

    def work_view(self, job):
        """Like work(): only text comes back, no window state is touched."""
        return self.told(self.run_view, *job)

    def run_view(self, target, phase, name, listed):
        def unchanged():
            self.release.check()
            need(self.release.stamp(listed.profile) == listed.stamp,
                 'Профиль изменился после отчёта или недоступен. Создайте отчёт заново')
            need(self.release.kit_stamp(listed.kits) == listed.kit_stamp,
                 'Комплект чтения изменился после отчёта или недоступен. Создайте отчёт заново')
            view, again = self.release.view_place(target, listed.profile, listed.kits.values())
            need(again == target, 'Путь назначения изменился')
            return view

        unchanged()
        # The command writes into a private folder beside the target. The chosen name appears only after every check.
        with tempfile.TemporaryDirectory(prefix='.enot-view-', dir=target.parent) as tmp:
            made = Path(tmp) / 'view.html'
            out, said, code = self.child(VIEW, ['--out', str(made), '--id', name, '--phase', phase, '--closed',
                                                listed.profile, *(f'{k}={v}' for k, v in listed.kits.items())], VIEW_LIMIT)
            need(stat.S_ISREG(os.lstat(made).st_mode), 'Код 0, но файла нет')
            data = made.read_bytes()
        view = self.release.load(VIEW, VIEW_PINNED)
        facts = self.facts(data, phase, name, listed.kits, view)
        self.bound_page(data, phase, name, listed, facts, view)
        told = [f'Экран создан: {made}', f'ID: {name}', f'Фаза: {phase}', f'Версия программы: {facts["kit"]}',
                f'SHA-256 сохранённого экрана: {facts[phase]}', f'SHA-256 файла: {sha256(data).hexdigest()}']
        need(out.splitlines() == [x.encode(code, 'backslashreplace') for x in told],
             'Код 0, но ответ программы не совпал с файлом')
        unchanged()
        self.release.writer.publish(target, data)
        need(stat.S_ISREG(os.lstat(target).st_mode) and target.read_bytes() == data, 'Записан не тот файл')
        lines = [f'Экран {PHASES[phase][0]} создан.', target, f'ID: {name}', f'Версия программы: {facts["kit"]}',
                 *(f'{PHASES[x][2]}: {facts[x]}' for x in PHASES if x in facts), f'SHA-256 файла: {sha256(data).hexdigest()}']
        return '\n'.join(map(str, lines)) + (f'\nЗамечание программы: {said}' if said else '')

    def bound_page(self, data, phase, name, listed, facts, view):
        """A self-consistent envelope is not sufficient: match the report and the exact archived bytes."""
        kind, fits = listed.evidence[name]
        need(kind in ('plan', 'result') and fits == (facts['kit'],)
             and (phase == 'plan' or kind == 'result'), 'Версия или фаза не совпала с подтверждённым отчётом')
        catalog = self.release.catalog
        home = catalog.checked_root(listed.profile)

        def saved(step, leaf):
            p = home / 'sessions' / name / step / 'screen' / leaf
            catalog.checked_root(p.parent)
            st = p.lstat()
            need(not catalog.linked(p) and stat.S_ISREG(st.st_mode) and st.st_size <= catalog.MAX_BYTES,
                 'Сохранённый экран недоступен')
            raw = p.read_bytes()
            need(catalog.identity(p.lstat()) == catalog.identity(st) and len(raw) == st.st_size
                 and sha256(raw).hexdigest() == facts[step], 'Экран не совпал с архивными байтами')
            return raw.decode('utf-8')

        got = {'plan': saved('plan', 'before.html'), 'read': kind}
        if phase == 'outcome':
            got['outcome'] = saved('outcome', 'after.html')
        original = got[phase]
        note = view.notice(name, facts['kit'], phase, got)
        need(original.count(view.ANCHOR) == 1
             and original.replace(view.ANCHOR, '<main>\n' + note + '<header>').encode('utf-8') == data,
             'Страница не совпала с архивом и проверенной пометкой')

    def facts(self, data, phase, name, kits, view):
        """What the page says about itself, compared with its own bytes and with the request."""
        text = data.decode('utf-8')
        need(text.count(view.BEGIN) == text.count(view.END) == 1, 'На странице нет единственной пометки')
        head, rest = text.split(view.BEGIN)
        note, tail = rest.split(view.END)
        one = lambda pattern: (re.findall(pattern, note) + [None] * 2)[:2]
        kit, extra = one(r'Подтвердила версия программы ([0-9a-f]{40})\.')
        need(kit in kits and extra is None, 'На странице не одна из выбранных версий программы')
        need(f'<h2>{PHASES[phase][1]}</h2>' in note and one(r'Эпизод <b>([^<]*)</b>') == [name, None],
             'Страница относится к другому ID или другой фазе')
        found = {x: one(f'{PHASES[x][2]}(?: этого эпизода)?: ([0-9a-f]{{64}})<') for x in PHASES}
        need(all((found[x][0] is not None) == (x in ('plan', phase)) and found[x][1] is None for x in found)
             and found[phase][0] == sha256((head + tail).encode()).hexdigest(), 'Экран не совпал со своим SHA-256')
        return dict(kit=kit, **{x: y[0] for x, y in found.items() if y[0]})

    def finish_view(self, view):
        self.busy = self.closed = False
        self.view = view


class Ask:
    """The real dialogs. The file dialog never offers to replace a file: the command refuses that."""
    def __init__(self, root):
        from tkinter import filedialog, messagebox
        self.root, self.files, self.boxes = root, filedialog, messagebox

    def folder(self, title):
        return self.files.askdirectory(parent=self.root, title=title, mustexist=True)

    def new_file(self, title='Новый файл отчёта'):
        return self.files.asksaveasfilename(parent=self.root, title=title, defaultextension='.html',
                                            filetypes=[('Страница HTML', '*.html')], confirmoverwrite=False)

    def confirm(self, text):
        return self.boxes.askokcancel(TITLE, text, parent=self.root, default='cancel')

    def error(self, text):
        self.boxes.showerror(TITLE, text, parent=self.root)


class Window:
    def __init__(self, root, release, ask=None):
        import queue, tkinter as tk
        from tkinter import ttk
        self.root, self.ask, self.answers = root, ask or Ask(root), queue.Queue()
        self.c = c = Controller(release, self.ask)
        root.title(TITLE)
        root.protocol('WM_DELETE_WINDOW', self.close)
        tabs = ttk.Notebook(root)
        tabs.pack(fill='both', expand=True)
        box, view = ttk.Frame(tabs, padding=16), ttk.Frame(tabs, padding=16)
        tabs.add(box, text='Отчёт')
        tabs.add(view, text='Просмотр эпизода')
        self.texts, self.controls = {}, []

        def label(text='', parent=box, **kw):
            made = ttk.Label(parent, text=text, wraplength=720, justify='left', **kw)
            made.pack(anchor='w', pady=(0, 6))
            return made

        def button(text, action, parent=box):
            made = ttk.Button(parent, text=text, command=lambda: self.do(action))
            made.pack(anchor='w', pady=(6, 2))
            self.controls.append(made)
            return made

        label('Только учебные данные. Отчёт сохраняется новым файлом, папки только читаются.')
        button('1. Выбрать закрытый учебный профиль…', c.choose_profile)
        self.texts['profile'] = label()
        label('2. Комплекты программы чтения. Для каждого точного SHA своя папка:')
        self.kits = {}
        for sha in release.catalog.TRUSTED:
            row = ttk.Frame(box)
            row.pack(anchor='w', fill='x')
            add = ttk.Button(row, text='Папка…', command=lambda s=sha: self.do(c.add_kit, s))
            drop = ttk.Button(row, text='Убрать', command=lambda s=sha: self.do(c.drop_kit, s))
            add.pack(side='left')
            drop.pack(side='left', padx=6)
            text = ttk.Label(row, wraplength=560, justify='left')
            text.pack(side='left', pady=4)
            self.kits[sha] = add, drop, text
        button('3. Выбрать новый файл отчёта…', c.choose_out)
        self.texts['out'] = label()
        self.closed = tk.BooleanVar(root, False)

        def promise(parent):
            made = ttk.Checkbutton(parent, text=CLOSED, variable=self.closed,
                                   command=lambda: self.do(c.attest, self.closed.get()))
            made.pack(anchor='w', pady=(10, 2))
            self.controls.append(made)
            label(LIMIT, parent)
            return made

        def result(parent):
            # Selectable, so that the exact path and SHA-256 can be copied.
            made = tk.Text(parent, height=8, width=92, wrap='char', state='disabled')
            made.pack(fill='both', expand=True)
            return made

        self.check = promise(box)
        self.start = ttk.Button(box, text='Создать отчёт', command=self.launch)
        self.start.pack(anchor='w', pady=8)
        self.status = result(box)

        label('Один ID из последнего отчёта. Папки и версии программы те же, что в отчёте. '
              'Ничего не выбрано заранее, файл сам не открывается.', view)
        self.ids = ttk.Treeview(view, columns=('kind',), height=8)
        self.ids.heading('#0', text='ID попытки')
        self.ids.heading('kind', text='Статус в отчёте')
        self.ids.column('#0', width=330)
        self.ids.column('kind', width=330)
        self.ids.pack(anchor='w', fill='x', pady=(0, 6))
        self.ids.bind('<<TreeviewSelect>>', self.select)
        self.texts['picked'] = label(parent=view)
        self.view_check = promise(view)
        self.views = {}
        for phase, text in (('plan', 'Сохранить план в новый файл…'), ('outcome', 'Сохранить исход в новый файл…')):
            made = self.views[phase] = ttk.Button(view, text=text, command=lambda p=phase: self.launch(p))
            made.pack(anchor='w', pady=(4, 2))
        self.viewed = result(view)
        self.listed = None          # what the list shows now
        self.show()

    def select(self, _=None):
        """The list reports its own redrawing too: only a real difference is a choice."""
        chosen = self.ids.selection()
        if self.c.busy:
            return
        expected = (self.c.picked,) if self.c.picked else ()
        if chosen != expected:
            if not chosen:
                self.do(self.c.clear_pick)
            else:
                self.do(self.c.pick, chosen[0] if len(chosen) == 1 else None)

    def do(self, action, *args):
        try:
            action(*args)
        except Refused as error:
            self.ask.error(str(error))
        self.show()

    def show(self):
        c = self.c
        self.texts['profile']['text'] = c.profile or 'не выбран'
        self.texts['out']['text'] = c.out or 'не выбран'
        self.closed.set(c.closed)
        for made in self.controls:
            made.state(['disabled' if c.busy else '!disabled'])
        for sha, (add, drop, text) in self.kits.items():
            text['text'] = f'{sha}\n{c.kits.get(sha, "не выбран")}'
            add.state(['disabled' if c.busy or sha in c.kits else '!disabled'])
            drop.state(['!disabled' if sha in c.kits and not c.busy else 'disabled'])
        self.start.state(['!disabled' if c.ready() else 'disabled'])
        if self.listed is not c.listed:
            self.listed = c.listed
            self.ids.delete(*self.ids.get_children())
            for name, kind in (c.listed.rows if c.listed else {}).items():
                self.ids.insert('', 'end', iid=name, text=name, values=(kind,))
        self.ids['selectmode'] = 'none' if c.busy else 'browse'
        if self.ids.selection() != ((c.picked,) if c.picked else ()):
            self.ids.selection_set((c.picked,) if c.picked else ())
        self.texts['picked']['text'] = f'Выбран ID: {c.picked or "не выбран"}'
        for made in self.views.values():
            made.state(['!disabled' if c.ready_view() else 'disabled'])
        for box, text in ((self.status, c.status), (self.viewed, c.view)):
            box['state'] = 'normal'
            box.delete('1.0', 'end')
            box.insert('1.0', text)
            box['state'] = 'disabled'

    def launch(self, phase=None):
        import threading
        work, finish = (self.c.work, self.c.finish) if phase is None else (self.c.work_view, self.c.finish_view)
        try:
            job = self.c.begin() if phase is None else self.c.begin_view(phase)
        except Refused as error:
            self.ask.error(str(error))
            self.show()
            return
        if job is None:
            return
        self.show()
        try:
            threading.Thread(target=lambda: self.answers.put((finish, work(job)))).start()
        except (RuntimeError, OSError) as error:
            # Thread.start failed before handing off the job; there will be no
            # answer in the queue. Restore controls; never poll an empty queue forever.
            finish(f'Успех не подтверждён. Рабочий поток не запущен: {type(error).__name__}. '
                   'Файл не проверялся.')
            self.show()
            return
        self.root.after(100, self.poll)

    def poll(self):
        if self.answers.empty():
            self.root.after(100, self.poll)
            return
        finish, said = self.answers.get()
        finish(said)
        self.show()

    def close(self):
        if self.c.busy:
            self.ask.error('Отчёт или экран ещё создаётся. Дождитесь ответа, затем закройте окно.')
        else:
            self.root.destroy()


def say(message):
    """A console that cannot show Cyrillic must not hide the refusal."""
    if sys.stderr is not None:
        sys.stderr.reconfigure(errors='backslashreplace')
        sys.stderr.write(message + '\n')


def main():
    try:
        release = Release(Path(__file__).resolve().parent)
    except Refused as error:
        say(f'Окно не открыто. {error}')
        return 2
    try:
        import tkinter
        root = tkinter.Tk()
    except Exception as error:      # no Tk in this Python, or no display
        say(f'Окно не открыто. Tk недоступен: {error}')
        return 2
    Window(root, release)
    root.mainloop()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

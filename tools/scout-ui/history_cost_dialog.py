"""Manual window: pick closed folders and one new file, then run history_cost_report.py once.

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

import locale, os, re, stat, subprocess, types
from hashlib import sha256
from pathlib import Path

REPORT = 'history_cost_report.py'
PINNED = '79ffec5c365d8bfefd4490619196b55da66675e82ae346544f08cd5dda41b2a9'      # it pins every other program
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
        path = self.home / REPORT
        try:
            raw = None if path.is_symlink() or not path.is_file() else path.read_bytes()
        except OSError:
            raw = None
        need(raw is not None and sha256(raw).hexdigest() == PINNED, f'Файл программы отсутствует или изменён: {REPORT}')
        self.report = types.ModuleType('history_cost_report')
        self.report.__file__ = str(path)
        exec(compile(raw, str(path), 'exec'), self.report.__dict__)
        self.identity = None
        self.identity = self.check()
        need(self.identity[1] == PINNED, f'Файл программы изменён: {REPORT}')
        files = self.guard(self.writer.program, self.home)
        self.catalog = self.writer.module('history_catalog', files['history_catalog.py'])
        self.html_name = self.writer.module('manifest_check', files['manifest_check.py']).html_name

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


class Controller:
    """Every decision of the window, without Tk. `ask` supplies the dialogs; an empty answer is a cancel."""
    def __init__(self, release, ask):
        self.release, self.ask = release, ask
        self.profile = self.out = None
        self.kits = {}              # exact SHA -> confirmed folder
        self.closed = self.busy = False
        self.status = 'Отчёт ещё не создавался.'

    def change(self):
        need(not self.busy, 'Отчёт создаётся, выбор менять нельзя')

    def changed(self):
        # A receipt certifies one completed job, not a newly edited selection.
        self.closed = False
        self.status = 'Отчёт ещё не создавался для текущего выбора.'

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
        return self.out, ['--out', self.out, '--closed', self.profile, *(f'{k}={v}' for k, v in self.kits.items())]

    def work(self, job):
        """Return the status text. Runs outside the window thread and touches no window state."""
        target, args = job
        try:
            return self.run(Path(target), args)
        except Refused as error:
            reason = str(error)
        except Exception as error:
            reason = f'Запуск прерван ошибкой {type(error).__name__}'
        left = '\nПо этому пути есть файл. Он не подтверждён, не считайте его отчётом.' if os.path.lexists(target) else ''
        return f'Успех не подтверждён. {reason}{left}'

    def run(self, target, args):
        self.release.check()
        need(not os.path.lexists(target), 'Файл с таким именем уже есть, запуска не было')
        done = subprocess.run([sys.executable, '-I', '-B', str(self.release.home / REPORT), *args],
                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        # The child writes to a pipe in the locale encoding and escapes what does not fit.
        code = locale.getpreferredencoding(False)
        said = done.stderr.decode(code, 'replace').strip()
        meaning = {2: 'Отказ, код 2.', 3: 'Запись не удалась, код 3.'}
        need(done.returncode == 0, f'{meaning.get(done.returncode, f"Непредусмотренный код {done.returncode}.")} {said}')
        lines = done.stdout.splitlines()
        receipt = re.fullmatch(rb'SHA-256: ([0-9a-f]{64})', lines[1]) if len(lines) == 2 else None
        need(receipt and lines[0] == f'Отчёт создан: {target}'.encode(code, 'backslashreplace'),
             'Код 0, но ответ программы не по форме')
        try:
            regular = stat.S_ISREG(os.lstat(target).st_mode)
            digest = sha256(target.read_bytes()).hexdigest() if regular else None
        except OSError:
            digest = None
        need(digest == receipt[1].decode(), 'Код 0, но файла нет или его SHA-256 другой')
        self.release.check()
        return f'Отчёт создан.\n{target}\nSHA-256: {digest}' + (f'\nЗамечание программы: {said}' if said else '')

    def finish(self, status):
        """One attestation covers one run."""
        self.busy = self.closed = False
        self.status = status


class Ask:
    """The real dialogs. The file dialog never offers to replace a file: the command refuses that."""
    def __init__(self, root):
        from tkinter import filedialog, messagebox
        self.root, self.files, self.boxes = root, filedialog, messagebox

    def changed(self):
        # A receipt certifies one completed job, not a newly edited selection.
        self.closed = False
        self.status = 'Отчёт ещё не создавался для текущего выбора.'

    def folder(self, title):
        return self.files.askdirectory(parent=self.root, title=title, mustexist=True)

    def new_file(self):
        return self.files.asksaveasfilename(parent=self.root, title='Новый файл отчёта', defaultextension='.html',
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
        box = ttk.Frame(root, padding=16)
        box.pack(fill='both', expand=True)
        self.texts, self.controls = {}, []

        def label(text='', **kw):
            made = ttk.Label(box, text=text, wraplength=720, justify='left', **kw)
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
        self.check = ttk.Checkbutton(box, text=CLOSED, variable=self.closed,
                                     command=lambda: self.do(c.attest, self.closed.get()))
        self.check.pack(anchor='w', pady=(10, 2))
        self.controls.append(self.check)
        label(LIMIT)
        self.start = ttk.Button(box, text='Создать отчёт', command=self.launch)
        self.start.pack(anchor='w', pady=8)
        # Selectable, so that the exact path and SHA-256 can be copied.
        self.status = tk.Text(box, height=7, width=92, wrap='char', state='disabled')
        self.status.pack(fill='both', expand=True)
        self.show()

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
        self.status['state'] = 'normal'
        self.status.delete('1.0', 'end')
        self.status.insert('1.0', c.status)
        self.status['state'] = 'disabled'

    def launch(self):
        import threading
        job = self.c.begin()
        if job is None:
            return
        self.show()
        try:
            threading.Thread(target=lambda: self.answers.put(self.c.work(job))).start()
        except (RuntimeError, OSError) as error:
            # Thread.start failed before handing off the job; there will be no
            # answer in the queue. Restore controls; never poll an empty queue forever.
            self.c.finish(f'Успех не подтверждён. Рабочий поток не запущен: {type(error).__name__}. '
                          'Файл не проверялся.')
            self.show()
            return
        self.root.after(100, self.poll)

    def poll(self):
        if self.answers.empty():
            self.root.after(100, self.poll)
            return
        self.c.finish(self.answers.get())
        self.show()

    def close(self):
        if self.c.busy:
            self.ask.error('Отчёт ещё создаётся. Дождитесь ответа, затем закройте окно.')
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

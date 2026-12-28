# HQ-UI01-SCOUT-COST-REPORT-DIALOG · ответ Светочки

Состояние: **answered**. 28.12.2026.

- Запрос: [ASK №960](https://github.com/myenotshop/Crypto/pull/960), автор myenotshop, head `f391ad7ed3686714de203197e69e7062f39d5709`.
- Рабочая база: `b6608e873b05b3a4b5321300de612a49e0e5c047`, дерево `4be55a9fd6193cdda466117d2f056a02a8f5320d` (сверено).
- Дерево после diff: `d9a071bf8e3b6160c9517734966d0b4f1d95d463`.

Для Стаса — отчёт о расходах теперь можно сохранить через небольшое окно, без набора длинных путей и SHA. Проверили на примере — из настоящего распакованного ZIP выбрали две версии программы чтения, получили новый файл, его SHA-256 совпал с показанным. Это учебные данные в Linux. В настоящей Windows окно не открывали, рынка здесь нет.

## Что появилось

В комплекте два новых файла: `history_cost_dialog.py` и `Отчёт расходов.cmd`. Окно открывается только вручную, «Разведчик» его не импортирует.

1. **Профиль.** Папка показывается целиком и требует подтверждения.
2. **Комплекты.** Список точных SHA берётся из закреплённого каталога. Для каждого SHA папка выбирается отдельно, её 35 файлов сверяются по байтам, имя папки не учитывается. Повтор SHA — отказ.
3. **Новый HTML.** Существующее имя и место внутри источников отклоняются сразу, затем ещё раз самой командой.
4. **Галочка о закрытии** снята по умолчанию, снимается при каждом изменении выбора и после каждого запуска. Рядом написано, что это обещание и чужой процесс окно не увидит.
5. **Запуск** — один процесс `sys.executable -I -B history_cost_report.py --out … --closed …`, список аргументов без shell. Пока он идёт, кнопки недоступны и окно не закрывается. Браузер не открывается.

**Неоднозначность не скрыта.** У `4aee7535…` и `8e65772b…` одинаковые файлы программы чтения, по папке их не различить. Окно говорит об этом и оставляет выбор человеку. Если взять оба, предупреждает, что записи останутся неоднозначными и без денег.

**Успех** показывается, только если одновременно: до запуска файла не было, код 0, в ответе ровно две строки, путь совпал, SHA-256 готового обычного файла равен напечатанному, комплект после запуска тот же. Иначе «Успех не подтверждён» и причина. Если файл при этом остался, окно прямо говорит не считать его отчётом.

**Доверие.** SHA-256 `history_cost_report.py` закреплён в самом окне, дальше работает прежняя цепочка закреплений. Согласованная подмена программы и манифеста отклоняется до её выполнения.

Правки прежних файлов: `manifest_check.py` знает два новых имени, поэтому обновлены по одному закреплённому SHA в `history_page.py` и `history_cost_report.py`. В `package.py` добавлены два файла и печать SHA окна, в `verify.py` — проверка логики окна. Прежняя команда без окна сохранена. Не менялись 35 модулей чтения, writer, расчёт денег, каталог, риск и торговля.

## Проверки

Python 3.13.18, Linux 6.18. Reader `1c77623a80fd95cccd00ab8ef4e0e7ec901e5157` и `8e65772b36f8008a801cc556d2917a1040e536ba`.

- **Новый набор `test_history_cost_dialog.py`, 16 тестов.** Python 3.13 без Tk: 14 OK, 2 пропущены, 11 с. Python 3.12.3 с Tk 8.6 под Xvfb: 16 OK, 16 с.
- **Решения, 10 тестов с подставными диалогами:** отмена, отказ, неизвестный, неверный и повторный SHA, двойники, каждое изменение выбора, двойной запуск, места файла. Подставные ответы процесса: коды 1, 2, 3, −9, ложный код 0, чужой путь, неверный SHA-256, исключения, ссылка вместо файла, подмена комплекта до и во время запуска.
- **Настоящая команда из распакованного ZIP, 4 теста.** Пути с пробелом и кириллицей. Два SHA: счётчики 0/2/0/0/0, у первой записи 60 → 68, комиссии 1+1, итог 6. Три SHA: 0/1/0/1/0. Байты, права и время профиля, комплекта и обоих reader не изменились. Изменённый reader, место внутри профиля и запись в профиль во время работы дали код 2, `/proc` — код 3.
- **Настоящее окно Tk в Linux, 2 теста:** нажатия кнопок, повторный щелчок, запрет закрытия, показ пути и SHA-256. Системные диалоги выбора подменены.
- **Чувствительность:** 10 намеренных ошибок, по одной на отдельной копии, все пойманы.
- **Прежние наборы, все OK:** catalog 5, report 14, compare 21, page 9, save 11, money 17, cost_report 15, cost_save 14, package 7, catalog_launch 11, accounting 12, snapshot_catalog 11. В `test_package.py` число записей 49 стало 51.
- **Сборка:** `build.py` и `package.py`, семь штатных шагов OK, в ZIP 52 файла вместе с манифестом. Этот ZIP распакован заново, отчёт через логику окна получен в кодировках UTF-8 и CP1251.

## SHA-256

| Файл | SHA-256 |
|---|---|
| `history_cost_dialog.py`, корень доверия окна | `e0bb0a488418bbd606be21a6e5104ad7f5370347efdf72e3945717ddb2d7431f` |
| `history_cost_report.py` | `79ffec5c365d8bfefd4490619196b55da66675e82ae346544f08cd5dda41b2a9` |
| `history_page.py` | `5357fb37e375eae674b0fa0df1dc9c103f5d821d2746cc270e8af0dd70db78ad` |
| `manifest_check.py` | `13f5782a11b823c83363f3ffbeb32d51305118584d69042cc82089da11f7f5d5` |
| ZIP из проверки | `3df04f65efa1e78cb65101e346891f777d7bbdc7f06850c5b9017c6343b42b65` |
| `manifest.json` в нём | `cc53d093b52baef2101a81277cc15221b17917fb06e89a5936e1fcccc7cf74d4` |

ZIP не приложен. При новой сборке его SHA будет другим, SHA программ не меняются.

## Ограничения

- Не проверены Windows, NTFS, `py`, запуск `Отчёт расходов.cmd`, системные диалоги выбора папки и файла, масштаб экрана. Наличие окна не означает готовый продукт.
- Подмену самого `history_cost_dialog.py` окно не обнаружит. Его SHA сверяют с числом не из архива.
- Команда запускается по пути. Подмена файла с возвратом между двумя сверками не видна.
- Окно не может доказать, что профиль учебный или закрыт. Это подтверждает человек.
- Отмены уже идущего запуска нет, собственного предела времени у окна нет.
- Кодировка CP1252 с кириллическими путями не проверена: в Linux такие имена файлов в ней невозможны.
- Расход квоты из этого запуска не виден. Новых ASK, доплат, сделок и слияний не было.

## Воспроизведение

Ниже полный diff от точной базы. SHA-256 `r.patch`: `1369220d0f2369866dc90c86e66c73dca4ba6490e97cdcfeb82d4e7fc34edad2`.

~~~sh
git fetch origin enot-ui01-cost-save-ack955
git worktree add --detach ../dialog b6608e873b05b3a4b5321300de612a49e0e5c047
sed -n '/^~~~~~~diff$/,/^~~~~~~$/p' "обсуждения/обмен/HQ-UI01-SCOUT-COST-REPORT-DIALOG-ответ.md" | sed '1d;$d' > r.patch
sha256sum r.patch && git -C ../dialog apply "$PWD/r.patch"
# OLD_KIT и NEW_KIT: git archive SHA tools/enot-eval tools/brain02, распакованный в отдельную папку
cd ../dialog/tools/scout-ui && python3 -B test_history_cost_dialog.py OLD_KIT NEW_KIT
xvfb-run -a python3.12 -B test_history_cost_dialog.py OLD_KIT NEW_KIT    # с окном, нужен python3-tk
python3 -B build.py "ПРИМЕР.html" && python3 -B package.py "КОМПЛЕКТ.zip" "ПРИМЕР.html" ack960
~~~

~~~~~~diff
diff --git a/tools/scout-ui/HISTORY-CATALOG.md b/tools/scout-ui/HISTORY-CATALOG.md
index a96e2fb..1a150a4 100644
--- a/tools/scout-ui/HISTORY-CATALOG.md
+++ b/tools/scout-ui/HISTORY-CATALOG.md
@@ -124,3 +124,13 @@ python3 -B tools/scout-ui/test_history_cost_report.py OLD_KIT NEW_KIT
 Перед отображением детализация повторно выводится из тех же байтов ответа каталога в памяти. Совпадение ID, SHA, категории и внутренней арифметики само по себе недостаточно: согласованная подмена цен, итога или состояния (включая сокрытие известного результата) отменяет всю страницу. Дополнительного чтения профиля или запуска reader нет.
 
 Сохранение отчёта с расходами привязано к одной версии распакованного пакета: начальная и заключительная проверки должны увидеть те же байты манифеста и тот же SHA корня отчёта. Две разные, но каждая по отдельности корректные версии (даже согласованная правка файла и его записи в манифесте) не дают отчёт. Это проверка наблюдаемых состояний, не атомарная блокировка: подмена с возвратом между проверками и подмена самого корня до запуска по-прежнему не обнаруживаются.
+
+## Окно для отчёта с расходами
+
+`history_cost_dialog.py` («Отчёт расходов.cmd» в ZIP) собирает аргументы и один раз запускает `history_cost_report.py --out … --closed …` списком, без shell. Окно «Разведчика» его не импортирует. `Controller` содержит все решения и не требует Tk, `Window` только показывает его состояние. Корень доверия — сам `history_cost_dialog.py`: в нём закреплён SHA-256 `history_cost_report.py`, остальное сверяет прежняя цепочка. После правки `manifest_check.py` обновить закрепления по порядку: `history_page.py`, `history_cost_report.py`, `history_cost_dialog.py`.
+
+```sh
+python3 -B tools/scout-ui/test_history_cost_dialog.py OLD_KIT NEW_KIT
+```
+
+Проверки окна пропускаются, если нет Tk или экрана. В Linux: `xvfb-run -a python3.12 -B …` с пакетом `python3-tk`.
diff --git a/tools/scout-ui/history_cost_dialog.py b/tools/scout-ui/history_cost_dialog.py
new file mode 100644
index 0000000..7e06c8e
--- /dev/null
+++ b/tools/scout-ui/history_cost_dialog.py
@@ -0,0 +1,336 @@
+"""Manual window: pick closed folders and one new file, then run history_cost_report.py once.
+
+py -3 -I -B history_cost_dialog.py          (or Отчёт расходов.cmd)
+
+The window computes nothing and never opens the report. It checks this package against the SHA-256
+pinned here, starts the checked command as a plain argument list, and shows success only when exit
+code, printed path, printed SHA-256 and the new file all agree.
+Integrity only: this file is the trust root, a replaced copy of it is not detected.
+"""
+import sys
+
+if __name__ == '__main__' and not sys.flags.isolated:
+    # Without -I a stray json.py beside this file would run before any check.
+    sys.stderr and sys.stderr.write('Окно не открыто. Нужен запуск с ключами -I -B\n')
+    raise SystemExit(2)
+
+import locale, os, re, stat, subprocess, types
+from hashlib import sha256
+from pathlib import Path
+
+REPORT = 'history_cost_report.py'
+PINNED = '79ffec5c365d8bfefd4490619196b55da66675e82ae346544f08cd5dda41b2a9'      # it pins every other program
+TITLE = 'Отчёт расходов · Енот «Разведчик»'
+CLOSED = 'Я закрыл все программы, которые пишут в этот профиль'
+LIMIT = ('Галочка — только ваше обещание. Окно не может проверить, что другой процесс не пишет в папку. '
+         'После любого изменения выбора её нужно поставить снова.')
+
+
+class Refused(Exception):
+    pass
+
+
+def need(ok, reason):
+    if not ok:
+        raise Refused(reason)
+
+
+class Release:
+    """The unpacked package seen when the window opened. Only bytes pinned above are executed."""
+    def __init__(self, home):
+        self.home = Path(home).resolve()
+        path = self.home / REPORT
+        try:
+            raw = None if path.is_symlink() or not path.is_file() else path.read_bytes()
+        except OSError:
+            raw = None
+        need(raw is not None and sha256(raw).hexdigest() == PINNED, f'Файл программы отсутствует или изменён: {REPORT}')
+        self.report = types.ModuleType('history_cost_report')
+        self.report.__file__ = str(path)
+        exec(compile(raw, str(path), 'exec'), self.report.__dict__)
+        self.identity = None
+        self.identity = self.check()
+        need(self.identity[1] == PINNED, f'Файл программы изменён: {REPORT}')
+        files = self.guard(self.writer.program, self.home)
+        self.catalog = self.writer.module('history_catalog', files['history_catalog.py'])
+        self.html_name = self.writer.module('manifest_check', files['manifest_check.py']).html_name
+
+    def guard(self, call, *args):
+        try:
+            return call(*args)
+        except self.report.Refused as error:
+            raise Refused(str(error)) from None
+        except OSError as error:
+            raise Refused(f'Комплект недоступен: {type(error).__name__}') from None
+
+    def check(self):
+        """Whole manifest and pins; later calls must see the very same release."""
+        self.writer = self.guard(self.report.pinned, 'history_page.py')
+        self.writer.Refused = self.report.Refused
+        return self.guard(self.report.package, self.writer, self.identity)
+
+    def twins(self, sha):
+        """Other known SHA with the same reader bytes: a folder cannot tell them apart."""
+        known = self.catalog.TRUSTED
+        return [x for x in known if x != sha and known[x] == known[sha]]
+
+
+class Controller:
+    """Every decision of the window, without Tk. `ask` supplies the dialogs; an empty answer is a cancel."""
+    def __init__(self, release, ask):
+        self.release, self.ask = release, ask
+        self.profile = self.out = None
+        self.kits = {}              # exact SHA -> confirmed folder
+        self.closed = self.busy = False
+        self.status = 'Отчёт ещё не создавался.'
+
+    def change(self):
+        need(not self.busy, 'Отчёт создаётся, выбор менять нельзя')
+
+    def folder(self, title):
+        self.change()
+        name = self.ask.folder(title)
+        if not name:
+            return None
+        need(os.path.isabs(name) and os.path.isdir(name), 'Нужна существующая папка с полным путём')
+        return str(Path(name))
+
+    def choose_profile(self):
+        path = self.folder('Закрытый учебный профиль')
+        if path and self.ask.confirm(f'Профиль для чтения:\n{path}\n\nЭто учебная папка, не рабочая?'):
+            self.profile, self.closed = path, False
+
+    def add_kit(self, sha):
+        self.change()
+        need(sha in self.release.catalog.TRUSTED, 'Неизвестный SHA комплекта')
+        need(sha not in self.kits, f'Для этого SHA папка уже выбрана, сначала уберите её:\n{sha}\n{self.kits.get(sha)}')
+        path = self.folder(f'Комплект {sha}')
+        if not path:
+            return
+        need(self.release.catalog.load_kit(f'{sha}={path}')[1] is not None,
+             f'Файлы в папке не соответствуют выбранному SHA:\n{sha}\n{path}')
+        text = f'SHA комплекта:\n{sha}\n\nПапка:\n{path}'
+        for twin in self.release.twins(sha):
+            text += f'\n\nНеоднозначность: те же файлы у SHA\n{twin}\nПо папке их не различить. SHA выбираете вы.'
+            if twin in self.kits:
+                text += '\nОн тоже выбран. Записи, которые подходят обоим, останутся в отчёте неоднозначными, без денег.'
+        if self.ask.confirm(text + '\n\nИспользовать?'):
+            self.kits[sha], self.closed = path, False
+
+    def drop_kit(self, sha):
+        self.change()
+        if self.kits.pop(sha, None):
+            self.closed = False
+
+    def choose_out(self):
+        self.change()
+        name = self.ask.new_file()
+        if not name:
+            return
+        need(os.path.isabs(name), 'Нужен полный путь нового файла')
+        # The command repeats this check itself; here it only answers early.
+        sources = [self.release.home, *filter(None, [self.profile]), *self.kits.values()]
+        target = self.release.guard(self.release.writer.destination, name, sources, self.release.html_name)
+        self.out, self.closed = str(target), False
+
+    def attest(self, value):
+        self.change()
+        self.closed = bool(value)
+
+    def ready(self):
+        return bool(self.profile and self.kits and self.out and self.closed and not self.busy)
+
+    def begin(self):
+        """Take the only run, or None. Called in the window thread, so a second click finds `busy`."""
+        if not self.ready():
+            return None
+        self.busy, self.status = True, 'Отчёт создаётся. Не закрывайте окно и не меняйте папки.'
+        return self.out, ['--out', self.out, '--closed', self.profile, *(f'{k}={v}' for k, v in self.kits.items())]
+
+    def work(self, job):
+        """Return the status text. Runs outside the window thread and touches no window state."""
+        target, args = job
+        try:
+            return self.run(Path(target), args)
+        except Refused as error:
+            reason = str(error)
+        except Exception as error:
+            reason = f'Запуск прерван ошибкой {type(error).__name__}'
+        left = '\nПо этому пути есть файл. Он не подтверждён, не считайте его отчётом.' if os.path.lexists(target) else ''
+        return f'Успех не подтверждён. {reason}{left}'
+
+    def run(self, target, args):
+        self.release.check()
+        need(not os.path.lexists(target), 'Файл с таким именем уже есть, запуска не было')
+        done = subprocess.run([sys.executable, '-I', '-B', str(self.release.home / REPORT), *args],
+                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
+        # The child writes to a pipe in the locale encoding and escapes what does not fit.
+        code = locale.getpreferredencoding(False)
+        said = done.stderr.decode(code, 'replace').strip()
+        meaning = {2: 'Отказ, код 2.', 3: 'Запись не удалась, код 3.'}
+        need(done.returncode == 0, f'{meaning.get(done.returncode, f"Непредусмотренный код {done.returncode}.")} {said}')
+        lines = done.stdout.splitlines()
+        receipt = re.fullmatch(rb'SHA-256: ([0-9a-f]{64})', lines[1]) if len(lines) == 2 else None
+        need(receipt and lines[0] == f'Отчёт создан: {target}'.encode(code, 'backslashreplace'),
+             'Код 0, но ответ программы не по форме')
+        try:
+            regular = stat.S_ISREG(os.lstat(target).st_mode)
+            digest = sha256(target.read_bytes()).hexdigest() if regular else None
+        except OSError:
+            digest = None
+        need(digest == receipt[1].decode(), 'Код 0, но файла нет или его SHA-256 другой')
+        self.release.check()
+        return f'Отчёт создан.\n{target}\nSHA-256: {digest}' + (f'\nЗамечание программы: {said}' if said else '')
+
+    def finish(self, status):
+        """One attestation covers one run."""
+        self.busy = self.closed = False
+        self.status = status
+
+
+class Ask:
+    """The real dialogs. The file dialog never offers to replace a file: the command refuses that."""
+    def __init__(self, root):
+        from tkinter import filedialog, messagebox
+        self.root, self.files, self.boxes = root, filedialog, messagebox
+
+    def folder(self, title):
+        return self.files.askdirectory(parent=self.root, title=title, mustexist=True)
+
+    def new_file(self):
+        return self.files.asksaveasfilename(parent=self.root, title='Новый файл отчёта', defaultextension='.html',
+                                            filetypes=[('Страница HTML', '*.html')], confirmoverwrite=False)
+
+    def confirm(self, text):
+        return self.boxes.askokcancel(TITLE, text, parent=self.root, default='cancel')
+
+    def error(self, text):
+        self.boxes.showerror(TITLE, text, parent=self.root)
+
+
+class Window:
+    def __init__(self, root, release, ask=None):
+        import queue, tkinter as tk
+        from tkinter import ttk
+        self.root, self.ask, self.answers = root, ask or Ask(root), queue.Queue()
+        self.c = c = Controller(release, self.ask)
+        root.title(TITLE)
+        root.protocol('WM_DELETE_WINDOW', self.close)
+        box = ttk.Frame(root, padding=16)
+        box.pack(fill='both', expand=True)
+        self.texts, self.controls = {}, []
+
+        def label(text='', **kw):
+            made = ttk.Label(box, text=text, wraplength=720, justify='left', **kw)
+            made.pack(anchor='w', pady=(0, 6))
+            return made
+
+        def button(text, action, parent=box):
+            made = ttk.Button(parent, text=text, command=lambda: self.do(action))
+            made.pack(anchor='w', pady=(6, 2))
+            self.controls.append(made)
+            return made
+
+        label('Только учебные данные. Отчёт сохраняется новым файлом, папки только читаются.')
+        button('1. Выбрать закрытый учебный профиль…', c.choose_profile)
+        self.texts['profile'] = label()
+        label('2. Комплекты программы чтения. Для каждого точного SHA своя папка:')
+        self.kits = {}
+        for sha in release.catalog.TRUSTED:
+            row = ttk.Frame(box)
+            row.pack(anchor='w', fill='x')
+            add = ttk.Button(row, text='Папка…', command=lambda s=sha: self.do(c.add_kit, s))
+            drop = ttk.Button(row, text='Убрать', command=lambda s=sha: self.do(c.drop_kit, s))
+            add.pack(side='left')
+            drop.pack(side='left', padx=6)
+            text = ttk.Label(row, wraplength=560, justify='left')
+            text.pack(side='left', pady=4)
+            self.kits[sha] = add, drop, text
+        button('3. Выбрать новый файл отчёта…', c.choose_out)
+        self.texts['out'] = label()
+        self.closed = tk.BooleanVar(root, False)
+        self.check = ttk.Checkbutton(box, text=CLOSED, variable=self.closed,
+                                     command=lambda: self.do(c.attest, self.closed.get()))
+        self.check.pack(anchor='w', pady=(10, 2))
+        self.controls.append(self.check)
+        label(LIMIT)
+        self.start = ttk.Button(box, text='Создать отчёт', command=self.launch)
+        self.start.pack(anchor='w', pady=8)
+        # Selectable, so that the exact path and SHA-256 can be copied.
+        self.status = tk.Text(box, height=7, width=92, wrap='char', state='disabled')
+        self.status.pack(fill='both', expand=True)
+        self.show()
+
+    def do(self, action, *args):
+        try:
+            action(*args)
+        except Refused as error:
+            self.ask.error(str(error))
+        self.show()
+
+    def show(self):
+        c = self.c
+        self.texts['profile']['text'] = c.profile or 'не выбран'
+        self.texts['out']['text'] = c.out or 'не выбран'
+        self.closed.set(c.closed)
+        for made in self.controls:
+            made.state(['disabled' if c.busy else '!disabled'])
+        for sha, (add, drop, text) in self.kits.items():
+            text['text'] = f'{sha}\n{c.kits.get(sha, "не выбран")}'
+            add.state(['disabled' if c.busy or sha in c.kits else '!disabled'])
+            drop.state(['!disabled' if sha in c.kits and not c.busy else 'disabled'])
+        self.start.state(['!disabled' if c.ready() else 'disabled'])
+        self.status['state'] = 'normal'
+        self.status.delete('1.0', 'end')
+        self.status.insert('1.0', c.status)
+        self.status['state'] = 'disabled'
+
+    def launch(self):
+        import threading
+        job = self.c.begin()
+        if job is None:
+            return
+        self.show()
+        threading.Thread(target=lambda: self.answers.put(self.c.work(job))).start()
+        self.root.after(100, self.poll)
+
+    def poll(self):
+        if self.answers.empty():
+            self.root.after(100, self.poll)
+            return
+        self.c.finish(self.answers.get())
+        self.show()
+
+    def close(self):
+        if self.c.busy:
+            self.ask.error('Отчёт ещё создаётся. Дождитесь ответа, затем закройте окно.')
+        else:
+            self.root.destroy()
+
+
+def say(message):
+    """A console that cannot show Cyrillic must not hide the refusal."""
+    if sys.stderr is not None:
+        sys.stderr.reconfigure(errors='backslashreplace')
+        sys.stderr.write(message + '\n')
+
+
+def main():
+    try:
+        release = Release(Path(__file__).resolve().parent)
+    except Refused as error:
+        say(f'Окно не открыто. {error}')
+        return 2
+    try:
+        import tkinter
+        root = tkinter.Tk()
+    except Exception as error:      # no Tk in this Python, or no display
+        say(f'Окно не открыто. Tk недоступен: {error}')
+        return 2
+    Window(root, release)
+    root.mainloop()
+    return 0
+
+
+if __name__ == '__main__':
+    raise SystemExit(main())
diff --git a/tools/scout-ui/history_cost_report.py b/tools/scout-ui/history_cost_report.py
index 97f608a..22a1bb0 100644
--- a/tools/scout-ui/history_cost_report.py
+++ b/tools/scout-ui/history_cost_report.py
@@ -24,7 +24,7 @@ from pathlib import Path
 PINNED = {
     'history_money.py': '531a4b5928f0a0cbe3df36b2ab062f8feb5b41a5166284ece4611b5e57ee31d4',   # pins the catalog
     'history_report.py': 'b74cc0240ea75aa2cd45977b13b138610a0d265b58ad896824bcb276a128815c',
-    'history_page.py': 'bb58423f29c2be7fd90f53821b3dc4abf53fcc81f64747863125ccdc50cac085'}
+    'history_page.py': '5357fb37e375eae674b0fa0df1dc9c103f5d821d2746cc270e8af0dd70db78ad'}
 SAVE_USAGE = 'Формат команды: history_cost_report.py --out НОВЫЙ.html --closed PROFILE SHA=KIT [SHA=KIT ...]'
 USAGE = 'Формат команды: history_cost_report.py --closed PROFILE SHA=KIT [SHA=KIT ...]'
 CONTRACT = 'enot-scout-cost-detail/1'
diff --git a/tools/scout-ui/history_page.py b/tools/scout-ui/history_page.py
index c26e2ba..5066761 100644
--- a/tools/scout-ui/history_page.py
+++ b/tools/scout-ui/history_page.py
@@ -38,7 +38,7 @@ from pathlib import Path
 # Everything executed here, besides the 35 kit modules that the catalog pins itself.
 PINNED = {
     'catalog_launch.py': '8f08b4ac2e77afa27218f6ab20a7b3a5bd3e6f908dc59b627988666396b4c3c8',
-    'manifest_check.py': 'fab7a79ec26d188cda0b56170e8b7d0a86ee90e9613c83b3b6cf1992c2b2ae6f',
+    'manifest_check.py': '13f5782a11b823c83363f3ffbeb32d51305118584d69042cc82089da11f7f5d5',
     'history_catalog.py': '0a6207d19f1cf72ab62b40d08952ec59dda0037bf38dbd1eeebe6faa1336c30e'}
 REPORT = 'b74cc0240ea75aa2cd45977b13b138610a0d265b58ad896824bcb276a128815c'
 USAGE = 'Формат команды: history_page.py --package PACKAGE --closed PROFILE SHA=KIT [SHA=KIT ...]'
diff --git a/tools/scout-ui/manifest_check.py b/tools/scout-ui/manifest_check.py
index df8f631..f9d95a4 100644
--- a/tools/scout-ui/manifest_check.py
+++ b/tools/scout-ui/manifest_check.py
@@ -14,7 +14,8 @@ test_intent test_listing_radar test_m1_turnover test_trial test_verified_radar t
 ROOT_FILES = {'Разведчик.pyw', 'Как открыть.txt', 'Запуск.cmd', 'start.py', 'manifest_check.py',
               'history_catalog.py', 'catalog_launch.py', 'Каталог истории.txt',
               'history_page.py', 'history_report.py', 'Отчёт истории.txt',
-              'history_cost_report.py', 'history_money.py'}
+              'history_cost_report.py', 'history_money.py',
+              'history_cost_dialog.py', 'Отчёт расходов.cmd'}
 
 
 def module_paths():
diff --git a/tools/scout-ui/package.py b/tools/scout-ui/package.py
index c2b5c93..438ccbd 100644
--- a/tools/scout-ui/package.py
+++ b/tools/scout-ui/package.py
@@ -34,6 +34,9 @@ def pack(path, html, rev):
     # The same with proven costs, also manual. history_cost_report.py is its own trust root.
     files['history_cost_report.py'] = (here / 'history_cost_report.py').read_bytes()
     files['history_money.py'] = (here / 'history_money.py').read_bytes()
+    # A window over that one command, also manual. history_cost_dialog.py is its own trust root.
+    files['history_cost_dialog.py'] = (here / 'history_cost_dialog.py').read_bytes()
+    files['Отчёт расходов.cmd'] = files['Запуск.cmd'].replace(b'start.py', b'history_cost_dialog.py')
     files['Отчёт истории.txt'] = (here / 'Отчёт истории.txt').read_text(encoding='utf8').replace(
         '\r\n', '\n').replace('\n', '\r\n').encode('utf-8-sig')
     files[html.name] = html.read_bytes()
@@ -63,7 +66,7 @@ def pack(path, html, rev):
         size = candidate.stat().st_size
         os.replace(candidate, path)
     print('OK', len(files), size)
-    for name in ('history_page.py', 'history_cost_report.py'):
+    for name in ('history_page.py', 'history_cost_report.py', 'history_cost_dialog.py'):
         print(name, sha256(files[name]).hexdigest())
 
 
diff --git a/tools/scout-ui/test_history_cost_dialog.py b/tools/scout-ui/test_history_cost_dialog.py
new file mode 100644
index 0000000..6cd3d1f
--- /dev/null
+++ b/tools/scout-ui/test_history_cost_dialog.py
@@ -0,0 +1,463 @@
+"""The cost report window: decisions with mocked dialogs, then the real command from a really unpacked ZIP.
+
+python3 -B test_history_cost_dialog.py OLD_KIT NEW_KIT
+Synthetic profiles only, no network. The Window tests need Tk and a display, otherwise they are skipped.
+"""
+import hashlib, importlib.util, json, os, shutil, subprocess, sys, tempfile, threading, time, unittest, zipfile
+from pathlib import Path
+from unittest.mock import patch
+ARGV = sys.argv[:]
+import test_history_cost_report as k    # reads the two kit paths from argv
+import package
+
+t = k.t
+OLD, NEW, SAME = t.OLD, t.NEW, t.SAME
+CALLS = subprocess.run
+
+
+def state(root):
+    """Names, bytes, modes and times of a whole tree."""
+    return {str(x.relative_to(root)): (x.lstat().st_mode, x.lstat().st_mtime_ns, x.read_bytes() if x.is_file() else None)
+            for x in (root, *root.rglob('*'))}
+
+
+class Ask:
+    """Scripted dialogs. An unexpected dialog fails the test."""
+    def __init__(self, *answers):
+        self.answers, self.seen = list(answers), []
+
+    def next(self, text):
+        self.seen.append(text)
+        return self.answers.pop(0)
+
+    folder = confirm = error = next
+
+    def new_file(self):
+        return self.next('new file')
+
+
+def tk_works():
+    try:
+        import tkinter
+        tkinter.Tk().destroy()
+        return True
+    except Exception:
+        return False
+
+
+class Base(unittest.TestCase):
+    @classmethod
+    def setUpClass(cls):
+        tmp = tempfile.TemporaryDirectory()
+        cls.addClassCleanup(tmp.cleanup)
+        root = cls.root = Path(tmp.name).resolve()
+        html = root / 'пример.html'
+        html.write_text('<html>synthetic</html>', encoding='utf-8')
+        with patch.object(package.subprocess, 'run'):
+            package.pack(root / 'release.zip', html, 'test')
+        cls.package = root / 'проверенный комплект'
+        with zipfile.ZipFile(root / 'release.zip') as z:
+            z.extractall(cls.package)
+        # Two attempts written by two different readers, in a path with a space and Cyrillic.
+        cls.home = root / 'учебный профиль'
+        cls.ids = [t.make(sha, root / sha, 'normal/demo') for sha in (OLD, NEW)]
+        for sha in (OLD, NEW):
+            shutil.copytree(root / sha, cls.home, dirs_exist_ok=True)
+        cls.kits = {sha: root / f'комплект чтения {sha[:4]}' for sha in (OLD, NEW)}
+        for sha, path in cls.kits.items():
+            shutil.copytree(t.KITS[sha], path)
+        cls.kits[SAME] = cls.kits[NEW]
+
+    def setUp(self):
+        tmp = tempfile.TemporaryDirectory()
+        self.addCleanup(tmp.cleanup)
+        self.tmp = Path(tmp.name).resolve()
+        self.dir = self.tmp / 'папка отчётов'
+        self.dir.mkdir()
+        self.out = self.dir / 'расходы.html'
+        self.d, self.release = self.load(self.package)
+
+    def load(self, kit):
+        spec = importlib.util.spec_from_file_location('packaged_dialog', kit / 'history_cost_dialog.py')
+        made = importlib.util.module_from_spec(spec)
+        spec.loader.exec_module(made)
+        return made, made.Release(kit)
+
+    def copy(self):
+        kit = Path(tempfile.mkdtemp(dir=self.tmp)) / 'kit'
+        shutil.copytree(self.package, kit)
+        return kit
+
+    def filled(self, *shas, home=None, out=None, closed=True, release=None):
+        c = self.d.Controller(release or self.release, Ask())
+        def give(action, *answers, args=()):
+            c.ask.answers = list(answers)
+            action(*args)
+            self.assertEqual(c.ask.answers, [])
+        give(c.choose_profile, str(home or self.home), True)
+        for sha in shas or (OLD, NEW):
+            give(c.add_kit, str(self.kits[sha]), True, args=(sha,))
+        give(c.choose_out, str(out or self.out))
+        if closed:
+            c.attest(True)
+        return c
+
+    def go(self, c):
+        job = c.begin()
+        self.assertIsNotNone(job)
+        c.finish(c.work(job))
+        return c.status
+
+    def failed(self, status, reason='', files=()):
+        self.assertTrue(status.startswith('Успех не подтверждён.'), status)
+        self.assertIn(reason, status)
+        self.assertNotIn('SHA-256:', status)
+        self.assertEqual(sorted(self.dir.iterdir()), sorted(files))
+
+
+class Decisions(Base):
+    def refuse(self, action, reason, *args):
+        with self.assertRaisesRegex(self.d.Refused, reason):
+            action(*args)
+
+    def test_nothing_starts_by_default_or_after_cancel(self):
+        before = [state(x) for x in (self.home, self.package, self.kits[NEW])]
+        with patch.object(subprocess, 'run', side_effect=AssertionError('started')):
+            c = self.d.Controller(self.release, Ask())
+            self.assertFalse(c.closed)
+            c.attest(True)
+            self.assertIsNone(c.begin())
+            for empty in ('', ()):          # both are what Tk returns for a cancel
+                c.ask.answers = [empty] * 3
+                c.choose_profile(), c.add_kit(NEW), c.choose_out()
+            c.ask.answers = [str(self.home), False, str(self.kits[NEW]), False]
+            c.choose_profile(), c.add_kit(NEW)
+            self.assertEqual((c.profile, c.kits, c.out), (None, {}, None))
+            c = self.filled(closed=False)
+            self.assertFalse(c.closed)
+            self.assertIsNone(c.begin())
+            c.attest(True)
+            c.attest(False)
+            self.assertIsNone(c.begin())
+        self.assertEqual(list(self.dir.iterdir()), [])
+        self.assertEqual([state(x) for x in (self.home, self.package, self.kits[NEW])], before)
+
+    def test_each_part_is_required(self):
+        for part, empty in (('profile', None), ('kits', {}), ('out', None), ('closed', False)):
+            with self.subTest(part):
+                c = self.filled()
+                setattr(c, part, empty)
+                self.assertIsNone(c.begin())
+
+    def test_any_change_removes_the_attestation(self):
+        for label, change, answers in (
+                ('profile', lambda c: c.choose_profile(), [str(self.home), True]),
+                ('add', lambda c: c.add_kit(OLD), [str(self.kits[OLD]), True]),
+                ('drop', lambda c: c.drop_kit(NEW), []),
+                ('out', lambda c: c.choose_out(), [str(self.dir / 'другой.html')])):
+            with self.subTest(label):
+                c = self.filled(NEW)
+                self.assertTrue(c.closed)
+                c.ask.answers = answers
+                change(c)
+                self.assertFalse(c.closed)
+                self.assertIsNone(c.begin())
+
+    def test_kits(self):
+        c = self.d.Controller(self.release, Ask())
+        self.assertEqual(set(self.release.catalog.TRUSTED), {OLD, NEW, SAME})
+        for sha in ('f' * 40, NEW[:12], NEW.upper(), ''):
+            self.refuse(c.add_kit, 'Неизвестный', sha)
+        self.assertEqual(c.ask.seen, [])
+        # A wrong folder is refused by its bytes, whatever its name says.
+        misnamed = self.tmp / NEW
+        shutil.copytree(self.kits[OLD], misnamed)
+        for folder in (misnamed, self.tmp):
+            c.ask.answers = [str(folder)]
+            self.refuse(c.add_kit, 'не соответствуют', NEW)
+        for bad in ('relative', str(self.tmp / 'нет')):
+            c.ask.answers = [bad]
+            self.refuse(c.add_kit, 'полным путём', NEW)
+        self.assertEqual(c.kits, {})
+        # The exact SHA and path are shown before they are used; no ambiguity for the old reader.
+        c.ask = Ask(str(self.kits[OLD]), True)
+        c.add_kit(OLD)
+        self.assertIn(OLD, c.ask.seen[1])
+        self.assertIn(str(self.kits[OLD]), c.ask.seen[1])
+        self.assertNotIn('Неоднозначность', c.ask.seen[1])
+        self.refuse(c.add_kit, 'уже выбрана', OLD)
+        # Two SHA with equal bytes: said for the first one, and again when both are taken.
+        c.ask = Ask(str(self.kits[NEW]), True, str(self.kits[NEW]), True)
+        c.add_kit(NEW), c.add_kit(SAME)
+        self.assertIn(SAME, c.ask.seen[1])
+        self.assertNotIn('останутся в отчёте неоднозначными', c.ask.seen[1])
+        self.assertIn(NEW, c.ask.seen[3])
+        self.assertIn('останутся в отчёте неоднозначными', c.ask.seen[3])
+        self.assertEqual(list(c.kits), [OLD, NEW, SAME])
+
+    def test_output_places(self):
+        c = self.filled(NEW)
+        old = self.dir / 'старый.html'
+        old.write_text('OLD')
+        kept = c.out
+        for name, reason in ((old, 'уже есть'), (self.home / 'x.html', 'внутри'), (self.home / 'sessions/x.html', 'внутри'),
+                             (self.package / 'x.html', 'внутри'), (self.kits[NEW] / 'tools/x.html', 'внутри'),
+                             (self.dir / 'нет/x.html', 'недоступна'), (self.dir / 'x.txt', 'Имя'),
+                             (self.dir / 'NUL.html', 'Имя'), ('x.html', 'полный путь')):
+            with self.subTest(name=name):
+                c.ask.answers = [str(name)]
+                self.refuse(c.choose_out, reason)
+                self.assertEqual(c.out, kept)
+        self.assertEqual(old.read_text(), 'OLD')
+
+    def test_second_click_and_changes_while_busy(self):
+        c = self.filled()
+        job = c.begin()
+        self.assertIsNone(c.begin())
+        for action in (c.choose_profile, c.choose_out, lambda: c.add_kit(SAME), lambda: c.drop_kit(NEW), lambda: c.attest(True)):
+            self.refuse(action, 'создаётся')
+        with patch.object(subprocess, 'run', side_effect=OSError):
+            c.finish(c.work(job))
+        self.assertFalse(c.closed)          # a second run needs a new attestation
+        self.assertIsNone(c.begin())
+        c.attest(True)
+        self.assertIsNotNone(c.begin())
+
+    def answer(self, code=0, out=None, err='', write=b'PAGE'):
+        """A child that lies in one chosen way."""
+        def run(args, **kw):
+            self.started = args, kw
+            if write is not None:
+                self.out.write_bytes(write)
+            good = f'Отчёт создан: {self.out}\nSHA-256: {hashlib.sha256(b"PAGE").hexdigest()}\n'
+            return subprocess.CompletedProcess(args, code, (good if out is None else out).encode(), err.encode())
+        return patch.object(subprocess, 'run', run)
+
+    def test_exact_command(self):
+        c = self.filled()
+        with self.answer():
+            self.assertTrue(self.go(c).startswith('Отчёт создан.'))
+        args, options = self.started
+        self.assertEqual(args, [sys.executable, '-I', '-B', str(self.package / 'history_cost_report.py'),
+                                '--out', str(self.out), '--closed', str(self.home),
+                                f'{OLD}={self.kits[OLD]}', f'{NEW}={self.kits[NEW]}'])
+        self.assertNotIn('shell', options)
+
+    def test_only_an_exact_receipt_is_success(self):
+        page = hashlib.sha256(b'PAGE').hexdigest()
+        first = f'Отчёт создан: {self.out}\n'
+        for label, kw, reason in (
+                ('code 2', dict(code=2, write=None, err='причина'), 'код 2. причина'),
+                ('code 3', dict(code=3, write=None), 'код 3'),
+                ('code 1', dict(code=1, write=None), 'Непредусмотренный код 1'),
+                ('signal', dict(code=-9, write=None), 'Непредусмотренный код -9'),
+                ('code 2 with a file and a good receipt', dict(code=2), 'не подтверждён, не считайте'),
+                ('code 0, no file', dict(write=None), 'файла нет'),
+                ('code 0, other bytes', dict(write=b'OTHER'), 'другой'),
+                ('code 0, silent', dict(out=''), 'не по форме'),
+                ('no digest', dict(out=first), 'не по форме'),
+                ('short digest', dict(out=first + f'SHA-256: {page[:-1]}'), 'не по форме'),
+                ('extra line', dict(out=first + f'SHA-256: {page}\nещё'), 'не по форме'),
+                ('other path', dict(out=f'Отчёт создан: {self.out}x\nSHA-256: {page}'), 'не по форме')):
+            with self.subTest(label), self.answer(**kw):
+                self.failed(self.go(self.filled()), reason, [self.out] if kw.get('write', 1) is not None else [])
+                self.out.unlink(missing_ok=True)
+
+    def test_exception_old_file_and_link(self):
+        for error in (OSError('x'), subprocess.TimeoutExpired('x', 1), ValueError('x')):
+            with self.subTest(error=error), patch.object(subprocess, 'run', side_effect=error):
+                self.failed(self.go(self.filled()), type(error).__name__)
+        c = self.filled()
+        self.out.write_bytes(b'PAGE')       # appears after the choice: never started, never accepted
+        with patch.object(subprocess, 'run', side_effect=AssertionError('started')):
+            self.failed(self.go(c), 'запуска не было', [self.out])
+        self.out.unlink()
+        other = self.tmp / 'other'
+        other.write_bytes(b'PAGE')
+        with self.answer(write=None):
+            c = self.filled()
+            real = subprocess.run
+            def link(args, **kw):
+                self.out.symlink_to(other)
+                return real(args, **kw)
+            with patch.object(subprocess, 'run', link):
+                self.failed(self.go(c), 'файла нет', [self.out])
+
+    def test_changed_package(self):
+        marker = self.tmp / 'executed'
+        def spoil(kit, name, both):
+            raw = f'open({str(marker)!r}, "w").close()\n'.encode() + (kit / name).read_bytes()
+            (kit / name).write_bytes(raw)
+            if both:
+                entries = json.loads((kit / 'manifest.json').read_bytes())
+                entries[name] = hashlib.sha256(raw).hexdigest()
+                (kit / 'manifest.json').write_text(json.dumps(entries, ensure_ascii=False), encoding='utf-8')
+        # A manifest that agrees with the changed code proves nothing: the pins decide.
+        for name in ('history_cost_report.py', 'history_page.py', 'history_catalog.py', 'manifest_check.py', 'history_money.py'):
+            for both in (False, True):
+                with self.subTest(name=name, both=both):
+                    kit = self.copy()
+                    spoil(kit, name, both)
+                    with self.assertRaises(self.d.Refused):
+                        self.d.Release(kit)
+        # The same after the window has opened, before the click and during the run.
+        for name in ('history_cost_report.py', 'start.py'):
+            kit = self.copy()
+            release = self.d.Release(kit)
+            c = self.filled(release=release)
+            spoil(kit, name, True)
+            with self.subTest(name=name, when='before'), patch.object(subprocess, 'run', side_effect=AssertionError('started')):
+                self.failed(self.go(c), 'Комплект')
+            kit = self.copy()
+            c = self.filled(release=self.d.Release(kit))
+            with self.subTest(name=name, when='during'), self.answer():
+                inner = subprocess.run
+                with patch.object(subprocess, 'run', lambda a, **kw: (spoil(kit, name, True), inner(a, **kw))[1]):
+                    self.failed(self.go(c), 'Комплект', [self.out])
+            self.out.unlink()
+        self.assertFalse(marker.exists())
+
+
+class RealCommand(Base):
+    def test_success_from_zip(self):
+        roots = [self.home, self.package, self.kits[OLD], self.kits[NEW]]
+        before = [state(x) for x in roots]
+        # OLD+NEW: two proven results. With SAME the new record fits two SHA and is shown as ambiguous.
+        for shas, counts in (((OLD, NEW), [0, 2, 0, 0, 0]), ((OLD, NEW, SAME), [0, 1, 0, 1, 0])):
+            with self.subTest(shas=len(shas)):
+                status = self.go(self.filled(*shas))
+                data = self.out.read_bytes()
+                self.assertEqual(status, f'Отчёт создан.\n{self.out}\nSHA-256: {hashlib.sha256(data).hexdigest()}')
+                page = k.Page(data.decode('utf-8'))
+                self.assertEqual((page.counts, set(page.rows)), (counts, set(self.ids)))
+                self.assertEqual(page.rows[self.ids[0]][1][1][2:], ['60', '68', '8', '1', '1', '2', '6'])
+                self.assertEqual(list(self.dir.iterdir()), [self.out])
+                self.out.unlink()
+        self.assertEqual([state(x) for x in roots], before)
+
+    def test_real_refusals(self):
+        c = self.filled()                   # code 2: the reader folder changed after it was confirmed
+        kit = self.tmp / 'reader'
+        shutil.copytree(self.kits[NEW], kit)
+        c.kits[NEW] = str(kit)
+        (kit / 'tools/enot-eval/costs.py').write_bytes(b'#')
+        self.failed(self.go(c), 'код 2')
+        c = self.filled()
+        c.out = str(self.home / 'x.html')   # past the early check: the command still refuses
+        self.failed(self.go(c), 'внутри профиля')
+        self.assertFalse((self.home / 'x.html').exists())
+        if os.path.isdir('/proc'):
+            c = self.filled()
+            c.out = '/proc/x.html'
+            self.failed(self.go(c), 'код 3')
+
+    def test_source_changes_during_the_run(self):
+        home = self.tmp / 'профиль'
+        shutil.copytree(self.home, home)
+        c = self.filled(home=home)
+        stop = threading.Event()
+        def writer():
+            n = 0
+            while not stop.is_set():
+                n += 1
+                (home / 'sessions' / self.ids[0] / 'late').write_text(str(n))
+                time.sleep(.002)
+        thread = threading.Thread(target=writer)
+        thread.start()
+        try:
+            self.failed(self.go(c), 'код 2')
+        finally:
+            stop.set()
+            thread.join()
+
+    def test_entry(self):
+        script = 'history_cost_dialog.py'
+        kit, marker = self.copy(), self.tmp / 'executed'
+        (kit / 'locale.py').write_text(f'open({str(marker)!r}, "w").close()\n')
+        env = {x: v for x, v in os.environ.items() if x != 'DISPLAY'}
+        run = CALLS([sys.executable, '-B', str(kit / script)], capture_output=True, env=env)
+        self.assertEqual((run.returncode, marker.exists()), (2, False))
+        self.assertIn('-I -B', run.stderr.decode())
+        run = CALLS([sys.executable, '-I', '-B', str(self.package / script)], capture_output=True, env=env)
+        self.assertEqual(run.returncode, 2)
+        self.assertIn('Tk недоступен', run.stderr.decode())
+        (kit / 'start.py').write_bytes(b'#')
+        run = CALLS([sys.executable, '-I', '-B', str(kit / script)], capture_output=True, env=env)
+        self.assertEqual(run.returncode, 2)
+        self.assertIn('Комплект не прошёл сверку', run.stderr.decode())
+        cmd = (self.package / 'Отчёт расходов.cmd').read_bytes()
+        self.assertEqual(cmd.count(b'-3 -I -B "history_cost_dialog.py"'), 1)
+        self.assertNotIn(b'start.py', cmd)
+        for name in ('start.py', 'Разведчик.pyw', 'tools/enot-eval/case_desktop.py'):
+            self.assertNotIn(b'history_cost_dialog', (self.package / name).read_bytes())
+
+
+@unittest.skipUnless(tk_works(), 'no Tk or display')
+class RealWindow(Base):
+    def open(self, *answers):
+        import tkinter
+        root = tkinter.Tk()
+        self.addCleanup(lambda: root.destroy() if self.alive(root) else None)
+        return root, self.d.Window(root, self.release, Ask(*answers))
+
+    def alive(self, root):
+        try:
+            return bool(root.winfo_exists())
+        except Exception:
+            return False
+
+    def test_clicks(self):
+        root, w = self.open(str(self.home), True, str(self.kits[OLD]), True, str(self.kits[NEW]), True, str(self.out))
+        on = lambda x: x.instate(['!disabled'])
+        said = lambda: w.status.get('1.0', 'end').strip()
+        self.assertFalse(on(w.start) or w.closed.get())
+        w.controls[0].invoke()
+        w.kits[OLD][0].invoke(), w.kits[NEW][0].invoke()
+        w.controls[1].invoke()
+        self.assertEqual(w.ask.answers, [])
+        self.assertIn(str(self.kits[NEW]), w.kits[NEW][2]['text'])
+        self.assertFalse(on(w.start))
+        w.check.invoke()
+        self.assertTrue(on(w.start))
+        w.kits[OLD][1].invoke()             # a changed choice removes the tick
+        self.assertFalse(on(w.start) or w.closed.get())
+        w.ask.answers = [str(self.kits[OLD]), True]
+        w.kits[OLD][0].invoke()
+        w.check.invoke()
+        started = []
+        def once(*a, **kw):
+            started.append(a) if a[0][3].endswith('history_cost_report.py') else None
+            return CALLS(*a, **kw)
+        with patch.object(subprocess, 'run', once):
+            w.start.invoke()
+            w.start.invoke()
+            w.launch()
+            self.assertFalse(on(w.start) or on(w.check) or on(w.controls[0]) or on(w.kits[OLD][1]))
+            w.ask.answers = [None]
+            w.close()                       # refused while running
+            self.assertIn('Дождитесь', w.ask.seen[-1])
+            end = time.monotonic() + 60
+            while w.c.busy and time.monotonic() < end:
+                root.update()
+                time.sleep(.01)
+        self.assertEqual(len(started), 1)
+        self.assertEqual(said(), f'Отчёт создан.\n{self.out}\nSHA-256: {hashlib.sha256(self.out.read_bytes()).hexdigest()}')
+        self.assertFalse(on(w.start) or w.closed.get())
+        if os.environ.get('ENOT_SHOT'):
+            root.update()
+            CALLS(['import', '-window', 'root', os.environ['ENOT_SHOT']])
+        w.close()
+        self.assertFalse(self.alive(root))
+
+    def test_refusal_is_shown(self):
+        self.out.write_text('OLD')
+        root, w = self.open(str(self.out), None)
+        w.controls[1].invoke()
+        self.assertIn('уже есть', w.ask.seen[-1])
+        self.assertIn('Отчёт ещё не создавался', w.status.get('1.0', 'end'))
+        self.assertEqual(self.out.read_text(), 'OLD')
+
+
+if __name__ == '__main__':
+    sys.argv[:] = ARGV[:1] + ARGV[3:]
+    unittest.main(verbosity=2)
diff --git a/tools/scout-ui/test_package.py b/tools/scout-ui/test_package.py
index d319987..ef3c393 100644
--- a/tools/scout-ui/test_package.py
+++ b/tools/scout-ui/test_package.py
@@ -56,9 +56,9 @@ class ReleaseGuard(unittest.TestCase):
         self.target.write_bytes(b'prior')
         self.pack_without_smoke()
         dest = self.unpack()
-        self.assertEqual(len(verify_manifest(dest)), 49)
+        self.assertEqual(len(verify_manifest(dest)), 51)
         (dest / 'unrelated-profile-file').write_text('not a package dependency')
-        self.assertEqual(len(verify_manifest(dest)), 49)
+        self.assertEqual(len(verify_manifest(dest)), 51)
         self.assertIn(self.html.name, (dest / 'Как открыть.txt').read_text(encoding='utf-8-sig'))
 
     def test_missing_modified_and_untrusted_paths(self):
@@ -70,7 +70,8 @@ class ReleaseGuard(unittest.TestCase):
         for name in ('tools/enot-eval/costs.py', 'start.py', self.html.name,
                      'history_catalog.py', 'catalog_launch.py', 'Каталог истории.txt',
                      'history_page.py', 'history_report.py', 'Отчёт истории.txt',
-                     'history_cost_report.py', 'history_money.py'):
+                     'history_cost_report.py', 'history_money.py',
+                     'history_cost_dialog.py', 'Отчёт расходов.cmd'):
             with self.subTest(name=name):
                 file = dest / name
                 raw = file.read_bytes()
@@ -147,7 +148,7 @@ class ReleaseGuard(unittest.TestCase):
         def check():
             return subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(dest / 'manifest_check.py')],
                                   capture_output=True, encoding='utf-8')
-        self.assertEqual((check().returncode, check().stdout), (0, 'OK 49\n'))
+        self.assertEqual((check().returncode, check().stdout), (0, 'OK 51\n'))
         with (dest / 'history_catalog.py').open('ab') as file:
             file.write(b'#')
         self.assertNotEqual(check().returncode, 0)
diff --git a/tools/scout-ui/verify.py b/tools/scout-ui/verify.py
index 95b3edc..3cd8b09 100644
--- a/tools/scout-ui/verify.py
+++ b/tools/scout-ui/verify.py
@@ -87,7 +87,7 @@ elif step=='restart':
 elif step=='catalog':
     import json, subprocess
     # Starting the app must not load the manual tool.
-    assert not {'history_catalog','catalog_launch','history_page','history_report','history_cost_report','history_money'} & set(sys.modules)
+    assert not {'history_catalog','catalog_launch','history_page','history_report','history_cost_report','history_money','history_cost_dialog'} & set(sys.modules)
     profile=root/'Профиль'
     snapshot=app.inventory(profile)
     for args in ([],[str(profile)],[str(profile),'--closed']):
@@ -149,6 +149,22 @@ elif step=='catalog':
             assert [x.name for x in Path(tmp).iterdir()]==[page.name]
         run=call(root/script,'--out',str(profile/'report.html'),'--closed',str(profile),spec)
         assert run.returncode==2, run.stderr
+    # The window's controller, without Tk: the same command from chosen folders.
+    import history_cost_dialog as d
+    release=d.Release(root)
+    with tempfile.TemporaryDirectory() as tmp:
+        page=Path(tmp).resolve()/'report.html'
+        class Ask:
+            folders=[str(profile),str(root)]
+            def folder(self,title): return self.folders.pop(0)
+            def new_file(self): return str(page)
+            def confirm(self,text): return True
+        c=d.Controller(release,Ask())
+        c.choose_profile(); c.add_kit(known[-1]); c.choose_out()
+        assert c.begin() is None and not page.exists(), 'started without attestation'
+        c.attest(True)
+        c.finish(c.work(c.begin()))
+        assert c.status.startswith('Отчёт создан.') and page.is_file(), c.status
     assert app.inventory(profile)==snapshot
 else:
     raise ValueError(step)
diff --git "a/tools/scout-ui/\320\236\321\202\321\207\321\221\321\202 \320\270\321\201\321\202\320\276\321\200\320\270\320\270.txt" "b/tools/scout-ui/\320\236\321\202\321\207\321\221\321\202 \320\270\321\201\321\202\320\276\321\200\320\270\320\270.txt"
index 034007a..9b5c4be 100644
--- "a/tools/scout-ui/\320\236\321\202\321\207\321\221\321\202 \320\270\321\201\321\202\320\276\321\200\320\270\320\270.txt"	
+++ "b/tools/scout-ui/\320\236\321\202\321\207\321\221\321\202 \320\270\321\201\321\202\320\276\321\200\320\270\320\270.txt"	
@@ -15,6 +15,9 @@ py -3 -I -B history_cost_report.py --out "ПАПКА_ДЛЯ_ОТЧЁТОВ\ра
 
 Рядом с подтверждённым результатом появятся вход, выход, комиссии и итог после комиссий. Это условные учебные единицы, не валюта. local, A и B — три отдельных варианта, складывать их нельзя. «Неизвестно» не означает ноль. Funding, спред и проскальзывание не считались.
 
+То же без набора путей
+Открой «Отчёт расходов.cmd». В окне выбери закрытую учебную папку, для каждого нужного SHA свою папку комплекта и новый файл. Окно покажет точный SHA и путь и попросит подтвердить. Поставь галочку, что все программы закрыты, и нажми «Создать отчёт». Галочка — твоё обещание, окно не видит чужие процессы. После любого изменения выбора и после каждого запуска она снимается. Успех появляется, только если совпали код 0, путь и SHA-256 нового файла. Отчёт сам не открывается. Окно выполняет ту же команду history_cost_report.py. Настоящая Windows не проверена.
+
 Куда сохранять
 До проверки отчёта источники ограничены 25 000 объектами и глубиной 80.
 Папка для отчёта должна уже существовать, лежать вне учебной папки и вне комплектов и поддерживать жёсткие ссылки (обычно NTFS). Имя нужно новое, с окончанием .html. Существующий файл программа не заменяет.
@@ -31,6 +34,7 @@ py -3 -I -B history_cost_report.py --out "ПАПКА_ДЛЯ_ОТЧЁТОВ\ра
 Все программы и манифест сверяет та программа, которую ты запускаешь, поэтому подмену самой себя она не обнаружит. До первого запуска сравни её SHA-256 с числом, полученным вместе со сборкой, но не из этого же архива:
 certutil -hashfile history_page.py SHA256
 certutil -hashfile history_cost_report.py SHA256
+certutil -hashfile history_cost_dialog.py SHA256
 Не совпало или сравнить не с чем — не запускай. Сверка не подпись и не защищает от программы, которая меняет файлы во время проверки.
 
 Для отчёта с расходами начальная и заключительная сверки должны увидеть те же байты манифеста и SHA корня отчёта; согласованное обновление пакета во время чтения — отказ. Не обновляйте пакет до завершения команды.
~~~~~~

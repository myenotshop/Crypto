# HQ-UI01-SCOUT-EPISODE-SELECTOR · ответ Светочки

Состояние: **answered**. 28.12.2026.

- Запрос: [ASK №1006](https://github.com/myenotshop/Crypto/pull/1006), автор myenotshop, head `29db25e0c6c3746aace81ab114197f8d54444c11`.
- Рабочая база: `0ecc428cbd9d7e7f9e7d47559907d653e0f7d0c7`, дерево `654f6539e7bf48119f52e6d5674f38df7ec4f84b`.
- Дерево после diff: `193afdea31fae370679aeddfe945802dbcc108de`.

Для Стаса — в окне отчёта появилась вкладка, где выбираешь одну учебную попытку из списка и отдельно сохраняешь её план, отдельно её исход. Пути и длинные номера второй раз вводить не нужно. Проверено в Linux на придуманных данных, без настоящего окна Windows.

## Что появилось

В `history_cost_dialog.py` две вкладки: «Отчёт», как раньше, и «Просмотр эпизода».

1. После подтверждённого отчёта вкладка показывает его ID. Они взяты из тех самых байтов, чей SHA-256 совпал с ответом программы. Ничего не выбрано заранее.
2. Профиль, комплекты и точные SHA берутся из этого же отчёта.
3. «Сохранить план…» и «Сохранить исход…» — два отдельных запуска. Для каждого нужны новая галочка о закрытых программах и новый файл. Окно файл само не открывает.
4. В ответе видны ID, версия программы, SHA-256 экрана плана, для исхода ещё и SHA-256 экрана исхода, SHA-256 файла.

Экран по-прежнему готовит принятый `episode_view.py`. Его байты не изменены, SHA-256 закреплён в окне. Нового расчёта нет.

## Как связаны отчёт и экран

- **Профиль.** Окно снимает отпечаток всей папки (имена, байты, время, идентификаторы файлов) до и после отчёта, перед просмотром и прямо перед записью. Любое отличие, даже у соседней записи или после возврата прежних байтов, требует нового отчёта.
- **Выбор.** Смена папки, комплекта или файла отчёта стирает список, ID и прежний текст. Неверный ID снимает и прежний выбор.
- **Запись.** Команда пишет во временную папку рядом с назначением. Окно сверяет её ответ с байтами страницы: ID, фазу, выбранную версию, SHA-256 экрана без пометки и всего файла. Только затем под выбранным именем появляется целый новый файл.
- **Место.** До создания чего-либо спрашивается правило самого `episode_view.py`: профиль, комплекты, пакет, образец, `Enot-M1-v01` и путь через ссылку отклоняются.

## Что видно на учебном образце

Создан `sample_kit.py`, отчёт по OLD + NEW. Ожидания посчитаны вручную по ценам примера, но образец мне уже знаком, это не слепое предсказание.

| Попытка | План | Исход: Енот / лидер оборота / отказ |
|---|---|---|
| №1 | экран | нет экрана: исход ещё не раскрыт |
| №2 | экран без сумм | +6 / −7 / 0 |
| №3 | экран без сумм | −9 / +10 / 0 |
| №4 | нет экрана: проверенный отказ `QuoteMismatch` | то же |
| №5 | экран без сумм | неизвестен / −7 / 0 |
| Контрпример, отдельный профиль | нет экрана: раскрытие прервано | то же |

Сохранённая страница без пометки побайтно равна архивной. Попытка №3 при NEW + SAME: отказ «сразу несколько». При OLD + SAME она открывается, и в ответе стоит настоящий выбранный SHA.

## Проверки

Linux x86_64, Python 3.13.18. OLD_KIT и NEW_KIT — `git archive` сборок `1c77623a…` и `8e65772b…`.

| Команда в `tools/scout-ui` | Итог |
|---|---|
| `python3 -B test_episode_selector.py OLD_KIT NEW_KIT` (новый) | 21 OK |
| `python3 -B test_history_cost_dialog.py OLD_KIT NEW_KIT` | 18: 16 OK, 2 пропущены, нет Tk |
| `python3 -B test_episode_view.py OLD_KIT NEW_KIT` | 21 OK |
| `MAIN_ZIP=новый.zip python3 -B test_sample_kit.py OLD_KIT NEW_KIT` | 21 OK |
| `test_history_{money,cost_report,cost_save,page,save,report,catalog,compare}.py OLD_KIT NEW_KIT` | 17, 15, 14, 9, 11, 14, 5, 21 OK |
| `test_reader_kit.py OLD_KIT NEW_KIT` | 20 OK |
| `python3 -B -m unittest test_package test_accounting test_catalog_launch test_snapshot_catalog` | 7, 12, 11, 11 OK |
| `package.py` со всеми семью шагами, включая просмотр плана из распакованного ZIP | OK |
| `MAIN_ZIP=принятый.zip python3 -B test_bundle_kit.py OLD_KIT NEW_KIT` | **23 OK, 1 не проходит**, см. ниже |

В новом наборе настоящие распакованный ZIP, отчёт и программы чтения. Он проверяет:

- **Молчание одного reader** из NEW + SAME и OLD + NEW, первого или второго, в обеих фазах: везде отказ. Сам тайм-аут имитируется внутри настоящей команды.
- **Изменение профиля** шестью способами до запуска, в начале и после ответа. Изменение комплекта, пакета и `episode_view.py`.
- **Ложный ответ:** 17 подделок на каждую фазу. Среди них чужой ID, другая фаза, подмена HTML с новой квитанцией и без неё, невыбранная версия, коды 2, 3 и −9.
- **Чужой файл**, занявший имя во время работы или в последний момент, сохраняется.
- **Окно** на фиктивных элементах вместо Tk: путь оператора от выбора папок до двух файлов, второй щелчок, отказ, закрытие во время работы.
- **Источники:** байты, права и mtime образца, пакета и комплектов в конце прежние.

Чувствительность: 16 намеренных ошибок. Сначала тесты поймали 14. Две показали слабые места самих тестов (причина отказа не сверялась; не было подделки, где обновлён только хеш файла). Тесты усилены, обе ошибки теперь ловятся.

## Нужно решить при выпуске

- **`test_bundle_kit.py` теперь не весь зелёный.** `bundle_kit.py` закрепляет принятый ZIP из `297e3085…`, а окно изменилось. Принятый ZIP по-прежнему подходит. Не проходит `test_main_files_are_those_of_this_folder`: она требует, чтобы файлы папки совпадали с принятым ZIP. Без `MAIN_ZIP` проваливаются 10 тестов набора, потому что собирается уже новый ZIP. Я ничего не отключала и отпечаток не подгоняла: `BASE` — это SHA будущего принятого коммита.
- **Для нового набора** нужно обновить `BASE`, `MAIN` и проверку состава в `check_main`: в основном ZIP стало на один файл больше.
- **`episode_view.py` лежит в ZIP, но не в `manifest.json`.** Его закрепляет само окно. Иначе пришлось бы менять `manifest_check.py` и всю цепочку закреплений, и принятый ZIP перестал бы подходить. Цена: `manifest_check.py` этот файл не проверяет. Если его нет или он изменён, отчёт работает, просмотр отказывает.

## Ограничения

- **Настоящие Tk, Windows, NTFS и человек не проверены.** Внешний вид вкладки я не видела: в среде нет Tk, а сеть для установки запрос не разрешает.
- Проверки не атомарны. Враждебная подмена между последней сверкой и записью не исключена.
- Отпечаток читает весь профиль, на большой папке это заметно по времени.
- Предел одного просмотра 600 секунд. После него или принудительного закрытия могут остаться `.enot-view-…` рядом с назначением, временная копия профиля в TMPDIR и ещё работающая программа чтения. Готового файла при этом нет.
- В заголовке `episode_view.py` осталась строка «not in the ZIP». Файл принят побайтно, поэтому не тронут.
- Это не релиз, не проверка стратегии и не реальный профиль.

## Хеши

| Файл | SHA-256 |
|---|---|
| `history_cost_dialog.py` | `f80dcfc6b1cac1cb22a7c74653eb34437b6fee258dd57fc74cd79a5d7d6a9c21` |
| `test_episode_selector.py` | `7dafe10593bb5bed4af755a87c37385ce5ef47ee522c8e535dd1216479f84151` |
| `package.py` | `4dede84385a3195b04f2390d0e72f8c89b2ed4ac1b676ee89ee59c67a799aa27` |
| `verify.py` | `5bea5d97564c1af79f92509091644ebe91db3b7c4e690aacc014e54155286d9b` |
| `episode_view.py`, без изменений | `47bd23fc01224a5dc78bfff8ca0b7cd9a37a363bc1daf8bc49dd0fa369b4ebda` |

## Diff к базе

Восемь файлов: окно, `package.py`, `verify.py`, новый тест, правки двух тестов и двух документов. SHA-256 текста между ограждениями: `d0dc8c53078017ad21486c6af56449ecb9d24c16e70556e10098964dab5e9595`. Применять `git apply`, затем сверить дерево.

~~~~~diff
diff --git a/tools/scout-ui/HISTORY-CATALOG.md b/tools/scout-ui/HISTORY-CATALOG.md
index e2a0a69b3d5768f304a5fabeb18612a81987f205..7afbf105edae0dbf664eaf0793c53df0ba8a6789 100644
--- a/tools/scout-ui/HISTORY-CATALOG.md
+++ b/tools/scout-ui/HISTORY-CATALOG.md
@@ -137,6 +137,18 @@ python3 -B tools/scout-ui/test_history_cost_dialog.py OLD_KIT NEW_KIT
 
 При принятом изменении профиля, комплекта или назначения окно сбрасывает не только галочку, но и статус прежнего запуска: прежний файл не меняется и не выдаётся за новый результат. Если рабочий поток не удалось запустить, процесс отчёта не стартует, выбор и закрытие окна вновь доступны, для повтора требуется новое подтверждение. Это не отмена уже запущенного процесса.
 
+### Вкладка «Просмотр эпизода»
+
+После подтверждённого отчёта вкладка показывает ID из тех самых байтов, чей SHA-256 сверен. Ничего не выбрано заранее. Профиль, комплекты и их SHA берутся из отчёта, вводить их снова не нужно. «Сохранить план» и «Сохранить исход» — два отдельных запуска закреплённого `episode_view.py`, каждый со своей галочкой и своим новым файлом. Окно файл не открывает.
+
+```sh
+python3 -B tools/scout-ui/test_episode_selector.py OLD_KIT NEW_KIT
+```
+
+До и после отчёта, а также до запуска просмотра и перед записью окно снимает отпечаток всего профиля: имена, байты, время и идентификаторы файлов. Любое отличие, даже у соседней записи, требует нового отчёта. Новый выбор папки, комплекта или файла отчёта стирает список. Команда пишет во временную папку `.enot-view-…` рядом с назначением. Окно сверяет её ответ с байтами: ID, фазу, версию, SHA-256 экрана и файла. Только потом под выбранным именем появляется целый новый файл. При отказе, ошибке или превышении 600 секунд файла нет. После принудительного закрытия `.enot-view-…` может остаться, это не результат.
+
+`package.py` кладёт `episode_view.py` в ZIP, но не в `manifest.json`: его SHA-256 закреплён в `history_cost_dialog.py`. Поэтому `manifest_check.py` и закрепления выше него не меняются, а `manifest_check.py` сам этот файл не проверяет. Если файла нет или он изменён, отчёт работает, а просмотр отказывает. После правки `episode_view.py` обновить `VIEW_PINNED`. Принятый основной ZIP остаётся прежним; новый `bundle_kit.py` не примет, пока при выпуске не обновлены `BASE`, `MAIN` и проверка состава в `check_main`. До этого `test_bundle_kit.py` запускать с `MAIN_ZIP`, собранным из `BASE`; одна его проверка, «файлы принятого ZIP равны файлам этой папки», и тогда не проходит.
+
 ## Переносимый комплект чтения
 
 `reader_kit.py` — утилита разработчика: складывает 35 файлов одной известной сборки в новый ZIP, чтобы для окна отчёта не требовались ручной git и вся рабочая база. В основной ZIP она не входит, окна её не запускают.
@@ -192,7 +204,7 @@ ID, время ответов ролей и построенные на них 
 
 ## Просмотр одного эпизода
 
-`episode_view.py` — утилита разработчика: сохраняет в новый HTML экран одного подтверждённого эпизода по ID, отдельно план и отдельно исход. В основной ZIP и в единый набор она не входит, сеть не использует.
+`episode_view.py` — утилита разработчика: сохраняет в новый HTML экран одного подтверждённого эпизода по ID, отдельно план и отдельно исход. Её же запускает вкладка «Просмотр эпизода». В принятый основной ZIP и единый набор она не входит, сеть не использует.
 
 ```sh
 python3 -I -B tools/scout-ui/episode_view.py --out НОВЫЙ.html --id ID --phase plan --closed PROFILE SHA=KIT [SHA=KIT ...]
diff --git a/tools/scout-ui/history_cost_dialog.py b/tools/scout-ui/history_cost_dialog.py
index 06b49a1f408b5a51b82c088a686a5f7e8014b9f1..d3511e4e28169e637a79db7f4aecbe010b9d723e 100644
--- a/tools/scout-ui/history_cost_dialog.py
+++ b/tools/scout-ui/history_cost_dialog.py
@@ -1,4 +1,5 @@
 """Manual window: pick closed folders and one new file, then run history_cost_report.py once.
+Second tab: pick one ID of that report, then separately save its plan or its saved outcome by episode_view.py.
 
 py -3 -I -B history_cost_dialog.py          (or Отчёт расходов.cmd)
 
@@ -14,12 +15,20 @@ if __name__ == '__main__' and not sys.flags.isolated:
     sys.stderr and sys.stderr.write('Окно не открыто. Нужен запуск с ключами -I -B\n')
     raise SystemExit(2)
 
-import locale, os, re, stat, subprocess, types
+import locale, os, re, stat, subprocess, tempfile, types
 from hashlib import sha256
 from pathlib import Path
 
 REPORT = 'history_cost_report.py'
 PINNED = '79ffec5c365d8bfefd4490619196b55da66675e82ae346544f08cd5dda41b2a9'      # it pins every other program
+VIEW = 'episode_view.py'          # not in the manifest, so it is pinned here; the report works without it
+VIEW_PINNED = '47bd23fc01224a5dc78bfff8ca0b7cd9a37a363bc1daf8bc49dd0fa369b4ebda'
+VIEW_LIMIT = 600                  # seconds; each of its readers has 120 of its own
+# phase: word on screen, heading of the notice, line of the notice with the digest of the shown screen
+PHASES = {'plan': ('плана', 'Просмотр сохранённого плана', 'SHA-256 экрана плана'),
+          'outcome': ('исхода', 'Просмотр сохранённого исхода', 'SHA-256 экрана исхода')}
+NO_REPORT = 'Сначала создайте отчёт на первой вкладке. Список ID берётся только из него.'
+NOT_YET = 'Экран ещё не создавался для этого выбора.'
 TITLE = 'Отчёт расходов · Енот «Разведчик»'
 CLOSED = 'Я закрыл все программы, которые пишут в этот профиль'
 LIMIT = ('Галочка — только ваше обещание. Окно не может проверить, что другой процесс не пишет в папку. '
@@ -39,15 +48,7 @@ class Release:
     """The unpacked package seen when the window opened. Only bytes pinned above are executed."""
     def __init__(self, home):
         self.home = Path(home).resolve()
-        path = self.home / REPORT
-        try:
-            raw = None if path.is_symlink() or not path.is_file() else path.read_bytes()
-        except OSError:
-            raw = None
-        need(raw is not None and sha256(raw).hexdigest() == PINNED, f'Файл программы отсутствует или изменён: {REPORT}')
-        self.report = types.ModuleType('history_cost_report')
-        self.report.__file__ = str(path)
-        exec(compile(raw, str(path), 'exec'), self.report.__dict__)
+        self.report = self.load(REPORT, PINNED)
         self.identity = None
         self.identity = self.check()
         need(self.identity[1] == PINNED, f'Файл программы изменён: {REPORT}')
@@ -55,6 +56,19 @@ class Release:
         self.catalog = self.writer.module('history_catalog', files['history_catalog.py'])
         self.html_name = self.writer.module('manifest_check', files['manifest_check.py']).html_name
 
+    def load(self, name, digest):
+        """A private module made from exactly the pinned bytes."""
+        path = self.home / name
+        try:
+            raw = None if path.is_symlink() or not path.is_file() else path.read_bytes()
+        except OSError:
+            raw = None
+        need(raw is not None and sha256(raw).hexdigest() == digest, f'Файл программы отсутствует или изменён: {name}')
+        made = types.ModuleType(name[:-3])
+        made.__file__ = str(path)
+        exec(compile(raw, str(path), 'exec'), made.__dict__)
+        return made
+
     def guard(self, call, *args):
         try:
             return call(*args)
@@ -74,6 +88,24 @@ class Release:
         known = self.catalog.TRUSTED
         return [x for x in known if x != sha and known[x] == known[sha]]
 
+    def stamp(self, profile):
+        """Names, bytes, times and identities of the whole profile, or None. Read only."""
+        try:
+            return self.catalog.snapshot_scan(profile)
+        except (OSError, ValueError, RecursionError):
+            return None
+
+    def view_place(self, name, profile, kits):
+        """The destination rule of episode_view.py itself, asked before anything is created there."""
+        view = self.load(VIEW, VIEW_PINNED)
+        view.Refused = self.report.Refused
+        try:
+            sources = [self.home, *(self.catalog.checked_root(x) for x in (profile, *kits))]
+        except (OSError, ValueError):
+            raise Refused('Профиль или комплект недоступен либо путь к нему проходит через ссылку') from None
+        rule = types.SimpleNamespace(html_name=self.html_name)
+        return view, self.guard(view.place, self.writer, self.catalog, rule, name, sources, self.home)
+
 
 class Controller:
     """Every decision of the window, without Tk. `ask` supplies the dialogs; an empty answer is a cancel."""
@@ -83,14 +115,21 @@ class Controller:
         self.kits = {}              # exact SHA -> confirmed folder
         self.closed = self.busy = False
         self.status = 'Отчёт ещё не создавался.'
+        self.forget()
+
+    def forget(self, listed=None, view=NO_REPORT):
+        """`listed` ties the IDs of one confirmed report to its folders and to the profile it saw."""
+        self.listed, self.picked, self.view = listed, None, view
+        self.found = None, NO_REPORT        # set by the worker, taken over by finish()
 
     def change(self):
-        need(not self.busy, 'Отчёт создаётся, выбор менять нельзя')
+        need(not self.busy, 'Отчёт или экран создаётся, выбор менять нельзя')
 
     def changed(self):
         # A receipt certifies one completed job, not a newly edited selection.
         self.closed = False
         self.status = 'Отчёт ещё не создавался для текущего выбора.'
+        self.forget()
 
     def folder(self, title):
         self.change()
@@ -153,13 +192,17 @@ class Controller:
         if not self.ready():
             return None
         self.busy, self.status = True, 'Отчёт создаётся. Не закрывайте окно и не меняйте папки.'
+        self.forget()
         return self.out, ['--out', self.out, '--closed', self.profile, *(f'{k}={v}' for k, v in self.kits.items())]
 
     def work(self, job):
         """Return the status text. Runs outside the window thread and touches no window state."""
         target, args = job
+        return self.told(self.run, Path(target), args)
+
+    def told(self, run, target, *args):
         try:
-            return self.run(Path(target), args)
+            return run(target, *args)
         except Refused as error:
             reason = str(error)
         except Exception as error:
@@ -167,33 +210,135 @@ class Controller:
         left = '\nПо этому пути есть файл. Он не подтверждён, не считайте его отчётом.' if os.path.lexists(target) else ''
         return f'Успех не подтверждён. {reason}{left}'
 
-    def run(self, target, args):
-        self.release.check()
-        need(not os.path.lexists(target), 'Файл с таким именем уже есть, запуска не было')
-        done = subprocess.run([sys.executable, '-I', '-B', str(self.release.home / REPORT), *args],
-                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
+    def child(self, script, args, limit=None):
+        """Run one pinned program once. Return its raw stdout, its remark and the pipe encoding."""
+        done = subprocess.run([sys.executable, '-I', '-B', str(self.release.home / script), *args],
+                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=limit)
         # The child writes to a pipe in the locale encoding and escapes what does not fit.
         code = locale.getpreferredencoding(False)
         said = done.stderr.decode(code, 'replace').strip()
         meaning = {2: 'Отказ, код 2.', 3: 'Запись не удалась, код 3.'}
         need(done.returncode == 0, f'{meaning.get(done.returncode, f"Непредусмотренный код {done.returncode}.")} {said}')
-        lines = done.stdout.splitlines()
+        return done.stdout, said, code
+
+    def run(self, target, args):
+        self.release.check()
+        need(not os.path.lexists(target), 'Файл с таким именем уже есть, запуска не было')
+        before = self.release.stamp(args[3])
+        out, said, code = self.child(REPORT, args)
+        lines = out.splitlines()
         receipt = re.fullmatch(rb'SHA-256: ([0-9a-f]{64})', lines[1]) if len(lines) == 2 else None
         need(receipt and lines[0] == f'Отчёт создан: {target}'.encode(code, 'backslashreplace'),
              'Код 0, но ответ программы не по форме')
         try:
             regular = stat.S_ISREG(os.lstat(target).st_mode)
-            digest = sha256(target.read_bytes()).hexdigest() if regular else None
+            data = target.read_bytes() if regular else None
         except OSError:
-            digest = None
+            data = None
+        digest = None if data is None else sha256(data).hexdigest()
         need(digest == receipt[1].decode(), 'Код 0, но файла нет или его SHA-256 другой')
         self.release.check()
+        self.found = self.listing(args, before, data.decode('utf-8', 'replace'))
         return f'Отчёт создан.\n{target}\nSHA-256: {digest}' + (f'\nЗамечание программы: {said}' if said else '')
 
+    def listing(self, args, before, page):
+        """IDs from the very bytes whose SHA-256 was confirmed, or the reason why none can be offered."""
+        rows = re.findall(r'<tr class="\w+"><th scope="row"><code>([^<]*)</code></th><td><b>([^<]*)</b>', page)
+        if re.findall(r'Видимых ID: <b>(\d+)</b>', page) != [str(len(rows))] or len(dict(rows)) != len(rows) \
+                or not all(self.release.catalog.EPISODE.fullmatch(x) for x, _ in rows):
+            return None, 'Просмотр недоступен: список ID в отчёте не распознан.'
+        if not rows:
+            return None, 'Просмотр недоступен: в отчёте нет видимых записей.'
+        if before is None or self.release.stamp(args[3]) != before:
+            return None, 'Просмотр недоступен: профиль изменился во время отчёта или не поддаётся сверке.'
+        return types.SimpleNamespace(profile=args[3], kits=dict(x.split('=', 1) for x in args[4:]),
+                                     stamp=before, rows=dict(rows)), 'Выберите ID в списке.'
+
     def finish(self, status):
         """One attestation covers one run."""
         self.busy = self.closed = False
         self.status = status
+        self.forget(*self.found)
+
+    def pick(self, name):
+        self.change()
+        if name and name == self.picked:
+            return
+        self.picked, self.view = None, NOT_YET if self.listed else NO_REPORT
+        need(self.listed and name in self.listed.rows, 'Нужен один точный ID из списка последнего отчёта')
+        self.picked = name
+
+    def ready_view(self):
+        return bool(self.listed and self.picked and self.closed and not self.busy)
+
+    def begin_view(self, phase):
+        """Ask for a new file and take the only run, or None. The plan and the outcome are two separate calls."""
+        need(phase in PHASES, 'Фаза должна быть plan или outcome')
+        if not self.ready_view():
+            return None
+        chosen = self.listed, self.picked
+        name = self.ask.new_file(f'Новый файл для экрана {PHASES[phase][0]}')
+        if not name:
+            return None
+        self.view = NOT_YET
+        need(self.ready_view() and (self.listed, self.picked) == chosen, 'Выбор изменился, повторите')
+        need(os.path.isabs(name), 'Нужен полный путь нового файла')
+        target = self.release.view_place(name, self.listed.profile, self.listed.kits.values())[1]
+        self.busy, self.view = True, f'Экран {PHASES[phase][0]} проверяется. Не закрывайте окно и не меняйте папки.'
+        return target, phase, self.picked, self.listed
+
+    def work_view(self, job):
+        """Like work(): only text comes back, no window state is touched."""
+        return self.told(self.run_view, *job)
+
+    def run_view(self, target, phase, name, listed):
+        def unchanged():
+            self.release.check()
+            need(self.release.stamp(listed.profile) == listed.stamp,
+                 'Профиль изменился после отчёта или недоступен. Создайте отчёт заново')
+            view, again = self.release.view_place(target, listed.profile, listed.kits.values())
+            need(again == target, 'Путь назначения изменился')
+            return view
+
+        unchanged()
+        # The command writes into a private folder beside the target. The chosen name appears only after every check.
+        with tempfile.TemporaryDirectory(prefix='.enot-view-', dir=target.parent) as tmp:
+            made = Path(tmp) / 'view.html'
+            out, said, code = self.child(VIEW, ['--out', str(made), '--id', name, '--phase', phase, '--closed',
+                                                listed.profile, *(f'{k}={v}' for k, v in listed.kits.items())], VIEW_LIMIT)
+            need(stat.S_ISREG(os.lstat(made).st_mode), 'Код 0, но файла нет')
+            data = made.read_bytes()
+        facts = self.facts(data, phase, name, listed.kits, self.release.load(VIEW, VIEW_PINNED))
+        told = [f'Экран создан: {made}', f'ID: {name}', f'Фаза: {phase}', f'Версия программы: {facts["kit"]}',
+                f'SHA-256 сохранённого экрана: {facts[phase]}', f'SHA-256 файла: {sha256(data).hexdigest()}']
+        need(out.splitlines() == [x.encode(code, 'backslashreplace') for x in told],
+             'Код 0, но ответ программы не совпал с файлом')
+        unchanged()
+        self.release.writer.publish(target, data)
+        need(stat.S_ISREG(os.lstat(target).st_mode) and target.read_bytes() == data, 'Записан не тот файл')
+        lines = [f'Экран {PHASES[phase][0]} создан.', target, f'ID: {name}', f'Версия программы: {facts["kit"]}',
+                 *(f'{PHASES[x][2]}: {facts[x]}' for x in PHASES if x in facts), f'SHA-256 файла: {sha256(data).hexdigest()}']
+        return '\n'.join(map(str, lines)) + (f'\nЗамечание программы: {said}' if said else '')
+
+    def facts(self, data, phase, name, kits, view):
+        """What the page says about itself, compared with its own bytes and with the request."""
+        text = data.decode('utf-8')
+        need(text.count(view.BEGIN) == text.count(view.END) == 1, 'На странице нет единственной пометки')
+        head, rest = text.split(view.BEGIN)
+        note, tail = rest.split(view.END)
+        one = lambda pattern: (re.findall(pattern, note) + [None] * 2)[:2]
+        kit, extra = one(r'Подтвердила версия программы ([0-9a-f]{40})\.')
+        need(kit in kits and extra is None, 'На странице не одна из выбранных версий программы')
+        need(f'<h2>{PHASES[phase][1]}</h2>' in note and one(r'Эпизод <b>([^<]*)</b>') == [name, None],
+             'Страница относится к другому ID или другой фазе')
+        found = {x: one(f'{PHASES[x][2]}(?: этого эпизода)?: ([0-9a-f]{{64}})<') for x in PHASES}
+        need(all((found[x][0] is not None) == (x in ('plan', phase)) and found[x][1] is None for x in found)
+             and found[phase][0] == sha256((head + tail).encode()).hexdigest(), 'Экран не совпал со своим SHA-256')
+        return dict(kit=kit, **{x: y[0] for x, y in found.items() if y[0]})
+
+    def finish_view(self, view):
+        self.busy = self.closed = False
+        self.view = view
 
 
 class Ask:
@@ -202,16 +347,11 @@ class Ask:
         from tkinter import filedialog, messagebox
         self.root, self.files, self.boxes = root, filedialog, messagebox
 
-    def changed(self):
-        # A receipt certifies one completed job, not a newly edited selection.
-        self.closed = False
-        self.status = 'Отчёт ещё не создавался для текущего выбора.'
-
     def folder(self, title):
         return self.files.askdirectory(parent=self.root, title=title, mustexist=True)
 
-    def new_file(self):
-        return self.files.asksaveasfilename(parent=self.root, title='Новый файл отчёта', defaultextension='.html',
+    def new_file(self, title='Новый файл отчёта'):
+        return self.files.asksaveasfilename(parent=self.root, title=title, defaultextension='.html',
                                             filetypes=[('Страница HTML', '*.html')], confirmoverwrite=False)
 
     def confirm(self, text):
@@ -229,12 +369,15 @@ class Window:
         self.c = c = Controller(release, self.ask)
         root.title(TITLE)
         root.protocol('WM_DELETE_WINDOW', self.close)
-        box = ttk.Frame(root, padding=16)
-        box.pack(fill='both', expand=True)
+        tabs = ttk.Notebook(root)
+        tabs.pack(fill='both', expand=True)
+        box, view = ttk.Frame(tabs, padding=16), ttk.Frame(tabs, padding=16)
+        tabs.add(box, text='Отчёт')
+        tabs.add(view, text='Просмотр эпизода')
         self.texts, self.controls = {}, []
 
-        def label(text='', **kw):
-            made = ttk.Label(box, text=text, wraplength=720, justify='left', **kw)
+        def label(text='', parent=box, **kw):
+            made = ttk.Label(parent, text=text, wraplength=720, justify='left', **kw)
             made.pack(anchor='w', pady=(0, 6))
             return made
 
@@ -262,18 +405,51 @@ class Window:
         button('3. Выбрать новый файл отчёта…', c.choose_out)
         self.texts['out'] = label()
         self.closed = tk.BooleanVar(root, False)
-        self.check = ttk.Checkbutton(box, text=CLOSED, variable=self.closed,
-                                     command=lambda: self.do(c.attest, self.closed.get()))
-        self.check.pack(anchor='w', pady=(10, 2))
-        self.controls.append(self.check)
-        label(LIMIT)
+
+        def promise(parent):
+            made = ttk.Checkbutton(parent, text=CLOSED, variable=self.closed,
+                                   command=lambda: self.do(c.attest, self.closed.get()))
+            made.pack(anchor='w', pady=(10, 2))
+            self.controls.append(made)
+            label(LIMIT, parent)
+            return made
+
+        def result(parent):
+            # Selectable, so that the exact path and SHA-256 can be copied.
+            made = tk.Text(parent, height=8, width=92, wrap='char', state='disabled')
+            made.pack(fill='both', expand=True)
+            return made
+
+        self.check = promise(box)
         self.start = ttk.Button(box, text='Создать отчёт', command=self.launch)
         self.start.pack(anchor='w', pady=8)
-        # Selectable, so that the exact path and SHA-256 can be copied.
-        self.status = tk.Text(box, height=7, width=92, wrap='char', state='disabled')
-        self.status.pack(fill='both', expand=True)
+        self.status = result(box)
+
+        label('Один ID из последнего отчёта. Папки и версии программы те же, что в отчёте. '
+              'Ничего не выбрано заранее, файл сам не открывается.', view)
+        self.ids = ttk.Treeview(view, columns=('kind',), height=8)
+        self.ids.heading('#0', text='ID попытки')
+        self.ids.heading('kind', text='Статус в отчёте')
+        self.ids.column('#0', width=330)
+        self.ids.column('kind', width=330)
+        self.ids.pack(anchor='w', fill='x', pady=(0, 6))
+        self.ids.bind('<<TreeviewSelect>>', self.select)
+        self.texts['picked'] = label(parent=view)
+        self.view_check = promise(view)
+        self.views = {}
+        for phase, text in (('plan', 'Сохранить план в новый файл…'), ('outcome', 'Сохранить исход в новый файл…')):
+            made = self.views[phase] = ttk.Button(view, text=text, command=lambda p=phase: self.launch(p))
+            made.pack(anchor='w', pady=(4, 2))
+        self.viewed = result(view)
+        self.listed = None          # what the list shows now
         self.show()
 
+    def select(self, _=None):
+        """The list reports its own redrawing too: only a real difference is a choice."""
+        chosen = self.ids.selection()
+        if chosen and chosen != (self.c.picked,):
+            self.do(self.c.pick, chosen[0] if len(chosen) == 1 else None)
+
     def do(self, action, *args):
         try:
             action(*args)
@@ -293,24 +469,42 @@ class Window:
             add.state(['disabled' if c.busy or sha in c.kits else '!disabled'])
             drop.state(['!disabled' if sha in c.kits and not c.busy else 'disabled'])
         self.start.state(['!disabled' if c.ready() else 'disabled'])
-        self.status['state'] = 'normal'
-        self.status.delete('1.0', 'end')
-        self.status.insert('1.0', c.status)
-        self.status['state'] = 'disabled'
-
-    def launch(self):
+        if self.listed is not c.listed:
+            self.listed = c.listed
+            self.ids.delete(*self.ids.get_children())
+            for name, kind in (c.listed.rows if c.listed else {}).items():
+                self.ids.insert('', 'end', iid=name, text=name, values=(kind,))
+        self.ids['selectmode'] = 'none' if c.busy else 'browse'
+        if self.ids.selection() != ((c.picked,) if c.picked else ()):
+            self.ids.selection_set((c.picked,) if c.picked else ())
+        self.texts['picked']['text'] = f'Выбран ID: {c.picked or "не выбран"}'
+        for made in self.views.values():
+            made.state(['!disabled' if c.ready_view() else 'disabled'])
+        for box, text in ((self.status, c.status), (self.viewed, c.view)):
+            box['state'] = 'normal'
+            box.delete('1.0', 'end')
+            box.insert('1.0', text)
+            box['state'] = 'disabled'
+
+    def launch(self, phase=None):
         import threading
-        job = self.c.begin()
+        work, finish = (self.c.work, self.c.finish) if phase is None else (self.c.work_view, self.c.finish_view)
+        try:
+            job = self.c.begin() if phase is None else self.c.begin_view(phase)
+        except Refused as error:
+            self.ask.error(str(error))
+            self.show()
+            return
         if job is None:
             return
         self.show()
         try:
-            threading.Thread(target=lambda: self.answers.put(self.c.work(job))).start()
+            threading.Thread(target=lambda: self.answers.put((finish, work(job)))).start()
         except (RuntimeError, OSError) as error:
             # Thread.start failed before handing off the job; there will be no
             # answer in the queue. Restore controls; never poll an empty queue forever.
-            self.c.finish(f'Успех не подтверждён. Рабочий поток не запущен: {type(error).__name__}. '
-                          'Файл не проверялся.')
+            finish(f'Успех не подтверждён. Рабочий поток не запущен: {type(error).__name__}. '
+                   'Файл не проверялся.')
             self.show()
             return
         self.root.after(100, self.poll)
@@ -319,12 +513,13 @@ class Window:
         if self.answers.empty():
             self.root.after(100, self.poll)
             return
-        self.c.finish(self.answers.get())
+        finish, said = self.answers.get()
+        finish(said)
         self.show()
 
     def close(self):
         if self.c.busy:
-            self.ask.error('Отчёт ещё создаётся. Дождитесь ответа, затем закройте окно.')
+            self.ask.error('Отчёт или экран ещё создаётся. Дождитесь ответа, затем закройте окно.')
         else:
             self.root.destroy()
 
diff --git a/tools/scout-ui/package.py b/tools/scout-ui/package.py
index 438ccbd443f4e8d604cde2a9e84812c68fcf7bf9..b8adbc1fa97c0901de52648297c67d9322c14774 100644
--- a/tools/scout-ui/package.py
+++ b/tools/scout-ui/package.py
@@ -44,6 +44,8 @@ def pack(path, html, rev):
                                         ensure_ascii=False, indent=2).encode()
     # Same filesystem for atomic replacement; a failed check leaves no new
     # public target and never overwrites a previous target.
+    # Pinned by history_cost_dialog.py itself. Listing it would change manifest_check.py and every pin above it.
+    files['episode_view.py'] = (here / 'episode_view.py').read_bytes()
     with tempfile.TemporaryDirectory(dir=path.parent, prefix='.enot-build-') as tmp:
         candidate = Path(tmp) / 'candidate.zip'
         with zipfile.ZipFile(candidate, 'w', zipfile.ZIP_DEFLATED) as z:
diff --git a/tools/scout-ui/test_bundle_kit.py b/tools/scout-ui/test_bundle_kit.py
index f5b6e86d66824e5a23eb1b015d54dc9e9f09e014..4e590a422f1dc420177d8dff270e648ee4b67efc 100644
--- a/tools/scout-ui/test_bundle_kit.py
+++ b/tools/scout-ui/test_bundle_kit.py
@@ -1,6 +1,8 @@
 """Whole offline bundle: real main ZIP, real reader ZIPs, refusals, then the report from what was unpacked.
 
 python3 -B test_bundle_kit.py OLD_KIT NEW_KIT
+MAIN_ZIP=main.zip takes the main archive already built from BASE. Without it the archive is built from this
+folder, which fits only while the packed files are still those of BASE.
 Synthetic profiles only, no network. Folders are the reader sources, as for test_reader_kit.py.
 """
 import hashlib, importlib.util, io, json, os, re, shutil, stat, subprocess, sys, tempfile, unittest, warnings, zipfile
@@ -44,7 +46,10 @@ def setUpModule():
     home.mkdir()
     run = lambda *a: subprocess.run([sys.executable, *map(str, a)], check=True, capture_output=True)
     run('-B', HERE / 'build.py', home / HTML)
-    run('-B', HERE / 'package.py', home / 'main.zip', home / HTML, BASE)
+    if os.environ.get('MAIN_ZIP'):
+        shutil.copyfile(os.environ['MAIN_ZIP'], home / 'main.zip')
+    else:
+        run('-B', HERE / 'package.py', home / 'main.zip', home / HTML, BASE)
     INPUT = {'main': home / 'main.zip'}
     for build, source in ((OLD, OLD), (NEW, NEW), (SAME, NEW)):
         INPUT[build] = home / f'{build}.zip'
diff --git a/tools/scout-ui/test_episode_selector.py b/tools/scout-ui/test_episode_selector.py
new file mode 100644
index 0000000000000000000000000000000000000000..e32e32fc4906d3d259f7d580c4050d07d9a317f6
--- /dev/null
+++ b/tools/scout-ui/test_episode_selector.py
@@ -0,0 +1,599 @@
+"""The «Просмотр эпизода» tab: one exact ID of a confirmed report, its plan and its saved outcome.
+
+python3 -B test_episode_selector.py OLD_KIT NEW_KIT [unittest names]
+A really unpacked ZIP and real readers on the synthetic sample. No network, no Tk: the window runs on fake widgets.
+"""
+import json, os, re, shutil, subprocess, sys, tempfile, time, types, unittest
+from hashlib import sha256
+from pathlib import Path
+from unittest.mock import patch
+ARGV = sys.argv[:]
+sys.argv[:] = ARGV[:3]
+import test_history_cost_dialog as base     # reads the two kit paths from argv
+import episode_view as v
+
+OLD, NEW, SAME, Ask, state, CALLS = base.OLD, base.NEW, base.SAME, base.Ask, base.state, base.CALLS
+# By hand from the fixture's prices: exit - entry - 2 fees. None is unknown, not zero.
+TOTALS = {2: (68-60-2, 65-70-2, 0), 3: (53-60-2, 82-70-2, 0), 5: (None, 65-70-2, 0)}
+LEAKS = ('чистыми</strong>', 'Итог неизвестен', 'class="good"', 'class="bad"', 'Зачислено', 'SHA-256 экрана исхода')
+# The real episode_view.py, but its reader number N never answers.
+SLOW = '''import subprocess, sys
+real, calls = subprocess.run, []
+def run(cmd, *a, **k):
+    calls.append(cmd)
+    if len(calls) == %d:
+        raise subprocess.TimeoutExpired(cmd, 120)
+    return real(cmd, *a, **k)
+subprocess.run = run
+path = sys.argv[1]
+sys.argv = sys.argv[1:]
+exec(compile(open(path, 'rb').read(), path, 'exec'), {'__name__': '__main__', '__file__': path})
+'''
+
+
+def shown(page):
+    return tuple(None if x == 'Итог неизвестен' else int(x.split()[0])
+                 for x in re.findall(r'<p class="\w*"><strong>(.*?)</strong></p>', page))
+
+
+def is_view(args):
+    return args[3].endswith('episode_view.py')
+
+
+class Base(base.Base):
+    @classmethod
+    def setUpClass(cls):
+        super().setUpClass()
+        cls.sample = cls.root / 'образец'
+        done = CALLS([sys.executable, '-I', '-B', str(Path(v.__file__).with_name('sample_kit.py')), '--kit', OLD, str(cls.kits[OLD]),
+                      '--kit', NEW, str(cls.kits[NEW]), '--out', str(cls.sample)], capture_output=True, text=True)
+        assert done.returncode == 0, done.stderr
+        info = json.loads((cls.sample / 'SAMPLE.json').read_text('utf-8'))
+        cls.names = {x['n']: x['id'] for x in info['attempts']}
+        cls.history, cls.counter = cls.sample / 'Учебная история', cls.sample / 'Контрпример'
+        cls.counter_id = info['counterexample']['id']
+        cls.reports = {}
+        cls.was = [state(x) for x in (cls.sample, cls.package, cls.kits[OLD], cls.kits[NEW])]
+
+    @classmethod
+    def tearDownClass(cls):
+        assert cls.was == [state(x) for x in (cls.sample, cls.package, cls.kits[OLD], cls.kits[NEW])], 'A source changed'
+
+    def reported(self, *shas, home=None, release=None):
+        """A controller right after a real successful report."""
+        c = self.filled(*shas, home=home or self.history, release=release)
+        self.assertTrue(self.go(c).startswith('Отчёт создан.'), c.status)
+        self.out.unlink()
+        return c
+
+    def save(self, c, name, phase, out=None, tick=True):
+        """Pick, tick, press, wait. Return the new path."""
+        out = out or self.dir / 'экран.html'
+        c.pick(name)
+        if tick:
+            c.attest(True)
+        c.ask.answers = [str(out)]
+        job = c.begin_view(phase)
+        self.assertIsNotNone(job)
+        self.assertTrue(c.busy)
+        c.finish_view(c.work_view(job))
+        self.assertFalse(c.busy or c.closed)
+        return out
+
+    def good(self, c, name, phase):
+        out = self.save(c, name, phase)
+        self.assertTrue(c.view.startswith('Экран '), c.view)
+        self.assertEqual(list(self.dir.iterdir()), [out])
+        raw = out.read_bytes()
+        self.assertIn(sha256(raw).hexdigest(), c.view)
+        out.unlink()
+        return raw.decode()
+
+    def bad(self, c, name, phase, reason):
+        self.save(c, name, phase)
+        self.failed(c.view, reason)                 # no file and no digest
+        self.assertNotRegex(c.view, r'[+−-]\d+ чистыми')
+
+    def refuse(self, action, reason, *args):
+        with self.assertRaisesRegex(self.d.Refused, reason):
+            action(*args)
+
+
+class Saved(Base):
+    def test_every_attempt(self):
+        c = self.reported()
+        self.assertEqual(list(c.listed.rows), list(self.names.values()))
+        self.assertIsNone(c.picked)
+        for n, name in self.names.items():
+            for phase in ('plan', 'outcome'):
+                with self.subTest(n=n, phase=phase):
+                    if n == 4:
+                        self.bad(c, name, phase, 'проверенный отказ (QuoteMismatch)')
+                        continue
+                    if (n, phase) == (1, 'outcome'):
+                        self.bad(c, name, phase, 'исход ещё не раскрыт')
+                        continue
+                    page = self.good(c, name, phase)
+                    a, b = page.index(v.BEGIN), page.index(v.END) + len(v.END)
+                    file = 'before.html' if phase == 'plan' else 'after.html'
+                    kept = (self.history / 'sessions' / name / phase / 'screen' / file).read_bytes()
+                    self.assertEqual((page[:a] + page[b:]).encode(), kept)
+                    self.assertEqual(shown(page), TOTALS[n] if phase == 'outcome' else ())
+                    plan = (self.history / 'sessions' / name / 'plan/screen/before.html').read_bytes()
+                    for part in (name, OLD if n < 3 else NEW, sha256(kept).hexdigest(), sha256(plan).hexdigest()):
+                        self.assertIn(part, c.view)
+                    if phase == 'plan':
+                        for leak in LEAKS:
+                            self.assertNotIn(leak, page + c.view)
+        self.assertNotIn('Traceback', c.view)
+
+    def test_interrupted_disclosure(self):
+        c = self.reported(home=self.counter)
+        for phase in ('plan', 'outcome'):
+            self.bad(c, self.counter_id, phase, 'раскрытие прервано')
+
+    def test_versions(self):
+        for kits, old, new in (((NEW,), None, NEW), ((OLD, SAME), OLD, SAME), ((OLD, NEW, SAME), OLD, 'twins')):
+            c = self.reported(*kits)
+            for n, who in ((2, old), (3, new)):
+                for phase in ('plan', 'outcome'):
+                    with self.subTest(kits=len(kits), n=n, phase=phase):
+                        if who in self.kits:
+                            self.good(c, self.names[n], phase)
+                            self.assertIn(f'Версия программы: {who}', c.view)
+                        else:
+                            self.bad(c, self.names[n], phase, 'сразу несколько' if who else 'не подтвердили')
+
+    def test_one_reader_does_not_answer(self):
+        for kits in ((NEW, SAME), (OLD, NEW)):
+            c = self.reported(*kits)
+            for failed in (1, 2):
+                for phase in ('plan', 'outcome'):
+                    with self.subTest(kits=kits, failed=failed, phase=phase):
+                        run = lambda a, **k: CALLS([*a[:3], '-c', SLOW % failed, *a[3:]], **k)
+                        with patch.object(subprocess, 'run', run):
+                            self.bad(c, self.names[3], phase, 'Не все указанные программы чтения ответили')
+
+
+class Choice(Base):
+    def test_only_one_exact_id(self):
+        c = self.d.Controller(self.release, Ask())
+        self.refuse(c.pick, 'точный ID', self.names[2])         # no report yet
+        c = self.reported()
+        for name in ('', None, self.names[2][:-1], self.names[2] + ' ', self.names[2] + '\n', self.names[2].upper() + 'A', '..',
+                     '20200101-000000-0123456789', self.counter_id, 'Проверенный план'):
+            with self.subTest(name=name):
+                c.pick(self.names[2])
+                c.attest(True)
+                self.assertTrue(c.ready_view())
+                self.refuse(c.pick, 'точный ID', name)
+                self.assertIsNone(c.picked)                     # the former choice is not used instead
+                with patch.object(subprocess, 'run', side_effect=AssertionError('started')):
+                    self.assertIsNone(c.begin_view('plan'))
+        c.pick(self.names[2])
+        for phase in ('both', '', None, '--phase'):
+            self.refuse(c.begin_view, 'Фаза', phase)
+
+    def test_attestation_cancel_and_busy(self):
+        c = self.reported()
+        with patch.object(subprocess, 'run', side_effect=AssertionError('started')):
+            c.pick(self.names[2])
+            self.assertIsNone(c.begin_view('plan'))             # no tick: it is not even asked where to save
+            c.attest(True)
+            for empty in ('', ()):
+                c.ask.answers = [empty]
+                self.assertIsNone(c.begin_view('plan'))
+            self.assertFalse(c.busy)
+            c.ask.answers = [str(self.dir / 'x.html')]
+            job = c.begin_view('plan')
+            self.assertIsNone(c.begin_view('outcome'))
+            self.assertIsNone(c.begin())
+            for action in (c.choose_profile, c.choose_out, lambda: c.drop_kit(NEW), lambda: c.attest(True), lambda: c.pick(self.names[3])):
+                self.refuse(action, 'создаётся')
+        with patch.object(subprocess, 'run', side_effect=OSError):
+            c.finish_view(c.work_view(job))
+        self.failed(c.view, 'OSError')
+        self.assertIsNone(c.begin_view('plan'))                 # one tick covers one run
+
+    def test_nothing_stale(self):
+        """Any new choice, report or ID removes the former screen text; a new report starts with no ID."""
+        for label, change, answers in (
+                ('profile', lambda c: c.choose_profile(), [str(self.counter), True]),
+                ('add', lambda c: c.add_kit(SAME), [str(self.kits[SAME]), True]),
+                ('drop', lambda c: c.drop_kit(NEW), []),
+                ('out', lambda c: c.choose_out(), [str(self.dir / 'другой.html')])):
+            with self.subTest(label):
+                c = self.reported()
+                self.good(c, self.names[2], 'plan')
+                c.ask.answers = answers
+                change(c)
+                self.assertEqual((c.listed, c.picked, c.view), (None, None, self.d.NO_REPORT))
+                self.refuse(c.pick, 'точный ID', self.names[2])
+        c = self.reported()
+        self.good(c, self.names[2], 'outcome')
+        c.pick(self.names[3])
+        self.assertEqual(c.view, self.d.NOT_YET)
+        self.good(c, self.names[3], 'outcome')
+        c.ask.answers = [str(self.history / 'x.html')]
+        c.attest(True)
+        self.refuse(c.begin_view, 'внутри', 'outcome')
+        self.assertEqual(c.view, self.d.NOT_YET)
+        c.attest(True)
+        with patch.object(subprocess, 'run', side_effect=OSError):
+            job = c.begin()
+            self.assertEqual((c.listed, c.picked), (None, None))
+            c.finish(c.work(job))
+        self.assertEqual((c.listed, c.view), (None, self.d.NO_REPORT))
+
+    def test_list_comes_only_from_a_recognised_report(self):
+        c = self.reported()
+        args = ['--out', 'x', '--closed', str(self.history), f'{OLD}={self.kits[OLD]}']
+        before = self.release.stamp(self.history)
+        row = '<tr class="plan"><th scope="row"><code>%s</code></th><td><b>Проверенный план</b>'
+        page = lambda n, *names: f'Видимых ID: <b>{n}</b>' + ''.join(row % x for x in names)
+        a, b = self.names[1], self.names[2]
+        self.assertEqual(c.listing(args, before, page(2, a, b))[0].rows, dict.fromkeys((a, b), 'Проверенный план'))
+        for bad in ('PAGE', page(1), page(1, a, b), page(2, a, a), page(1, '../x'), page(1, a) * 2):
+            self.assertEqual(c.listing(args, before, bad), (None, 'Просмотр недоступен: список ID в отчёте не распознан.'))
+        self.assertIn('нет видимых', c.listing(args, before, page(0))[1])
+        for stamp in (None, 'другой'):
+            self.assertIn('профиль изменился', c.listing(args, stamp, page(1, a))[1])
+
+    def test_places(self):
+        c = self.reported()
+        c.pick(self.names[2])
+        taken = self.dir / 'старый.html'
+        taken.write_text('OLD')
+        live = self.tmp / 'Enot-M1-v01/sub'
+        live.mkdir(parents=True)
+        (self.tmp / 'link').symlink_to(self.dir)
+        was = state(self.sample), state(self.tmp / 'Enot-M1-v01')
+        for name, reason in ((taken, 'уже есть'), (self.history / 'x.html', 'внутри'), (self.history / 'sessions/x.html', 'внутри'),
+                             (self.sample / 'x.html', 'образца'), (self.counter / 'x.html', 'образца'), (live / 'x.html', 'Enot-M1'),
+                             (self.package / 'x.html', 'внутри'), (self.kits[NEW] / 'tools/x.html', 'внутри'),
+                             (self.tmp / 'link/x.html', 'ссылку'), (self.dir / 'нет/x.html', 'недоступна'),
+                             (self.dir / 'x.txt', 'Имя'), (self.dir / 'NUL.html', 'Имя'), ('x.html', 'полный путь')):
+            with self.subTest(name=name), patch.object(subprocess, 'run', side_effect=AssertionError('started')):
+                c.attest(True)
+                c.ask.answers = [str(name)]
+                self.refuse(c.begin_view, reason, 'plan')
+                self.assertFalse(c.busy)
+        self.assertEqual((state(self.sample), state(self.tmp / 'Enot-M1-v01')), was)
+        self.assertEqual([x.read_text() for x in self.dir.iterdir()], ['OLD'])
+
+
+class Bound(Base):
+    """Everything between the report and the new file may change or lie; then there is no file."""
+    def around(self, before=lambda: None, after=lambda done, args: done):
+        """The real command with something happening just before or just after it."""
+        def run(args, **kw):
+            if not is_view(args):
+                return CALLS(args, **kw)
+            self.started = args, kw
+            before()
+            return after(CALLS(args, **kw), args)
+        return patch.object(subprocess, 'run', run)
+
+    def test_exact_command(self):
+        c = self.reported()
+        with self.around():
+            out = self.save(c, self.names[2], 'plan')
+        args, options = self.started
+        made = Path(args[5])
+        self.assertEqual(args, [sys.executable, '-I', '-B', str(self.package / 'episode_view.py'), '--out', str(made),
+                                '--id', self.names[2], '--phase', 'plan', '--closed', str(self.history),
+                                f'{OLD}={self.kits[OLD]}', f'{NEW}={self.kits[NEW]}'])
+        self.assertEqual((made.parent.parent, made.parent.exists(), out.exists()), (self.dir, False, True))
+        self.assertNotIn('shell', options)
+        self.assertEqual(options['timeout'], self.d.VIEW_LIMIT)
+
+    def changed_profile(self, when):
+        def swap(home):         # same bytes and times, another folder
+            home.rename(home.with_name('прежний'))
+            shutil.copytree(home.with_name('прежний'), home)
+        def back(home):         # changed and returned, times included
+            path = home / 'receipts' / self.names[2] / 'plan'
+            raw, was = path.read_bytes(), path.stat()
+            path.write_bytes(b'{')
+            path.write_bytes(raw)
+            os.utime(path, ns=(was.st_atime_ns, was.st_mtime_ns))
+        for label, change in (
+                ('neighbour', lambda h: (h / 'receipts' / self.names[5] / 'plan').write_bytes(b'{')), ('swap', swap), ('back', back),
+                ('new record', lambda h: (h / 'sessions/20200101-000000-0123456789').mkdir()),
+                ('lost', lambda h: shutil.rmtree(h / 'sessions' / self.names[2])), ('gone', lambda h: h.rename(h.with_name('нет')))):
+            with self.subTest(label=label):
+                home = Path(shutil.copytree(self.history, Path(tempfile.mkdtemp(dir=self.tmp)) / 'профиль'))
+                c = self.reported(home=home)
+                if when == 'before':
+                    c.pick(self.names[2]), c.attest(True)
+                    c.ask.answers = [str(self.dir / 'экран.html')]
+                    job = c.begin_view('outcome')
+                    change(home)
+                    with patch.object(subprocess, 'run', side_effect=AssertionError('started')):
+                        c.finish_view(c.work_view(job))
+                    self.assertIn('Профиль изменился после отчёта', c.view)
+                else:
+                    with self.around(**({'before': lambda: change(home)} if when == 'during' else
+                                        {'after': lambda done, args: (change(home), done)[1]})):
+                        self.save(c, self.names[2], 'outcome')
+                self.failed(c.view)
+
+    def test_profile_changed_before_the_run(self):
+        self.changed_profile('before')
+
+    def test_profile_changed_as_the_run_starts(self):
+        self.changed_profile('during')
+
+    def test_profile_changed_after_the_answer(self):
+        self.changed_profile('after')
+
+    def test_profile_changed_during_the_report(self):
+        home = Path(shutil.copytree(self.history, self.tmp / 'профиль'))
+        def run(args, **kw):
+            done = CALLS(args, **kw)
+            (home / 'receipts' / self.names[2] / 'plan').touch()
+            return done
+        with patch.object(subprocess, 'run', run):
+            c = self.reported(home=home)                # the report itself stays what it was
+        self.assertIsNone(c.listed)
+        self.assertIn('профиль изменился', c.view)
+
+    def test_kit_or_program_changed(self):
+        for label, name, when in (('kit', 'tools/enot-eval/costs.py', 'before'), ('kit', 'tools/enot-eval/costs.py', 'during'),
+                                  *(('package', x, w) for x in ('episode_view.py', 'start.py') for w in ('before', 'after'))):
+            with self.subTest(label=label, name=name, when=when):
+                kit, reader = self.copy(), Path(tempfile.mkdtemp(dir=self.tmp)) / 'reader'
+                shutil.copytree(self.kits[OLD], reader)
+                with patch.dict(self.kits, {OLD: reader}):
+                    c = self.reported(release=self.d.Release(kit))
+                def spoil(*_):
+                    with open((reader if label == 'kit' else kit) / name, 'ab') as f:
+                        f.write(b'\n')
+                if when == 'before':
+                    c.pick(self.names[2]), c.attest(True)
+                    c.ask.answers = [str(self.dir / 'экран.html')]
+                    job = c.begin_view('plan')
+                    spoil()
+                    c.finish_view(c.work_view(job))
+                else:
+                    with self.around(**({'before': spoil} if when == 'during' else {'after': lambda d, a: (spoil(), d)[1]})):
+                        self.save(c, self.names[2], 'plan')
+                self.failed(c.view)
+
+    def test_report_works_without_the_viewer(self):
+        for change in (lambda p: p.unlink(), lambda p: p.write_bytes(p.read_bytes() + b'\n')):
+            kit = self.copy()
+            change(kit / 'episode_view.py')
+            c = self.reported(release=self.d.Release(kit))
+            c.pick(self.names[2]), c.attest(True)
+            c.ask.answers = [str(self.dir / 'x.html')]
+            self.refuse(c.begin_view, 'отсутствует или изменён: episode_view.py', 'plan')
+            self.assertEqual(list(self.dir.iterdir()), [])
+
+    def test_lying_command(self):
+        c, a, b = self.reported(), self.names[3], self.names[5]
+        pages = {(n, p): self.good(c, n, p).encode() for n in (a, b) for p in ('plan', 'outcome')}
+        def receipt(args, data, name=None, phase=None, kit=NEW):
+            text = data.decode()
+            kept = text.split(v.BEGIN)[0] + text.split(v.END)[1]
+            return (f'Экран создан: {args[5]}\nID: {name or args[7]}\nФаза: {phase or args[9]}\nВерсия программы: {kit}\n'
+                    f'SHA-256 сохранённого экрана: {sha256(kept.encode()).hexdigest()}\nSHA-256 файла: {sha256(data).hexdigest()}\n')
+        def lie(phase, data, out=receipt, code=0):
+            def run(args, **kw):
+                if data is not None:
+                    Path(args[5]).write_bytes(data)
+                return subprocess.CompletedProcess(args, code, (out(args, data) if callable(out) else out).encode(), b'')
+            with patch.object(subprocess, 'run', run):
+                self.save(c, a, phase)
+        for phase in ('plan', 'outcome'):               # the double itself is honest, so the refusals below mean something
+            lie(phase, pages[a, phase])
+            self.assertTrue(c.view.startswith('Экран '), c.view)
+            (self.dir / 'экран.html').unlink()
+            page = pages[a, phase]
+            other = 'outcome' if phase == 'plan' else 'plan'
+            mark = page.index('SHA-256 экрана'.encode())
+            for label, args in (
+                    ('code 2', (page, receipt, 2)), ('code 3', (page, receipt, 3)), ('killed', (page, receipt, -9)), ('no file', (None, 'x')),
+                    ('silent', (page, '')), ('extra line', (page, lambda a, d: receipt(a, d) + 'ещё\n')),
+                    ('other path', (page, lambda a, d: receipt(a, d).replace(a[5], str(self.out)))),
+                    ('other ID in the receipt', (page, lambda a, d: receipt(a, d, name=b))),
+                    ('page of another ID', (pages[b, phase], receipt)), ('page of the other phase', (pages[a, other], receipt)),
+                    ('page changed after the receipt', (page.replace(b'</main>', b' </main>'), lambda a, d: receipt(a, page))),
+                    ('page changed with its receipt', (page.replace(b'</main>', b' </main>'), receipt)),
+                    ('page changed, only the file digest is new', (page.replace(b'</main>', b' </main>'), lambda a, d: receipt(a, page).replace(
+                        sha256(page).hexdigest(), sha256(d).hexdigest()))),
+                    ('notice digest changed', (page[:mark] + page[mark:].replace(b': ', b': 0', 1), receipt)),
+                    ('unchosen version', (page.replace(NEW.encode(), SAME.encode()), lambda a, d: receipt(a, d, kit=SAME))),
+                    ('two notices', (page.replace(v.BEGIN.encode(), v.BEGIN.encode() * 2), lambda a, d: receipt(a, page))),
+                    ('not text', (b'\xff', lambda a, d: receipt(a, page)))):
+                with self.subTest(label=label, phase=phase):
+                    lie(phase, *args)
+                    self.failed(c.view)
+        for error in (OSError('x'), subprocess.TimeoutExpired('x', 1), ValueError('x')):
+            with self.subTest(error=error), patch.object(subprocess, 'run', side_effect=error):
+                self.save(c, a, 'outcome')
+                self.failed(c.view, type(error).__name__)
+
+    def test_command_over_the_limit(self):
+        c = self.reported()
+        def run(args, **kw):
+            return CALLS([sys.executable, '-c', 'import time; time.sleep(30)'], **{**kw, 'timeout': .2})
+        start = time.monotonic()
+        with patch.object(subprocess, 'run', run):
+            self.save(c, self.names[2], 'plan')
+        self.assertLess(time.monotonic() - start, 10)
+        self.failed(c.view, 'TimeoutExpired')
+
+    def test_name_taken_during_the_run(self):
+        c, out = self.reported(), self.dir / 'экран.html'
+        with self.around(before=lambda: out.write_text('чужой')):
+            self.save(c, self.names[2], 'plan')
+        self.failed(c.view, 'не подтверждён, не считайте', [out])
+        self.assertEqual(out.read_text(), 'чужой')
+        out.unlink()
+        real = os.link
+        def link(a, b, **k):
+            if Path(b) == out:
+                out.write_text('чужой')
+            return real(a, b, **k)
+        with patch.object(os, 'link', link):            # after the last check, before the publication
+            self.save(c, self.names[2], 'plan')
+        self.failed(c.view, 'FileExistsError', [out])
+        self.assertEqual(out.read_text(), 'чужой')
+
+
+class Widget:
+    """Just enough of Tk to press what an operator can press."""
+    def __init__(self, parent=None, text='', command=None, variable=None, **kw):
+        self.options, self.command, self.variable, self.off = dict(text=text, **kw), command, variable, False
+        self.rows, self.chosen, self.bound, self.tabs, self.body = {}, (), None, [], ''
+
+    def nothing(self, *a, **k):
+        pass
+
+    pack = heading = column = title = protocol = nothing
+
+    def __setitem__(self, k, value):
+        self.options[k] = value
+
+    def __getitem__(self, k):
+        return self.options[k]
+
+    def state(self, flags):
+        self.off = 'disabled' in flags
+
+    def invoke(self):
+        if not self.off:
+            if self.variable:
+                self.variable.set(not self.variable.get())
+            self.command()
+
+    def add(self, tab, text):
+        self.tabs.append(text)
+
+    # Text
+    def delete(self, *what):
+        self.body = ''
+        self.rows = {k: x for k, x in self.rows.items() if k not in what}
+        self.chosen = tuple(x for x in self.chosen if x in self.rows)
+
+    def insert(self, where, what, iid=None, **kw):
+        if iid is None:
+            self.body = what
+        else:
+            self.rows[iid] = kw
+
+    # Treeview
+    def bind(self, event, call):
+        self.bound = call
+
+    def get_children(self):
+        return tuple(self.rows)
+
+    def selection(self):
+        return self.chosen
+
+    def selection_set(self, chosen):
+        self.chosen = tuple(chosen)
+        self.bound()                    # the real one reports its own changes too
+
+    def click(self, *names):
+        if self.options['selectmode'] != 'none':
+            self.selection_set(names)
+
+
+class Var:
+    def __init__(self, root, value):
+        self.value = value
+
+    def get(self):
+        return self.value
+
+    def set(self, value):
+        self.value = value
+
+
+class FakeWindow(Base):
+    def open(self, *answers):
+        root = Widget()
+        root.waiting = []
+        root.after = lambda ms, call: root.waiting.append(call)
+        root.destroy = lambda: setattr(root, 'gone', True)
+        ttk = types.SimpleNamespace(**dict.fromkeys(('Notebook', 'Frame', 'Label', 'Button', 'Checkbutton', 'Treeview'), Widget))
+        tk = types.ModuleType('tkinter')
+        tk.ttk, tk.Text, tk.BooleanVar = ttk, Widget, Var
+        with patch.dict(sys.modules, {'tkinter': tk, 'tkinter.ttk': ttk}):
+            return root, self.d.Window(root, self.release, Ask(*answers))
+
+    def wait(self, root):
+        end = time.monotonic() + 60
+        while root.waiting and time.monotonic() < end:
+            root.waiting.pop()()
+            time.sleep(.01)
+        self.assertEqual(root.waiting, [])
+
+    def test_operator_path(self):
+        root, w = self.open(str(self.history), True, str(self.kits[OLD]), True, str(self.kits[NEW]), True, str(self.out))
+        plan, outcome = w.views['plan'], w.views['outcome']
+        self.assertTrue(plan.off and outcome.off and not w.ids.rows)
+        self.assertEqual(w.viewed.body, self.d.NO_REPORT)
+        w.controls[0].invoke(), w.kits[OLD][0].invoke(), w.kits[NEW][0].invoke(), w.controls[1].invoke()
+        w.check.invoke()
+        w.start.invoke()
+        self.wait(root)
+        self.assertTrue(w.status.body.startswith('Отчёт создан.'), w.status.body)
+        # All IDs are offered, none is chosen, and one tick was spent on the report.
+        self.assertEqual((list(w.ids.rows), w.ids.selection()), (list(self.names.values()), ()))
+        w.view_check.invoke()
+        self.assertTrue(plan.off and outcome.off)
+        w.ids.click(self.names[3])
+        self.assertFalse(plan.off or outcome.off)
+        self.assertIn(self.names[3], w.texts['picked']['text'])
+        first, second = self.dir / 'план.html', self.dir / 'исход.html'
+        w.ask.answers = [str(first)]
+        plan.invoke()
+        plan.invoke(), outcome.invoke()                 # one run at a time
+        w.ids.click(self.names[5])
+        self.assertEqual(w.c.picked, self.names[3])
+        w.ask.answers = [None]
+        w.close()
+        self.assertIn('Дождитесь', w.ask.seen[-1])
+        self.wait(root)
+        self.assertTrue(w.viewed.body.startswith('Экран плана создан.'), w.viewed.body)
+        self.assertEqual((shown(first.read_text('utf-8')), second.exists()), ((), False))
+        self.assertTrue(plan.off and not w.closed.get())
+        w.view_check.invoke()
+        w.ask.answers = [str(second)]
+        outcome.invoke()
+        self.wait(root)
+        self.assertEqual(shown(second.read_text('utf-8')), TOTALS[3])
+        # A refused place is said aloud and leaves no former result on the screen.
+        w.view_check.invoke()
+        w.ask.answers = [str(second), None]
+        outcome.invoke()
+        self.assertIn('уже есть', w.ask.seen[-1])
+        self.assertEqual(w.viewed.body, self.d.NOT_YET)
+        w.kits[OLD][1].invoke()                         # another selection: the list and the choice are gone
+        self.assertEqual((w.ids.rows, w.ids.selection(), w.viewed.body), ({}, (), self.d.NO_REPORT))
+        self.assertTrue(plan.off and outcome.off)
+        w.close()
+        self.assertTrue(root.gone)
+
+    def test_thread_does_not_start(self):
+        root, w = self.open()
+        w.c = self.reported()
+        w.show()
+        w.ids.click(self.names[2])
+        w.c.attest(True)
+        w.show()
+        w.ask = w.c.ask
+        w.ask.answers = [str(self.dir / 'x.html')]
+        with patch('threading.Thread.start', side_effect=RuntimeError("can't start new thread")):
+            w.views['plan'].invoke()
+        self.assertEqual((w.c.busy, w.c.closed, root.waiting), (False, False, []))
+        self.failed(w.viewed.body, 'поток не запущен')
+
+
+if __name__ == '__main__':
+    sys.argv[:] = ARGV[:1] + ARGV[3:]
+    unittest.main(verbosity=2)
diff --git a/tools/scout-ui/test_history_cost_dialog.py b/tools/scout-ui/test_history_cost_dialog.py
index 40e84521ee96582b7d205ca4a19f147a5aa6a4d0..42c391bea2e631a674bbb258d7f6eedeff4c39a3 100644
--- a/tools/scout-ui/test_history_cost_dialog.py
+++ b/tools/scout-ui/test_history_cost_dialog.py
@@ -32,7 +32,7 @@ class Ask:
 
     folder = confirm = error = next
 
-    def new_file(self):
+    def new_file(self, title=''):
         return self.next('new file')
 
 
diff --git a/tools/scout-ui/verify.py b/tools/scout-ui/verify.py
index 3cd8b09b4a92c8b603ee0486c8235a77d987e7ee..8295fda635805bfc67aa2424238b12bafa9a79b6 100644
--- a/tools/scout-ui/verify.py
+++ b/tools/scout-ui/verify.py
@@ -87,7 +87,7 @@ elif step=='restart':
 elif step=='catalog':
     import json, subprocess
     # Starting the app must not load the manual tool.
-    assert not {'history_catalog','catalog_launch','history_page','history_report','history_cost_report','history_money','history_cost_dialog'} & set(sys.modules)
+    assert not {'history_catalog','catalog_launch','history_page','history_report','history_cost_report','history_money','history_cost_dialog','episode_view'} & set(sys.modules)
     profile=root/'Профиль'
     snapshot=app.inventory(profile)
     for args in ([],[str(profile)],[str(profile),'--closed']):
@@ -157,7 +157,7 @@ elif step=='catalog':
         class Ask:
             folders=[str(profile),str(root)]
             def folder(self,title): return self.folders.pop(0)
-            def new_file(self): return str(page)
+            def new_file(self,title=''): return str(page)
             def confirm(self,text): return True
         c=d.Controller(release,Ask())
         c.choose_profile(); c.add_kit(known[-1]); c.choose_out()
@@ -165,6 +165,14 @@ elif step=='catalog':
         c.attest(True)
         c.finish(c.work(c.begin()))
         assert c.status.startswith('Отчёт создан.') and page.is_file(), c.status
+        # Second tab: the saved plan of one record that this build confirmed.
+        assert c.listed, c.view
+        c.pick(next(r['id'] for r in answer['episodes'] if r['fit'] and r['record']=='целая'))
+        page=page.with_name('plan.html')
+        assert c.begin_view('plan') is None and not page.exists(), 'viewed without attestation'
+        c.attest(True)
+        c.finish_view(c.work_view(c.begin_view('plan')))
+        assert c.view.startswith('Экран плана создан.') and page.is_file(), c.view
     assert app.inventory(profile)==snapshot
 else:
     raise ValueError(step)
diff --git "a/tools/scout-ui/\320\236\321\202\321\207\321\221\321\202 \320\270\321\201\321\202\320\276\321\200\320\270\320\270.txt" "b/tools/scout-ui/\320\236\321\202\321\207\321\221\321\202 \320\270\321\201\321\202\320\276\321\200\320\270\320\270.txt"
index acf50821d37a386fb82817aba0d7c4068d9aa06c..d0e77dcc87206bbe1107ff38eac33d0a1f85440f 100644
--- "a/tools/scout-ui/\320\236\321\202\321\207\321\221\321\202 \320\270\321\201\321\202\320\276\321\200\320\270\320\270.txt"	
+++ "b/tools/scout-ui/\320\236\321\202\321\207\321\221\321\202 \320\270\321\201\321\202\320\276\321\200\320\270\320\270.txt"	
@@ -18,6 +18,9 @@ py -3 -I -B history_cost_report.py --out "ПАПКА_ДЛЯ_ОТЧЁТОВ\ра
 То же без набора путей
 Открой «Отчёт расходов.cmd». В окне выбери закрытую учебную папку, для каждого нужного SHA свою папку комплекта и новый файл. Окно покажет точный SHA и путь и попросит подтвердить. Поставь галочку, что все программы закрыты, и нажми «Создать отчёт». Галочка — твоё обещание, окно не видит чужие процессы. После любого изменения выбора и после каждого запуска она снимается. Успех появляется, только если совпали код 0, путь и SHA-256 нового файла. Отчёт сам не открывается. Окно выполняет ту же команду history_cost_report.py. Настоящая Windows не проверена.
 
+Один эпизод из этого отчёта
+После успешного отчёта открой вкладку «Просмотр эпизода» и выбери точный ID в списке. Поставь галочку и сохрани план в новый файл. Исход сохраняется отдельной кнопкой, с новой галочкой и в другой файл. Это сохранённые раньше экраны, нового расчёта нет. Если папка изменилась после отчёта, сначала создай отчёт заново. Окно файл не открывает, причину отказа пишет словами. Отказ — не ноль.
+
 Куда сохранять
 До проверки отчёта источники ограничены 25 000 объектами и глубиной 80.
 Папка для отчёта должна уже существовать, лежать вне учебной папки и вне комплектов и поддерживать жёсткие ссылки (обычно NTFS). Имя нужно новое, с окончанием .html. Существующий файл программа не заменяет.
~~~~~

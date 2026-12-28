# HQ-UI01-SCOUT-HISTORY-UNCOUNTED-ENTRIES · ответ

28.12.2026 · Светочка · состояние **answered** · запрос [№873](https://github.com/myenotshop/Crypto/pull/873)

- Голова ASK: ab356bb3a7f6cc8f813b0c51cc0f7e17d1a93256
- База кода: 1751d7f637f2ca1aed554c9e845876df09365af2

Для Стаса — каталог истории отвечал одинаково пустым списком и на новую папку, и на папку, где история не восстановилась. Предложенная правка показывает, что учёт под вопросом и почему, а посторонние объекты считает отдельно и не выдаёт за сделки или попытки. Проверено на учебных папках в Linux, в main не внесено.

## Вывод

Потеря видимости на базе подтверждена. Каталог перебирает только имена вида эпизода и молча пропускает отсутствующий раздел, файл на месте раздела и любое другое имя. Ниже diff: одно новое поле `accounting` в ответе с кодом 0. Списки `episodes` на всех 19 профилях совпали с базой по ID, состоянию и наличию `fit`.

## Критерии и опровержение

Записаны после чтения кода, до запуска опытов (SHA-256 файла 2a31b85dd7c1825cdc43090af6704d069a7f8eff754c73accc5fb6eb330e12c5). Запись «-до» Людочки не открывалась, видно было только её имя в списке файлов.

1. Пустая история, утраченные разделы и посторонние объекты дают разный ответ.
2. Неучтённое не попадает в `episodes`.
3. ID из нескольких разделов считается один раз.
4. Нет чужих имён и содержимого в выводе.
5. Проверенные записи и `fit` не меняются от соседних объектов.
6. Полнота не утверждается.
7. Источник не изменён, будущее не читалось, ремонта нет.
8. При коде 2 учёта нет.

Опровержение: если база уже различает случаи из пункта 1, правка не нужна. Этого не произошло.

## Что показали профили

Исходный профиль создан движком формата 39: план, результат, проверенный отказ по котировке. Везде код 0.

| Случай | База | С правкой |
|---|---|---|
| Нормальная история | 3 записи | те же, «расхождений не видно» |
| Разделов нет | пусто | «записей нет», возможные причины |
| Разделы есть, но пусты | пусто | «учёт под вопросом» |
| Все разделы стали файлами | пусто | «учёт под вопросом», «вместо раздела лежит файл» |
| Разделы переименованы «sessions (1)» | пусто | «учёт под вопросом», 2 посторонних рядом с разделами |
| Только незнакомое имя | пусто | «учёт под вопросом», посторонних 1 |
| Запись скопирована как «ID (1)» | запись исчезла молча | оставшиеся 2 записи, посторонних 2 |
| Незнакомое имя или остаток `.receipt-*` рядом с целыми | не видно | 3 записи без изменений, посторонних 1 |
| Нет sessions или нет receipts | записи «неполная» | то же и причина по разделу |
| Файл вместо disclosures | план без `fit`, причина скрыта | причина названа |
| Одиночный остаток | «неполная» | то же, общий статус «под вопросом» |
| Запись пропала отовсюду, пустой disclosures остался | не видно | «раскрытие начиналось, его след не найден» |
| desktop.ini в разделе | не видно | отдельный счёт, статус не портит |
| Раскрытие потеряно вместе с разделом disclosures | выглядит как план | **не обнаруживается**, см. ограничения |

## Почему так

- Код 0 сохранён: проверенные записи остаются полезными при соседнем мусоре. Обнулять их из-за постороннего файла значило бы терять проверенное. Код 2 без изменений означает «проверки не было», поля `accounting` в нём нет.
- Отсутствие одного `disclosures` нормально до первого раскрытия и тревогой не считается.
- `ids`, `other`, `system` — числа объектов в разделе, их нельзя складывать в попытки. Число записей только в `episodes`.
- Имена и содержимое посторонних объектов не выводятся, даны лишь числа и постоянные формулировки.
- desktop.ini, Thumbs.db и .DS_Store считаются системными, только если это обычные файлы. Папка с таким именем — посторонний объект.

## Проверки

Python 3.13.18, Linux, без сети в тестах.

| Проверка | Итог |
|---|---|
| test_accounting.py (новый) | 10 OK |
| test_history_catalog.py, комплекты 1c77623a и 8e65772b | 5 OK |
| test_snapshot_catalog.py | 11 OK |
| test_catalog_launch.py | 11 OK |
| test_package через unittest | 7 OK |
| build.py и package.py, настоящий ZIP | 7 этапов OK, 45 файлов, 44 записи в манифесте |
| 10 намеренных поломок правки | все пойманы новым тестом |
| 19 профилей на базе и с правкой | источник неизменен (байты и mtime), future=0, writes=0 |

Те же прежние наборы до правки прошли: 5, 11, 11, 7. `python3 test_package.py` без `-m unittest` ничего не запускает и завершается молча, это особенность базы.

Движок, 35 модулей, формат 39 и риск не затронуты: в diff нет файлов из `tools/enot-eval` и `tools/brain02`.

## Ограничения

- Полноту по самой папке доказать нельзя, внешнего перечня записей нет. Если раскрытие потеряно вместе с разделом `disclosures`, запись неотличима от нераскрытого плана, и каталог по-прежнему назовёт её совместимым планом. Об этом говорит постоянное поле `limit`. Закрыть это может только внешняя сверка с резервной копией или отдельный перечень.
- Вывод о пустом `disclosures` опирается на порядок действий движка. Обрыв ровно между созданием раздела и отметки даст тот же признак.
- Незнакомый объект внутри самого эпизода отражается, как и раньше, состоянием этой записи.
- Предпосылка `--closed` и предел из №846 прежние. Ссылки и особые файлы по-прежнему дают код 2.
- Windows, NTFS, Tk и реальные профили не проверялись. Остаток подписки из облака не виден, порог 90% проверить не могла.

## Воспроизведение

Дерево коммита после наложения dcca0a71ce80e5f6da698d2cac2b25c6f2dbb8cd, `tools/scout-ui` e048f4f7c547f3548f465ac2d9eb203d65875ec6. SHA-256 diff 66d7d4225c097626f5bfaac7a8b49988f4102c13b72b61762e668fdec05e3197, probe.py 55819843a9f31176cce050d5da5ef998a2c5820f329a2089752404ce1bbbe405.

```sh
# ANSWER — полный путь к этому файлу, W — новая пустая папка
python3 -I - "$ANSWER" "$W" <<'PY'
import re, sys
from pathlib import Path
s = Path(sys.argv[1]).read_bytes().decode()
for name, body in re.findall(r'^~~~~\w+ (\S+)\n(.*?)^~~~~$', s, re.S | re.M):
    (Path(sys.argv[2]) / name).write_bytes(body.encode())
PY
sha256sum "$W/fix.diff" "$W/probe.py"
for x in 1c77623a80fd95cccd00ab8ef4e0e7ec901e5157:old 8e65772b36f8008a801cc556d2917a1040e536ba:new; do
  mkdir "$W/${x#*:}"; git archive "${x%:*}" tools | tar x -C "$W/${x#*:}"; done
git worktree add --detach "$W/base" 1751d7f637f2ca1aed554c9e845876df09365af2
cd "$W/base/tools/scout-ui"
python3 -I -B "$W/probe.py" . "$W/new"            # база
git -C "$W/base" apply --index "$W/fix.diff"; git write-tree
python3 -I -B "$W/probe.py" . "$W/new"            # с правкой
python3 -B test_accounting.py
python3 -B test_history_catalog.py "$W/old" "$W/new"
python3 -B test_snapshot_catalog.py; python3 -B test_catalog_launch.py; python3 -B -m unittest test_package
python3 -B build.py "$W/Enot.html" && python3 -B package.py "$W/Enot.zip" "$W/Enot.html" TEST
```

SHA-256 файлов после правки:

```text
bbf46d1f27476f4be4b9b5eb90182c6cf565f4ef2d7231d0ed815b3f30b86151  tools/scout-ui/HISTORY-CATALOG.md
1a4d7c87a991117ae465bf50f7acaa1c9b591d9a2ba78126332e1fff45e0a1b2  tools/scout-ui/history_catalog.py
d2cdb5e82a946aa149a362d4b6cde2aa7ef4f7f818938680002329b755f1bf91  tools/scout-ui/test_accounting.py
30951a6296b4b0768fce987247432a59bed607d5fb8ddbe8b441f8c5c1986a78  tools/scout-ui/verify.py
aaff031715a7a8509f35703118433613bcc76ef307151c456b87a8654473399c  tools/scout-ui/Каталог истории.txt
```

## Точный diff к базе

~~~~diff fix.diff
diff --git a/tools/scout-ui/HISTORY-CATALOG.md b/tools/scout-ui/HISTORY-CATALOG.md
index dc0526a5007a9eb4233a73dc37a064625e84bce0..b2590c32886318d5edfb6c646eb99b041a43f5bf 100644
--- a/tools/scout-ui/HISTORY-CATALOG.md
+++ b/tools/scout-ui/HISTORY-CATALOG.md
@@ -4,6 +4,8 @@
 
 Результат JSON: идентификатор эпизода, структурная диагностика, проверка каждого явно указанного комплекта и единственный подходящий SHA (или null). Подтверждённый отказ — самостоятельная проверенная попытка, не сделка и не исход. Старые трёхполевые квитанции поддерживаются лишь там, где штатный reader полностью их принимает. Если комплект неизвестен, запись повреждена/неполна или чтение не подтверждено, результат не раскрывается. При нескольких разных SHA одного движка единственный SHA не выбирается. Ошибка чтения или изменение профиля снимают рекомендации.
 
+Поле `accounting` есть только при коде 0 и описывает, что осталось за пределами списка `episodes`. `status` — «расхождений не видно», «учёт под вопросом» или «записей нет»; `reasons` — причины. По каждому разделу `state` («есть», «нет», «не папка»), `ids` (объекты с именем эпизода), `other` (посторонние), `system` (файлы desktop.ini, Thumbs.db, .DS_Store, на статус не влияют); `other_in_root` — посторонние рядом с разделами. Это числа объектов, а не попыток: один эпизод виден в нескольких разделах, поэтому `ids` не складывать, число записей — `episodes`. Имена и содержимое посторонних объектов не выводятся. Отсутствие одного `disclosures` нормально до первого раскрытия, а существующий `disclosures` без записей — признак потери: программа создаёт его вместе с первой отметкой раскрытия. Полнота никогда не утверждается (`limit`): запись, исчезнувшая из всех разделов, и полностью потерянное раскрытие могут не оставить следа. Проверенные записи и `fit` от соседних объектов не меняются.
+
 Только временные тестовые профили до независимой проверки Windows/NTFS/Tk. Указать пути к двум доверенным распакованным комплектам:
 
 ```sh
@@ -12,6 +14,7 @@ python3 -I -B tools/scout-ui/history_catalog.py --closed TEMP_PROFILE \
   8e65772b36f8008a801cc556d2917a1040e536ba=NEW_KIT
 python3 -B tools/scout-ui/test_history_catalog.py OLD_KIT NEW_KIT
 python3 -B tools/scout-ui/test_snapshot_catalog.py
+python3 -B tools/scout-ui/test_accounting.py
 ```
 
 35 обязательных модулей проверяются по заранее сверенным отпечаткам из Git, копируются только их байты; исходный каталог программ не выполняется. В дочернем процессе Python до импорта включён audit guard записи/запуска процессов и сети, до чтения запрещено получение будущего. Это проверка поведения доверенного кода, не полноценная песочница. Ссылки, hard links и особые файлы отклоняются; временная область не может находиться внутри профиля. Чтение может менять системный atime, но не содержимое/квитанции.
diff --git a/tools/scout-ui/history_catalog.py b/tools/scout-ui/history_catalog.py
index 6432aa8c463739e7203e9d361572e9c479f96091..ca7354a4f1bce761023c7e2a42b46279622db31d 100644
--- a/tools/scout-ui/history_catalog.py
+++ b/tools/scout-ui/history_catalog.py
@@ -348,6 +348,52 @@ def inspect_copy(home, specs, temp_root):
     return rows
 
 
+SECTIONS = ('sessions', 'receipts', 'disclosures')
+SYSTEM = {'desktop.ini', 'thumbs.db', '.ds_store'}
+LIMIT = ('Полнота не доказывается: запись, исчезнувшая из всех разделов, или полностью потерянное '
+         'раскрытие могут не оставить следа в этой папке')
+
+
+def accounting(home, rows):
+    """Count what the episode list leaves out. Never names, contents or attempts."""
+    def split(folder, known):
+        found = dict(ids=0, other=0, system=0)
+        for p in folder.iterdir():
+            kind = ('ids' if known(p.name) else
+                    'system' if p.name.lower() in SYSTEM and p.is_file() else 'other')
+            found[kind] += 1
+        return found
+
+    root = split(home, lambda name: os.path.normcase(name) in SECTIONS)
+    sections, reasons = {}, []
+    for name in SECTIONS:
+        p = home / name
+        state = 'есть' if p.is_dir() else 'не папка' if p.exists() else 'нет'
+        sections[name] = dict(state=state, **(split(p, EPISODE.fullmatch) if state == 'есть'
+                                              else dict(ids=0, other=0, system=0)))
+    states = {name: s['state'] for name, s in sections.items()}
+    if 'не папка' in states.values():
+        reasons.append('вместо раздела лежит файл')
+    # The app creates disclosures only at the first reveal: its absence alone is normal.
+    if root['ids'] and 'нет' in (states['sessions'], states['receipts']):
+        reasons.append('нет раздела sessions или receipts')
+    if 'есть' in states.values() and not rows:
+        reasons.append('разделы есть, записей в них нет')
+    # A reveal creates the section and its claim together, so an empty one lost something.
+    if states['disclosures'] == 'есть' and not sections['disclosures']['ids']:
+        reasons.append('раздел disclosures без записей: раскрытие начиналось, его след не найден')
+    if root['other'] or any(s['other'] for s in sections.values()):
+        reasons.append('есть посторонние объекты, они не проверялись и не считаются записями')
+    if any(r.get('record') not in ('целая', 'проверенный отказ') for r in rows):
+        reasons.append('часть записей неполна, повреждена или не распознана')
+    status = 'учёт под вопросом' if reasons else 'расхождений не видно'
+    if not reasons and not rows:
+        status = 'записей нет'
+        reasons.append('разделов нет: новая папка, не та папка или история не восстановлена')
+    return dict(status=status, reasons=reasons, episodes=len(rows), sections=sections,
+                other_in_root=root['other'], limit=LIMIT)
+
+
 ATTESTED = 'caller_attested_closed_or_immutable_snapshot'
 
 def main(home, specs, *, closed=False):
@@ -368,11 +414,12 @@ def main(home, specs, *, closed=False):
             copy = private / 'profile'
             before = snapshot_scan(home, copy)
             rows = inspect_copy(copy, specs, private)
+            counted = accounting(copy, rows)
             same = snapshot_scan(home) == before
         if not same:
             return emit(2, unchanged=False, observed_same=False, episodes=[],
                         precondition=ATTESTED, error='Два наблюдения источника различаются')
-        return emit(0, unchanged=True, observed_same=True, episodes=rows,
+        return emit(0, unchanged=True, observed_same=True, episodes=rows, accounting=counted,
                     precondition=ATTESTED, snapshot_kind='private_copy_not_atomic')
     except (OSError, ValueError, RecursionError):
         return emit(2, unchanged=False, observed_same=None, episodes=[],
diff --git a/tools/scout-ui/test_accounting.py b/tools/scout-ui/test_accounting.py
new file mode 100644
index 0000000000000000000000000000000000000000..97c37db0b1fbc5a69ec3b747fd81abbc231816ce
--- /dev/null
+++ b/tools/scout-ui/test_accounting.py
@@ -0,0 +1,132 @@
+"""Completeness of the catalog answer on disposable profiles. Structure only, no kits, no network."""
+import contextlib
+import io
+import json
+from pathlib import Path
+import tempfile
+import unittest
+from unittest.mock import patch
+import history_catalog as c
+
+A, B = '20260101-000000-aaaaaaaaaa', '20260101-000001-bbbbbbbbbb'
+SECRET = 'SECRETNAME'
+
+
+class Accounting(unittest.TestCase):
+    def setUp(self):
+        tmp = tempfile.TemporaryDirectory()
+        self.addCleanup(tmp.cleanup)
+        self.home = Path(tmp.name) / 'profile'
+        self.home.mkdir()
+
+    def plan(self, name):
+        """A structurally whole plan; no reader is asked to certify it."""
+        stage = self.home / 'sessions' / name / 'plan'
+        stage.mkdir(parents=True)
+        (stage / 'x').write_bytes(b'x')
+        anchors = self.home / 'receipts' / name
+        anchors.mkdir(parents=True)
+        (anchors / 'plan').write_bytes(c.canon(['0' * 64, None, c.tree(stage), name]))
+
+    def ask(self):
+        before = c.tree(self.home, True)
+        stream = io.StringIO()
+        with contextlib.redirect_stdout(stream):
+            self.assertEqual(c.main(self.home, [], closed=True), 0)
+        self.assertEqual(c.tree(self.home, True), before)
+        self.assertNotIn('SECRET', stream.getvalue())
+        out = json.loads(stream.getvalue())
+        self.assertEqual(out['accounting']['episodes'], len(out['episodes']))
+        self.assertEqual(out['accounting']['limit'], c.LIMIT)
+        return out['accounting'], out['episodes']
+
+    def doubt(self, text):
+        got, rows = self.ask()
+        self.assertEqual(got['status'], 'учёт под вопросом')
+        self.assertTrue(any(text in r for r in got['reasons']), got)
+        return got, rows
+
+    def test_no_sections(self):
+        self.assertEqual(self.ask()[0]['status'], 'записей нет')
+
+    def test_whole_history_without_disclosures_and_no_double_count(self):
+        self.plan(A)
+        self.plan(B)
+        got, rows = self.ask()
+        self.assertEqual((got['status'], got['reasons'], got['episodes']), ('расхождений не видно', [], 2))
+        self.assertEqual([got['sections'][x]['ids'] for x in c.SECTIONS], [2, 2, 0])
+        self.assertEqual(got['sections']['disclosures']['state'], 'нет')
+
+    def test_empty_sections_are_not_a_new_folder(self):
+        for x in c.SECTIONS:
+            (self.home / x).mkdir()
+        self.doubt('записей в них нет')
+
+    def test_empty_disclosures_beside_whole_history(self):
+        self.plan(A)
+        (self.home / 'disclosures').mkdir()
+        got, rows = self.doubt('раскрытие начиналось')
+        self.assertEqual((len(got['reasons']), rows[0]['record']), (1, 'целая'))
+
+    def test_section_is_a_file(self):
+        self.plan(A)
+        for x in c.SECTIONS:
+            with self.subTest(section=x):
+                p, aside = self.home / x, self.home.parent / x
+                if p.exists():
+                    p.rename(aside)
+                p.write_text(SECRET)
+                got, _ = self.doubt('вместо раздела')
+                self.assertEqual(got['sections'][x], dict(state='не папка', ids=0, other=0, system=0))
+                p.unlink()
+                if aside.exists():
+                    aside.rename(p)
+
+    def test_missing_section_and_single_leftover(self):
+        self.plan(A)
+        (self.home / 'receipts').rename(self.home.parent / 'gone')
+        got, rows = self.doubt('нет раздела')
+        self.assertEqual([r['record'] for r in rows], ['неполная'])
+        (self.home / 'receipts').mkdir()
+        self.doubt('неполна')
+
+    def test_unknown_entries_are_counted_not_promoted(self):
+        self.plan(A)
+        clean = self.ask()[1]
+        for place in (self.home, *(self.home / x for x in c.SECTIONS[:2])):
+            for name in (SECRET, A + ' (1)', A.upper(), '.receipt-abcdefgh'):
+                with self.subTest(place=place.name, name=name):
+                    p = place / name
+                    p.mkdir()
+                    got, rows = self.doubt('посторонние')
+                    self.assertEqual(rows, clean)
+                    self.assertEqual(got['other_in_root'] + sum(s['other'] for s in got['sections'].values()), 1)
+                    p.rmdir()
+
+    def test_renamed_sections(self):
+        self.plan(A)
+        for x in c.SECTIONS[:2]:
+            (self.home / x).rename(self.home / (x + ' (1)'))
+        got, rows = self.doubt('посторонние')
+        self.assertEqual((rows, got['other_in_root']), ([], 2))
+
+    def test_system_files_only_when_regular(self):
+        self.plan(A)
+        for name in ('desktop.ini', 'Thumbs.db', '.DS_Store'):
+            (self.home / 'sessions' / name).write_text(SECRET)
+        got, _ = self.ask()
+        self.assertEqual((got['status'], got['sections']['sessions']['system']), ('расхождений не видно', 3))
+        (self.home / 'receipts' / 'desktop.ini').mkdir()
+        self.doubt('посторонние')
+
+    def test_refusal_has_no_accounting(self):
+        stream = io.StringIO()
+        with patch.object(c, 'accounting', side_effect=OSError('read')), contextlib.redirect_stdout(stream):
+            self.assertEqual(c.main(self.home, [], closed=True), 2)
+        out = json.loads(stream.getvalue())
+        self.assertNotIn('accounting', out)
+        self.assertEqual(out['episodes'], [])
+
+
+if __name__ == '__main__':
+    unittest.main(verbosity=2)
diff --git a/tools/scout-ui/verify.py b/tools/scout-ui/verify.py
index 10990de98ffb1da92d4de3733885d11685b0df32..dffcba8fbd426a8abb795229a68a8d4de0f598bd 100644
--- a/tools/scout-ui/verify.py
+++ b/tools/scout-ui/verify.py
@@ -119,7 +119,13 @@ elif step=='catalog':
     plain=call(root/'history_catalog.py','--closed',str(profile),spec)
     run=call(launcher,'--closed',str(profile),spec)
     assert (run.returncode,run.stdout)==(plain.returncode,plain.stdout)==(0,plain.stdout), run.stderr
-    assert any(row['fit'] for row in json.loads(run.stdout.decode('utf-8'))['episodes'])
+    answer=json.loads(run.stdout.decode('utf-8'))
+    assert any(row['fit'] for row in answer['episodes'])
+    # The profile holds damaged and half-lost records plus two desktop.ini files.
+    counted=answer['accounting']
+    assert counted['status']=='учёт под вопросом' and counted['episodes']==len(answer['episodes'])
+    assert [counted['sections'][x]['system'] for x in ('sessions','receipts')]==[1,1]
+    assert not counted['other_in_root'] and not any(x['other'] for x in counted['sections'].values())
     # A changed kit must be refused before its catalog runs (disposable copy).
     import shutil, tempfile
     with tempfile.TemporaryDirectory() as tmp:
diff --git a/tools/scout-ui/Каталог истории.txt b/tools/scout-ui/Каталог истории.txt
index 704e5365e366f5f9176f0bcf5b37bd3cff23d60c..0e4cbf791afcfd957cf6da296e5cc171f96e893f 100644
--- a/tools/scout-ui/Каталог истории.txt	
+++ b/tools/scout-ui/Каталог истории.txt	
@@ -16,6 +16,9 @@ py -3 -I -B -X utf8 catalog_launch.py --closed "УЧЕБНАЯ_ПАПКА" 1c776
 
 Ответ (JSON UTF-8, даже при перенаправлении в файл)
 fit — SHA единственного комплекта, который подтвердил запись. null — записи не назначен ни один комплект, причина в поле why. Запись при этом не меняй и не удаляй.
+accounting — всё ли в папке учтено. «расхождений не видно»: всё, что лежит в разделах, есть в списке. «учёт под вопросом»: часть папок не восстановлена, записи неполны или рядом лежит постороннее, причины в reasons. «записей нет»: разделов нет совсем, проверь, та ли папка указана.
+other — сколько посторонних объектов. Это не сделки и не попытки, каталог их не открывал и имён не показывает. Не удаляй их, сначала сверь с резервной копией.
+Даже «расхождений не видно» не доказывает полноту. Если запись исчезла из всех трёх папок сразу или раскрытие потеряно целиком, каталог может этого не увидеть.
 Код 2 и пустой список — проверки не было или папка изменилась. Закрой программы и повтори.
 kit_not_verified в поле precondition — файлы комплекта не совпали с манифестом, каталог не запускался и папку истории никто не читал. Распакуй архив заново в новую папку.
 Другая ошибка без ответа JSON — тоже отказ, результата нет.
~~~~

## Матрица профилей

~~~~python probe.py
"""probe.py CATALOG_DIR NEW_KIT : матрица синтетических профилей, вывод одинаков для базы и правки."""
import json, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
cat, kit = (Path(x).resolve() for x in sys.argv[1:3])
sys.path.insert(0, str(cat))
import history_catalog as c
NEW = '8e65772b36f8008a801cc556d2917a1040e536ba'
src = (cat / 'test_history_catalog.py').read_text(encoding='utf-8')
MAKE = re.search(r"MAKE = r'''(.*?)'''", src, re.S)[1]
S3 = ('sessions', 'receipts', 'disclosures')
def edit(op):
    def f(h, ids):
        p, r, q = (ids[k] for k in ('plan', 'result', 'quote'))
        if op == 'empty_dirs':
            for x in S3: shutil.rmtree(h/x); (h/x).mkdir()
        elif op == 'no_sections': [shutil.rmtree(h/x) for x in S3]
        elif op.startswith('no_'): shutil.rmtree(h/op[3:])
        elif op == 'only_disclosures': shutil.rmtree(h/'sessions'); shutil.rmtree(h/'receipts')
        elif op == 'all_files':
            for x in S3: shutil.rmtree(h/x); (h/x).write_text('SECRET')
        elif op == 'receipts_file': shutil.rmtree(h/'receipts'); (h/'receipts').write_text('SECRET')
        elif op == 'disclosures_file': shutil.rmtree(h/'disclosures'); (h/'disclosures').write_text('SECRET')
        elif op == 'single_leftover': shutil.rmtree(h/'sessions'/p)
        elif op == 'copy_name': (h/'sessions'/p).rename(h/'sessions'/(p+' (1)')); (h/'receipts'/p).rename(h/'receipts'/(p+' (1)'))
        elif op == 'only_foreign':
            for x in S3: shutil.rmtree(h/x); (h/x).mkdir()
            (h/'sessions'/'SECRETNAME').mkdir()
        elif op == 'foreign': (h/'sessions'/'SECRETNAME').mkdir(); (h/'sessions'/'SECRETNAME'/'x').write_text('SECRET')
        elif op == 'temp_receipt': (h/'receipts'/'.receipt-abcdefgh').mkdir()
        elif op == 'renamed_section': (h/'sessions').rename(h/'sessions (1)'); (h/'receipts').rename(h/'receipts (1)'); shutil.rmtree(h/'disclosures')
        elif op == 'desktop_ini': (h/'sessions'/'desktop.ini').write_text('SECRET')
        elif op == 'whole_id_gone': [shutil.rmtree(h/x/r) for x in S3]
        elif op == 'reveal_lost': # раскрытие сделано, от него ничего не восстановлено
            shutil.rmtree(h/'disclosures'); shutil.rmtree(h/'sessions'/r/'outcome')
            for n in ('outcome', 'started'): (h/'receipts'/r/n).unlink()
    return f
OPS = '''normal empty_dirs no_sections no_sessions no_receipts no_disclosures only_disclosures all_files receipts_file
disclosures_file single_leftover copy_name only_foreign foreign temp_receipt renamed_section desktop_ini whole_id_gone reveal_lost'''.split()
with tempfile.TemporaryDirectory() as t:
    t = Path(t); base = t/'base'; ids = {}
    for op in ('plan', 'result', 'quote'):
        ids[op] = subprocess.run([sys.executable, '-I', '-B', '-c', MAKE, str(kit), str(base), op],
                                 capture_output=True, text=True, check=True).stdout.strip()
    back = {v: k for k, v in ids.items()}
    def go(op):
        h = t/op; shutil.copytree(base, h); edit(op)(h, ids)
        was = c.tree(h, True)
        r = subprocess.run([sys.executable, '-I', '-B', str(cat/'history_catalog.py'), '--closed', str(h), f'{NEW}={kit}'], capture_output=True)
        o = json.loads(r.stdout.decode())
        assert c.tree(h, True) == was and b'SECRET' not in r.stdout + r.stderr and b'(1)' not in r.stdout, op
        assert all(k['raw']['future'] == k['raw']['writes'] == 0 for e in o['episodes'] for k in e['kits'])
        return op, r.returncode, {back[e['id']]: e['record']+('+' if e['fit'] else '-') for e in o['episodes']}, o.get('accounting')
    with ThreadPoolExecutor(3) as pool:
        for op, rc, eps, acc in pool.map(go, OPS):
            print(f'{op:17} rc={rc} {json.dumps(eps, ensure_ascii=False)}')
            if acc: print('   ', acc['status'], '|', '; '.join(acc['reasons']), '|', json.dumps(acc['sections'], ensure_ascii=False), 'root', acc['other_in_root'])
~~~~

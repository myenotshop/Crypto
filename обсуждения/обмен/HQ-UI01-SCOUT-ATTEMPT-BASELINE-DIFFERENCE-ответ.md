# HQ-UI01-SCOUT-ATTEMPT-BASELINE-DIFFERENCE · ответ

28.12.2026 · Светочка · состояние **answered** · запрос [№883](https://github.com/myenotshop/Crypto/pull/883)

- Голова ASK: 1be1be6b45af7f0770c0661015914b76b8461b27
- База кода: 049b6ad0dceedfdd5bed7a9d472aa70da92fd181

Для Стаса — если есть резервная копия истории, теперь можно увидеть, каких записей не хватает в восстановленной папке и где раскрытый результат снова выглядит как план. Сверка только показывает отличия, она ничего не чинит и не решает, какая копия верная. Проверено на учебных папках в Linux, в main не внесено.

## Вывод

Предложена отдельная лабораторная утилита `history_compare.py`. Она дважды вызывает существующий каталог без его изменения и сопоставляет ответы по ID. Полная потеря раскрытия, которую каталог по одной папке не видит, при наличии контрольной копии показана как `result→plan`.

## Критерии и опровержение

Записаны после чтения кода, до написания утилиты и опытов (SHA-256 файла 850c79cd554d886b80fb169543d2a613c05a88446dde20b69b76934a8bd3a8bf).

1. Роли названы явно, закрытость каждого источника подтверждена отдельно, иначе пути не читаются.
2. Пропавший ID и результат, ставший планом, видны; при обмене ролей отличие зеркально.
3. Стадия и уверенность раздельны: неоднозначный SHA не выбирается и не скрывает смену стадии.
4. Неподтверждённая, неполная и повреждённая запись не получает стадию.
5. Код 2, неизвестный комплект или изменение источника: сводки нет.
6. Временные файлы не создаются ни в одном из источников; один источник дважды не принимается.
7. Одинаковое наблюдение не называется одинаковыми байтами или полнотой.

Опровержение: если `fit`, `record` или счётчики двух ответов каталога уже однозначно показывают потерю, утилита не нужна.

**Проверка на базе, утилита не участвует.** В контрольной копии план P и результат R. В восстановленной нет P, а R потерял все следы раскрытия.

| Поле каталога | Контрольная | Восстановленная |
|---|---|---|
| статус | расхождений не видно | расхождений не видно |
| план / результат | 1 / 1 | 1 / 0 |
| R: `record` и `fit` | целая, есть | целая, есть |
| R: `detail` | result | plan |

Опровержение не подтвердилось, но частично верно: внимательный человек может найти отличие вручную по списку ID и полю `detail`. Число планов при этом совпало, хотя P исчез. Ответ с кодом 2 содержит пустой список, и ручное сравнение приняло бы его за пропажу всего. Утилита закрывает эти две ловушки, а не открывает новые данные.

## Что показывает сверка

| Случай | Ответ |
|---|---|
| Неизменная копия: план, результат, отказ | 3 общих ID, каждый один раз, «видимых отличий нет» |
| Пропал целый ID плана, результата или отказа | `only_reference` со стадией; при обмене ролей `only_current` |
| Потеряны все следы раскрытия | `stage_differs`, `result→plan`; при обмене ролей `plan→result` |
| То же, подходят два SHA | `stage_differs`, `ambiguous`, оба SHA в `candidates` |
| То же, комплект не подтверждает запись | `evidence_differs`, стадии нет, отдельно подсказка по папкам |
| Нет одного раздела результата | `evidence_differs`, `incomplete`, стадии нет |
| Испорчена квитанция плана | `evidence_differs`, `damaged` |
| Испорчена квитанция отказа | `evidence_differs`, `unconfirmed`: каталог такой отказ не опознаёт |
| Та же стадия, другая уверенность, другой SHA или вид отказа | `evidence_differs` (вид отказа и SHA проверены на построенных строках) |
| Посторонний объект | отличием не считается, имя не выводится, учёт этой копии «под вопросом» |
| Обе папки пусты | «сравнивать нечего» |
| Код 2 любого источника, ссылка внутри, чужой комплект | код 2, только причина |
| Источники совпадают или вложены, TEMP внутри любого из них | код 2 |

Код 0 означает, что сверка выполнена, а не что отличий нет.

## Почему так

- Два флага, `--closed-reference` и `--closed-current`. Общий флаг не показал бы, что закрыты обе папки, а перепутанные роли меняют направление отличия.
- Каталог проверяет, что TEMP не внутри его профиля, но о второй папке не знает. Без отдельной проверки чтение одной копии создало бы временные файлы в другой.
- Если комплект изменился между двумя чтениями, все записи одной стороны стали бы неподтверждёнными. Это ложное отличие, поэтому код 2.
- Обе папки обходятся ещё раз до и после обоих чтений. Так замечено изменение контрольной копии, пока читалась восстановленная.

## Проверки

Python 3.13.18, Linux, тесты без сети.

| Проверка | Итог |
|---|---|
| test_history_compare.py (новый), также на чистой базе с diff | 19 OK |
| test_accounting / test_history_catalog / test_snapshot_catalog / test_catalog_launch | 12 / 5 / 11 / 11 OK |
| test_package | 7 OK |
| build.py и package.py | этапы OK, 45 файлов, состав ZIP прежний |
| 13 намеренных поломок | пойманы все |

Первый прогон поймал 12 из 13: отказ по неизвестному комплекту прикрывала вторая проверка. Тест усилен, эта поломка повторена и поймана; остальные 12 после усиления не повторялись, их тесты не менялись. Прежние наборы, кроме test_package, выполнены до последней правки теста и документации; код с тех пор не менялся.

Все вызовы сверки через общий помощник тестов подтверждают неизменность обеих папок по байтам и mtime. `history_catalog.py`, 35 модулей, формат 39, риск и main не затронуты.

## Ограничения

- Отличие не доказывает удаление, потерю или виновника. Контрольная копия сама может быть неполной: чего нет в обеих папках, сверка не покажет.
- `same` не сравнивает содержимое (`content: not_compared`). Две разные записи с одним ID, стадией и SHA выглядят одинаково.
- Атомарности нет, папки читаются по очереди. Повторный обход может пропустить изменение, сделанное и отменённое между обходами, правку уже пройденного файла и запись через mmap. Опора — закрытые источники, флаг это не доказывает.
- Если reader не ответил вовремя, запись станет `unconfirmed`. Возможное ложное отличие стадии не получит, но `evidence_differs` появится.
- Утилита себя не сверяет, в ZIP и `catalog_launch.py` не входит. Включать ли её туда, решать отдельно.
- Windows, NTFS, Tk и реальные профили не проверялись. Остаток подписки из облака не виден, порог 90% проверить не могла.

## Воспроизведение

Дерево коммита после наложения 5129a34f558acf5bb8aeeb8e275eb9ea170e3fd4, `tools/scout-ui` d7306903c1340eb535e0482295c22328e4a36122.

```sh
# ANSWER — полный путь к этому файлу, W — новая пустая папка, запуск из клона
python3 -I - "$ANSWER" "$W" <<'PY'
import re, sys
from pathlib import Path
s = Path(sys.argv[1]).read_bytes().decode()
for name, body in re.findall(r'^~~~~\w+ (\S+)\n(.*?)^~~~~$', s, re.S | re.M):
    (Path(sys.argv[2]) / name).write_bytes(body.encode())
PY
sha256sum "$W"/fix.diff "$W"/*.py
for x in 1c77623a80fd95cccd00ab8ef4e0e7ec901e5157:old 8e65772b36f8008a801cc556d2917a1040e536ba:new; do
  mkdir "$W/${x#*:}"; git archive "${x%:*}" tools | tar x -C "$W/${x#*:}"; done
git worktree add --detach "$W/base" 049b6ad0dceedfdd5bed7a9d472aa70da92fd181
cd "$W/base/tools/scout-ui"
python3 -I -B "$W/probe.py" . "$W/new"            # база
git -C "$W/base" apply --index "$W/fix.diff"; git write-tree
python3 -B test_history_compare.py "$W/old" "$W/new"
python3 -B "$W/mutate.py" . "$W/old" "$W/new"     # несколько минут
python3 -B test_accounting.py; python3 -B test_history_catalog.py "$W/old" "$W/new"
python3 -B test_snapshot_catalog.py; python3 -B test_catalog_launch.py; python3 -B -m unittest test_package
python3 -B build.py "$W/Enot.html" && python3 -B package.py "$W/Enot.zip" "$W/Enot.html" TEST
```

SHA-256:

```text
5065c6f71ccf580784e57b3e4815166bedee52da23c734f645a595cc7b5de62d  fix.diff
a04f53b56baedaf298bf4efd530cf4bde7269d7ae58e135729766681e1ad166f  probe.py
4e36a9eafb26904c1ad9f26a91be623b9dbec908a63b39c39122aa7ef6538d26  mutate.py
6ad19e5e202f7e494e5703d39759c6464a28eadc789c4df4ea920f392ad33127  tools/scout-ui/HISTORY-CATALOG.md
50457da555857a07fa94a391aa8dc859def9786b41b8c2dff02e8c1ebe5d2d4e  tools/scout-ui/history_compare.py
afc6d033a93df8a32d6c06bc764ec0a143c641cbbfbb75d78ad63319ea6dafa8  tools/scout-ui/test_history_compare.py
```

## Точный diff к базе

~~~~diff fix.diff
diff --git a/tools/scout-ui/HISTORY-CATALOG.md b/tools/scout-ui/HISTORY-CATALOG.md
index 64c07f0649aaec1608bce0bbe7ce27a9e5ca4496..fc22724305e2fb03ba6eaa9c246605e627c7ba74 100644
--- a/tools/scout-ui/HISTORY-CATALOG.md
+++ b/tools/scout-ui/HISTORY-CATALOG.md
@@ -28,3 +28,16 @@ python3 -B tools/scout-ui/test_accounting.py
 Каталог входит в тестовый ZIP как отдельная ручная утилита, инструкция — «Каталог истории.txt». В комплекте его запускает `catalog_launch.py` после сверки манифеста. Ему нужен хотя бы один `SHA=KIT`; прямой вызов каталога без комплектов остаётся диагностическим. Настоящие профили и Windows/NTFS/Tk пока не проверены.
 
 CLI всегда отдаёт JSON в UTF-8 независимо от исходной кодировки stdout (в том числе при перенаправлении в файл). Код 2 без флага сохраняется при cp1252, ASCII и других проверенных кодировках. Для сценариев, где вывод читает другой процесс, декодировать именно UTF-8; проверка реальной Windows-консоли открыта.
+
+## Сверка с явной контрольной копией (лаборатория, не в ZIP)
+
+`history_compare.py` дважды вызывает этот каталог и сравнивает видимые ID и стадии. Роль и закрытость каждого источника указываются отдельно:
+
+```sh
+python3 -I -B tools/scout-ui/history_compare.py --closed-reference BACKUP --closed-current RESTORED SHA=KIT [SHA=KIT ...]
+python3 -B tools/scout-ui/test_history_compare.py OLD_KIT NEW_KIT
+```
+
+`only_reference` и `only_current` — ID, видимые лишь в одном источнике. В `common` поле `observed`: `stage_differs` (стадии опознаны с обеих сторон и различаются, направление в `stages`), `evidence_differs` (различаются подтверждение, причина или подходящие комплекты), `same`. `stage` даёт только штатный reader; `structure` — непроверенная подсказка по папкам. При нескольких подходящих SHA `confidence:ambiguous`, все они в `candidates`, один не выбирается. Код 0 означает, что сверка выполнена, а не что отличий нет. При коде 2 сводки нет.
+
+Отличие не доказывает удаление и не называет верную копию. `same` не означает одинаковые байты или полноту. Источники читаются последовательно, атомарного снимка двух папок нет; повторный обход замечает не всякое изменение, поэтому обе аттестации обязательны.
diff --git a/tools/scout-ui/history_compare.py b/tools/scout-ui/history_compare.py
new file mode 100644
index 0000000000000000000000000000000000000000..31dc1f25ea0f006a888b726bbdbf079f1b3b3f18
--- /dev/null
+++ b/tools/scout-ui/history_compare.py
@@ -0,0 +1,114 @@
+"""Read-only comparison of two explicitly named history copies: visible IDs and stages.
+
+Two sequential catalog observations, not a transaction. A difference is not a
+proven deletion and equality is not proven completeness. Nothing is chosen,
+merged, restored or written to either source. Laboratory tool, not in the ZIP.
+"""
+import contextlib, importlib.util, io, json, os, sys
+from pathlib import Path
+
+_spec = importlib.util.spec_from_file_location('history_catalog', Path(__file__).with_name('history_catalog.py'))
+c = importlib.util.module_from_spec(_spec)
+_spec.loader.exec_module(c)
+
+ROLES = ('reference', 'current')
+STAGES = {'совместимый план': 'plan', 'проверенный результат': 'result', 'проверенный отказ': 'refusal'}
+BROKEN = {'повреждённая': 'damaged', 'неполная': 'incomplete'}
+LIMIT = ('Сравнены только видимые ID и стадии двух последовательных наблюдений. Отличие не доказывает удаление, '
+         'потерю или причину. Контрольная копия сама может быть неполной. Одинаковое наблюдение не доказывает '
+         'полноту или одинаковое содержимое')
+
+
+class Refused(Exception):
+    pass
+
+
+def view(row):
+    """What one catalog row supports. A stage needs reader evidence; structure is only a hint."""
+    fits = [k for k in row['kits'] if k['state'] in STAGES]
+    stages = {STAGES[k['state']] for k in fits}
+    whole = row['record'] == 'целая'
+    return dict(stage=stages.pop() if len(stages) == 1 else None,
+                confidence='ambiguous' if len(fits) > 1 else 'confirmed' if fits
+                else BROKEN.get(row['record'], 'unconfirmed'),
+                structure=row['detail'] if whole else None,
+                reason=None if whole or fits else row['detail'],
+                refusal=sorted({k['raw']['refusal'] for k in fits if k['raw']['refusal']}),
+                candidates=sorted(k['sha'] for k in fits))
+
+
+def compare(reference, current):
+    old, new = ({r['id']: view(r) for r in rows} for rows in (reference, current))
+    if len(old) != len(reference) or len(new) != len(current):
+        raise Refused('Повторный ID в ответе каталога')
+    common = []
+    for name in sorted(old.keys() & new.keys()):
+        a, b = old[name], new[name]
+        moved = a['stage'] and b['stage'] and a['stage'] != b['stage']
+        common.append(dict(id=name, observed='stage_differs' if moved else 'evidence_differs' if a != b else 'same',
+                           stages=f"{a['stage']}→{b['stage']}" if moved else None, reference=a, current=b))
+    return dict(only_reference=[dict(id=n, **old[n]) for n in sorted(old.keys() - new.keys())],
+                only_current=[dict(id=n, **new[n]) for n in sorted(new.keys() - old.keys())],
+                common=common)
+
+
+def observe(role, home, specs):
+    stream = io.StringIO()
+    with contextlib.redirect_stdout(stream):
+        code = c.main(home, specs, closed=True)
+    out = json.loads(stream.getvalue())
+    if code != 0 or out['observed_same'] is not True:
+        raise Refused(f'Источник {role} не проверен или изменился')
+    # A kit lost between the two observations would look like lost evidence.
+    if any(k['state'] == 'комплект не опознан' for r in out['episodes'] for k in r['kits']):
+        raise Refused('Комплект изменился во время сверки')
+    return out
+
+
+def run(paths, specs):
+    if not specs or any(c.load_kit(s)[1] is None for s in specs):
+        raise Refused('Нужны только опознанные комплекты SHA=KIT')
+    homes = [c.checked_root(p) for p in paths]
+    a, b = homes
+    if os.path.samefile(a, b) or a in b.parents or b in a.parents:
+        raise Refused('Источники совпадают или вложены друг в друга')
+    for home in homes:
+        c.temp_workspace(home)  # The catalog checks only its own source, not the other one.
+    before = [c.snapshot_scan(h) for h in homes]
+    seen = [observe(role, h, specs) for role, h in zip(ROLES, homes)]
+    if [c.snapshot_scan(h) for h in homes] != before:
+        raise Refused('Источник изменился между наблюдениями')
+    found = compare(*(s['episodes'] for s in seen))
+    differs = found['only_reference'] or found['only_current'] or any(x['observed'] != 'same' for x in found['common'])
+    return dict(status='есть видимые отличия' if differs else 'видимых отличий нет' if found['common']
+                else 'сравнивать нечего: видимых записей нет', **found,
+                counts=dict(only_reference=len(found['only_reference']), only_current=len(found['only_current']),
+                            **{k: sum(x['observed'] == k for x in found['common'])
+                               for k in ('same', 'stage_differs', 'evidence_differs')}),
+                structure={role: {k: s['accounting'][k] for k in ('status', 'reasons', 'episodes')}
+                           for role, s in zip(ROLES, seen)},
+                content='not_compared', atomic=False, limit=LIMIT)
+
+
+def main(args):
+    def emit(code, **values):
+        print(json.dumps(values, ensure_ascii=False, indent=1))
+        return code
+
+    # Each source is named and attested by its own flag, before any path lookup.
+    if (len(args) < 5 or args[0] != '--closed-reference' or args[2] != '--closed-current'
+            or any(not x.strip() or x.startswith('-') for x in (args[1], args[3], *args[4:]))):
+        return emit(2, status='отказ', precondition='not_attested',
+                    error='usage: history_compare.py --closed-reference DIR --closed-current DIR SHA=KIT [SHA=KIT ...]')
+    try:
+        return emit(0, precondition=c.ATTESTED, **run((args[1], args[3]), args[4:]))
+    except Refused as error:
+        reason = str(error)
+    except (OSError, ValueError, RecursionError):
+        reason = 'Источник недоступен, изменился или не подходит для безопасного чтения'
+    return emit(2, status='отказ', precondition=c.ATTESTED, error=reason)
+
+
+if __name__ == '__main__':
+    sys.stdout.reconfigure(encoding='utf-8', errors='backslashreplace')
+    raise SystemExit(main(sys.argv[1:]))
diff --git a/tools/scout-ui/test_history_compare.py b/tools/scout-ui/test_history_compare.py
new file mode 100644
index 0000000000000000000000000000000000000000..eb4803a03d776bacfa393fa386adcb6b7aad29a8
--- /dev/null
+++ b/tools/scout-ui/test_history_compare.py
@@ -0,0 +1,262 @@
+"""Comparison of two disposable histories with real verified kits. Synthetic only, no network.
+
+python3 -B test_history_compare.py OLD_KIT NEW_KIT
+"""
+import contextlib, io, json, os, shutil, subprocess, sys, tempfile, unittest
+from pathlib import Path
+from unittest.mock import patch
+import history_compare as h
+import test_history_catalog as t   # reads the two kit paths from argv
+
+c = h.c
+SPEC = f'{t.NEW}={t.NEW_PATH}'
+
+
+class Compare(unittest.TestCase):
+    @classmethod
+    def setUpClass(cls):
+        cls.tmp = tempfile.TemporaryDirectory()
+        cls.addClassCleanup(cls.tmp.cleanup)
+        root = Path(cls.tmp.name)
+        _, data = c.load_kit(SPEC)
+        for name, raw in data.items():
+            (root / 'kit' / name).parent.mkdir(parents=True, exist_ok=True)
+            (root / 'kit' / name).write_bytes(raw)
+        cls.ref, cls.ids = root / 'контроль', {}
+        for op in ('plan', 'result', 'quote'):
+            cls.ids[op] = subprocess.run([sys.executable, '-I', '-B', '-c', t.MAKE, str(root / 'kit'), str(cls.ref), op],
+                                         capture_output=True, text=True, check=True).stdout.strip()
+
+    def setUp(self):
+        self.cur = Path(self.tmp.name) / 'current'
+        shutil.copytree(self.ref, self.cur)
+        self.addCleanup(shutil.rmtree, self.cur, True)
+
+    def call(self, a, b, *specs, code=0):
+        homes = [Path(x) for x in (a, b)]
+        was = [c.tree(x, True) for x in homes]
+        stream = io.StringIO()
+        with contextlib.redirect_stdout(stream):
+            got = h.main(['--closed-reference', str(a), '--closed-current', str(b), *(specs or (SPEC,))])
+        self.assertEqual([c.tree(x, True) for x in homes], was)
+        self.assertEqual(got, code, stream.getvalue())
+        self.assertNotIn('SECRET', stream.getvalue())
+        out = json.loads(stream.getvalue())
+        if code:
+            self.assertEqual(set(out), {'status', 'precondition', 'error'})
+        return out
+
+    def one(self, out, op):
+        """The record under test is the only difference; the others are the same."""
+        rows = {x['id']: x for x in out['common']}
+        self.assertEqual(out['status'], 'есть видимые отличия')
+        self.assertEqual([x['id'] for x in out['common'] if x['observed'] != 'same'], [self.ids[op]])
+        self.assertEqual(out['only_reference'] + out['only_current'], [])
+        return rows[self.ids[op]]
+
+    def lose_reveal(self, name):
+        for p in ('sessions/%s/outcome', 'receipts/%s/outcome', 'receipts/%s/started', 'disclosures/%s'):
+            p = self.cur / (p % name)
+            shutil.rmtree(p) if p.is_dir() else p.unlink()
+
+    def drop(self, name, *sections):
+        for x in sections:
+            shutil.rmtree(self.cur / x / name, True)
+
+    def test_equal_copies(self):
+        out = self.call(self.ref, self.cur)
+        self.assertEqual((out['status'], out['content'], out['atomic']), ('видимых отличий нет', 'not_compared', False))
+        # Each ID lives in several sections and is still listed once.
+        self.assertEqual({x['id']: x['reference']['stage'] for x in out['common']},
+                         {self.ids['plan']: 'plan', self.ids['result']: 'result', self.ids['quote']: 'refusal'})
+        self.assertEqual(len(out['common']), 3)
+        self.assertEqual({x['reference']['confidence'] for x in out['common']}, {'confirmed'})
+
+    def test_whole_id_absent_and_added(self):
+        for op, stage in (('plan', 'plan'), ('result', 'result'), ('quote', 'refusal')):
+            with self.subTest(op=op):
+                shutil.rmtree(self.cur)
+                shutil.copytree(self.ref, self.cur)
+                self.drop(self.ids[op], *c.SECTIONS)
+                lost, added = self.call(self.ref, self.cur), self.call(self.cur, self.ref)
+                self.assertEqual([(x['id'], x['stage']) for x in lost['only_reference']], [(self.ids[op], stage)])
+                self.assertEqual(lost['only_reference'], added['only_current'])
+                self.assertEqual((lost['only_current'], added['only_reference']), ([], []))
+                self.assertEqual(lost['counts']['same'], 2)
+
+    def test_reveal_lost_and_mirrored(self):
+        self.lose_reveal(self.ids['result'])
+        row = self.one(self.call(self.ref, self.cur), 'result')
+        self.assertEqual((row['observed'], row['stages']), ('stage_differs', 'result→plan'))
+        self.assertEqual(row['current']['confidence'], 'confirmed')
+        row = self.one(self.call(self.cur, self.ref), 'result')
+        self.assertEqual((row['observed'], row['stages']), ('stage_differs', 'plan→result'))
+
+    def test_ambiguous_kit_does_not_hide_stage(self):
+        self.lose_reveal(self.ids['result'])
+        row = self.one(self.call(self.ref, self.cur, SPEC, f'{t.SAME}={t.NEW_PATH}'), 'result')
+        self.assertEqual((row['observed'], row['stages']), ('stage_differs', 'result→plan'))
+        for side in h.ROLES:
+            self.assertEqual((row[side]['confidence'], row[side]['candidates']), ('ambiguous', sorted((t.NEW, t.SAME))))
+
+    def test_unconfirmed_never_gets_a_stage(self):
+        self.lose_reveal(self.ids['result'])
+        row = self.one(self.call(self.ref, self.cur, f'{t.OLD}={t.OLD_PATH}'), 'result')
+        self.assertEqual((row['observed'], row['stages']), ('evidence_differs', None))
+        for side, hint in zip(h.ROLES, ('result', 'plan')):
+            self.assertEqual((row[side]['stage'], row[side]['confidence'], row[side]['structure']),
+                             (None, 'unconfirmed', hint))
+
+    def test_one_section_lost(self):
+        for x in c.SECTIONS:
+            with self.subTest(section=x):
+                shutil.rmtree(self.cur)
+                shutil.copytree(self.ref, self.cur)
+                self.drop(self.ids['result'], x)
+                row = self.one(self.call(self.ref, self.cur), 'result')
+                self.assertEqual((row['observed'], row['stages'], row['reference']['stage']),
+                                 ('evidence_differs', None, 'result'))
+                self.assertEqual((row['current']['stage'], row['current']['confidence']), (None, 'incomplete'))
+
+    def test_damage(self):
+        for op, name in (('plan', 'plan'), ('quote', c_refusal(self))):
+            with self.subTest(op=op):
+                p = self.cur / 'receipts' / self.ids[op] / name
+                raw = p.read_bytes()
+                p.write_bytes(raw + b' ')
+                row = self.one(self.call(self.ref, self.cur), op)
+                self.assertEqual((row['observed'], row['current']['stage']), ('evidence_differs', None))
+                self.assertEqual(row['current']['confidence'], 'damaged' if op == 'plan' else 'unconfirmed')
+                p.write_bytes(raw)
+
+    def test_foreign_objects_are_not_records(self):
+        (self.cur / 'sessions' / 'SECRET').mkdir()
+        (self.cur / 'SECRET.txt').write_text('SECRET')
+        out = self.call(self.ref, self.cur)
+        self.assertEqual(out['status'], 'видимых отличий нет')
+        self.assertEqual([out['structure'][r]['status'] for r in h.ROLES], ['расхождений не видно', 'учёт под вопросом'])
+
+    def test_empty_sources(self):
+        shutil.rmtree(self.cur)
+        self.cur.mkdir()
+        other = Path(self.tmp.name) / 'empty'
+        other.mkdir()
+        self.addCleanup(shutil.rmtree, other)
+        out = self.call(other, self.cur)
+        self.assertEqual(out['status'], 'сравнивать нечего: видимых записей нет')
+        self.assertEqual(self.call(self.ref, self.cur)['counts']['only_reference'], 3)
+
+    def test_unverified_source_gives_no_summary(self):
+        (self.cur / 'sessions' / 'link').symlink_to(self.ref)
+        for pair in ((self.ref, self.cur), (self.cur, self.ref)):
+            stream = io.StringIO()
+            with contextlib.redirect_stdout(stream):
+                self.assertEqual(h.main(['--closed-reference', str(pair[0]), '--closed-current', str(pair[1]), SPEC]), 2)
+            self.assertEqual(set(json.loads(stream.getvalue())), {'status', 'precondition', 'error'})
+
+    def test_catalog_code_2_of_either_source(self):
+        real = c.main
+        for bad in (self.ref, self.cur):
+            with self.subTest(bad=bad.name):
+                def answer(home, specs, *, closed):
+                    if home == bad:
+                        print(json.dumps(dict(observed_same=False, episodes=[])))
+                        return 2
+                    return real(home, specs, closed=closed)
+                with patch.object(c, 'main', answer):
+                    self.call(self.ref, self.cur, code=2)
+
+    def test_reference_changed_while_current_is_read(self):
+        real, late = h.observe, self.ref / 'late'
+        def observe(role, home, specs):
+            if role == 'current':
+                late.write_text('SECRET')
+            return real(role, home, specs)
+        stream = io.StringIO()
+        stamp = self.ref.stat()
+        try:
+            with patch.object(h, 'observe', observe), contextlib.redirect_stdout(stream):
+                self.assertEqual(h.main(['--closed-reference', str(self.ref), '--closed-current', str(self.cur), SPEC]), 2)
+        finally:
+            late.unlink()
+            os.utime(self.ref, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
+        self.assertIn('между наблюдениями', json.loads(stream.getvalue())['error'])
+
+    def test_kits(self):
+        # Refused before any profile is read, not only when an episode reveals the bad kit.
+        for specs in ((f'{t.NEW}={t.OLD_PATH}',), (SPEC, 'x=y')):
+            with patch.object(c, 'snapshot_scan', side_effect=AssertionError('read')):
+                self.assertIn('опознанные', self.call(self.ref, self.cur, *specs, code=2)['error'])
+        real, calls = c.load_kit, []
+        def vanishing(spec):
+            calls.append(spec)
+            return real(spec) if len(calls) < 3 else (t.NEW, None)
+        with patch.object(c, 'load_kit', vanishing):
+            self.assertIn('Комплект', self.call(self.ref, self.cur, code=2)['error'])
+
+    def test_same_nested_and_temp_inside_other(self):
+        self.call(self.cur, self.cur, code=2)
+        self.call(self.cur, self.cur / 'sessions', code=2)
+        self.call(self.cur / 'sessions', self.cur, code=2)
+        for inside in (self.ref, self.cur):
+            with patch.dict(os.environ, TMPDIR=str(inside)), patch.object(c, 'main', side_effect=AssertionError('read')):
+                self.call(self.ref, self.cur, code=2)
+
+    def test_gate_before_any_read(self):
+        a, b = str(self.ref), str(self.cur)
+        for args in ([], [a, b, SPEC], ['--closed', a, b, SPEC], ['--closed-reference', a, b, SPEC, SPEC],
+                     ['--closed-reference', a, '--closed-current', b], ['--closed-current', a, '--closed-reference', b, SPEC],
+                     ['--closed-reference', ' ', '--closed-current', b, SPEC], ['--closed-reference', a, '--closed-current', '', SPEC]):
+            with self.subTest(args=len(args)), patch.object(h, 'run', side_effect=AssertionError('read')):
+                stream = io.StringIO()
+                with contextlib.redirect_stdout(stream):
+                    self.assertEqual(h.main(args), 2)
+                self.assertEqual(json.loads(stream.getvalue())['precondition'], 'not_attested')
+
+    def test_isolated_cli_is_utf8(self):
+        self.lose_reveal(self.ids['result'])
+        r = subprocess.run([sys.executable, '-I', '-B', h.__file__, '--closed-reference', str(self.ref),
+                            '--closed-current', str(self.cur), SPEC], capture_output=True,
+                           env={**os.environ, 'PYTHONIOENCODING': 'ascii', 'LC_ALL': 'C'})
+        self.assertEqual((r.returncode, r.stderr), (0, b''))
+        self.one(json.loads(r.stdout.decode('utf-8')), 'result')
+
+
+class Rows(unittest.TestCase):
+    """Combinations the available kits cannot produce for one real ID."""
+    def row(self, *kits, record='целая', detail='plan', name='x'):
+        return dict(id=name, record=record, detail=detail,
+                    kits=[dict(sha=s, state=st, raw=dict(refusal=f)) for s, st, f in kits])
+
+    def pair(self, a, b):
+        return h.compare([a], [b])['common'][0]
+
+    def test_same_stage_other_evidence(self):
+        plan = 'совместимый план'
+        a, b, both = self.row(('a', plan, None)), self.row(('b', plan, None)), self.row(('a', plan, None), ('b', plan, None))
+        none = self.row(('a', 'неизвестно', None))
+        for x, y in ((a, b), (a, both), (a, none), (none, both)):
+            self.assertEqual(self.pair(x, y)['observed'], 'evidence_differs')
+        self.assertEqual(self.pair(none, none)['observed'], 'same')
+        self.assertIsNone(self.pair(none, none)['reference']['stage'])
+
+    def test_refusal_kind_and_conflicting_candidates(self):
+        def refusal(kind):
+            return self.row(('a', 'проверенный отказ', kind), record='проверенный отказ', detail='требуется проверка отказа')
+        self.assertEqual(self.pair(refusal('QuoteMismatch'), refusal('TapeConflict'))['observed'], 'evidence_differs')
+        torn = h.view(self.row(('a', 'совместимый план', None), ('b', 'проверенный результат', None)))
+        self.assertEqual((torn['stage'], torn['confidence']), (None, 'ambiguous'))
+
+    def test_repeated_id_refused(self):
+        with self.assertRaises(h.Refused):
+            h.compare([self.row(), self.row()], [self.row()])
+
+
+def c_refusal(case):
+    """Name of the refusal receipt in this profile."""
+    return next(p.name for p in (case.ref / 'receipts' / case.ids['quote']).iterdir() if p.name in c.SPECIAL)
+
+
+del t.Catalog   # only its helpers are reused here
+if __name__ == '__main__':
+    unittest.main(verbosity=2)
~~~~

## Проверка базы

~~~~python probe.py
"""Does the unmodified catalog alone already show the loss? probe.py SCOUT_UI_DIR NEW_KIT"""
import contextlib, io, json, shutil, subprocess, sys, tempfile
from pathlib import Path
ui, kit = map(lambda x: Path(x).resolve(), sys.argv[1:3])
sys.path.insert(0, str(ui)); sys.argv[1:] = [str(kit), str(kit)]
import test_history_catalog as t
c = t.c
def ask(home):
    s = io.StringIO()
    with contextlib.redirect_stdout(s): code = c.main(home, [f'{t.NEW}={kit}'], closed=True)
    return code, json.loads(s.getvalue())
with tempfile.TemporaryDirectory() as tmp:
    a, b = Path(tmp)/'a', Path(tmp)/'b'
    ids = [subprocess.run([sys.executable,'-I','-B','-c',t.MAKE,str(kit),str(a),op],capture_output=True,text=True,check=True).stdout.strip() for op in ('plan','result')]
    shutil.copytree(a, b); p, r = ids
    for x in (f'sessions/{r}/outcome', f'disclosures/{r}', f'sessions/{p}', f'receipts/{p}'): shutil.rmtree(b/x)
    for x in ('outcome','started'): (b/'receipts'/r/x).unlink()
    (b/'disclosures').rmdir()
    for label, home in (('reference', a), ('current', b)):
        code, o = ask(home)
        print(label, code, o['accounting']['status'], o['accounting']['verification'],
              [('PR'[e['id']==r], e['record'], e['detail'], bool(e['fit'])) for e in o['episodes']])
    (b/'link').symlink_to(a); code, o = ask(b); print('unverified', code, o['episodes'])
~~~~

## Намеренные поломки

~~~~python mutate.py
"""Deliberate breaks of history_compare.py; every one must fail the new test. mutate.py DIR OLD NEW"""
import shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ui, old, new = sys.argv[1:]
M = {
 'ambiguous_hides_stage': ("if len(stages) == 1 else None", "if len(fits) == 1 else None"),
 'structure_as_stage': ("stage=stages.pop() if len(stages) == 1 else None", "stage=stages.pop() if len(stages) == 1 else row['detail'] if whole else None"),
 'drop_only_current': ("sorted(new.keys() - old.keys())", "[]"),
 'swap_roles': ("zip(ROLES, homes)", "zip(ROLES, homes[::-1])"),
 'ignore_code2': ("if code != 0 or out['observed_same'] is not True:", "if False:"),
 'ignore_kit_loss': ("if any(k['state'] == 'комплект не опознан'", "if False and any(k['state'] == 'комплект не опознан'"),
 'ignore_unknown_kit': ("if not specs or any(c.load_kit(s)[1] is None for s in specs):", "if not specs or [c.load_kit(s) for s in specs] is None:"),
 'no_final_scan': ("if [c.snapshot_scan(h) for h in homes] != before:", "if False:"),
 'allow_nested': (" or a in b.parents or b in a.parents", ""),
 'temp_unchecked': ("c.temp_workspace(home)  #", "pass  #"),
 'gate_second_flag': (" or args[2] != '--closed-current'", ""),
 'evidence_ignored': ("'evidence_differs' if a != b else 'same'", "'same'"),
 'duplicate_ids': ("if len(old) != len(reference) or len(new) != len(current):", "if False:"),
}
src = (Path(ui)/'history_compare.py').read_text()
def go(item):
    name, (a, b) = item
    assert src.count(a) == 1, name
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)/'ui'; shutil.copytree(ui, d)
        (d/'history_compare.py').write_text(src.replace(a, b))
        r = subprocess.run([sys.executable,'-B','test_history_compare.py',old,new],cwd=d,capture_output=True,text=True)
        bad = sorted({l.split()[1] for l in r.stderr.splitlines() if l.startswith(('FAIL:','ERROR:'))})
        return name, r.returncode, bad
with ThreadPoolExecutor(int(__import__('os').cpu_count())) as ex:
    res = list(ex.map(go, M.items()))
for x in res: print(*x)
print('caught', sum(r[1] != 0 for r in res), 'of', len(res))
~~~~

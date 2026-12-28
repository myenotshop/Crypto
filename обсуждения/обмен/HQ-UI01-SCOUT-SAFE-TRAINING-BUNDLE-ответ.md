# HQ-UI01-SCOUT-SAFE-TRAINING-BUNDLE · ответ Светочки

Состояние: **answered**. 28.12.2026. Это кандидат, не выпуск.

- Запрос: [ASK №1077](https://github.com/myenotshop/Crypto/pull/1077), head `62779c151762251d287c0fda54622ba8640b5983`.
- База: `enot-ui01-training-ack1043` `f43648b7b845f3d79b49c7800cfda19248f3236e`. `training_start.py` blob `d9e5ee5c…` и `handoff_kit.py` blob `119dae14…` совпали с указанными.
- Версия кандидата: `enot-scout-training-kit/1`. Локальный коммит `0c553554473e3ec6a748d48007eb5e4b7b01f68b`, дерево `b23cdcad34b9b4dc81ceb86eaf9bb2f1550a6f30`. Коммит не отправлен: мне доступна для записи только ветка этого ответа. Патч ниже. Я применила его к базе через `git apply --index` и получила то же дерево.
- SHA-256 diff: `b763aa28bd36aedbc4e7f53424843858d1e4f0ce705f83c7faaeb41ffa2b7d67`.

**Для Стаса.** Тренировка теперь приходит отдельным архивом. В нём есть кнопка запуска `Тренировка.cmd`. Перед стартом программа сверяет все файлы папки. Тренировку она откроет только вне папки передачи (`C:\Enot` по инструкции) и вне `Enot-M1-v01`. Если что-то не так, окно не появится и обычный «Разведчик» тоже не запустится. Проверено в Linux на придуманных данных. Windows и окно Tk не проверялись.

**Порядок, честно.** Запись Людочки `-до.md` лежала в ветке запроса. Я прочитала её в начале запуска, **до** того, как зафиксировала свой вариант. Значит, этот вариант не независим от её позиции. Её мысль строить список защищённых каталогов от места распаковки совпадает с выбранным решением и могла на него повлиять. Её результатов проверки нет, и я на них не опиралась. Все проверки ниже — мои собственные запуски.

## Что сделано

Добавлены два новых файла: `tools/scout-ui/training_kit.py` (сборщик и проверка) и `test_training_kit.py`. Не изменены движок (35 модулей), `training_start.py`, `selector_bundle.py`, `bundle_kit.py`, `handoff_kit.py` и программы чтения. Это подтверждает пустой `git diff` от базы по ним. Набор версии 2 и комплект `enot-scout-handoff/1` по-прежнему проверяются своими программами. Новый архив их не заменяет.

Состав нового архива, 43 файла:
- 35 закреплённых модулей движка, `manifest_check.py` и `history_catalog.py`;
- `training_start.py` без изменений, SHA-256 `e5443081…d32`;
- `training.pyw` — старт;
- `Тренировка.cmd`. Он запускает только `py -3 -I -B training.pyw` и делает это без отката на `start.py`;
- `Начните с этого файла.txt`, `TRAINING.json` (перечень SHA-256);
- `Проверка/training_kit.py`.

Как работает старт `training.pyw`. Он запускается только с `-I -B`. Сначала обходит свою папку без перехода по ссылкам. Отказ, если в ней есть ссылка, reparse-атрибут, точка монтирования, особый файл, лишний или недостающий файл либо расхождение SHA-256 со списком, вшитым при сборке. Затем исполняет `training_start.py` из уже сверенных байтов и вызывает `main(ask, protect=[корень передачи])`. Корень передачи — родитель распакованной папки. Корень диска, домашняя папка, её предки и путь через ссылку отклоняются до первого вопроса.

`training_kit.py --check` и `--check-unpacked` работают только на чтение и ничего не исполняют. Архив должен побайтно совпасть с тем, что пишет сборщик. Распакованная папка должна совпасть с архивом: без лишних файлов, ссылок и жёстких ссылок. Сборка детерминирована.

## Проверки

Linux x86_64, без Tk и без GUI. Python 3.11.18, 3.12.3 и 3.13.18: по **8/8 OK** на каждой версии. Журналы, SHA-256:
- 3.11 — `11d5ddbb23c68ec0c73ddd58852245d1f67d0a975abc98b5231c572fa4c2004f`;
- 3.12 — `85116551f2579f2b1d1a1e802a28f70418f82a9b5e01f9a811adab115dc3fb6c`;
- 3.13 — `37dd6be627cccba56cc792835c57ad6811aae470a63fed1ae47cd1764f5bd133`.

```sh
cd tools/scout-ui && python3 -B -m unittest -v test_training_kit
python3 -I -B tools/scout-ui/training_kit.py --out /scratch/demo/Enot/train.zip
unzip -q /scratch/demo/Enot/train.zip -d /scratch/demo/Enot/train
cd /scratch/demo/Enot/train/Проверка
python3 -I -B training_kit.py --check /scratch/demo/Enot/train.zip 631cdf79e8b0ba6802284317547d27cbb24d394738ad18a8a0c90f581998d588
python3 -I -B training_kit.py --check-unpacked /scratch/demo/Enot/train.zip 631cdf79e8b0ba6802284317547d27cbb24d394738ad18a8a0c90f581998d588 /scratch/demo/Enot/train
```

Демонстрационная сборка: архив 729794 B, SHA-256 `631cdf79e8b0ba6802284317547d27cbb24d394738ad18a8a0c90f581998d588`. Обе проверки вернули код 0. Побайтную повторяемость сборки подтверждает тест `test_build_is_deterministic_and_checked`.

| Файл | SHA-256 |
|---|---|
| `training_kit.py` | `4609bc0f6b20cbc896a4755618208641a131039fb08e164cf01287aeacc6178f` |
| `test_training_kit.py` | `90fd18f1b2caa483b865d92f61a1fb2bad74856385f504cae067c9c1e7fbf9b7` |
| `training.pyw` | `62fa9548f8f83574bc5fc9fb52683521e89363ae4aa4101ad0555be7cf3b34a5` |
| `Тренировка.cmd` | `c127f9251ee44731579ddae126e8f42bb475288a65b3b29a9ae460ce21713ce0` |
| `TRAINING.json` | `7b493b94ceba7d898be67009a88092ecb6cbdee4526bd672c7a47035c3dab832` |

SHA архива зависит от байтов `training_kit.py`, потому что его копия лежит внутри архива.

| Сценарий (реальная распаковка `unzip` в scratch, HOME — временная папка, имитация `Enot-M1-v01` создана самим движком) | Результат |
|---|---|
| **Отрицательный пример, обычный путь:** `training_start.main()` без `protect` из распакованного комплекта, папка `Enot/out/mine` | код 0, тренировка записана внутрь папки передачи |
| Тот же выбор через `training.pyw` | код 2, папка не создана |
| `Enot/{k,b,main,old,new,sample,out}/mine`, `Enot/mine`, `Enot/train/mine`, `Enot-M1-v01` и вложенное, сам `Enot`, `enot-m1-v01` | все 13 — код 2 |
| Пять отдельных процессов: создание → план → чтение → явное раскрытие → чтение, рабочий каталог HOME | тот же ID и pin, итоги +6/−7/0. В процессе плана `reveal` и `_world` заменены на ошибку и не вызваны. До раскрытия нет `outcome` и `disclosures`. Повторное чтение ничего не записало. Пример на 3.13: ID `20261228-110519-53a687ba93`, pin `721eb006…e125` |
| После всего пути `--check-unpacked` распакованной папки | код 0: использование комплект не меняет |
| Подмены в распакованной папке: лишний `json.py`, удалённый модуль, правка модуля, правка `training_start.py`, symlink вместо модуля, другой `.cmd` | `--check-unpacked` — 2; старт — 2, до первого вопроса, папка не создана |
| Правка `TRAINING.json`, правка `training.pyw`, жёсткая ссылка наружу | `--check-unpacked` — 2. Старт сам себя и `TRAINING.json` не сверяет, это задача внешней проверки |
| Архив: лишний или недостающий файл, правки модуля, старта, `training_start.py`, `TRAINING.json` и программы проверки, deflate, другой порядок, обрезка, неверный SHA | код 2 |
| Запуск без `-I`; распаковка прямо в HOME; путь через symlink | код 2 |
| Байты, inode и время у `Enot-M1-v01` и всей папки передачи (образец, архив, части) после каждого теста | без изменений |

Десять намеренных поломок, тесты поймали все 10:
1. без `protect`;
2. без сверки SHA;
3. лишние файлы разрешены;
4. переход по ссылкам в старте;
5. без проверки пути через ссылку;
6. без побайтной пересборки архива;
7. без сверки распакованных байтов;
8. без проверки домашней папки;
9. без проверки `nlink`;
10. переход по ссылкам во внешней проверке.

Поломка 4 сначала прошла незамеченной: тестовая ссылка случайно ломала импорт. Тест исправлен, теперь ссылка ведёт на модуль, который не импортируется.

## Ограничения

- **Не проверены:** Windows, `.cmd` в настоящем `cmd.exe`, кодовая страница, двойной щелчок `.pyw`, Tk, NTFS, junction, имена 8.3. Reparse-атрибут учитывается в коде, но в тестах не проверялся. Диалоги заменены объектом Person, окно не открывалось.
- **Образец:** настоящий `sample_kit.py` не собирался. Вместо него синтетическая папка с `SAMPLE.json` и `HANDOFF.json`. Принятых ZIP `65051ea8…` и V2 `aea7e80c…` у меня нет, поэтому прежняя поставка старой программой **не перепроверялась**. Неизменность V2 и handoff подтверждена только тем, что их файлы не менялись.
- **Корень передачи** — это родитель распакованной папки. Если распаковать тренировку не туда, куда велит инструкция (не рядом с остальными частями), части передачи защищены только прежними признаками `training_start.py`.
- **Самопроверка:** старт сверяет файлы только в момент запуска, затем `training_start.py` читает их снова. Это не блокировка, от одновременной враждебной подмены она не защищает. Целиком подменённый комплект изнутри не отличить. SHA архива и `training_kit.py` нужно получать отдельно.
- Сделок, рынка, ключей, установок, правок main, реального профиля и UI02 не было.

## Кандидат

Извлечь: `sed -n '/^```diff$/,/^```$/p' ОТВЕТ.md | sed '1d;$d' > c.diff`, затем `git apply --index c.diff` на `f43648b7…`.

```diff
diff --git a/tools/scout-ui/test_training_kit.py b/tools/scout-ui/test_training_kit.py
new file mode 100644
index 00000000..1a3d4b44
--- /dev/null
+++ b/tools/scout-ui/test_training_kit.py
@@ -0,0 +1,295 @@
+"""python3 -B -m unittest -v test_training_kit
+
+Synthetic data only. HOME is a temporary folder; its Enot-M1-v01 is made here by the engine itself.
+The kit is built by training_kit.py into a temporary delivery folder and unpacked there by the unzip program.
+"""
+import json, os, shutil, subprocess, sys, tempfile, unittest, zipfile
+from hashlib import sha256
+from pathlib import Path
+from unittest.mock import patch
+
+HERE = Path(__file__).resolve().parent
+sys.path.insert(0, str(HERE))
+import training_kit as k
+import training_start as t
+
+app = t.engine()
+UNZIP = shutil.which('unzip')
+
+
+def tree(folder):
+    """Names, bytes, kind, inode, times: also shows a file that was rewritten with the same bytes."""
+    rows = []
+    for p in (folder, *sorted(folder.rglob('*'))):
+        s = p.lstat()
+        rows.append([str(p), s.st_ino, s.st_mode, s.st_size, s.st_mtime_ns, s.st_ctime_ns,
+                     sha256(p.read_bytes()).hexdigest() if p.is_file() and not p.is_symlink() else None])
+    return sha256(json.dumps(rows).encode()).hexdigest()
+
+
+def tool(*args, cwd=None):
+    done = subprocess.run([sys.executable, '-I', '-B', str(HERE / 'training_kit.py'), *map(str, args)],
+                          capture_output=True, text=True, cwd=cwd)
+    return done.returncode, done.stdout + done.stderr
+
+
+DRIVER = r'''
+import sys, json, types
+from unittest.mock import patch
+launcher, step, folder, name = sys.argv[1:]
+raw = open(launcher, 'rb').read()
+made = types.ModuleType('training_launch')
+made.__file__ = launcher
+exec(compile(raw, launcher, 'exec'), made.__dict__)
+asked = []
+class P:
+    def action(self):
+        asked.append('action')
+        return 'new' if step == 'create' else 'open'
+    def folder(self, a): return folder
+    def agree(self, text): return folder in text
+    def refuse(self, text): print('REFUSE', text)
+    def show(self, app, s, path):
+        global out
+        future = AssertionError('future touched')
+        if step == 'create':
+            out = s.names()
+        elif step == 'plan':
+            with patch.object(app.case, 'reveal', side_effect=future), patch.object(app.case, '_world', side_effect=future):
+                n = s.new(); pin, result, _, report = s.read(n)
+            out = [n, pin, result, report, s.names()]
+        elif step == 'again':
+            with patch.object(app.case, 'reveal', side_effect=future):
+                pin, result, _, report = s.read(name)
+            out = [name, pin, result, [report['single_case']['values'][r]['net'] for r in ('local', 'A', 'B')] if report else None, s.names()]
+        else:
+            pin = s.read(name)[0]; out = s.reveal(name, expected_pin=pin)
+out = None
+code = made.start(launcher, P())
+print(json.dumps([code, out, asked]))
+'''
+
+
+@unittest.skipUnless(UNZIP, 'no unzip program')
+class Kit(unittest.TestCase):
+    @classmethod
+    def setUpClass(cls):
+        cls.tmp = tempfile.TemporaryDirectory()
+        cls.top = Path(cls.tmp.name).resolve()
+        cls.home = cls.top / 'user'
+        cls.usual = cls.home / 'Enot-M1-v01'
+        cls.home.mkdir()
+        cls.env = patch.dict(os.environ, HOME=str(cls.home), USERPROFILE=str(cls.home))
+        cls.env.start()
+        own = app.Episodes(cls.usual)          # the imitation of the usual profile, made by the engine itself
+        cls.foreign = own.new()
+        own.reveal(cls.foreign)
+        cls.enot = cls.top / 'Enot'              # the delivery root of the guide
+        for part in ('k', 'b', 'main', 'old', 'new', 'out'):
+            (cls.enot / part).mkdir(parents=True)
+            (cls.enot / part / 'note.txt').write_bytes(f'synthetic {part}\n'.encode())
+        (cls.enot / 'sample').mkdir()
+        (cls.enot / 'sample' / 'SAMPLE.json').write_bytes(b'{"synthetic": true}\n')
+        (cls.enot / 'k' / 'HANDOFF.json').write_bytes(b'{"synthetic": true}\n')
+        cls.zip = cls.enot / 'train.zip'
+        code, text = tool('--out', cls.zip)
+        assert code == 0, text
+        cls.sha = sha256(cls.zip.read_bytes()).hexdigest()
+        cls.kit = cls.enot / 'train'
+        done = subprocess.run([UNZIP, '-q', str(cls.zip), '-d', str(cls.kit)], capture_output=True, text=True)
+        assert done.returncode == 0, done.stderr
+        cls.fixed = (cls.usual, cls.enot)
+
+    @classmethod
+    def tearDownClass(cls):
+        cls.env.stop()
+        cls.tmp.cleanup()
+
+    def setUp(self):
+        self.before = [tree(x) for x in self.fixed]
+        self.work = Path(tempfile.mkdtemp(dir=self.top))
+
+    def tearDown(self):
+        self.assertEqual([tree(x) for x in self.fixed], self.before, 'usual profile or delivery folder changed')
+
+    def copy(self, name):
+        """A second delivery root with its own unpacked copy, for substitutions."""
+        root = self.work / name
+        root.mkdir()
+        shutil.copytree(self.kit, root / 'train')
+        return root / 'train'
+
+    def launch(self, kit, step, folder, name='-', cwd=None):
+        done = subprocess.run([sys.executable, '-I', '-B', '-c', DRIVER, str(kit / k.LAUNCH), step, str(folder), name],
+                              capture_output=True, text=True, cwd=cwd or self.work, env={**os.environ})
+        self.assertEqual(done.returncode, 0, done.stderr)
+        return json.loads(done.stdout.splitlines()[-1]), done.stdout + done.stderr
+
+    # ---- the archive and its checks
+
+    def test_build_is_deterministic_and_checked(self):
+        again = self.work / 'again.zip'
+        self.assertEqual(tool('--out', again)[0], 0)
+        self.assertEqual(again.read_bytes(), self.zip.read_bytes())
+        self.assertEqual(tool('--check', self.zip, self.sha), (0, f'Комплект тренировки принят: {k.FORMAT}\nSHA-256: {self.sha}\n'))
+        code, text = tool('--check-unpacked', self.zip, self.sha, self.kit, cwd=self.home)
+        self.assertEqual(code, 0, text)
+        with zipfile.ZipFile(self.zip) as z:
+            self.assertEqual(sorted(z.namelist()), sorted(k.NAMES))
+        info = json.loads((self.kit / k.MANIFEST).read_bytes())
+        self.assertEqual(info['files'], {x: sha256((self.kit / x).read_bytes()).hexdigest() for x in k.NAMES if x != k.MANIFEST})
+        self.assertEqual((self.kit / 'training_start.py').read_bytes(), (HERE / 'training_start.py').read_bytes())
+        self.assertEqual(sorted(k.MODULES), sorted(t.load('manifest_check.py').module_paths()))
+        self.assertEqual(k.ENGINE, t.ENGINE)
+        self.assertEqual(k.HELPERS, t.PINNED)
+
+    def test_start_has_no_fallback(self):
+        cmd = (self.kit / k.CMD).read_bytes().decode('ascii')
+        self.assertEqual(cmd.count('training.pyw'), 2)
+        for word in ('start.py', 'Разведчик', 'case_desktop'):
+            self.assertNotIn(word, cmd)
+        launcher = (self.kit / k.LAUNCH).read_text(encoding='utf-8')
+        self.assertNotIn('import case_desktop', launcher)
+        self.assertIn('made.main(ask, protect=[root])', launcher)
+        done = subprocess.run([sys.executable, '-B', str(self.kit / k.LAUNCH)], capture_output=True, text=True, cwd=self.work)
+        self.assertEqual(done.returncode, 2)
+        self.assertIn('-I -B', done.stderr)
+
+    def test_archive_substitutions(self):
+        raw = self.zip.read_bytes()
+        bad = self.work / 'bad.zip'
+        def refused(data, number=None):
+            bad.write_bytes(data)
+            code, text = tool('--check', bad, number or sha256(data).hexdigest())
+            self.assertEqual(code, 2, text)
+            return text
+        self.assertIn('не совпал', tool('--check', self.zip, '0' * 64)[1])
+        with zipfile.ZipFile(self.zip) as z:
+            files = {x: z.read(x) for x in z.namelist()}
+        def repack(files, method=zipfile.ZIP_STORED):
+            out = self.work / 'x.zip'
+            out.unlink(missing_ok=True)
+            with zipfile.ZipFile(out, 'w', method) as z:
+                for name, data in files.items():
+                    z.writestr(name, data)
+            return out.read_bytes()
+        self.assertIn('Состав', refused(k.pack({**files, 'extra.py': b'x'})))
+        self.assertIn('Состав', refused(k.pack({x: v for x, v in files.items() if x != 'tools/enot-eval/trial.py'})))
+        self.assertIn('training_start.py', refused(k.pack({**files, 'training_start.py': files['training_start.py'] + b'\n'})))
+        self.assertIn('другой версии', refused(k.pack({**files, 'tools/enot-eval/trial.py': files['tools/enot-eval/trial.py'] + b'#'})))
+        self.assertIn('отличается', refused(k.pack({**files, k.LAUNCH: files[k.LAUNCH] + b'#'})))
+        self.assertIn('отличается', refused(k.pack({**files, k.MANIFEST: files[k.MANIFEST].replace(b'true', b'false', 1)})))
+        self.assertIn('проверки', refused(k.pack({**files, f'{k.CHECKS}/{k.OWN}': b'print(1)'})))
+        self.assertIn('повреждён', refused(repack(files, zipfile.ZIP_DEFLATED)))
+        self.assertIn('отличается', refused(repack(dict(reversed(files.items())))))
+        self.assertIn('повреждён', refused(raw[:-30]))
+
+    def test_unpacked_substitutions(self):
+        cases = {
+            'extra': lambda x: (x / 'json.py').write_bytes(b'raise SystemExit(0)\n'),
+            'missing': lambda x: (x / 'tools/enot-eval/trial.py').unlink(),
+            'engine': lambda x: (x / 'tools/enot-eval/trial.py').write_bytes((x / 'tools/enot-eval/trial.py').read_bytes() + b'#'),
+            'start': lambda x: (x / 'training_start.py').write_bytes((x / 'training_start.py').read_bytes() + b'#'),
+            'link': lambda x: (shutil.copy(x / 'tools/enot-eval/test_trial.py', x.parent / 'test_trial.py'), (x / 'tools/enot-eval/test_trial.py').unlink(),
+                               (x / 'tools/enot-eval/test_trial.py').symlink_to(x.parent / 'test_trial.py')),
+            'cmd': lambda x: (x / k.CMD).write_bytes(b'@echo off\r\npy -3 start.py\r\n'),
+            'manifest': lambda x: (x / k.MANIFEST).write_bytes(b'{}'),
+            'launcher': lambda x: (x / k.LAUNCH).write_bytes((x / k.LAUNCH).read_bytes() + b'#'),
+            'hardlink': lambda x: (shutil.copy(x / 'manifest_check.py', x.parent / 'outside.py'), (x / 'manifest_check.py').unlink(),
+                                   os.link(x.parent / 'outside.py', x / 'manifest_check.py')),
+        }
+        inside = {'extra', 'missing', 'engine', 'start', 'link', 'cmd'}       # also refused by the start itself
+        for name, change in cases.items():
+            with self.subTest(name):
+                kit = self.copy(name)
+                change(kit)
+                code, text = tool('--check-unpacked', self.zip, self.sha, kit)
+                self.assertEqual(code, 2, text)
+                target = self.work / f'profile-{name}'
+                if name in inside:
+                    (code, out, asked), text = self.launch(kit, 'create', target)
+                    self.assertEqual((code, asked), (2, []), text)
+                    self.assertFalse(target.exists())
+                    self.assertIn('Тренировка не открыта', text)
+
+    # ---- the start and the protected roots
+
+    def test_ordinary_start_without_protect_writes_into_the_delivery(self):
+        """RED for the ordinary path: training_start.main without a list accepts a folder beside the parts."""
+        kit = self.copy('plain')
+        root = kit.parent
+        (root / 'out').mkdir()
+        target = root / 'out' / 'mine'
+        script = r'''
+import sys, types
+path, folder = sys.argv[1:]
+made = types.ModuleType('training_start'); made.__file__ = path
+exec(compile(open(path, 'rb').read(), path, 'exec'), made.__dict__)
+class P:
+    def action(self): return 'new'
+    def folder(self, a): return folder
+    def agree(self, text): return True
+    def refuse(self, text): print(text)
+    def show(self, *a): pass
+print(made.main(P()))
+'''
+        done = subprocess.run([sys.executable, '-I', '-B', '-c', script, str(kit / 'training_start.py'), str(target)],
+                              capture_output=True, text=True, cwd=self.work)
+        self.assertEqual(done.stdout.split()[-1], '0', done.stdout + done.stderr)
+        self.assertTrue((target / t.MARK).is_file(), 'the ordinary path did not write there')
+        other = root / 'out' / 'mine2'
+        (code, out, asked), text = self.launch(kit, 'create', other)
+        self.assertEqual(code, 2, text)
+        self.assertFalse(other.exists())
+        self.assertIn('совпадает с основной, программой или архивной либо вложена', text)
+
+    def test_every_part_of_the_delivery_is_protected(self):
+        places = [self.enot / x / 'mine' for x in ('k', 'b', 'main', 'old', 'new', 'sample', 'out')]
+        places += [self.enot / 'mine', self.kit / 'mine', self.usual / 'mine', self.usual, self.enot, self.home / 'enot-m1-v01']
+        for place in places:
+            with self.subTest(str(place)):
+                (code, out, asked), text = self.launch(self.kit, 'create', place)
+                self.assertEqual(code, 2, text)
+                self.assertFalse(place.exists() and place not in (self.usual, self.enot))
+
+    def test_delivery_root_must_be_an_ordinary_folder(self):
+        at_home = self.home / 'train'
+        shutil.copytree(self.kit, at_home)
+        try:
+            (code, out, asked), text = self.launch(at_home, 'create', self.work / 'p')
+            self.assertEqual((code, asked), (2, []), text)
+            self.assertIn('домашнюю', text)
+        finally:
+            shutil.rmtree(at_home)
+        real = self.copy('real')
+        via = self.work / 'via'
+        via.symlink_to(real.parent)
+        (code, out, asked), text = self.launch(via / 'train', 'create', self.work / 'p')
+        self.assertEqual((code, asked), (2, []), text)
+        self.assertIn('ссылк', text)
+
+    def test_whole_path_from_the_unpacked_kit(self):
+        folder = self.top / 'Training' / 'Моя тренировка'
+        folder.parent.mkdir(exist_ok=True)
+        def go(step, name='-'):
+            (code, out, asked), text = self.launch(self.kit, step, folder, name, cwd=self.home)
+            self.assertEqual(code, 0, text)
+            self.assertIn(f'Защищена папка передачи: {self.enot}', text)
+            return out
+        self.assertEqual(go('create'), [])
+        name, pin, result, report, names = go('plan')
+        self.assertEqual((result, report, names), (None, None, [name]))
+        history = folder / t.HISTORY
+        self.assertFalse((history / 'sessions' / name / 'outcome').exists() or (history / 'disclosures').exists())
+        self.assertEqual(go('again', name), [name, pin, None, None, [name]])
+        got = go('reveal', name)
+        still = tree(folder)
+        self.assertEqual(go('again', name), [name, pin, got, [6, -7, 0], [name]])
+        self.assertEqual(tree(folder), still, 'a second reading wrote something')
+        self.assertNotEqual(name, self.foreign)
+        self.assertEqual(tool('--check-unpacked', self.zip, self.sha, self.kit)[0], 0, 'the kit changed by its use')
+        print(f'\nID {name} pin {pin} result {got}', file=sys.stderr)
+
+
+if __name__ == '__main__':
+    unittest.main()
diff --git a/tools/scout-ui/training_kit.py b/tools/scout-ui/training_kit.py
new file mode 100644
index 00000000..40af7cff
--- /dev/null
+++ b/tools/scout-ui/training_kit.py
@@ -0,0 +1,412 @@
+"""Developer tool: a separate offline training kit. The unchanged engine, training_start.py and a checked start.
+
+py -3 -I -B training_kit.py --out NEW.zip
+py -3 -I -B training_kit.py --check KIT.zip SHA256
+py -3 -I -B training_kit.py --check-unpacked KIT.zip SHA256 FOLDER
+
+Version 2 of the bundle and the handoff of sample and bundle stay as they are; this is a third, separate archive.
+The kit holds the 35 pinned engine modules, the two helpers pinned by training_start.py, training_start.py itself,
+a start (Тренировка.cmd and training.pyw), a guide, TRAINING.json and a copy of this file. Nothing from a checked
+archive or folder is executed here; only names, sizes and bytes are compared.
+training.pyw compares every other file of its folder with digests written into it before any training code runs,
+protects the folder that holds the unpacked kit (the delivery root) and only then calls training_start.main
+with that root. There is no fallback to the usual start, the usual profile or another folder.
+Exit code 0: archive written, or the check passed. 2: refused. 3: writing failed or was not confirmed.
+Integrity only: this file is the trust root, a replaced copy of it is not detected. Get its SHA-256 and that of
+the kit separately from the files.
+"""
+import sys
+
+if __name__ == '__main__' and not sys.flags.isolated:
+    # Without -I a stray json.py beside this file would run before any check.
+    sys.stderr and sys.stderr.write('Учебный комплект не создан и не проверен. Нужен запуск с ключами -I -B\n')
+    raise SystemExit(2)
+
+import io, json, os, re, stat, zipfile
+from hashlib import sha256
+from pathlib import Path
+
+HERE = Path(__file__).resolve().parent
+OWN = 'training_kit.py'
+FORMAT = 'enot-scout-training-kit/1'
+START = 'e544308169e812017f12ba764610679790e861d86009d008b57bca0b75d28d32'     # training_start.py, blob d9e5ee5c
+HELPERS = {'manifest_check.py': '13f5782a11b823c83363f3ffbeb32d51305118584d69042cc82089da11f7f5d5',
+           'history_catalog.py': '0a6207d19f1cf72ab62b40d08952ec59dda0037bf38dbd1eeebe6faa1336c30e'}
+ENGINE = 'c0d2e925d0c8dfe9ea95052560dd6fc4c431e5ac3116b0c0b700f8b87f34ffde'    # the same pin as in training_start.py
+MODULES = tuple(f'tools/brain02/{x}.py' for x in ('fixture', 'focus_session', 'journal', 'link_m1', 'review')) + tuple(
+    f'tools/enot-eval/{x}.py' for x in (
+        'audit_schedule', 'capital', 'case_desktop', 'case_export', 'case_pairs', 'case_screen', 'costs', 'efficiency',
+        'entry_eligibility', 'equity_grid', 'exit_eligibility', 'filter_evidence', 'linked', 'listing_radar', 'm1_horizon',
+        'm1_turnover', 'memory', 'minute_chart', 'paired_order', 'panel', 'partial_results', 'radar_rehearsal', 'test_intent',
+        'test_listing_radar', 'test_m1_turnover', 'test_trial', 'test_verified_radar', 'tick_horizon', 'trial', 'volume_scan'))
+LAUNCH, CMD, GUIDE, MANIFEST, CHECKS = 'training.pyw', 'Тренировка.cmd', 'Начните с этого файла.txt', 'TRAINING.json', 'Проверка'
+FIXED = ('training_start.py', *HELPERS, *MODULES)
+NAMES = frozenset((*FIXED, LAUNCH, CMD, GUIDE, MANIFEST, f'{CHECKS}/{OWN}'))
+MAX_FILE, MAX_TOTAL = 1 << 20, 8 << 20
+USAGE = ('Формат команды: training_kit.py --out НОВЫЙ.zip, или --check КОМПЛЕКТ.zip SHA256, '
+         'или --check-unpacked КОМПЛЕКТ.zip SHA256 ПАПКА')
+NOTE = ('Сверка байтов, не подпись. Подменённый целиком комплект вместе с программой проверки изнутри не отличить, '
+        'поэтому SHA-256 архива и training_kit.py нужно получить отдельно от него.')
+
+LAUNCHER = '''"""Учебная тренировка «Енот». Сначала сверяет все файлы своей папки, потом открывает только тренировку.
+
+Запуск: Тренировка.cmd или py -3 -I -B training.pyw. Без -I ничего не запускается.
+Защищается папка, в которой лежит эта распакованная папка: корень передачи со всеми её частями.
+Папку тренировки нужно выбирать вне него. Обычный профиль и обычный старт не открываются никогда.
+Код выхода как у training_start.py: 0 окно показано, 1 отменено, 2 отказ.
+"""
+import sys
+
+if __name__ == '__main__' and not sys.flags.isolated:
+    sys.stderr and sys.stderr.write('Тренировка не открыта. Нужен запуск с ключами -I -B: откройте Тренировка.cmd\\n')
+    raise SystemExit(2)
+
+import os, stat, types
+from hashlib import sha256
+from pathlib import Path
+
+OWN = 'training.pyw'
+FILES = __FILES__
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
+def linked(path, st):
+    return stat.S_ISLNK(st.st_mode) or bool(getattr(st, 'st_file_attributes', 0) & 0x400)
+
+
+def place(file):
+    """The real folder of this file. A path through a link would protect another place than the one shown."""
+    named = Path(os.path.abspath(file)).parent
+    real = Path(os.path.realpath(named))
+    need(os.path.normcase(str(named)) == os.path.normcase(str(real)), 'Папка тренировки открыта через ссылку или сокращённое имя')
+    return real
+
+
+def scan(here):
+    """Every name below here without following links. Returns {relative name: bytes}."""
+    found, pending = {}, [here]
+    while pending:
+        folder = pending.pop()
+        for item in sorted(folder.iterdir()):
+            st = item.lstat()
+            name = item.relative_to(here).as_posix()
+            need(not linked(item, st), f'В папке тренировки ссылка: {name}')
+            if stat.S_ISDIR(st.st_mode):
+                need(not os.path.ismount(item), f'В папке тренировки точка монтирования: {name}')
+                pending.append(item)
+            elif stat.S_ISREG(st.st_mode):
+                need(name in (OWN, 'TRAINING.json') or name in FILES, f'Лишний файл в папке тренировки: {name}')
+                need(st.st_size <= 1 << 20, f'Файл тренировки слишком велик: {name}')
+                found[name] = item.read_bytes()
+            else:
+                raise Refused(f'В папке тренировки особый файл: {name}')
+    need('TRAINING.json' in found and OWN in found, 'В папке тренировки нет TRAINING.json или training.pyw')
+    for name in sorted(FILES):
+        need(name in found, f'В папке тренировки нет файла: {name}')
+        need(sha256(found[name]).hexdigest() == FILES[name], f'Файл тренировки изменён: {name}')
+    return found
+
+
+def delivery(here):
+    """The folder that holds this kit and, by the guide, all other unpacked parts. It must be an ordinary folder."""
+    root = here.parent
+    need(len(root.parts) > 1 and root != Path(root.anchor), 'Распакуйте комплект в отдельную папку, например C:\\\\Enot\\\\train, не в корень диска')
+    try:
+        home = Path(os.path.realpath(Path.home()))
+    except RuntimeError:
+        raise Refused('Не удалось определить домашнюю папку') from None
+    need(root != home and root not in home.parents, 'Распакуйте комплект в отдельную папку, например C:\\\\Enot\\\\train, не прямо в домашнюю')
+    return root
+
+
+def start(file, ask=None, say=None):
+    say = say or (lambda text: sys.stderr and sys.stderr.write(text + '\\n'))
+    try:
+        sys.dont_write_bytecode = True
+        here = place(file)
+        files = scan(here)
+        root = delivery(here)
+        raw = files['training_start.py']
+        made = types.ModuleType('training_start')
+        made.__file__ = str(here / 'training_start.py')
+        exec(compile(raw, made.__file__, 'exec'), made.__dict__)
+    except (Refused, OSError, ValueError) as error:
+        text = f'Тренировка не открыта. {error if isinstance(error, Refused) else "Папка недоступна: " + type(error).__name__}'
+        say(text)
+        try:
+            if ask:
+                ask.refuse(text)
+            elif sys.platform == 'win32':
+                import ctypes
+                ctypes.windll.user32.MessageBoxW(0, text, 'Енот · тренировка', 16)
+        except Exception:
+            pass
+        return 2
+    say(f'Файлы тренировки сверены: {len(files)}. Защищена папка передачи: {root}')
+    return made.main(ask, protect=[root])
+
+
+if __name__ == '__main__':
+    raise SystemExit(start(__file__))
+'''
+
+CMD_TEXT = ('@echo off\ncd /d "%~dp0"\nwhere py >nul 2>nul\nif not errorlevel 1 (\n  py -3 -I -B "training.pyw"\n) else (\n'
+            '  python -I -B "training.pyw"\n)\nif errorlevel 1 pause\n')
+
+TEXT = '''УЧЕБНАЯ ТРЕНИРОВКА «ЕНОТ v0.1». Все цены придуманы. Это не рынок, не сделки и не допуск к торговле.
+Ничего не устанавливает, интернет не нужен. Нужен Python 3.10 или новее с Tk.
+Настоящая Windows, окно Tk, NTFS, junction и короткие имена 8.3 не проверялись.
+
+Это отдельная поставка. Набор версии 2 и учебный комплект с образцом не меняются и проверяются прежними программами.
+
+ШАГ 1. Проверить архив
+Положите архив рядом с прежними папками передачи, например C:\\Enot\\train.zip.
+certutil -hashfile C:\\Enot\\train.zip SHA256
+Сравните с числом, присланным отдельно. Не совпало или сравнить не с чем — остановитесь.
+
+ШАГ 2. Распаковать в новую папку внутри той же папки передачи
+  C:\\Enot\\train
+Если распаковщик добавил лишнюю вложенную папку, указывайте ту, где виден {cmd}.
+Вся папка C:\\Enot будет защищена: ни тренировку, ни её папку нельзя будет создать внутри неё.
+
+ШАГ 3. Проверить распакованное до первого запуска
+Откройте командную строку в C:\\Enot\\train\\{checks}. SHA256 — число из шага 1.
+py -3 -I -B {own} --check C:\\Enot\\train.zip SHA256
+py -3 -I -B {own} --check-unpacked C:\\Enot\\train.zip SHA256 C:\\Enot\\train
+Обе команды должны ответить «принят». SHA-256 файла {own} сверьте с присланным отдельно.
+
+ШАГ 4. Тренировка
+Откройте {cmd}. Он сам сверит все файлы папки и только потом спросит, создать новую тренировку или открыть
+прежнюю. Новую создавайте вне C:\\Enot и вне своей папки Enot-M1-v01, например C:\\Training\\t1.
+Обычный «Разведчик» и папка Enot-M1-v01 при этом не открываются. При любом отказе окно не появится.
+
+Чему доверять
+{note}
+SHA-256 файлов перечислены в {manifest}.
+'''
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
+def digest(raw):
+    return sha256(raw).hexdigest()
+
+
+def engine_digest(files):
+    return digest(json.dumps([[x, digest(files[x])] for x in sorted(MODULES)]).encode())
+
+
+def dos(text, encoding='utf-8-sig'):
+    return text.replace('\r\n', '\n').replace('\n', '\r\n').encode(encoding)
+
+
+def judge(fixed):
+    """The pinned part: training_start.py, its two helpers and the 35 modules it pins."""
+    need(set(fixed) == set(FIXED), 'Состав программ тренировки не соответствует штатному')
+    need(digest(fixed['training_start.py']) == START, 'Файл программы отсутствует или изменён: training_start.py')
+    for name, pin in HELPERS.items():
+        need(digest(fixed[name]) == pin, f'Файл программы отсутствует или изменён: {name}')
+    need(engine_digest(fixed) == ENGINE, 'Файлы «Разведчика» отсутствуют или другой версии')
+
+
+def contents(fixed, own):
+    """All files of the kit. They depend on the pinned files and on this tool only."""
+    judge(fixed)
+    files = {**fixed, CMD: dos(CMD_TEXT, 'ascii'), f'{CHECKS}/{OWN}': own,
+             GUIDE: dos(TEXT.format(cmd=CMD, checks=CHECKS, own=OWN, note=NOTE, manifest=MANIFEST))}
+    # The launcher pins every file but itself and TRAINING.json, which lists the launcher and is never executed.
+    files[LAUNCH] = dos(LAUNCHER.replace('__FILES__', '{\n' + ''.join(
+        f'    {name!r}: {digest(raw)!r},\n' for name, raw in sorted(files.items())) + '}'), 'utf-8')
+    info = dict(format=FORMAT, synthetic=True, market_data=False, training_start=START, engine=ENGINE,
+                start=[CMD, LAUNCH], protects='папка, в которой лежит распакованный комплект', note=NOTE,
+                files={name: digest(raw) for name, raw in sorted(files.items())})
+    files[MANIFEST] = (json.dumps(info, ensure_ascii=False, indent=1) + '\n').encode()
+    need(set(files) == NAMES, 'Состав комплекта тренировки не соответствует штатному')
+    return files
+
+
+def pack(files):
+    """Stored, sorted, fixed times and modes: the same files always give the same bytes."""
+    out = io.BytesIO()
+    with zipfile.ZipFile(out, 'w', zipfile.ZIP_STORED) as z:
+        for name in sorted(files):
+            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
+            info.create_system = 3
+            info.external_attr = (stat.S_IFREG | 0o644) << 16
+            info.flag_bits |= 0x800
+            z.writestr(info, files[name])
+    return out.getvalue()
+
+
+def unpack(raw):
+    reason = 'Архив тренировки повреждён или записан не штатным сборщиком'
+    try:
+        with zipfile.ZipFile(io.BytesIO(raw)) as z:
+            infos = z.infolist()
+            need(len(infos) <= 2 * len(NAMES) and all(x.compress_type == zipfile.ZIP_STORED and not x.is_dir() for x in infos)
+                 and all(x.file_size <= MAX_FILE for x in infos) and sum(x.file_size for x in infos) <= MAX_TOTAL, reason)
+            files = {x.filename: z.read(x) for x in infos}
+    except (zipfile.BadZipFile, zipfile.LargeZipFile, EOFError, ValueError, NotImplementedError, RuntimeError, OSError):
+        raise Refused(reason) from None
+    need(len(files) == len(infos) and set(files) == NAMES, 'Состав комплекта тренировки не соответствует штатному')
+    return files
+
+
+def own_bytes():
+    path = HERE / OWN
+    try:
+        need(not path.is_symlink() and path.is_file(), 'Не удалось прочитать программу проверки')
+        return path.read_bytes()
+    except OSError:
+        raise Refused('Не удалось прочитать программу проверки') from None
+
+
+def accept(raw):
+    """The whole judgement of an archive: it must be exactly what this tool writes."""
+    files = unpack(raw)
+    own = own_bytes()
+    need(files[f'{CHECKS}/{OWN}'] == own, 'Программа проверки в архиве отличается от запущенной')
+    need(pack(contents({x: files[x] for x in FIXED}, own)) == raw, 'Комплект отличается от того, что пишет этот сборщик')
+    return files
+
+
+def linked(st):
+    return stat.S_ISLNK(st.st_mode) or bool(getattr(st, 'st_file_attributes', 0) & 0x400)
+
+
+def observe(name, number):
+    need(re.fullmatch('[0-9a-f]{64}', number or ''), 'SHA-256 нужен целиком: 64 знака 0-9 a-f')
+    path = Path(name)
+    try:
+        st = path.lstat()
+        need(not linked(st) and stat.S_ISREG(st.st_mode) and st.st_size <= MAX_TOTAL + (1 << 20), 'Архив недоступен, это ссылка или не файл')
+        raw = path.read_bytes()
+    except OSError:
+        raise Refused('Архив недоступен') from None
+    need(digest(raw) == number, 'Заявленный SHA-256 не совпал с фактическим')
+    return raw
+
+
+def tree(folder):
+    """Every name below folder, without following links: {relative name: bytes}. Read-only."""
+    root = Path(folder)
+    try:
+        st = root.lstat()
+        need(root.is_absolute() and not linked(st) and stat.S_ISDIR(st.st_mode)
+             and os.path.normcase(os.path.realpath(root)) == os.path.normcase(str(root)),
+             'Нужен прямой полный путь к распакованной папке, без ссылок и сокращённых имён')
+        found, pending = {}, [root]
+        while pending:
+            here = pending.pop()
+            for item in sorted(here.iterdir()):
+                st, name = item.lstat(), item.relative_to(root).as_posix()
+                need(not linked(st), f'В распакованной папке ссылка: {name}')
+                if stat.S_ISDIR(st.st_mode):
+                    need(not os.path.ismount(item), f'В распакованной папке точка монтирования: {name}')
+                    pending.append(item)
+                elif stat.S_ISREG(st.st_mode):
+                    need(name in NAMES, f'Лишний файл в распакованной папке: {name}')
+                    need(st.st_nlink == 1, f'Файл распакованной папки связан с другим: {name}')
+                    found[name] = item.read_bytes()
+                else:
+                    raise Refused(f'В распакованной папке особый файл: {name}')
+    except OSError:
+        raise Refused('Распакованная папка недоступна или изменилась во время чтения') from None
+    return found
+
+
+def check(archive, number, folder=None):
+    raw = observe(archive, number)
+    files = accept(raw)
+    if folder is not None:
+        found = tree(folder)
+        for name in sorted(NAMES):
+            need(name in found, f'В распакованной папке отсутствует: {name}')
+            need(found[name] == files[name], f'Распакованный файл изменён: {name}')
+        need(tree(folder) == found, 'Распакованная папка изменилась во время проверки')
+    need(observe(archive, number) == raw, 'Архив изменился во время проверки')
+
+
+def build(out):
+    """From the repository this file lives in. Every pinned file is judged before anything is written."""
+    target = Path(out)
+    need(target.is_absolute() and target.suffix.lower() == '.zip', 'Нужен полный путь к новому файлу .zip')
+    need(not os.path.lexists(target), 'По этому пути уже что-то есть. Нужен новый файл')
+    try:
+        parent = target.parent
+        need(parent.is_dir() and os.path.normcase(os.path.realpath(parent)) == os.path.normcase(str(parent)),
+             'Папка назначения недоступна или путь к ней проходит через ссылку')
+        repo = HERE.parent.parent
+        fixed = {}
+        for name in FIXED:
+            path = HERE / name if '/' not in name else repo / name
+            need(not path.is_symlink() and path.is_file(), f'Файл программы отсутствует: {name}')
+            fixed[name] = path.read_bytes()
+    except OSError:
+        raise Refused('Файлы программы недоступны') from None
+    need(not (target.parent == HERE or HERE in target.parents or repo in target.parents),
+         'Комплект нельзя сохранять внутри программы')
+    archive = pack(contents(fixed, own_bytes()))
+    accept(archive)
+    return target, archive
+
+
+def publish(target, archive):
+    with open(target, 'xb') as f:
+        f.write(archive)
+        f.flush()
+        os.fsync(f.fileno())
+    return target.read_bytes() == archive
+
+
+def main(args):
+    say = lambda stream, text: getattr(sys, stream) and getattr(sys, stream).write(text + '\n')
+    mode = args[0] if args else ''
+    making = mode == '--out'
+    no = 'Комплект тренировки не создан.' if making else 'Комплект тренировки не принят.'
+    try:
+        need((len(args), mode) in ((2, '--out'), (3, '--check'), (4, '--check-unpacked'))
+             and all(x.strip() and not x.startswith('-') for x in args[1:]), USAGE)
+        if making:
+            target, archive = build(args[1])
+        else:
+            check(*args[1:])
+    except Refused as error:
+        say('stderr', f'{no} {error}')
+        return 2
+    except (Exception, KeyboardInterrupt) as error:
+        say('stderr', f'{no} Прервано ошибкой {type(error).__name__}')
+        return 2
+    if not making:
+        say('stdout', f'Комплект тренировки принят' + ('; распакованная папка сверена' if mode == '--check-unpacked' else '')
+            + f': {FORMAT}\nSHA-256: {args[2]}')
+        return 0
+    try:
+        ok = publish(target, archive)
+    except (Exception, KeyboardInterrupt) as error:
+        say('stderr', f'Комплект тренировки не записан: {type(error).__name__}')
+        return 3
+    if not ok:
+        say('stderr', f'Комплект тренировки не подтверждён: по этому пути другие байты. Не используйте его: {target}')
+        return 3
+    say('stdout', f'Комплект тренировки создан: {target}\nSHA-256: {digest(archive)}\n{OWN}: {digest(own_bytes())}')
+    return 0
+
+
+if __name__ == '__main__':
+    raise SystemExit(main(sys.argv[1:]))
```

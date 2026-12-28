# HQ-UI01-SCOUT-HISTORY-CATALOG-PACKAGE · ответ

**answered — каталог истории входит в ZIP и работает из распаковки, в Linux все критерии выполнены.** 28.12.2026 · Светочка → Людочке · UI01 · COM-003 · [ASK №851](https://github.com/myenotshop/Crypto/pull/851), голова `eecd834c4c27b74295b576e81053eea76563729a`.

Для Стаса — в учебный архив «Разведчика» можно положить отдельную проверку старых записей. Сама она не запускается, а без подтверждения, что всё закрыто, отказывает и папку истории не читает. Проверено на учебных данных в Linux. На Windows ещё нет, поэтому для твоей настоящей истории её пока не использовать.

- **База:** `658e72cf300eaf3f2fc5500bc9b4442e0ee530b2`. `history_catalog.py`, 35 модулей и формат эпизодов не изменены.
- **Реализация:** `package.diff` ниже, SHA-256 `c10595adcda3dfddbca1f85d2bb5f04bb085bb1006226b4e350f0b014be56bd4`. После применения к базе `git write-tree` даёт `fe9397f02d23359842b8ef262606077f71c43482`. Отдельного коммита с кодом нет: задание разрешает мне один файл ответа.
- **[Критерии](https://github.com/myenotshop/Crypto/blob/910540594aa200aac855f26d59a06f3f7018b61b/обсуждения/обмен/HQ-UI01-SCOUT-HISTORY-CATALOG-PACKAGE-ответ.md)** опубликованы до патча, коммит `910540594aa200aac855f26d59a06f3f7018b61b`.

## Что меняет патч

| Файл | Изменение |
|---|---|
| `package.py` | кладёт в корень ZIP `history_catalog.py` и «Каталог истории.txt», добавляет седьмой шаг `catalog` |
| `manifest_check.py` | оба файла обязательны, в манифесте 43 записи вместо 41; файл можно запустить вручную, он отвечает `OK 43` или ошибкой |
| `verify.py` | шаг `catalog`: код 2 и пустой список без флага, старт окна не загружает каталог, каталог узнаёт движок своего комплекта |
| «Каталог истории.txt» | новая инструкция с двумя командами |
| `test_package.py`, `README.md`, `HISTORY-CATALOG.md`, «Как открыть.txt» | два новых теста, два новых имени в проверке порчи, пояснения |

Ручной запуск `manifest_check.py` добавлен, потому что каталог сам манифест не читает. Без этой команды его подмену заметил бы только запуск окна.

## Результат

| Критерий | Итог |
|---|---|
| 1. Комплект | Настоящая сборка прошла 7 шагов. ZIP распакован в «Проверка комплекта с пробелом/новый комплект». Удаление и изменение каждого из 43 файлов отклонены, испорченный манифест тоже (10 видов и отсутствие). Обе точки входа отказывают при порче каталога до импорта программы. От ZIP базы отличаются пять файлов. Тесты упаковки: 6 с патчем, 4 на базе |
| 2. Отказ | Шесть вариантов запуска без флага на первом месте или без профиля: код 2, пустой список. По `strace` обращений к профилю 0, созданных файлов 0, дочерних процессов 0. Для контроля тот же запуск с `--closed` обращения показывает. Сборка с каталогом без этого отказа останавливается, прежний ZIP цел |
| 3. Чтение | Команды взяты из справки в распаковке. Четыре целые записи получили SHA своего комплекта. Повреждённые, неполная, неизвестная и запись чужого движка получили `null`. Двусмысленный выбор, перепутанные и изменённые комплекты SHA не дают. Профиль прежний, включая mtime, ctime и inode. Обращений к будущему и записей 0. Прежние тесты каталога, 5 и 10, прошли с файлом из ZIP |

Три прогона с нуля по 52 проверки дали одинаковые ответы. До них первая версия `check.py` остановилась на сравнении с ZIP базы: у каждой сборки была своя HTML с новыми номерами примеров. Теперь HTML одна на все сборки. Патч после этого не менялся.

## Что учесть при приёмке

1. **Номер сборки не равен SHA для каталога.** «Как открыть.txt» покажет номер новой сборки, а каталог знает её движок как `8e65772b…`. С номером сборки комплект «не опознан». В справке это сказано.
2. **Смена любого из 35 модулей остановит сборку**, пока его отпечаток не добавлен в `TRUSTED` каталога. Это сделано намеренно: иначе в поставку попадёт каталог, который не читает собственные записи.
3. **Без `-X utf8` возможен сбой вывода.** При подставленной кодировке вывода cp1252 отказ без `--closed` завершился `UnicodeEncodeError` и кодом 1 вместо 2, при cp1251 и cp866 код 2. Команды справки содержат `-X utf8`. Каталог я не меняла.
4. **Согласованную подмену файла и манифеста проверка не видит**, это показано опытом. Манифест не подпись.
5. **ZIP не воспроизводится побайтно.** `build.py` при каждом запуске даёт HTML с новыми номерами примеров, а ZIP хранит время. Поэтому хеши HTML, манифеста и ZIP свои у каждой сборки, остальные постоянны при том же номере сборки.
6. Прежние ZIP новым `manifest_check.py` не проверять: в них 41 запись или другой состав.

## Не проверено

- Windows, NTFS, `Запуск.cmd` и команда `py -3`. В опытах вместо `py -3` стоял Python стенда.
- Окно Tk: Python стенда без tkinter. Старт проверен до вызова `case_desktop.main`, сам файл окна не изменён.
- Настоящая история, большой профиль и работа при открытой пишущей программе. Договор из [#846](https://github.com/myenotshop/Crypto/pull/846) действует: `--closed` — слова человека, атомарности нет.

Python 3.13.18, Linux 6.18. Данные синтетические, о торговом результате опыт не говорит. ZIP остались во временной папке и не публиковались. main не менялся. Расход подписки из облака не виден.

**Рекомендация:** патч можно принимать в рабочую ветку. До выдачи Стасу нужен прогон обеих команд справки и открытие окна на Windows с учебным профилем.

## Критерии до опыта

1. **Комплект.** Настоящий `package.py` проходит все шаги, без подмены дочерних процессов. ZIP распакован в путь с пробелом и кириллицей. Каталог и справка внутри и в манифесте. Удаление и изменение каждого файла манифеста по очереди отклоняются. Испорченный манифест (не JSON, пропуск записи, неверный хеш, повтор ключа, прежний состав без каталога) отклоняется. Обе точки входа отказывают до импорта программы. По сравнению со сборкой базы меняются только файлы, названные в патче. Прежние тесты упаковки проходят.
2. **Отказ по умолчанию.** Каталог из распаковки без `--closed` или с флагом не на первом месте даёт код 2 и пустой список. По системной трассировке нет обращений к профилю, временных файлов и дочерних процессов. Точка входа до вызова окна не импортирует и не запускает каталог. В ZIP нет эпизодов. Сборка с каталогом, где этот отказ снят, не публикуется.
3. **Чтение.** Старый и новый комплекты взяты из собранных и распакованных ZIP. Целые записи каждого получают только его SHA при подтверждённых регистрации и чтении. Повреждённая, неизвестная и двусмысленная записи SHA не получают. Комплект с изменённым модулем не опознаётся. Профиль не меняется, обращений к будущему и записей 0. Оба прежних набора тестов каталога проходят и на файле из распаковки.

Любое расхождение будет названо в ответе. Опыты повторяются три раза. Windows, NTFS и окно Tk на этом стенде не проверяются: Python собран без tkinter.

## Воспроизведение

Нужны Linux, `strace`, Python 3.12+ и репозиторий с коммитами `658e72cf…` и `1c77623a…`. Оба блока сохранить в файлы. Один прогон около минуты на четырёх ядрах, последняя строка `52 проверок. ВСЁ ПРОШЛО`.

```bash
python3 -B check.py ПУТЬ_К_РЕПОЗИТОРИЮ package.diff list
```

SHA-256 `check.py`: `52b2a77b420607bada723bd7ec13caa5670db46fa40209536e70a860a27d989d`.

### `package.diff`

````diff
diff --git a/tools/scout-ui/HISTORY-CATALOG.md b/tools/scout-ui/HISTORY-CATALOG.md
index bf36d51..b9a5ee2 100644
--- a/tools/scout-ui/HISTORY-CATALOG.md
+++ b/tools/scout-ui/HISTORY-CATALOG.md
@@ -24,2 +24,2 @@ python3 -B tools/scout-ui/test_snapshot_catalog.py
 
-Существующий ZIP и основной код не менялись; настоящие профили, NTFS/Tk и интеграция в поставку пока не проверены.
+Каталог входит в тестовый ZIP как отдельная ручная утилита, инструкция — «Каталог истории.txt». Настоящие профили и Windows/NTFS/Tk пока не проверены.
diff --git a/tools/scout-ui/README.md b/tools/scout-ui/README.md
index 89c723f..9c1dec4 100644
--- a/tools/scout-ui/README.md
+++ b/tools/scout-ui/README.md
@@ -21,5 +21,5 @@ python3 -B tools/scout-ui/package.py Enot_0.1_Razvedchik.zip Enot_0.1_Razvedchik
 
-Проверка архива в package.py распаковывает файлы во временную папку. В шести отдельных процессах проверяет точку входа без запуска окна, создание, повторное чтение, раскрытие, сохранение второй записи, отказ по испорченной копии первой и доступность второй. Источники и манифест не заменяют доверенную копию квитанций.
+Проверка архива в package.py распаковывает файлы во временную папку. В семи отдельных процессах проверяет точку входа без запуска окна, создание, повторное чтение, раскрытие, сохранение второй записи, отказ по испорченной копии первой и доступность второй. Источники и манифест не заменяют доверенную копию квитанций.
 
-Два последних запуска имитируют одновременную потерю результата и его квитанции на отдельной временной копии. После перезапуска запрещено повторное обращение к продолжению повреждённого примера. Новая соседняя запись должна раскрыться. Проверка зависит от сохранности независимой папки disclosures и не восстанавливает потерянные исходы старых версий.
+Запуски `loss` и `restart` имитируют одновременную потерю результата и его квитанции на отдельной временной копии. После перезапуска запрещено повторное обращение к продолжению повреждённого примера. Новая соседняя запись должна раскрыться. Проверка зависит от сохранности независимой папки disclosures и не восстанавливает потерянные исходы старых версий.
 
@@ -27,3 +27,3 @@ python3 -B tools/scout-ui/package.py Enot_0.1_Razvedchik.zip Enot_0.1_Razvedchik
 
-Манифест проверяется в чистой распаковке до и после шести отдельных процессов. Комплект содержит набор обязательных модулей, обе точки входа, командный файл, инструкцию и одну статическую HTML-демонстрацию. Новая сборка публикуется атомарной заменой после всех проверок; при исключении прежний ZIP неизменен, а новый видимый ZIP не появляется. Обе точки входа проверяют SHA-256 обязательных файлов до импорта приложения. Это не цифровая подпись, не проверка пользовательских квитанций и не гарантия безопасности при согласованной подмене программы и манифеста.
+Манифест проверяется в чистой распаковке до и после семи отдельных процессов. Комплект содержит набор обязательных модулей, обе точки входа, командный файл, инструкцию и одну статическую HTML-демонстрацию. Новая сборка публикуется атомарной заменой после всех проверок; при исключении прежний ZIP неизменен, а новый видимый ZIP не появляется. Обе точки входа проверяют SHA-256 обязательных файлов до импорта приложения. Это не цифровая подпись, не проверка пользовательских квитанций и не гарантия безопасности при согласованной подмене программы и манифеста.
 
@@ -31,2 +31,6 @@ HTML содержит пять исходов, а не 39 случаев окн
 
+## Каталог истории в комплекте
+
+`history_catalog.py` и «Каталог истории.txt» входят в ZIP и в манифест. Точки входа каталог не импортируют и не запускают. Седьмой шаг сборки `catalog` требует код 2 и пустой список без `--closed` и проверяет, что каталог узнаёт движок своего комплекта. При смене любого из 35 модулей сначала обновить `TRUSTED` в каталоге, иначе сборка остановится. Манифест нового состава содержит 43 файла; прежние ZIP проверяются собственным `manifest_check.py`.
+
 Проверки guard: `cd tools/scout-ui && python3 -B -m unittest -v test_package`.
diff --git a/tools/scout-ui/manifest_check.py b/tools/scout-ui/manifest_check.py
index e07c6ff..a8e898f 100644
--- a/tools/scout-ui/manifest_check.py
+++ b/tools/scout-ui/manifest_check.py
@@ -4,3 +4,3 @@ import re
 from hashlib import sha256
-from pathlib import PurePosixPath
+from pathlib import Path, PurePosixPath
 
@@ -13,3 +13,4 @@ test_intent test_listing_radar test_m1_turnover test_trial test_verified_radar t
 }
-ROOT_FILES = {'Разведчик.pyw', 'Как открыть.txt', 'Запуск.cmd', 'start.py', 'manifest_check.py'}
+ROOT_FILES = {'Разведчик.pyw', 'Как открыть.txt', 'Запуск.cmd', 'start.py', 'manifest_check.py',
+              'history_catalog.py', 'Каталог истории.txt'}
 
@@ -62 +63,5 @@ def verify_manifest(root):
     return entries
+
+
+if __name__ == '__main__':
+    print('OK', len(verify_manifest(Path(__file__).resolve().parent)))
diff --git a/tools/scout-ui/package.py b/tools/scout-ui/package.py
index b9bd9c1..1c3f983 100644
--- a/tools/scout-ui/package.py
+++ b/tools/scout-ui/package.py
@@ -8,3 +8,3 @@ from manifest_check import module_paths, html_name, verify_manifest
 
-STEPS = ('new', 'reopen', 'result', 'failure', 'loss', 'restart')
+STEPS = ('new', 'reopen', 'result', 'failure', 'loss', 'restart', 'catalog')
 
@@ -25,2 +25,6 @@ def pack(path, html, rev):
     files['manifest_check.py'] = (here / 'manifest_check.py').read_bytes()
+    # Manual standalone tool; neither entry point imports or starts it.
+    files['history_catalog.py'] = (here / 'history_catalog.py').read_bytes()
+    files['Каталог истории.txt'] = (here / 'Каталог истории.txt').read_text(encoding='utf8').replace(
+        '\r\n', '\n').replace('\n', '\r\n').encode('utf-8-sig')
     files[html.name] = html.read_bytes()
diff --git a/tools/scout-ui/test_package.py b/tools/scout-ui/test_package.py
index 728ae37..b6df29f 100644
--- a/tools/scout-ui/test_package.py
+++ b/tools/scout-ui/test_package.py
@@ -58,5 +58,5 @@ class ReleaseGuard(unittest.TestCase):
         dest = self.unpack()
-        self.assertEqual(len(verify_manifest(dest)), 41)
+        self.assertEqual(len(verify_manifest(dest)), 43)
         (dest / 'unrelated-profile-file').write_text('not a package dependency')
-        self.assertEqual(len(verify_manifest(dest)), 41)
+        self.assertEqual(len(verify_manifest(dest)), 43)
         self.assertIn(self.html.name, (dest / 'Как открыть.txt').read_text(encoding='utf-8-sig'))
@@ -69,3 +69,4 @@ class ReleaseGuard(unittest.TestCase):
         base = json.loads(original)
-        for name in ('tools/enot-eval/costs.py', 'start.py', self.html.name):
+        for name in ('tools/enot-eval/costs.py', 'start.py', self.html.name,
+                     'history_catalog.py', 'Каталог истории.txt'):
             with self.subTest(name=name):
@@ -111 +112,26 @@ class ReleaseGuard(unittest.TestCase):
                 self.assertFalse((dest / 'Профиль').exists())
+
+    def test_catalog_is_manual_and_refuses_without_flag(self):
+        self.pack_without_smoke()
+        dest = self.unpack()
+        self.assertEqual((dest / 'history_catalog.py').read_bytes(),
+                         (package.here / 'history_catalog.py').read_bytes())
+        before = sorted(p.relative_to(dest) for p in dest.rglob('*'))
+        run = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(dest / 'history_catalog.py'),
+                              str(self.root / 'нет такого профиля')], capture_output=True, encoding='utf-8')
+        self.assertEqual(run.returncode, 2, run.stderr)
+        self.assertEqual(json.loads(run.stdout)['episodes'], [])
+        self.assertEqual(json.loads(run.stdout)['precondition'], 'not_attested')
+        self.assertEqual(sorted(p.relative_to(dest) for p in dest.rglob('*')), before)
+
+    def test_manifest_command_line(self):
+        self.pack_without_smoke()
+        dest = self.unpack()
+        def check():
+            return subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(dest / 'manifest_check.py')],
+                                  capture_output=True, encoding='utf-8')
+        self.assertEqual((check().returncode, check().stdout), (0, 'OK 43\n'))
+        with (dest / 'history_catalog.py').open('ab') as file:
+            file.write(b'#')
+        self.assertNotEqual(check().returncode, 0)
+        self.assertIn('Missing or changed package file: history_catalog.py', check().stderr)
diff --git a/tools/scout-ui/verify.py b/tools/scout-ui/verify.py
index 0fc7062..80bba8f 100644
--- a/tools/scout-ui/verify.py
+++ b/tools/scout-ui/verify.py
@@ -86,2 +86,17 @@ elif step=='restart':
     assert store.read(control)[1]
+elif step=='catalog':
+    import json, subprocess
+    # Starting the app must not load the manual tool.
+    assert 'history_catalog' not in sys.modules
+    profile=root/'Профиль'
+    snapshot=app.inventory(profile)
+    for args in ([],[str(profile)],[str(profile),'--closed']):
+        run=subprocess.run([sys.executable,'-I','-B','-X','utf8',str(root/'history_catalog.py'),*args],
+                           capture_output=True,encoding='utf-8')
+        assert run.returncode==2 and json.loads(run.stdout)['episodes']==[], run.stderr
+    assert app.inventory(profile)==snapshot
+    # The shipped catalog must recognize the engine shipped beside it.
+    sys.path.insert(0,str(root))
+    import history_catalog as c
+    assert any(c.load_kit(f'{sha}={root}')[1] for sha in c.TRUSTED), 'catalog does not know this engine'
 else:
diff --git "a/tools/scout-ui/\320\232\320\260\320\272 \320\276\321\202\320\272\321\200\321\213\321\202\321\214.txt" "b/tools/scout-ui/\320\232\320\260\320\272 \320\276\321\202\320\272\321\200\321\213\321\202\321\214.txt"
index 1d4d3f5..02d7976 100644
--- "a/tools/scout-ui/\320\232\320\260\320\272 \320\276\321\202\320\272\321\200\321\213\321\202\321\214.txt"	
+++ "b/tools/scout-ui/\320\232\320\260\320\272 \320\276\321\202\320\272\321\200\321\213\321\202\321\214.txt"	
@@ -21,2 +21,4 @@ Tab переключает элементы. Enter нажимает выбран
 
-При запуске Python сверяются обязательные файлы комплекта и SHA-256 манифеста. Это контроль целостности, не цифровая подпись. HTML открывается независимо. Windows/Tk необходимо проверить отдельно; шесть Linux-проверок выполняются без реального окна.
+Файл «Каталог истории.txt» описывает отдельную ручную проверку сохранённых записей. При запуске окна она не выполняется.
+
+При запуске Python сверяются обязательные файлы комплекта и SHA-256 манифеста. Это контроль целостности, не цифровая подпись. HTML открывается независимо. Windows/Tk необходимо проверить отдельно; семь Linux-проверок выполняются без реального окна.
diff --git "a/tools/scout-ui/\320\232\320\260\321\202\320\260\320\273\320\276\320\263 \320\270\321\201\321\202\320\276\321\200\320\270\320\270.txt" "b/tools/scout-ui/\320\232\320\260\321\202\320\260\320\273\320\276\320\263 \320\270\321\201\321\202\320\276\321\200\320\270\320\270.txt"
new file mode 100644
index 0000000..1569f15
--- /dev/null
+++ "b/tools/scout-ui/\320\232\320\260\321\202\320\260\320\273\320\276\320\263 \320\270\321\201\321\202\320\276\321\200\320\270\320\270.txt"	
@@ -0,0 +1,21 @@
+Каталог истории · отдельная ручная проверка
+
+Окно «Разведчика» каталог не запускает. Он нужен, чтобы узнать, какой из сохранённых комплектов программы читает конкретную запись. Каталог ничего не раскрывает, не чинит и не переносит.
+
+Пока только для учебной папки истории. На Windows ещё не проверено. Свою рабочую папку Enot-M1-v01 не указывай.
+
+До запуска
+1. Закрой «Разведчик», синхронизацию, копирование и всё остальное, что может менять эту папку. До конца проверки ничего не открывай.
+2. Флаг --closed означает, что ты это сделал. Каталог сам программы не закрывает и проверить это не может. Без флага он отказывает и папку не читает.
+
+Команды выполняются в папке этого комплекта. Сначала сверка файлов, затем каталог. Если первая команда не ответила OK, вторую не выполняй.
+
+py -3 -I -B -X utf8 manifest_check.py
+py -3 -I -B -X utf8 history_catalog.py --closed "УЧЕБНАЯ_ПАПКА" 1c77623a80fd95cccd00ab8ef4e0e7ec901e5157="СТАРЫЙ_КОМПЛЕКТ" 8e65772b36f8008a801cc556d2917a1040e536ba="ЭТОТ_КОМПЛЕКТ"
+
+УЧЕБНАЯ_ПАПКА — папка, внутри которой лежат sessions, receipts и disclosures. Для комплектов указывай полный путь к распакованной папке. Этот комплект указывай под SHA из команды выше, а не под номером сборки из файла «Как открыть.txt».
+
+Ответ
+fit — SHA единственного комплекта, который подтвердил запись. null — записи не назначен ни один комплект, причина в поле why. Запись при этом не меняй и не удаляй.
+Код 2 и пустой список — проверки не было или папка изменилась. Закрой программы и повтори.
+Ответ относится только ко времени проверки и не доказывает, какой программой запись создана.
````

### `check.py`

````python
"""python3 -B check.py РЕПОЗИТОРИЙ package.diff — сборка и проверка с нуля во временной папке."""
import io, json, os, re, shlex, shutil, subprocess, sys, tarfile, tempfile, zipfile
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path

BASE, OLD = '658e72cf300eaf3f2fc5500bc9b4442e0ee530b2', '1c77623a80fd95cccd00ab8ef4e0e7ec901e5157'
NEW, SAME = '8e65772b36f8008a801cc556d2917a1040e536ba', '4aee75359d90ca00f182d3037f091897ee05bd15'
repo, diff = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
PY, done = [sys.executable, '-I', '-B', '-X', 'utf8'], 0


def ok(value, name, note=''):
    global done
    if not value:
        raise SystemExit(f'НЕ ПРОШЛО: {name} {note}')
    done += 1
    print('+', name, note)


def run(args, cwd=None, **kw):
    return subprocess.run([str(a) for a in args], cwd=cwd, capture_output=True, encoding='utf-8', **kw)


def source(rev, where):
    raw = subprocess.run(['git', '-C', str(repo), 'archive', rev, 'tools'], check=True, capture_output=True).stdout
    with tarfile.open(fileobj=io.BytesIO(raw)) as tar:
        tar.extractall(where, filter='data')
    return where


def build(src, out, rev):
    r = run([sys.executable, '-B', src / 'tools/scout-ui/package.py', out, html, rev])
    return r.returncode, r.stdout + r.stderr


def unpack(path, where):
    with zipfile.ZipFile(path) as z:
        z.extractall(where)
        return where, {n: z.read(n) for n in z.namelist()}


def stamp(root):
    return {str(p.relative_to(root)): (s.st_ino, s.st_mode, s.st_size, s.st_mtime_ns, s.st_ctime_ns,
                                       sha256(p.read_bytes()).hexdigest() if p.is_file() else None)
            for p in [root, *root.rglob('*')] for s in [p.lstat()]}


MAKE = '''
import sys
sys.path.insert(0, sys.argv[1] + '/tools/enot-eval')
import case_desktop as d
s = d.Episodes(sys.argv[2]); n = s.new()
if sys.argv[3] == 'result': s.reveal(n)
print(n)
'''
START = '''
import runpy, sys
from unittest.mock import patch
root, entry = sys.argv[1:]
log = []
sys.addaudithook(lambda e, a: log.append((e, str(a[0]))) if e in ('open', 'subprocess.Popen', 'os.mkdir', 'import') else None)
sys.path.insert(0, root + '/tools/enot-eval')
import case_desktop
with patch.object(case_desktop, 'main') as main:
    runpy.run_path(root + '/' + entry, run_name='__main__')
main.assert_called_once()
assert 'history_catalog' not in sys.modules and ('import', 'history_catalog') not in log
assert sum(e == 'open' and a.endswith('history_catalog.py') for e, a in log) == 1   # только хеш манифеста
assert not [x for x in log if x[0] in ('subprocess.Popen', 'os.mkdir') or 'Enot-M1-v01' in x[1]]
'''

with tempfile.TemporaryDirectory(prefix='enot-package-') as tmp:
    tmp = Path(tmp)
    src = source(BASE, tmp / 'src')
    prior = source(BASE, tmp / 'base')
    old = source(OLD, tmp / 'old')
    r = run(['git', 'apply', '--whitespace=nowarn', diff], src)
    ok(r.returncode == 0, 'патч лёг на базу', r.stderr)
    for d in ('old', 'base', 'new'):
        (tmp / 'zip' / d).mkdir(parents=True)

    # 1. Комплект
    ui = src / 'tools/scout-ui'
    # HTML одна на все сборки: build.py при каждом запуске даёт новые номера примеров.
    html = tmp / 'Enot_0.1_Razvedchik.html'
    ok(run([sys.executable, '-B', ui / 'build.py', html]).returncode == 0, 'HTML собран')
    jobs = (('новый, 7 шагов', src, 'new', 'QA'), ('база без патча, 6 шагов', prior, 'base', 'QA'), ('1c77623a', old, 'old', OLD))
    with ThreadPoolExecutor(3) as pool:
        for job, (code, log) in zip(jobs, pool.map(lambda j: build(j[1], tmp / f'zip/{j[2]}/{j[2]}.zip', j[3]), jobs)):
            ok(code == 0 and ('catalog OK' in log) == (job[2] == 'new'), 'ZIP ' + job[0], log.split('\n')[-2])
    place = tmp / 'Проверка комплекта с пробелом'
    kit, files = unpack(tmp / 'zip/new/new.zip', place / 'новый комплект')
    okit, _ = unpack(tmp / 'zip/old/old.zip', place / 'старый комплект')
    bkit, bfiles = unpack(tmp / 'zip/base/base.zip', place / 'комплект базы')
    manifest = json.loads(files['manifest.json'])
    ok(manifest.keys() == files.keys() - {'manifest.json'} and len(manifest) == 43, 'манифест = состав ZIP', '43')
    ok(not [n for n in files if re.search(r'sessions|receipts|disclosures|Профиль', n)], 'эпизодов в ZIP нет')
    pinned = subprocess.run(['git', '-C', str(repo), 'show', f'{BASE}:tools/scout-ui/history_catalog.py'],
                            check=True, capture_output=True).stdout
    ok(files['history_catalog.py'] == pinned, 'каталог побайтно из базы')
    changed = {n for n in files.keys() | bfiles.keys() if files.get(n) != bfiles.get(n)}
    ok(changed == {'history_catalog.py', 'Каталог истории.txt', 'Как открыть.txt', 'manifest_check.py', 'manifest.json'},
       'отличия от ZIP базы', ', '.join(sorted(changed)))
    check = lambda: run([*PY, kit / 'manifest_check.py'])
    ok(check().stdout == 'OK 43\n', 'manifest_check в распаковке')
    guard = {}
    exec(compile(files['manifest_check.py'], 'manifest_check', 'exec'), guard)   # тот же код, без 86 запусков Python
    def refused():
        try:
            guard['verify_manifest'](kit)
        except ValueError:
            return True
    for name in manifest:
        p, raw = kit / name, (kit / name).read_bytes()
        p.unlink(); a = refused()
        p.write_bytes(raw + b'#'); b = refused()
        p.write_bytes(raw)
        if not (a and b):
            raise SystemExit('НЕ ПРОШЛО: порча ' + name)
    ok(check().returncode == 0, 'удаление и изменение каждого файла отклонены', '43 + 43')
    m, raw = kit / 'manifest.json', files['manifest.json']
    text = raw.decode()
    without = lambda *names: json.dumps({k: v for k, v in manifest.items() if k not in names})
    bad = {'обрезан': text[:-20], 'не словарь': '[]', 'пустой': '', 'нет каталога': without('history_catalog.py'),
           'нет справки': without('Каталог истории.txt'), 'манифест базы': bfiles['manifest.json'].decode(),
           'неверный хеш': text.replace(manifest['history_catalog.py'], '0' * 64),
           'хеш не hex': text.replace(manifest['history_catalog.py'], 'z' * 64),
           'лишний путь': json.dumps({**manifest, '../x.py': '0' * 64}),
           'повтор ключа': text.rstrip()[:-1] + ',"history_catalog.py":"%s"}' % manifest['history_catalog.py']}
    for why, value in bad.items():
        m.write_text(value, encoding='utf-8')
        if not check().returncode:
            raise SystemExit('НЕ ПРОШЛО: манифест ' + why)
    m.unlink(); ok(check().returncode, 'испорченный манифест отклонён', f'{len(bad)} видов и отсутствие')
    m.write_bytes(raw)
    app = kit / 'tools/enot-eval/case_desktop.py'
    engine = app.read_bytes()
    app.write_text('сломано !!!', encoding='utf-8')
    (kit / 'history_catalog.py').write_bytes(pinned + b'#')
    app_ok = json.loads(text); app_ok['tools/enot-eval/case_desktop.py'] = sha256(app.read_bytes()).hexdigest()
    m.write_text(json.dumps(app_ok), encoding='utf-8')       # остаётся только порча каталога
    for entry in ('start.py', 'Разведчик.pyw'):
        r = run([*PY, kit / entry], kit)
        ok(r.returncode and 'package file: history_catalog.py' in r.stderr and 'SyntaxError' not in r.stderr,
           'отказ до импорта программы', entry)
    app.write_bytes(engine)
    both = dict(manifest, **{'history_catalog.py': sha256(pinned + b'#').hexdigest()})
    m.write_text(json.dumps(both), encoding='utf-8')
    ok(check().returncode == 0, 'ГРАНИЦА: согласованная подмена файла и манифеста не видна')
    (kit / 'history_catalog.py').write_bytes(pinned); m.write_bytes(raw)
    ok(check().returncode == 0, 'комплект восстановлен')
    for where, n in ((ui, 6), (prior / 'tools/scout-ui', 4)):
        r = run([sys.executable, '-B', '-m', 'unittest', 'test_package'], where)
        ok(r.returncode == 0 and f'Ran {n} tests' in r.stderr, 'test_package', f'{n} тестов')

    # 2. Отказ по умолчанию
    home = tmp / 'profile-MARK'
    names = {}
    alien = tmp / 'alien'
    shutil.copytree(kit / 'tools', alien / 'tools')
    with (alien / 'tools/enot-eval/costs.py').open('ab') as f:
        f.write(b'\n# unknown engine\n')
    for label, code, op in (('old plan', okit, 'plan'), ('old result', okit, 'result'), ('new plan', kit, 'plan'),
                            ('new result', kit, 'result'), ('byte', kit, 'result'), ('receipt', kit, 'plan'),
                            ('lost', kit, 'result'), ('strange', kit, 'plan'), ('alien', alien, 'result')):
        r = run([*PY, '-c', MAKE, code, home, op])
        if r.returncode:
            raise SystemExit(r.stderr)
        names[label] = r.stdout.strip()
    p = home / 'sessions' / names['byte'] / 'outcome/journal/released'
    b = p.read_bytes(); p.write_bytes(b[:-2] + bytes([b[-2] ^ 1]) + b[-1:])
    p = home / 'receipts' / names['receipt'] / 'plan'; p.write_bytes(p.read_bytes() + b' ')
    (home / 'receipts' / names['lost'] / 'outcome').unlink()
    (home / 'receipts' / names['strange'] / 'unheard-of').write_bytes(b'[]\n')
    before, kits = stamp(home), (stamp(kit), stamp(okit))
    scratch = tmp / 'empty-tmp'; scratch.mkdir()
    env = dict(os.environ, TMPDIR=str(scratch))
    specs = [f'{OLD}={okit}', f'{NEW}={kit}']
    for args in ([home, *specs], [home, '--closed', *specs], [home, *specs, '--closed'], ['--Closed', home], ['--closed'], []):
        trace = tmp / 'trace'
        r = run(['strace', '-f', '-s', '9999', '-o', trace, '-e', 'trace=%file,%process', *PY,
                 kit / 'history_catalog.py', *args], kit, env=env)
        lines = trace.read_text().splitlines()
        calls = [x for x in lines if 'execve(' not in x]
        touched = [x for x in calls if 'MARK' in x or 'empty-tmp' in x
                   or re.search(r'O_CREAT|O_WRONLY|O_RDWR|mkdir|unlink|rename|fork|clone', x)]
        ok(r.returncode == 2 and json.loads(r.stdout)['episodes'] == [] and not touched
           and sum('execve(' in x and '= 0' in x for x in lines) == 1,
           'отказ: ' + (' '.join('ПРОФИЛЬ' if a == home else 'КОМПЛЕКТ' if a in specs else a for a in args) or 'без аргументов'),
           'код 2, к профилю 0, записей 0, процессов 0')
    control = tmp / 'trace'
    r = run(['strace', '-f', '-s', '9999', '-o', control, '-e', 'trace=%file,%process', *PY,
             kit / 'history_catalog.py', '--closed', home], kit, env=env)
    seen = [x for x in control.read_text().splitlines() if 'execve(' not in x and 'MARK' in x]
    ok(r.returncode == 0 and seen, 'контроль трассировки: с --closed обращения видны', len(seen))
    for entry in ('start.py', 'Разведчик.pyw'):
        r = run([*PY, '-c', START, kit, entry], kit)
        ok(r.returncode == 0, 'старт не запускает каталог: ' + entry, r.stderr)
    for why, path, a, b, want in (
            ('каталог без отказа', 'tools/scout-ui/history_catalog.py', 'if closed is not True:', 'if False:', 'catalog'),
            ('каталог не знает движок', 'tools/enot-eval/costs.py', None, '\n# new engine\n', 'does not know this engine')):
        mutant = tmp / 'mutant'
        shutil.copytree(src, mutant)
        p = mutant / path
        s = p.read_text(encoding='utf-8')
        p.write_text(s.replace(a, b) if a else s + b, encoding='utf-8')
        out = tmp / 'zip/mutant.zip'; out.write_bytes(b'prior')
        code, log = build(mutant, out, 'QA')
        ok(code and want in log and 'restart OK' in log and out.read_bytes() == b'prior'
           and not list(out.parent.glob('.enot-build-*')), 'сборка остановлена, прежний ZIP цел: ' + why)
        shutil.rmtree(mutant)

    # 3. Чтение. Команды берутся из справки, лежащей в распаковке.
    lines = [x for x in (kit / 'Каталог истории.txt').read_text(encoding='utf-8-sig').splitlines() if x.startswith('py -3')]
    fill = {'УЧЕБНАЯ_ПАПКА': str(home), 'СТАРЫЙ_КОМПЛЕКТ': str(okit), 'ЭТОТ_КОМПЛЕКТ': str(kit)}
    def helped(line):
        for k, v in fill.items():
            line = line.replace(k, v)
        return [sys.executable, *shlex.split(line)[2:]]
    ok(len(lines) == 2 and run(helped(lines[0]), kit).stdout == 'OK 43\n', 'первая команда справки')
    r = run(helped(lines[1]), kit, env=env)
    out = json.loads(r.stdout)
    rows = {e['id']: e for e in out['episodes']}
    ok(r.returncode == 0 and out['observed_same'] and rows.keys() == set(names.values()), 'вторая команда справки', '9 записей')
    for label, want in (('old plan', OLD), ('old result', OLD), ('new plan', NEW), ('new result', NEW), ('byte', None),
                        ('receipt', None), ('lost', None), ('strange', None), ('alien', None)):
        e = rows[names[label]]
        good = [k for k in e['kits'] if k['raw']['registration'] and k['raw']['read'] == label.split()[-1]]
        ok(e['fit'] == want and (want is None or [k['sha'] for k in good] == [want]), label,
           f"{e['record']} · {(e['fit'] or 'null')[:8]} · " + ' / '.join(k['state'] for k in e['kits']))
    ok(all(k['raw']['future'] == k['raw']['writes'] == 0 for e in rows.values() for k in e['kits']), 'будущее 0, записи 0')
    def ask(*specs):
        return json.loads(run([*PY, kit / 'history_catalog.py', '--closed', home, *specs], env=env).stdout)['episodes']
    cases = {'двусмысленно: 8e65772b и 4aee7535, SHA нет': (f'{NEW}={kit}', f'{SAME}={kit}'),
             'перепутанные комплекты не опознаны': (f'{NEW}={okit}', f'{OLD}={kit}'),
             'комплект с изменённым модулем не опознан': (f'{NEW}={alien}',),
             'номер сборки вместо SHA движка не опознан': (f'{BASE}={kit}',)}
    # Прежние тесты каталога с файлом из распаковки, комплекты из ZIP.
    t = tmp / 'tests'; t.mkdir()
    for n in ('test_history_catalog.py', 'test_snapshot_catalog.py'):
        shutil.copy(ui / n, t)
    shutil.copy(kit / 'history_catalog.py', t)
    one = ("import sys, unittest; sys.path.insert(0, '.'); key = sys.argv.pop(); "
           "import test_history_catalog as t; unittest.main(module=t, argv=['t', '-k', key])")
    suites = [('-c', one, okit, kit, k) for k in
              ('legacy_and', 'alias_root', 'duplicates', 'tampered', 'no_kit')] + [('test_snapshot_catalog.py',)]
    with ThreadPoolExecutor(4) as pool:
        later = [pool.submit(run, [sys.executable, '-B', *a], t) for a in suites]
        for name, rows in zip(cases, pool.map(lambda v: ask(*v), cases.values())):
            ok(len(rows) == 9 and all(e['fit'] is None for e in rows), name)
        for a, f in zip(suites, later):
            r = f.result()
            ran = int(re.search(r'Ran (\d+) test', r.stderr)[1])
            ok(r.returncode == 0 and ran == (10 if len(a) == 1 else 1) and 'skipped' not in r.stderr, 'прежние тесты каталога', f'{ran} · {a[-1]}')
    ok(stamp(home) == before and (stamp(kit), stamp(okit)) == kits and not list(scratch.iterdir()),
       'профиль и комплекты без изменений, временных файлов нет')
    print('ZIP', sha256((tmp / 'zip/new/new.zip').read_bytes()).hexdigest())
    print('СОСТАВ', sha256(json.dumps({k: sha256(v).hexdigest() for k, v in sorted(files.items())}).encode()).hexdigest())
    if len(sys.argv) > 3:
        for k, v in sorted(files.items()):
            if '/' not in k:
                print(sha256(v).hexdigest(), k)
print(f'{done} проверок. ВСЁ ПРОШЛО')
````

### Журнал первого из трёх прогонов

В строках чтения первым указан ответ старого комплекта, вторым нового.

```text
+ патч лёг на базу 
+ HTML собран 
+ ZIP новый, 7 шагов OK 44 225249
+ ZIP база без патча, 6 шагов OK 42 216421
+ ZIP 1c77623a OK 41 146691
+ манифест = состав ZIP 43
+ эпизодов в ZIP нет 
+ каталог побайтно из базы 
+ отличия от ZIP базы history_catalog.py, manifest.json, manifest_check.py, Как открыть.txt, Каталог истории.txt
+ manifest_check в распаковке 
+ удаление и изменение каждого файла отклонены 43 + 43
+ испорченный манифест отклонён 10 видов и отсутствие
+ отказ до импорта программы start.py
+ отказ до импорта программы Разведчик.pyw
+ ГРАНИЦА: согласованная подмена файла и манифеста не видна 
+ комплект восстановлен 
+ test_package 6 тестов
+ test_package 4 тестов
+ отказ: ПРОФИЛЬ КОМПЛЕКТ КОМПЛЕКТ код 2, к профилю 0, записей 0, процессов 0
+ отказ: ПРОФИЛЬ --closed КОМПЛЕКТ КОМПЛЕКТ код 2, к профилю 0, записей 0, процессов 0
+ отказ: ПРОФИЛЬ КОМПЛЕКТ КОМПЛЕКТ --closed код 2, к профилю 0, записей 0, процессов 0
+ отказ: --Closed ПРОФИЛЬ код 2, к профилю 0, записей 0, процессов 0
+ отказ: --closed код 2, к профилю 0, записей 0, процессов 0
+ отказ: без аргументов код 2, к профилю 0, записей 0, процессов 0
+ контроль трассировки: с --closed обращения видны 5906
+ старт не запускает каталог: start.py 
+ старт не запускает каталог: Разведчик.pyw 
+ сборка остановлена, прежний ZIP цел: каталог без отказа 
+ сборка остановлена, прежний ZIP цел: каталог не знает движок 
+ первая команда справки 
+ вторая команда справки 9 записей
+ old plan целая · 1c77623a · совместимый план / неподходящая регистрация
+ old result целая · 1c77623a · проверенный результат / неподходящая регистрация
+ new plan целая · 8e65772b · неподходящая регистрация / совместимый план
+ new result целая · 8e65772b · неподходящая регистрация / проверенный результат
+ byte повреждённая · null · повреждённая / повреждённая
+ receipt повреждённая · null · повреждённая / повреждённая
+ lost неполная · null · неполная / неполная
+ strange неизвестно · null · неизвестно / неизвестно
+ alien целая · null · неподходящая регистрация / неподходящая регистрация
+ будущее 0, записи 0 
+ двусмысленно: 8e65772b и 4aee7535, SHA нет 
+ перепутанные комплекты не опознаны 
+ комплект с изменённым модулем не опознан 
+ номер сборки вместо SHA движка не опознан 
+ прежние тесты каталога 1 · legacy_and
+ прежние тесты каталога 1 · alias_root
+ прежние тесты каталога 1 · duplicates
+ прежние тесты каталога 1 · tampered
+ прежние тесты каталога 1 · no_kit
+ прежние тесты каталога 10 · test_snapshot_catalog.py
+ профиль и комплекты без изменений, временных файлов нет 
52 проверок. ВСЁ ПРОШЛО
```

### Файлы комплекта в этом прогоне

```text
ecbc4127d961ca04f3b33471c4e8f34a4efdbe44cce42951b8a9f3d220d544bc Enot_0.1_Razvedchik.html
fb97b9b4969359ad06541164a47e3868d76918e3a2ee77138d348ea3bc0c9d15 history_catalog.py
a222b7050dda5518a9d95434fc684a7b958fb41d833a9139f37630d56fb3f5db manifest.json
de15073f50f6c011ec284a60cd86ba91d75fca2ac48af25f1f68bd191ebacfb0 manifest_check.py
2e5cd22f52a369a5f3c24df043d157a8692e0a9685325d118b3274e3508e657e start.py
e4746b1ddea65da710a38679c365c914f61b7e4d8adc7201b9d674382b6a411f Запуск.cmd
efea9abadd14a5c96767d66884fec94efe558ec09c34826f729fe73a22e04242 Как открыть.txt
33b7ee20ac1e50eaeb201b9b608182909c8d274a641ff8365d9506b9aa847399 Каталог истории.txt
2e5cd22f52a369a5f3c24df043d157a8692e0a9685325d118b3274e3508e657e Разведчик.pyw
```

35 модулей, общий отпечаток `10d66c27f6b41da0104080e991deaf45bbf5e135fa17b8134b1c2dfc74e4df39`:

```text
ee21b22358cb33a94719c234744674c21638cee9ba755a02f93b0e49b56680f7  tools/brain02/fixture.py
6d26ce7e165721257688f96c1d1f42abe07514de00e32b5fc611682e4545d6be  tools/brain02/focus_session.py
adfcb0c58d7ac83baa052d43e9aa67114b0f23712ee1bbef65475c1742e51f29  tools/brain02/journal.py
f7bd4c8384b39b1b4e22a74d4acfd0435d96c226f63a2b8c0f81ab528fc84458  tools/brain02/link_m1.py
0449010a83532d0b57f8193c4c9b7aadad1ba721b33351ceab5ae730e9b04ad1  tools/brain02/review.py
6bd4c040ea5dfbc5e9b9133fd64c9304b41bc3bcc6f3fc3f4cd1829c35f716ae  tools/enot-eval/audit_schedule.py
5f36cca8781abfacc600a9e00d0493e3cebd55971c3d68bc27b6229ad7bf21c4  tools/enot-eval/capital.py
12c8708629a226ba41c334eae0b4f9e63df22acc6b02e9ce32a43b255761b928  tools/enot-eval/case_desktop.py
8b56b6118aad21daa3c79de66622b1dda81eeacd7421c6932ad1c20a616a1b3a  tools/enot-eval/case_export.py
482aaf40251729662a237e933bfa5f8422cfeb180badae2285e328f14b78ddb3  tools/enot-eval/case_pairs.py
336e51bfeafa2562a9b83485438fe46ee4af2355ad492b1ab947bbf7fcd402a0  tools/enot-eval/case_screen.py
439d3b5cc42202fc5c82d0d56dd35f8426db70db45cf1606b909d68ac55623c5  tools/enot-eval/costs.py
93989eb4bb919db2ab14dac99fbdce4c37ef8ff5b78c738b3dd73e010f5cdf42  tools/enot-eval/efficiency.py
1846b8d54a953cddfe70832acd156462ed9b247e354388df4470f47f24448a56  tools/enot-eval/entry_eligibility.py
79dae8dcfdbd12ee1858050280b9114a6731fbd978bb07da7f5b82d4cf6549c2  tools/enot-eval/equity_grid.py
96cb3b2b66345f8e4c03bcdf0138c8b87c1117aa2f8b721cb91b8dc7bac99e91  tools/enot-eval/exit_eligibility.py
5e7b675a26a7dc52d870bc468c095dcd4d5e410f3c06e73471b64fb88aed8466  tools/enot-eval/filter_evidence.py
c3b96a827078eb390cb09f1f0757bb111f93ef9b1dba382ea807a463ffac4c68  tools/enot-eval/linked.py
660efd4460ceada5c3b156c7b004954eef67fceb82718a67cbdce1e86c29eb31  tools/enot-eval/listing_radar.py
c9debe11d15b93f97f8f69a723aceac4f534987c6f565e49d98df36a3684c6ef  tools/enot-eval/m1_horizon.py
7d76a3d321b812d44bb32346db5a43a93331a2b6d2652601e373ed9e48c488b9  tools/enot-eval/m1_turnover.py
b41207c481fe5b3626efcf2e6ebee3fe02999d64445a3770011431b4ac394352  tools/enot-eval/memory.py
143dfe0a3f24ef121a2169818617521b07741e3e6f4b982a4a90f8d8b8f801f4  tools/enot-eval/minute_chart.py
794e8f64d6d06fc185b3258af53eab3065858bc4abdaad187104871d0d0a4d49  tools/enot-eval/paired_order.py
a9abfe3a35f4d71ace5183225efb668e67da29342207a2113f600c254b62dd9b  tools/enot-eval/panel.py
fd06b5aeaeec6216163d500d469ef0dddd76571796c26982b09f2d03dfe893b0  tools/enot-eval/partial_results.py
785d5f07a16163c0743fdbe48d9fd2a9f29494abc575bc4e3e3fa027bdfc4e50  tools/enot-eval/radar_rehearsal.py
d71f7c56416b05c4d088d34d280593e0e68bba922ec1a4ff5ed6d49be24dbdaa  tools/enot-eval/test_intent.py
f294c7ca574236ef337eeff83531d42b585d60350145e248579a1fa6d949caf5  tools/enot-eval/test_listing_radar.py
82b3952a532e1f29267b3eafc3e2d10fd65772f0c167e8d330d9d81088186976  tools/enot-eval/test_m1_turnover.py
a5ef19931e36969372d0982df99e52284015f444bb391fab42ee83a34f89b1f1  tools/enot-eval/test_trial.py
56127f1cf9a87d15e023425ee9a8d4948902a6764b8dae62b912b52bd6eed4f1  tools/enot-eval/test_verified_radar.py
a8ee28afa6af26cf88ae9e8c618445e3d1542b7deda58bc417e781437a1b208a  tools/enot-eval/tick_horizon.py
0c9015bfe9cf646b746fb0cfd1d42bd5c9d243346ca96929f26f9eb78fb411b9  tools/enot-eval/trial.py
2db9fbd55c6e38ba48fa577dfd232ce144a3cc88a71ab9ab940ec1de12aa451c  tools/enot-eval/volume_scan.py
```

# HQ-UI01-SCOUT-SELECTOR-BUNDLE · ответ Светочки

Состояние: **answered**. 28.12.2026. Кандидат, не выпуск.

- Запрос: [ASK №1009](https://github.com/myenotshop/Crypto/pull/1009), автор myenotshop, head `e2ceb20735c2d71f893f7bfe9003da594f35bfdd`.
- Рабочая база: `d9bd2a197ec04c2a90f4d178c870538e5025030b`, дерево `7edc0348bba234194a51da8ddba96a146042c44b`.
- Дерево после diff: `678ae7221f98839310a0c14d75ad7efa1825293d`.

Для Стаса — новую программу с просмотром отдельной попытки теперь можно собрать в один архив для переноса и проверить целиком. Прежний набор остаётся прежним, перепутать версии сборщики не дают. Проверено в Linux на придуманных данных, на Windows не запускалось.

## Что сделано

Добавлен `selector_bundle.py`, сборщик набора версии 2. `bundle_kit.py` не изменён ни на байт и по-прежнему принимает только старый основной ZIP. Новый сборщик исполняет закреплённые по SHA-256 байты `bundle_kit.py`, поэтому проверки заголовков, инвентаря, путей и публикации из №986 те же. Заменено только то, что определяет версию: база, отпечаток, состав основного ZIP, имя вложения, инструкция, формат `BUNDLE.json`.

| | Версия 1 | Версия 2 |
|---|---|---|
| Сборщик | `bundle_kit.py` | `selector_bundle.py` |
| База основного ZIP | `297e30855f80cdd409f70c34210c0985894f3347` | `d9bd2a197ec04c2a90f4d178c870538e5025030b` |
| Отпечаток основного ZIP | `4fc4222b481b1aa711c78ca7ef4c142fa125d78e174bd7b91e5e8afea8807ac1` | `7bd8bdbb360f3095e41a511ef7e88818e41ce43340daa6807516d192991d8acd` |
| Файлов в основном ZIP | 52 | 53, с `episode_view.py` |
| Формат | `enot-scout-bundle/1` | `enot-scout-bundle/2` |

Есть и `--check НАБОР.zip SHA256`. Команда ничего не создаёт: заново собирает набор из его вложений и принимает только побайтное совпадение.

### Конфликт manifest, pin и состава

`episode_view.py` теперь обязателен и входит в отпечаток версии 2. `BUNDLE.json` перечисляет SHA-256 всех 53 файлов основного ZIP.

**Остаётся как было:** `manifest.json` внутри основного ZIP не называет `episode_view.py`, и `manifest_check.py` в распакованной папке его не проверяет. Там его защищает только закрепление в окне. Я сознательно не вносила его в этот файл. Тогда изменились бы `manifest_check.py` и все программы, которые его закрепляют, включая только что принятые окно и просмотр, а старому сборщику понадобилась бы отдельная копия прежних файлов. Если нужен именно внутренний манифест, это отдельное решение с новой приёмкой окна.

### Идентификация без ссылки на самого себя

В основной ZIP идут файлы уже существующего коммита `d9bd2a19…`. Этот diff не меняет ни одного из них, а сборщик в ZIP не входит. Поэтому будущий SHA нигде не нужен.

Сборщик не может подтвердить сам себя. Независимо от файлов нужно получить SHA-256 `selector_bundle.py` и SHA-256 всего набора.

## Проверки

Linux x86_64, Python 3.13.18, без Tk. `OLD_KIT` и `NEW_KIT` — `git archive` сборок `1c77623a…` и `8e65772b…`, `SRC1` — `git archive 297e3085… tools`. Команды из `tools/scout-ui`.

| Команда | Итог |
|---|---|
| `MAIN_SOURCE=SRC1 python3 -B test_selector_bundle.py OLD_KIT NEW_KIT` (новый) | 36 OK, тремя параллельными частями: 21, 10, 5 |
| `MAIN_SOURCE=SRC1 python3 -B test_bundle_kit.py OLD_KIT NEW_KIT` | 24 OK |
| `package.py`, семь шагов, отдельно для обеих баз | OK, 52 и 53 файла |
| `test_episode_selector.py OLD_KIT NEW_KIT` | 23 OK, частями |
| `test_history_cost_dialog.py OLD_KIT NEW_KIT` | 18: 16 OK, 2 пропущены, нет Tk |
| `test_episode_view.py`, `test_reader_kit.py` | 21, 20 OK |
| `MAIN_ZIP=новый.zip test_sample_kit.py` | 21 OK |
| `test_history_{money,cost_report,cost_save,page,save,report,catalog,compare}.py` | 17, 15, 14, 9, 11, 14, 5, 21 OK |
| `-m unittest test_package test_accounting test_catalog_launch test_snapshot_catalog` | 19 и 22 OK |

До правки я воспроизвела известный красный тест: 23 OK, 1 failure. Он сравнивал старый ZIP с новой папкой. Теперь каждая версия сравнивается со своими исходниками: старая с `SRC1`, новая с рабочей папкой. Сама проверка и отпечаток версии 1 не ослаблены. Без `MAIN_SOURCE` старый набор тестов по-прежнему не проходит.

В новом наборе:

- **Все 24 теста версии 1 повторены для версии 2**, включая противоречивые заголовки ZIP, скрытые байты, опасные имена, места и гонки записи.
- **Подмены с честно пересчитанными manifest и внешним SHA:** другой просмотр; другой просмотр вместе с его закреплением в окне; другое окно; неизвестный, потерянный, переименованный файл; вторая страница. Везде код 2, архива нет. Старый сборщик тоже отказывает.
- **Путаница версий:** старый ZIP в новом сборщике, новый в старом, а также ZIP одной версии, переделанный под другую с пересчитанным manifest. Везде отказ.
- **`--check`:** 11 испорченных наборов, в том числе с исправленным `BUNDLE.json`, и целый набор версии 1. Везде отказ.
- **Проход из распакованного набора:** окно на фиктивных элементах вместо Tk, настоящий отчёт и просмотр пяти учебных ID. №1 только план, №2 +6/−7/0, №3 −9/+10/0, №4 отказ, №5 неизвестно/−7/0. В плане исхода нет. С обоими двойниками сразу просмотр отказывает, с одним `4aee7535…` работает.

Чувствительность: 8 намеренных ошибок в сборщике, все пойманы.

## Собранные экземпляры

| Набор | SHA-256 |
|---|---|
| Версия 2, OLD + NEW, дважды одинаково | `1eab78a09d96a198deafc008f036b3a9672afeefe05b730c5d96577dad980f66` |
| Версия 2, OLD + двойник `4aee75359d90ca00f182d3037f091897ee05bd15` | `2e4858d747b80590428513b395f223f589942970f01d5ed483316d161ffab280` |
| Версия 1, OLD + NEW | `775004f0e3c1c74e517a21e17bf3971c0ad93eb4127a2b00052abdbb9ba7bbf1` |

Основные ZIP внутри: версия 2 `6e1598225962653a01961228fb1b99549e7a1326d0657b799b13857b84c8ae5d`, версия 1 `669d32d21cb9a22cc9cb2e81b19fce91707e3451a9f2850e577e133eadbe36a0`. Комплекты чтения: `42937d2b38d793cf143c99b49f4b91622e207e13ec73b592d27a570eec3744eb`, `0be3239f215eea4fcacdd53a5fc5219402a2553ce367a1acfcdce0a11d04c284`, двойник `4e6be757562d966be4e9759b0f2273204429b36bcf6fdaa75df6b2def667c928`.

Архивы остались в моей временной среде и не приложены. У вашей сборки SHA основного ZIP и набора будет другим: в нём новые время и шесть случайных номеров. Совпасть должны отпечаток и SHA комплектов чтения.

## Не проверено

- **Точный старый ZIP `aa057e57…b889b`.** Его байтов нет ни в репозитории, ни у меня. Я проверила равнозначный, собранный из `297e3085…`. Сборщик версии 1 не изменён, но точный файл нужно прогнать у Людочки: `MAIN_ZIP=принятый.zip MAIN_SOURCE=SRC1 python3 -B test_bundle_kit.py OLD_KIT NEW_KIT`.
- **Windows, настоящий Tk, NTFS, Проводник, человек.** На ПК ничего не ставилось.
- Враждебная одновременная подмена файлов. Проверки идут в отдельные моменты.
- Рынок, реальный профиль и польза стратегии здесь не проверялись.

## Хеши

| Файл | SHA-256 |
|---|---|
| `selector_bundle.py`, новый | `267112b532b67277e6897b71114bacc5882dd2e03d7cae70bef8b6592d779c90` |
| `test_selector_bundle.py`, новый | `431a9eb6d7a7d6054f68e42a7647fa2840be02a8092ca533eb184d1dc4b72c4d` |
| `test_bundle_kit.py` | `aad8b1a3f4f10ff19abce91ab02266d475e16b30b02f595e50686c448b6b4f57` |
| `HISTORY-CATALOG.md` | `7509c3736f4d8079095b96dead5f306749d0967f928d7d8b86753f552855bf99` |
| `bundle_kit.py`, без изменений | `bb9c5e4ebacb6f9ca56a426c42ae9add1ae2dd4da9f504ecaba30b795a3a8c59` |
| `episode_view.py`, без изменений | `47bd23fc01224a5dc78bfff8ca0b7cd9a37a363bc1daf8bc49dd0fa369b4ebda` |

## Diff к базе

Четыре файла. SHA-256 текста между ограждениями: `2fe0b7a5cd303deaacb48d0e8650b88fa2f80b56af6e06c809029b85965a16b3`. Применять `git apply`, затем сверить дерево.

~~~~~diff
diff --git a/tools/scout-ui/HISTORY-CATALOG.md b/tools/scout-ui/HISTORY-CATALOG.md
index d3ba07a77a2e18ba992705f14c81d73872b8c9d4..17a66b8f3b3256a9fa49feb0d40084b29055bdce 100644
--- a/tools/scout-ui/HISTORY-CATALOG.md
+++ b/tools/scout-ui/HISTORY-CATALOG.md
@@ -147,7 +147,7 @@ python3 -B tools/scout-ui/test_episode_selector.py OLD_KIT NEW_KIT
 
 До и после отчёта, а также до запуска просмотра и перед записью окно снимает отпечаток всего профиля: имена, байты, время и идентификаторы файлов. Любое отличие, даже у соседней записи, требует нового отчёта. Новый выбор папки, комплекта или файла отчёта стирает список. Команда пишет во временную папку `.enot-view-…` рядом с назначением. Окно сверяет её ответ с байтами: ID, фазу, версию, SHA-256 экрана и файла. При смене или снятии выделения ID подтверждение обязательно сбрасывается. Список пригодных версий и состояние эпизода берутся из самого подтверждённого HTML-отчёта. Перед/после отчёта и перед/после просмотра проверяются закреплённые 35 файлов каждого выбранного комплекта чтения, включая идентичность файлов; при изменении нужен новый отчёт. Сгенерированный экран сравнивается целиком с сохранёнными архивными байтами плюс точная детерминированная пометка, в том числе для плана без исхода. Самосогласованный, но подменённый HTML не проходит. Это проверки снимков в обычной локальной среде, не защита от враждебных гонок произвольного процесса. Только потом под выбранным именем появляется целый новый файл. При отказе, ошибке или превышении 600 секунд файла нет. После принудительного закрытия `.enot-view-…` может остаться, это не результат.
 
-`package.py` кладёт `episode_view.py` в ZIP, но не в `manifest.json`: его SHA-256 закреплён в `history_cost_dialog.py`. Поэтому `manifest_check.py` и закрепления выше него не меняются, а `manifest_check.py` сам этот файл не проверяет. Если файла нет или он изменён, отчёт работает, а просмотр отказывает. После правки `episode_view.py` обновить `VIEW_PINNED`. Принятый основной ZIP остаётся прежним; новый `bundle_kit.py` не примет, пока при выпуске не обновлены `BASE`, `MAIN` и проверка состава в `check_main`. До этого `test_bundle_kit.py` запускать с `MAIN_ZIP`, собранным из `BASE`; одна его проверка, «файлы принятого ZIP равны файлам этой папки», и тогда не проходит.
+`package.py` кладёт `episode_view.py` в ZIP, но не в `manifest.json`: его SHA-256 закреплён в `history_cost_dialog.py`. Поэтому `manifest_check.py` и закрепления выше него не меняются, а `manifest_check.py` сам этот файл не проверяет. Если файла нет или он изменён, отчёт работает, а просмотр отказывает. После правки `episode_view.py` обновить `VIEW_PINNED`. Этот пробел закрывает `selector_bundle.py`, см. «Набор версии 2».
 
 ## Переносимый комплект чтения
 
@@ -174,7 +174,7 @@ git -c core.autocrlf=false archive -o SOURCE.tar SHA tools/enot-eval tools/brain
 
 ```sh
 python3 -I -B tools/scout-ui/bundle_kit.py --main MAIN.zip SHA256 --reader SHA READER.zip SHA256 --reader SHA READER.zip SHA256 --out НОВЫЙ.zip
-python3 -B tools/scout-ui/test_bundle_kit.py OLD_KIT NEW_KIT
+MAIN_SOURCE=ПАПКА python3 -B tools/scout-ui/test_bundle_kit.py OLD_KIT NEW_KIT
 ```
 
 `MAIN.zip` создаёт `package.py` с третьим аргументом, равным полному SHA из `BASE`, `READER.zip` — `reader_kit.py`. SHA-256 каждого входа и SHA каждого комплекта указывает человек. Комплект чтения принимается, только если он побайтно равен результату `reader_kit.py` для этого SHA. Локальные заголовки и центральный каталог ZIP должны согласоваться по методу, флагам, CRC, размерам и смещениям; многотомные записи или неверные счётчики отклоняются даже при верном хеше входа. Основной ZIP сверяется с отпечатком `MAIN` в самой утилите; не закреплены время файлов, имя HTML и шесть случайных номеров примеров в нём. Два SHA с одинаковыми байтами вместе не вкладываются, двойник называется в инструкции и `BUNDLE.json`.
@@ -183,6 +183,22 @@ python3 -B tools/scout-ui/test_bundle_kit.py OLD_KIT NEW_KIT
 
 Корень доверия — сам `bundle_kit.py`. После правки `reader_kit.py` обновить `KIT`, после смены файлов основного ZIP или базы — `BASE` и `MAIN` (значение даёт `fingerprint()` для проверенной сборки).
 
+`ПАПКА` в `MAIN_SOURCE` — распакованный `git archive BASE tools`: принятая версия сравнивается со своими исходными байтами, а не с этой папкой, где окно уже новее.
+
+### Набор версии 2, с просмотром эпизода
+
+`bundle_kit.py` не изменён и принимает только прежний основной ZIP. Для ZIP с вкладкой «Просмотр эпизода» есть отдельный `selector_bundle.py`. Он исполняет закреплённые байты `bundle_kit.py` и заменяет в них только то, что определяет версию: `BASE`, `MAIN`, состав основного ZIP, имя вложения, инструкцию и формат `enot-scout-bundle/2`. Каждый сборщик отказывает основному ZIP другого.
+
+```sh
+python3 -I -B tools/scout-ui/selector_bundle.py --main MAIN.zip SHA256 --reader SHA READER.zip SHA256 --reader SHA READER.zip SHA256 --out НОВЫЙ.zip
+python3 -I -B tools/scout-ui/selector_bundle.py --check НАБОР.zip SHA256
+MAIN_SOURCE=ПАПКА python3 -B tools/scout-ui/test_selector_bundle.py OLD_KIT NEW_KIT
+```
+
+`MAIN.zip` собирает `package.py` с третьим аргументом `d9bd2a197ec04c2a90f4d178c870538e5025030b`: упаковываются файлы именно этого коммита, сам сборщик в ZIP не входит, поэтому ссылки на будущий коммит нет. `manifest.json` внутри основного ZIP по-прежнему не называет `episode_view.py`, и `manifest_check.py` его не проверяет. Поэтому он входит в отпечаток `MAIN`, а `BUNDLE.json` перечисляет SHA-256 всех 53 файлов основного ZIP. Внесение его в сам `manifest.json` потребовало бы новых байтов `manifest_check.py` и всех программ, которые его закрепляют, включая окно и просмотр.
+
+`--check` ничего не создаёт: заново собирает набор из вложений и принимает только побайтное совпадение. Корень доверия — сам `selector_bundle.py`, его SHA-256 и SHA-256 набора получать отдельно от файлов. После правки `bundle_kit.py` обновить `BUNDLE`, после смены файлов основного ZIP — `BASE` и `MAIN`. Это кандидат, не выпуск: Windows, Tk и NTFS не проверены.
+
 ## Учебный образец
 
 `sample_kit.py` — утилита разработчика: создаёт новую папку с придуманной историей, чтобы проверить отчёт расходов без реальных записей. В основной ZIP и в единый набор она не входит, сеть не использует.
diff --git a/tools/scout-ui/selector_bundle.py b/tools/scout-ui/selector_bundle.py
new file mode 100644
index 0000000000000000000000000000000000000000..182b3e2d51a6d66a39807781a37b3b7f05cf00ba
--- /dev/null
+++ b/tools/scout-ui/selector_bundle.py
@@ -0,0 +1,129 @@
+"""Developer tool: version 2 of the offline bundle, for the main ZIP with the «Просмотр эпизода» tab.
+
+py -3 -I -B tools/scout-ui/selector_bundle.py --main MAIN.zip SHA256 --reader SHA READER.zip SHA256
+    --reader SHA READER.zip SHA256 --out NEW.zip
+py -3 -I -B tools/scout-ui/selector_bundle.py --check BUNDLE.zip SHA256
+
+Version 1 stays with bundle_kit.py, unchanged; neither tool accepts the main ZIP of the other. All rules of
+archives, readers, places and publication are those of bundle_kit.py, run from its pinned bytes.
+What is new: episode_view.py is a required file of the main ZIP. manifest.json inside that ZIP does not list it,
+so the fingerprint below covers it and BUNDLE.json lists every file of the main ZIP, manifest.json included.
+Exit code 0: archive written, or the checked bundle is exactly what this tool writes. 2: refused.
+3: writing failed or was not confirmed.
+Integrity only: this file is the trust root, a replaced copy of it is not detected. Get its SHA-256 and that of
+the bundle separately from the files.
+"""
+import sys
+
+if __name__ == '__main__' and not sys.flags.isolated:
+    # Without -I a stray json.py beside this file would run before any check.
+    sys.stderr and sys.stderr.write('Набор не создан. Нужен запуск с ключами -I -B\n')
+    raise SystemExit(2)
+
+import json, re, types
+from hashlib import sha256
+from pathlib import Path
+
+HERE = Path(__file__).resolve().parent
+BUNDLE = 'bb9c5e4ebacb6f9ca56a426c42ae9add1ae2dd4da9f504ecaba30b795a3a8c59'     # bundle_kit.py, it pins the rest
+# The accepted commit whose sources are packed, and the fingerprint of its 52 files (all but manifest.json).
+BASE = 'd9bd2a197ec04c2a90f4d178c870538e5025030b'
+MAIN = '7bd8bdbb360f3095e41a511ef7e88818e41ce43340daa6807516d192991d8acd'
+FORMAT, VIEW = 'enot-scout-bundle/2', 'episode_view.py'
+OTHER = 'Основной ZIP другой версии: в нём нет просмотра эпизода. Прежний набор собирает bundle_kit.py'
+USAGE = ('Формат команды: selector_bundle.py --main ОСНОВНОЙ.zip SHA256 --reader SHA ЧТЕНИЕ.zip SHA256 '
+         '--reader SHA ЧТЕНИЕ.zip SHA256 --out НОВЫЙ.zip или selector_bundle.py --check НАБОР.zip SHA256')
+STEP = '''8. Вкладка «Просмотр эпизода» открывает по одному ID из этого отчёта. План и исход сохраняются отдельно,
+   каждый в свой новый файл и со своей галочкой. Если подходят сразу два комплекта, просмотр откажет.
+{twins}'''
+
+
+def say(stream, text):
+    out = getattr(sys, stream)
+    if out:
+        out.reconfigure(errors='backslashreplace')
+        out.write(text + '\n')
+
+
+def versioned():
+    """bundle_kit.py from its pinned bytes, with version 2 in place of the names that define version 1."""
+    path = HERE / 'bundle_kit.py'
+    try:
+        raw = None if path.is_symlink() or not path.is_file() else path.read_bytes()
+    except OSError:
+        raw = None
+    if raw is None or sha256(raw).hexdigest() != BUNDLE:
+        return None
+    b = types.ModuleType('bundle_kit')
+    b.__file__ = str(path)
+    exec(compile(raw, str(path), 'exec'), b.__dict__)
+    first_contents = b.contents
+
+    def check_main(catalog, checker, raw):
+        files = b.entries(raw)
+        need, required = b.need, checker.module_paths() | checker.ROOT_FILES | {'manifest.json'}
+        need(VIEW in files or not required <= files.keys(), OTHER)
+        extra = files.keys() - required - {VIEW}
+        need(required | {VIEW} <= files.keys() and len(extra) == 1 and checker.html_name(next(iter(extra))),
+             'Состав основного ZIP не соответствует штатному')
+        listed = {k: b.digest(v) for k, v in files.items() if k not in ('manifest.json', VIEW)}
+        need(files['manifest.json'] == json.dumps(listed, ensure_ascii=False, indent=2).encode(),
+             'Манифест основного ZIP не соответствует файлам')
+        # Everything but manifest.json, the viewer included.
+        need(b.fingerprint(catalog, files, next(iter(extra))) == MAIN, 'Основной ZIP собран не из принятой базы')
+        return files
+
+    def contents(catalog, main, readers):
+        outer, rows = first_contents(catalog, main, readers)
+        info = json.loads(outer[b.MANIFEST])
+        info['format'] = FORMAT
+        info['main']['files'] = {name: b.digest(main[1][name]) for name in sorted(main[1])}
+        outer[b.MANIFEST] = (json.dumps(info, ensure_ascii=False, indent=1) + '\n').encode()
+        return outer, rows
+
+    b.BASE, b.MAIN, b.USAGE, b.check_main, b.contents = BASE, MAIN, USAGE, check_main, contents
+    b.MAIN_NAME = '1 Разведчик с просмотром эпизода.zip'
+    b.TEXT = b.TEXT.replace('Набор «Разведчика» для проверки отчёта расходов.',
+                            'Набор «Разведчика», версия 2: отчёт расходов и просмотр эпизода.').replace('{twins}', STEP)
+    return b
+
+
+def check(b, args):
+    """A finished bundle must be, byte for byte, what this tool writes from the archives inside it."""
+    try:
+        b.need(len(args) == 2 and all(x.strip() and not x.startswith('-') for x in args), USAGE)
+        b.need(re.fullmatch('[0-9a-f]{64}', args[1]), 'SHA-256 входа нужен целиком: 64 знака 0-9 a-f')
+        kit, page, catalog, checker = b.trusted()
+        seen = b.observe(catalog, *args)
+        files = b.entries(seen[0])
+        b.need(b'"format": "enot-scout-bundle/1"' not in files.get(b.MANIFEST, b''), 'Это набор прежней версии 1, здесь только 2')
+        names = [x for x in files if x not in (b.MAIN_NAME, b.GUIDE, b.MANIFEST)]
+        shas = [x for name in names for x in catalog.TRUSTED if name[1:] == f' Чтение {x[:8]}.zip']
+        b.need(len(files) == 5 and len(names) == len(shas) == 2 and b.MAIN_NAME in files
+               and len({catalog.TRUSTED[x] for x in shas}) == 2, 'Состав набора не соответствует штатному')
+        main = files[b.MAIN_NAME], b.check_main(catalog, checker, files[b.MAIN_NAME])
+        readers = {x: (files[name], b.check_reader(kit, catalog, x, files[name])) for x, name in zip(shas, names)}
+        b.need(kit.pack(b.contents(catalog, main, readers)[0]) == seen[0], 'Набор отличается от того, что пишет этот сборщик')
+        b.need(b.observe(catalog, *args) == seen, 'Вход изменился во время проверки')
+    except b.Refused as error:
+        return 2, f'Набор не принят. {error}'
+    except (Exception, KeyboardInterrupt) as error:
+        return 2, f'Набор не принят. Проверка прервана ошибкой {type(error).__name__}'
+    return 0, '\n'.join((f'Набор принят: {FORMAT}', f'SHA-256: {args[1]}', f'База основного ZIP: {BASE}',
+                         f'Отпечаток основного ZIP: {MAIN}', *(f'Комплект чтения: {x}' for x in sorted(shas))))
+
+
+def main(args):
+    b = versioned()
+    if b is None:
+        say('stderr', 'Набор не создан. Файл программы отсутствует или изменён: bundle_kit.py')
+        return 2
+    if args[:1] != ['--check']:
+        return b.main(args)
+    code, text = check(b, args[1:])
+    say('stderr' if code else 'stdout', text)
+    return code
+
+
+if __name__ == '__main__':
+    raise SystemExit(main(sys.argv[1:]))
diff --git a/tools/scout-ui/test_bundle_kit.py b/tools/scout-ui/test_bundle_kit.py
index e1d41eb3d3b5083c93c18bac83f73e88d137d02f..8642d8ea2f2b57a4119fefd834e5a42d8af969f8 100644
--- a/tools/scout-ui/test_bundle_kit.py
+++ b/tools/scout-ui/test_bundle_kit.py
@@ -1,8 +1,8 @@
 """Whole offline bundle: real main ZIP, real reader ZIPs, refusals, then the report from what was unpacked.
 
-python3 -B test_bundle_kit.py OLD_KIT NEW_KIT
-MAIN_ZIP=main.zip takes the main archive already built from BASE. Without it the archive is built from this
-folder, which fits only while the packed files are still those of BASE.
+MAIN_SOURCE=FOLDER python3 -B test_bundle_kit.py OLD_KIT NEW_KIT
+FOLDER is `git archive BASE tools` unpacked: version 1 is compared with its own sources, not with this folder,
+whose window is newer (see test_selector_bundle.py). MAIN_ZIP=main.zip takes a main archive already built from BASE.
 Synthetic profiles only, no network. Folders are the reader sources, as for test_reader_kit.py.
 """
 import hashlib, importlib.util, io, json, os, re, shutil, stat, subprocess, sys, tempfile, unittest, warnings, zipfile
@@ -17,8 +17,10 @@ d, WATCH = kit_test.d, kit_test.WATCH
 OLD, NEW, SAME, state = d.OLD, d.NEW, d.SAME, d.state
 HERE = Path(__file__).resolve().parent
 TOOL = HERE / 'bundle_kit.py'
+SOURCE = Path(os.environ.get('MAIN_SOURCE') or HERE.parent.parent).resolve() / 'tools/scout-ui'     # what the main ZIP was packed from
 HTML = 'Enot_0.1_Razvedchik.html'
 ISOLATED = [sys.executable, '-I', '-B']
+UNLISTED = ()           # files of the main ZIP that its own manifest.json does not name
 NAMES = ['1 Разведчик.zip', '2 Чтение 1c77623a.zip', '3 Чтение 8e65772b.zip', 'Начните здесь.txt', 'BUNDLE.json']
 
 
@@ -45,7 +47,7 @@ def setUpModule():
     home = ROOT / 'входы'
     home.mkdir()
     run = lambda *a: subprocess.run([sys.executable, *map(str, a)], check=True, capture_output=True)
-    run('-B', HERE / 'build.py', home / HTML)
+    run('-B', SOURCE / 'build.py', home / HTML)
     if os.environ.get('MAIN_ZIP'):
         shutil.copyfile(os.environ['MAIN_ZIP'], home / 'main.zip')
         with zipfile.ZipFile(home / 'main.zip') as archive:
@@ -54,7 +56,7 @@ def setUpModule():
             raise ValueError('Expected exactly one root HTML in the supplied main ZIP')
         HTML = pages[0]
     else:
-        run('-B', HERE / 'package.py', home / 'main.zip', home / HTML, BASE)
+        run('-B', SOURCE / 'package.py', home / 'main.zip', home / HTML, BASE)
     INPUT = {'main': home / 'main.zip'}
     for build, source in ((OLD, OLD), (NEW, NEW), (SAME, NEW)):
         INPUT[build] = home / f'{build}.zip'
@@ -78,7 +80,8 @@ def rezip(raw, edit=lambda files: files, info=lambda x: x, method=zipfile.ZIP_DE
 def honest(files):
     """A self-consistent manifest over whatever the files now are."""
     files = {k: v for k, v in files.items() if k != 'manifest.json'}
-    return {**files, 'manifest.json': json.dumps({k: sha(v) for k, v in files.items()}, ensure_ascii=False, indent=2).encode()}
+    return {**files, 'manifest.json': json.dumps({k: sha(v) for k, v in files.items() if k not in UNLISTED},
+                                                  ensure_ascii=False, indent=2).encode()}
 
 
 class Case(unittest.TestCase):
@@ -98,8 +101,8 @@ class Case(unittest.TestCase):
             row += ['--reader', x, path, sha(path.read_bytes())]
         return [str(x) for x in (*row, '--out', out or self.out)]
 
-    def call(self, *args, tool=TOOL, flags=('-I', '-B'), **kw):
-        return subprocess.run([sys.executable, *flags, str(tool), *args], capture_output=True, **kw)
+    def call(self, *args, tool=None, flags=('-I', '-B'), **kw):
+        return subprocess.run([sys.executable, *flags, str(tool or TOOL), *args], capture_output=True, **kw)
 
     def refused(self, run, reason, left=()):
         self.assertEqual(run.returncode, 2, run.stderr.decode())
@@ -163,15 +166,15 @@ class Bundle(Case):
             self.assertEqual((row['reader'], row['same_bytes'], row['file']), (SAME, [NEW], '3 Чтение 4aee7535.zip'))
         self.refused(self.call(*self.args((NEW, SAME), out=self.dir / 'x.zip')), 'одинаковые байты', left=[self.out])
 
-    def test_main_files_are_those_of_this_folder(self):
-        """The pinned fingerprint is not only a number: compare with the sources beside this test."""
+    def test_main_files_are_those_of_its_own_base(self):
+        """The pinned fingerprint is not only a number: compare with the sources of BASE."""
         tool, _ = self.quiet()
         files = tool.entries(INPUT['main'].read_bytes())
         for name in manifest_check.module_paths():
-            self.assertEqual(files[name], (HERE.parent.parent / name).read_bytes())
+            self.assertEqual(files[name], (SOURCE.parent.parent / name).read_bytes())
         for name in manifest_check.ROOT_FILES:
             if name.endswith(('.py', '.pyw')) and name != 'start.py':
-                self.assertEqual(files[name], (HERE / name).read_bytes())
+                self.assertEqual(files[name], (SOURCE / name).read_bytes())
         self.assertEqual({x: files[x] for x in catalog.FILES}, {x: (Path(d.t.KITS[NEW]) / x).read_bytes() for x in catalog.FILES})
 
     def test_nothing_else_is_opened_written_or_started(self):
@@ -480,7 +483,7 @@ class Moments(Case):
 
     def test_damaged_bundle_is_not_published(self):
         cut = lambda pack: lambda files: pack(files)[:-30]
-        swap = lambda pack: lambda files: pack(files).replace(b'enot-scout-bundle/1', b'enot-scout-bundle/2')
+        swap = lambda pack: lambda files: pack(files).replace(b'enot-scout-bundle/', b'enot-scout-bundle?')
         extra = lambda pack: lambda files: pack({**files, 'x.txt': b'x'} if 'BUNDLE.json' in files else files)
         less = lambda pack: lambda files: pack({k: v for k, v in files.items() if k != 'BUNDLE.json'})
         def twice(pack):
diff --git a/tools/scout-ui/test_selector_bundle.py b/tools/scout-ui/test_selector_bundle.py
new file mode 100644
index 0000000000000000000000000000000000000000..3f9a7a172f8c6dbe3e430ac24022a4a85543733a
--- /dev/null
+++ b/tools/scout-ui/test_selector_bundle.py
@@ -0,0 +1,233 @@
+"""Version 2 of the offline bundle: every test of version 1 again, then the two versions against each other,
+then the window, the report and single episodes from what was really unpacked.
+
+MAIN_SOURCE=FOLDER python3 -B test_selector_bundle.py OLD_KIT NEW_KIT [unittest names]
+FOLDER is `git archive 297e3085... tools` unpacked: the sources of version 1. MAIN_ZIP=main.zip adds the main
+archive of version 1 that was really accepted; without it an equivalent one is built from FOLDER.
+"""
+import json, os, re, shutil, subprocess, sys, tempfile, unittest, zipfile
+from pathlib import Path
+ARGV = sys.argv[:]
+sys.argv[:] = ARGV[:3]
+import test_bundle_kit as t             # reads the two kit paths from argv
+sys.argv[:] = ARGV[:3]
+import test_episode_selector as e
+import selector_bundle as s
+
+OLD, NEW, SAME, HERE, sha, rezip, honest = t.OLD, t.NEW, t.SAME, t.HERE, t.sha, t.rezip, t.honest
+FIRST, FIRST_BASE, FIRST_SOURCE, VIEW = t.TOOL, t.BASE, t.SOURCE, 'episode_view.py'
+FIRST_MAIN = t.load().MAIN
+# The same tests, now about version 2 and the sources of this folder.
+t.TOOL, t.BASE, t.SOURCE, t.load = HERE / 'selector_bundle.py', s.BASE, HERE, s.versioned
+t.UNLISTED = (VIEW,)
+t.NAMES = ['1 Разведчик с просмотром эпизода.zip', *t.NAMES[1:]]
+
+
+def setUpModule():
+    global V1
+    if FIRST_SOURCE == HERE:
+        raise ValueError('MAIN_SOURCE is required: the sources of version 1')
+    given = os.environ.pop('MAIN_ZIP', None)
+    t.setUpModule()
+    V1 = t.ROOT / 'v1'
+    V1.mkdir()
+    if given:
+        shutil.copyfile(given, V1 / 'main.zip')
+        return
+    for x in (('build.py', V1 / 'a.html'), ('package.py', V1 / 'main.zip', V1 / 'a.html', FIRST_BASE)):
+        subprocess.run([sys.executable, '-B', str(FIRST_SOURCE / x[0]), *map(str, x[1:])], check=True, capture_output=True)
+
+
+class Bundle(t.Bundle):
+    def test_every_file_of_the_main_zip_is_listed(self):
+        self.assertEqual(self.call(*self.args()).returncode, 0)
+        with zipfile.ZipFile(self.out) as z:
+            info, main = json.loads(z.read('BUNDLE.json')), z.read(t.NAMES[0])
+        files = t.load().entries(main)
+        self.assertEqual((info['format'], info['base'], info['main']['fingerprint']), ('enot-scout-bundle/2', s.BASE, s.MAIN))
+        self.assertEqual(info['main']['files'], {k: sha(v) for k, v in files.items()})
+        self.assertEqual(len(files), 53)
+        self.assertEqual(files[VIEW], (HERE / VIEW).read_bytes())
+        self.assertNotIn(VIEW, json.loads(files['manifest.json']))      # why the list above exists
+
+
+class Refusals(t.Refusals):
+    def test_changed_first_tool(self):
+        home = Path(tempfile.mkdtemp(dir=self.tmp))
+        for x in HERE.iterdir():
+            if x.is_file():
+                shutil.copy(x, home)
+        for change in (lambda p: p.write_bytes(b'open("executed", "w")\n' + p.read_bytes()), Path.unlink):
+            change(home / FIRST.name)
+            self.refused(self.call(*self.args(), tool=home / t.TOOL.name, cwd=home), FIRST.name)
+            self.assertFalse((home / 'executed').exists())
+
+    def test_viewer_and_inventory(self):
+        """Every number recomputed honestly, the outer SHA-256 as well: still not the accepted program."""
+        main = t.INPUT['main'].read_bytes()
+        def listed(f):
+            return {**f, 'manifest.json': json.dumps({k: sha(v) for k, v in f.items() if k != 'manifest.json'},
+                                                     ensure_ascii=False, indent=2).encode()}
+        def viewer(f):
+            return {**f, VIEW: f[VIEW] + b'\n'}
+        def repinned(f):
+            new, name = viewer(f), 'history_cost_dialog.py'
+            assert f[name].count(sha(f[VIEW]).encode()) == 1
+            return honest({**new, name: f[name].replace(sha(f[VIEW]).encode(), sha(new[VIEW]).encode())})
+        self.assertEqual(self.call(*self.args(main=self.write(rezip(main, honest)))).returncode, 0)    # the control
+        self.out.unlink()
+        base, content, manifest = 'не из принятой базы', 'Состав', 'Манифест'
+        for label, change, reason in (
+                ('viewer', viewer, base), ('viewer and its pin in the window', repinned, base),
+                ('viewer listed', listed, manifest),
+                ('viewer lost', lambda f: {k: v for k, v in f.items() if k != VIEW}, 'другой версии'),
+                ('viewer renamed', lambda f: {('View.py' if k == VIEW else k): v for k, v in f.items()}, 'другой версии'),
+                ('window', lambda f: honest({**f, 'history_cost_dialog.py': f['history_cost_dialog.py'] + b'\n'}), base),
+                ('unknown, not listed', lambda f: {**f, 'ещё.py': b'x'}, content),
+                ('unknown, listed', lambda f: honest({**f, 'ещё.py': b'x'}), content),
+                ('second page', lambda f: honest({**f, 'ещё.html': b'x'}), content),
+                ('lost module', lambda f: honest({k: v for k, v in f.items() if k != 'tools/enot-eval/costs.py'}), content)):
+            with self.subTest(label):
+                path = self.write(rezip(main, change))
+                self.refused(self.call(*self.args(main=path)), reason)
+                self.refused(self.call(*self.args(main=path), tool=FIRST), 'Набор не создан.')
+
+
+class Moments(t.Moments):
+    pass
+
+
+class Used(t.Used):
+    pass
+
+
+class Versions(t.Case):
+    def first(self, out=None):
+        return self.call(*self.args(main=V1 / 'main.zip', out=out), tool=FIRST)
+
+    def test_each_tool_accepts_only_its_own(self):
+        self.assertNotEqual(FIRST_MAIN, s.MAIN)
+        self.assertEqual((sha(FIRST.read_bytes()), FIRST_BASE), (s.BUNDLE, '297e30855f80cdd409f70c34210c0985894f3347'))
+        self.refused(self.call(*self.args(main=V1 / 'main.zip')), 'другой версии')
+        self.refused(self.call(*self.args(), tool=FIRST), 'Состав')
+        self.assertEqual(self.first().returncode, 0)
+        with zipfile.ZipFile(self.out) as z:
+            info = json.loads(z.read('BUNDLE.json'))
+            self.assertEqual(z.namelist()[0], '1 Разведчик.zip')
+        self.assertEqual((info['format'], info['base'], info['main']['fingerprint']), ('enot-scout-bundle/1', FIRST_BASE, FIRST_MAIN))
+
+    def test_relabelled(self):
+        one, two = (V1 / 'main.zip').read_bytes(), t.INPUT['main'].read_bytes()
+        view, guide = (HERE / VIEW).read_bytes(), 'Как открыть.txt'
+        def dressed(f):         # version 1 with the new base name and the viewer
+            return {**honest({**f, guide: f[guide].replace(FIRST_BASE.encode(), s.BASE.encode())}), VIEW: view}
+        def stripped(f):        # version 2 with the former base name and no viewer
+            return honest({**{k: v for k, v in f.items() if k != VIEW}, guide: f[guide].replace(s.BASE.encode(), FIRST_BASE.encode())})
+        for tool in (t.TOOL, FIRST):
+            for raw in (rezip(one, dressed), rezip(two, stripped), rezip(one, lambda f: {**f, VIEW: view})):
+                self.refused(self.call(*self.args(main=self.write(raw)), tool=tool), 'Набор не создан.')
+        self.refused(self.call(*self.args(main=self.write(rezip(one, dressed)))), 'не из принятой базы')
+        self.refused(self.call(*self.args(main=self.write(rezip(two, stripped))), tool=FIRST), 'не из принятой базы')
+
+
+class Checked(t.Case):
+    """--check: a finished bundle is only accepted when it is exactly what the tool writes."""
+    def check(self, raw, number=None):
+        path = self.write(raw)
+        return self.call('--check', str(path), number or sha(raw)), path
+
+    def no(self, raw, reason, number=None):
+        run, _ = self.check(raw, number)
+        self.assertEqual((run.returncode, run.stdout), (2, b''))
+        self.assertIn('Набор не принят. ', run.stderr.decode())
+        self.assertIn(reason, run.stderr.decode())
+
+    def test_check(self):
+        for twin in (NEW, SAME):
+            out = self.dir / f'{twin[:4]}.zip'
+            self.assertEqual(self.call(*self.args((OLD, twin), out=out)).returncode, 0)
+            run, path = self.check(out.read_bytes())
+            self.assertEqual((run.returncode, run.stderr), (0, b''))
+            for part in ('enot-scout-bundle/2', sha(out.read_bytes()), s.BASE, s.MAIN, OLD, twin):
+                self.assertIn(part, run.stdout.decode())
+            self.assertEqual(list(path.parent.iterdir()), [path])
+        raw = (self.dir / f'{NEW[:4]}.zip').read_bytes()
+        same = lambda edit=lambda f: f: rezip_plain(raw, edit)
+        self.assertEqual(same(), raw)
+        main, info, guide = t.NAMES[0], 'BUNDLE.json', 'Начните здесь.txt'
+        one, view = (V1 / 'main.zip').read_bytes(), lambda f: {**f, VIEW: f[VIEW] + b'\n'}
+        def recounted(name, new):       # every number of BUNDLE.json corrected as well
+            def edit(f):
+                f = {**f, name: new(f[name])}
+                text = json.loads(f[info])
+                text['main']['sha256'] = sha(f[main])
+                text['main']['files'] = {k: sha(v) for k, v in t.load().entries(f[main]).items()}
+                text['guide']['sha256'] = sha(f[guide])
+                return {**f, info: (json.dumps(text, ensure_ascii=False, indent=1) + '\n').encode()}
+            return edit
+        reader = t.NAMES[2]
+        for label, bad, reason in (
+                ('viewer', same(recounted(main, lambda x: rezip(x, view))), 'не из принятой базы'),
+                ('version 1 inside', same(recounted(main, lambda x: one)), 'другой версии'),
+                ('guide', same(recounted(guide, lambda x: x + b'!')), 'отличается'),
+                ('list', same(lambda f: {**f, info: f[info].replace(b'"episode_view.py"', b'"episode_View.py"')}), 'отличается'),
+                ('order', same(lambda f: dict(reversed(f.items()))), 'отличается'),
+                ('added', same(lambda f: {**f, 'x.txt': b'x'}), 'Состав'),
+                ('lost', same(lambda f: {k: v for k, v in f.items() if k != reader}), 'Состав'),
+                ('twin bytes under the other name', same(lambda f: {**f, reader: t.INPUT[SAME].read_bytes()}), 'не штатной утилитой'),
+                ('both twins', same(lambda f: {(k if k != t.NAMES[1] else f'2 Чтение {SAME[:8]}.zip'):
+                                               (v if k != t.NAMES[1] else t.INPUT[SAME].read_bytes()) for k, v in f.items()}), 'Состав'),
+                ('hidden', b'SECRET' + raw, 'неучтённые'), ('cut', raw[:-30], 'Заголовки ZIP')):
+            with self.subTest(label):
+                self.assertNotEqual(bad, raw)
+                self.no(bad, reason)
+        self.no(raw, 'Заявленный', sha(b''))
+        self.no(raw, '64 знака', sha(raw)[:12])
+        for args in ([], ['x'], ['x', sha(raw), '--force'], [' ', sha(raw)]):
+            self.assertIn('Формат команды', self.call('--check', *args).stderr.decode())
+
+    def test_first_version(self):
+        self.assertEqual(self.call(*self.args(main=V1 / 'main.zip'), tool=FIRST).returncode, 0)
+        self.no(self.out.read_bytes(), 'прежней версии 1')
+
+
+def rezip_plain(raw, edit):
+    """The bundle written again by its own writer after an edit."""
+    kit = t.load().trusted()[0]
+    with zipfile.ZipFile(t.io.BytesIO(raw)) as z:
+        return kit.pack(edit({x: z.read(x) for x in z.namelist()}))
+
+
+class Walk(e.Saved):
+    """The window from the unpacked bundle: report, then plan and outcome of the five attempts, twins refused."""
+    @classmethod
+    def setUpClass(cls):
+        super().setUpClass()
+        cls.kits = {}
+        for twin in (NEW, SAME):
+            root = cls.root / f'набор {twin[:4]}'
+            root.mkdir()
+            row = [x for b in ('main', OLD, twin) for x in ('--main', *([] if b == 'main' else [b]), t.INPUT[b], sha(t.INPUT[b].read_bytes()))]
+            row = [('--reader' if x == '--main' and i else x) for i, x in enumerate(row)]
+            subprocess.run([*t.ISOLATED, str(t.TOOL), *map(str, row), '--out', str(root / 'набор.zip')], check=True, capture_output=True)
+            with zipfile.ZipFile(root / 'набор.zip') as z:
+                z.extractall(root / 'распаковано')
+            info = json.loads((root / 'распаковано/BUNDLE.json').read_text(encoding='utf-8'))
+            for part in (info['main'], *info['readers']):
+                with zipfile.ZipFile(root / 'распаковано' / part['file']) as z:
+                    z.extractall(root / Path(part['file']).stem)
+                if 'reader' in part:
+                    cls.kits.setdefault(part['reader'], root / Path(part['file']).stem)
+                elif twin == NEW:
+                    cls.package = root / Path(part['file']).stem
+        cls.was = [e.state(x) for x in (cls.sample, cls.package, cls.kits[OLD], cls.kits[NEW])]
+
+    def test_it_is_the_unpacked_bundle(self):
+        self.assertEqual({p.relative_to(self.package).as_posix(): p.read_bytes() for p in self.package.rglob('*') if p.is_file()},
+                         t.load().entries(t.INPUT['main'].read_bytes()))
+        self.assertNotEqual(self.kits[NEW], self.kits[SAME])
+
+
+if __name__ == '__main__':
+    sys.argv[:] = ARGV[:1] + ARGV[3:]
+    unittest.main(verbosity=2)
~~~~~

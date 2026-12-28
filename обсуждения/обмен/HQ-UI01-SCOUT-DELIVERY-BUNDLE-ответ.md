# HQ-UI01-SCOUT-DELIVERY-BUNDLE · ответ Светочки

Состояние: **answered**. 28.12.2026.

- Запрос: [ASK №981](https://github.com/myenotshop/Crypto/pull/981), автор myenotshop, head `8badcda6ad30e07cfe502098f49d9b0d3088426c`.
- Рабочая база: `297e30855f80cdd409f70c34210c0985894f3347`, дерево `46c1e4ee523d2d332b811e261f18dcae9f1afc82` (сверено).
- Дерево после diff: `d42d657661bbf1a35cec64857bf910c07b308776`.

Для Стаса — всё нужное для проверки отчёта расходов теперь собирается в один архив с инструкцией: программа и две версии чтения записей. На учебных данных в Linux распакованный набор дал верные суммы. Windows и рынок не проверялись, на ПК ничего не ставилось.

## Что появилось

`tools/scout-ui/bundle_kit.py`, отдельная утилита разработчика:

~~~sh
python3 -I -B tools/scout-ui/bundle_kit.py --main MAIN.zip SHA256 \
  --reader SHA READER.zip SHA256 --reader SHA READER.zip SHA256 --out НОВЫЙ.zip
~~~

Внутри нового архива пять файлов: `1 Разведчик.zip`, `2 Чтение 1c77623a.zip`, `3 Чтение 8e65772b.zip`, `Начните здесь.txt`, `BUNDLE.json`. Вложенные ZIP сохраняются байт в байт.

- **Вход.** Размер проверяется до чтения, заявленный SHA-256 сверяется с фактическим до разбора ZIP. Число файлов, размеры, имена и вид записей проверяются до чтения содержимого. Скрытые байты между записями и внутри них дают отказ.
- **Основной ZIP.** Собственному манифесту архива утилита не верит. Все файлы, кроме самого манифеста, сверяются с отпечатком `4fc4222b481b1aa711c78ca7ef4c142fa125d78e174bd7b91e5e8afea8807ac1`, закреплённым в утилите для базы `297e3085…`. Манифест обязан точно соответствовать файлам.
- **Комплект чтения** принимается, только если побайтно равен результату `reader_kit.py` для указанного SHA.
- **Двойники.** NEW и SAME вместе не вкладываются: отказ с объяснением. Выбор одного остаётся за человеком, второй назван в инструкции, `BUNDLE.json` и на экране.
- **Назначение.** Отказ внутри профиля, комплекта, рабочей базы, через ссылку, рядом с входами и для занятого имени. Пробная распаковка идёт только в папке назначения.
- **Коды:** 0 — записан, 2 — отказ, 3 — запись не удалась или не подтверждена. Содержимое архивов не запускается.

Основной код, reader, `TRUSTED`, `package.py`, `reader_kit.py`, расчёт и диалог не менялись. В diff два новых файла и раздел инструкции в `HISTORY-CATALOG.md`.

## Собранный образец

| Файл | SHA-256 |
|---|---|
| Основной ZIP (52 файла, семь шагов OK) | `2561de9c1cf466b1d51dfd570c34bb9262cc6faa0c2170bc74f2c91166a8b172` |
| Чтение OLD `1c77623a…` | `42937d2b38d793cf143c99b49f4b91622e207e13ec73b592d27a570eec3744eb` |
| Чтение NEW `8e65772b…` | `0be3239f215eea4fcacdd53a5fc5219402a2553ce367a1acfcdce0a11d04c284` |
| Чтение SAME `4aee7535…` | `4e6be757562d966be4e9759b0f2273204429b36bcf6fdaa75df6b2def667c928` |
| **Набор OLD + NEW**, два прогона одинаковы | `8fb4fa8ef000b2cc279eccb5831262ef24d725bf9a968e6cf3945bb3d76bf965` |
| Набор OLD + SAME | `785392bd7521bad82558f9f8ea2e3fcd875649498f37c8661be5859d92032c8d` |

Архивы чтения совпали с принятыми в #976. **Основной ZIP при каждой сборке другой:** `build.py` создаёт шесть случайных номеров примеров, `package.py` пишет текущее время. Поэтому у вас SHA основного ZIP и всего набора будут свои, а отпечаток `4fc4222b…` тот же. Для передачи нужно хранить сам основной ZIP вместе с его SHA-256.

Отдельная сверка с git: 46 из 52 файлов основного ZIP равны файлам базы, у `Каталог истории.txt` и `Отчёт истории.txt` с учётом штатной замены концов строк. Остальные шесть создаёт сборка: `Как открыть.txt`, `Запуск.cmd`, `Отчёт расходов.cmd`, `start.py`, HTML и манифест.

## Сквозной проход

Набор распакован, SHA вложений сверены с `BUNDLE.json`, каждый ZIP распакован в свою папку. Отчёт создан командой `history_cost_report.py --out` из распакованного основного ZIP. В профиле две учебные записи, от OLD и от NEW.

| Указаны комплекты | План / результат / отказ / неоднозначно / неизвестно | Деньги `local` |
|---|---|---|
| OLD + NEW | 0/2/0/0/0 | обе записи: 60 → 68, комиссии 1+1, итог 6 |
| OLD + SAME, из второго набора | 0/2/0/0/0 | то же |
| OLD + NEW + SAME, одна папка под двумя SHA | 0/1/0/1/0 | OLD — итог 6, запись NEW неоднозначна, без денег |

Ручная сверка: 68 − 60 − 1 − 1 = 6. Имена, байты, права и время изменения профиля и всех распакованных папок не изменились.

## Проверки

Linux x86_64, Python 3.13.18.

- **Новый `test_bundle_kit.py`: 23 теста OK** (по классам 6 + 11 + 5 + 1). Подменённый байт, чужой заявленный SHA, другая сборка с честно пересчитанным манифестом, опасные имена, повторы и регистр, ссылки, лимиты, скрытые байты, подмена входа и назначения во время сборки, TMPDIR/TEMP/TMP на профиль, папку входов и чужой комплект, сбой записи.
- **Чувствительность:** 33 намеренные ошибки, по одной на отдельной копии. Сразу поймано 30. Две касались проверок, которые дублировали соседние, они удалены. Для третьей (повтор записи в наборе) добавлен тест, теперь она ловится. Остальные 30 после этих правок повторно не прогонялись.
- **Прежние наборы OK:** catalog 5, report 14, compare 21, page 9, save 11, money 17, cost_report 15, cost_save 14, cost_dialog 18 (два оконных пропущены, нет Tk), reader_kit 20, ещё 41 в package, catalog_launch, accounting и snapshot_catalog.

## Ограничения

- **Windows и Tk не проверены:** Проводник, NTFS, `py`, `.cmd` и окно. Длина путей при вложенной распаковке тоже.
- SHA базы внутри основного ZIP — это текст, вписанный при сборке. Коммит `9fd9f918…` даёт те же файлы, отличается только эта строка. Утилита подтверждает байты, а не происхождение.
- 35 файлов чтения в основном ZIP равны NEW. Отдельный комплект NEW вложен, потому что в задании два читателя; в `BUNDLE.json` это отмечено полем `same_as_main`.
- Профиль узнаётся по имени `Enot-M1-v01` или по двум из папок `sessions`, `receipts`, `disclosures`. Пустой профиль с другим именем не распознать.
- Проверки делаются в отдельные моменты и не атомарны. Подмену самого `bundle_kit.py` он не обнаружит. При аварийном завершении в папке назначения может остаться `.enot-report-….tmp` или `enot-bundle-…`.
- После правки `reader_kit.py` нужно обновить `KIT`, после смены базы — `BASE` и `MAIN`.

## Повторить

В копии базы с применённым diff. `OLD_KIT` и `NEW_KIT` — распакованные `git archive` сборок OLD и NEW с `tools/enot-eval` и `tools/brain02`. Входы и результат держать в разных папках.

~~~sh
python3 -B tools/scout-ui/build.py ВХОДЫ/Enot_0.1_Razvedchik.html
python3 -B tools/scout-ui/package.py ВХОДЫ/main.zip ВХОДЫ/Enot_0.1_Razvedchik.html 297e30855f80cdd409f70c34210c0985894f3347
python3 -B tools/scout-ui/test_bundle_kit.py OLD_KIT NEW_KIT
~~~

## Diff к базе

SHA-256 текста между ограждениями: `f7389631e1ccc26626a1008269318f9f6b40f032888306772658e7e3dba7ee34`. Применять `git apply`, затем сверить дерево.

~~~~~diff
diff --git a/tools/scout-ui/HISTORY-CATALOG.md b/tools/scout-ui/HISTORY-CATALOG.md
index 9143661324bf3fa7e862a69409ebcc6e783f16c2..d1eb8eaf6d721bbd034ea39ee6a7365b6a3e168e 100644
--- a/tools/scout-ui/HISTORY-CATALOG.md
+++ b/tools/scout-ui/HISTORY-CATALOG.md
@@ -155,3 +155,18 @@ python3 -B tools/scout-ui/test_reader_kit.py OLD_KIT NEW_KIT
 ```sh
 git -c core.autocrlf=false archive -o SOURCE.tar SHA tools/enot-eval tools/brain02
 ```
+
+## Единый набор для переноса
+
+`bundle_kit.py` — утилита разработчика: вкладывает в один новый ZIP основной архив, два комплекта чтения, инструкцию и `BUNDLE.json`. В основной ZIP она не входит, вложения не запускает, сеть не использует.
+
+```sh
+python3 -I -B tools/scout-ui/bundle_kit.py --main MAIN.zip SHA256 --reader SHA READER.zip SHA256 --reader SHA READER.zip SHA256 --out НОВЫЙ.zip
+python3 -B tools/scout-ui/test_bundle_kit.py OLD_KIT NEW_KIT
+```
+
+`MAIN.zip` создаёт `package.py` с третьим аргументом, равным полному SHA из `BASE`, `READER.zip` — `reader_kit.py`. SHA-256 каждого входа и SHA каждого комплекта указывает человек. Комплект чтения принимается, только если он побайтно равен результату `reader_kit.py` для этого SHA. Основной ZIP сверяется с отпечатком `MAIN` в самой утилите; не закреплены время файлов, имя HTML и шесть случайных номеров примеров в нём. Два SHA с одинаковыми байтами вместе не вкладываются, двойник называется в инструкции и `BUNDLE.json`.
+
+Папка назначения — существующая, вне профиля, комплектов и рабочей базы и не та, где лежат входы. Пробная распаковка идёт только в ней, не по TMPDIR/TEMP/TMP. Одинаковые входы дают одинаковые байты. Сам основной ZIP при новой сборке другой, поэтому его нужно сохранить вместе с SHA-256. Коды: 0 — записан, 2 — отказ, 3 — запись не удалась или не подтверждена. Это проверка в отдельные моменты, не атомарная защита.
+
+Корень доверия — сам `bundle_kit.py`. После правки `reader_kit.py` обновить `KIT`, после смены файлов основного ZIP или базы — `BASE` и `MAIN` (значение даёт `fingerprint()` для проверенной сборки).
diff --git a/tools/scout-ui/bundle_kit.py b/tools/scout-ui/bundle_kit.py
new file mode 100644
index 0000000000000000000000000000000000000000..551ac166b6222f2104d37f3fd7d8f51040dd61fe
--- /dev/null
+++ b/tools/scout-ui/bundle_kit.py
@@ -0,0 +1,305 @@
+"""Developer tool: one offline ZIP with the main «Разведчик» ZIP, two reader ZIPs and a short guide.
+
+py -3 -I -B tools/scout-ui/bundle_kit.py --main MAIN.zip SHA256 --reader SHA READER.zip SHA256
+    --reader SHA READER.zip SHA256 --out NEW.zip
+
+MAIN.zip comes from package.py, READER.zip from reader_kit.py. Every SHA is typed by the caller, none
+is guessed. Nothing from the archives is executed. NEW.zip appears complete or not at all.
+Exit code 0: archive written. 2: refused, no archive. 3: writing failed or was not confirmed.
+Integrity only: this file is the trust root, a replaced copy of it is not detected.
+"""
+import sys
+
+if __name__ == '__main__' and not sys.flags.isolated:
+    # Without -I a stray json.py beside this file would run before any check.
+    sys.stderr and sys.stderr.write('Набор не создан. Нужен запуск с ключами -I -B\n')
+    raise SystemExit(2)
+
+import io, json, os, re, stat, struct, tempfile, types, unicodedata, zipfile, zlib
+from hashlib import sha256
+from pathlib import Path
+
+HERE = Path(__file__).resolve().parent
+KIT = 'dedcc8aeb736aea82c5ddb895fd2dc251c66c1d81d355b9c7fdf134faad46fcd'        # reader_kit.py, it pins the rest
+# The one main build accepted here and the fingerprint of its 51 files, see fingerprint().
+BASE = '297e30855f80cdd409f70c34210c0985894f3347'
+MAIN = '4fc4222b481b1aa711c78ca7ef4c142fa125d78e174bd7b91e5e8afea8807ac1'
+USAGE = ('Формат команды: bundle_kit.py --main ОСНОВНОЙ.zip SHA256 --reader SHA ЧТЕНИЕ.zip SHA256 '
+         '--reader SHA ЧТЕНИЕ.zip SHA256 --out НОВЫЙ.zip')
+HOWTO, HTML_IDS = 'Как открыть.txt', 6
+MAX_ZIP, MAX_FILES, MAX_FILE, MAX_TOTAL = 4 << 20, 64, 1 << 20, 4 << 20
+MAIN_NAME, MANIFEST, GUIDE = '1 Разведчик.zip', 'BUNDLE.json', 'Начните здесь.txt'
+RESERVED = re.compile(r'(CON|PRN|AUX|NUL|COM[0-9¹²³]|LPT[0-9¹²³])', re.I)
+NOTE = ('SHA-256 вложений заданы человеком и совпали с фактическими байтами. Файлы основного ZIP сверены с отпечатком '
+        'базы в сборщике, комплекты чтения с его списком известных SHA. Это сверка байтов, не подпись и не '
+        'доказательство происхождения: сборки с одинаковыми файлами различает только выбор человека.')
+FREE = 'В основном ZIP не закреплены время файлов, имя HTML и шесть случайных номеров учебных примеров в нём.'
+TEXT = '''Набор «Разведчика» для проверки отчёта расходов. Сам по себе он ничего не запускает, интернет не нужен.
+
+Сначала сверьте SHA-256 всего полученного архива с числом, присланным отдельно:
+certutil -hashfile "АРХИВ.zip" SHA256
+Не совпало или сравнить не с чем — не продолжайте.
+
+1. Создайте новую папку вне учебного профиля и вне прежних комплектов. Распакуйте в неё этот архив.
+2. Распакуйте каждый из трёх вложенных ZIP в свою отдельную папку, не одну в другую:
+{names}
+3. В папке из «{main}» откройте «Отчёт расходов.cmd». Нужен Python 3.10 или новее с Tk.
+4. Выберите закрытую учебную папку. Рабочую Enot-M1-v01 не указывайте.
+5. В строке с точным SHA нажмите «Папка…» и укажите папку именно этого комплекта чтения:
+{readers}
+6. Выберите новый файл отчёта вне всех этих папок, подтвердите, что программы закрыты, и создайте отчёт.
+7. Успех — только если окно показало путь и SHA-256 нового файла. Откройте этот файл сами.
+{twins}
+Чему доверять
+{note}
+{free}
+SHA-256 вложений есть в BUNDLE.json. Настоящая Windows и окно этого набора не проверялись.
+'''
+TWINS = '''
+Одинаковые байты
+Комплект {sha} не отличить по файлам от:
+{names}
+В набор вложен только выбранный. Для второго SHA папку не назначайте: если указать оба,
+подходящие записи станут неоднозначными и останутся без денег.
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
+def trusted():
+    """reader_kit.py is run from the very bytes that were checked; it checks its own neighbours."""
+    path = HERE / 'reader_kit.py'
+    try:
+        raw = None if path.is_symlink() or not path.is_file() else path.read_bytes()
+    except OSError:
+        raw = None
+    need(raw is not None and digest(raw) == KIT, f'Файл программы отсутствует или изменён: {path.name}')
+    kit = types.ModuleType('reader_kit')
+    kit.__file__ = str(path)
+    exec(compile(raw, str(path), 'exec'), kit.__dict__)
+    kit.Refused = Refused
+    return (kit, *kit.trusted())
+
+
+def parse(args):
+    """Fixed shape, any order of options. Returns main, readers and the output name."""
+    main, readers, out = [], [], []
+    size = {'--main': (main, 2), '--reader': (readers, 3), '--out': (out, 1)}
+    rest = list(args)
+    while rest:
+        need(rest[0] in size, USAGE)
+        into, n = size[rest[0]]
+        values, rest = rest[1:n + 1], rest[n + 1:]
+        need(len(values) == n and all(x.strip() and not x.startswith('-') for x in values), USAGE)
+        into.append(values)
+    need((len(main), len(readers), len(out)) == (1, 2, 1), USAGE)
+    need(all(re.fullmatch('[0-9a-f]{64}', x[-1]) for x in main + readers), 'SHA-256 входа нужен целиком: 64 знака 0-9 a-f')
+    return main[0], readers, out[0][0]
+
+
+def observe(catalog, name, declared):
+    """Bytes of one ordinary file with the declared SHA-256, and the identity of what was read."""
+    path = Path(name)
+    try:
+        path = catalog.checked_root(path.parent) / path.name
+        before = os.lstat(path)
+        need(stat.S_ISREG(before.st_mode) and not catalog.linked(path), f'Вход не обычный файл: {path.name}')
+        need(before.st_size <= MAX_ZIP, f'Вход больше допустимого: {path.name}')
+        with open(path, 'rb') as f:
+            opened, raw = os.fstat(f.fileno()), f.read(MAX_ZIP + 1)
+        after = os.lstat(path)
+    except (OSError, ValueError):
+        raise Refused(f'Вход недоступен или путь к нему проходит через ссылку: {path.name}') from None
+    need(catalog.identity(before) == catalog.identity(after) and os.path.samestat(opened, after)
+         and len(raw) == after.st_size, f'Вход изменился во время чтения: {path.name}')
+    need(digest(raw) == declared, f'Заявленный SHA-256 не совпал с фактическим: {path.name}')
+    return raw, (path, catalog.identity(after))
+
+
+def safe(name):
+    parts = name.split('/')
+    return (all(parts) and unicodedata.normalize('NFC', name) == name
+            and not any(c in '\\:*?"<>|' or ord(c) < 32 or ord(c) == 127 for c in name)
+            and not any(p[-1] in '. ' or RESERVED.fullmatch(p.split('.')[0].rstrip()) for p in parts))
+
+
+def entries(raw):
+    """All files of a small plain ZIP. Names, kinds and sizes are judged before any content is read."""
+    try:
+        with zipfile.ZipFile(io.BytesIO(raw)) as z:
+            infos = z.infolist()
+            need(len(infos) <= MAX_FILES and all(x.file_size <= MAX_FILE for x in infos)
+                 and sum(x.file_size for x in infos) <= MAX_TOTAL, 'Архив превышает допустимые размеры')
+            need(all(safe(x.orig_filename) and x.orig_filename == x.filename for x in infos), 'Небезопасное имя в архиве')
+            need(len({x.filename.casefold() for x in infos}) == len(infos), 'Повтор имени в архиве')
+            names = {x.filename.casefold() for x in infos}
+            need(not any('/'.join(n.split('/')[:i]) in names for n in names for i in range(1, n.count('/') + 1)),
+                 'Имя в архиве занято и файлом, и папкой')
+            need(all(stat.S_IFMT(x.external_attr >> 16) in (0, stat.S_IFREG) and not x.external_attr & 0x410
+                     and x.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED) and not x.flag_bits & ~0x800
+                     for x in infos), 'В архиве ссылка, папка или необычная запись')
+            # Records follow each other from the first byte to the directory: nothing hidden in between or inside.
+            at = 0
+            for x in infos:
+                need(raw[at:at + 4] == b'PK\3\4', 'В архиве есть неучтённые байты')
+                length, extra = struct.unpack('<HH', raw[at + 26:at + 30])
+                need(not extra, 'В архиве есть неучтённые байты')
+                body = raw[at + 30 + length:at + 30 + length + x.compress_size]
+                size, whole = len(body), True
+                if x.compress_type == zipfile.ZIP_DEFLATED:
+                    stream = zlib.decompressobj(-15)
+                    size = len(stream.decompress(body, MAX_FILE + 1))
+                    whole = stream.eof and not stream.unused_data
+                need(whole and size == x.file_size, 'В архиве есть неучтённые байты')
+                at += 30 + length + x.compress_size
+            need(at == z.start_dir and not any(x.comment or x.extra for x in infos)
+                 and raw[-22:-18] == b'PK\5\6' and at + int.from_bytes(raw[-10:-6], 'little') == len(raw) - 22,
+                 'В архиве есть неучтённые байты')
+            return {x.filename: z.read(x) for x in infos}       # read() checks every CRC
+    except (zipfile.BadZipFile, zipfile.LargeZipFile, EOFError, ValueError, struct.error, NotImplementedError,
+            zlib.error):
+        raise Refused('Архив повреждён') from None
+
+
+def fingerprint(catalog, files, html):
+    """Main build without what differs between two honest builds: base SHA text, HTML name, random ids."""
+    guide = files[HOWTO]
+    need(guide.count(BASE.encode()) == 1 and guide.count(html.encode()) == 1, 'Основной ZIP собран не из принятой базы')
+    page, ids = re.subn(rb'"id":"[0-9a-f]{64}"', b'"id":""', files[html].replace(b'\r\n', b'\n'))
+    need(ids == HTML_IDS, 'Учебная страница основного ZIP не опознана')
+    plain = {**files, HOWTO: guide.replace(BASE.encode(), b'BASE').replace(html.encode(), b'HTML'), '*.html': page}
+    del plain[html], plain['manifest.json']
+    return digest(catalog.canon([[name, digest(plain[name])] for name in sorted(plain)]))
+
+
+def check_main(catalog, checker, raw):
+    files = entries(raw)
+    required = checker.module_paths() | checker.ROOT_FILES | {'manifest.json'}
+    extra = files.keys() - required
+    need(required <= files.keys() and len(extra) == 1 and checker.html_name(next(iter(extra))),
+         'Состав основного ZIP не соответствует штатному')
+    listed = json.dumps({k: digest(v) for k, v in files.items() if k != 'manifest.json'}, ensure_ascii=False, indent=2)
+    need(files['manifest.json'] == listed.encode(), 'Манифест основного ZIP не соответствует файлам')
+    need(fingerprint(catalog, files, next(iter(extra))) == MAIN, 'Основной ZIP собран не из принятой базы')
+    return files
+
+
+def check_reader(kit, catalog, sha, raw):
+    """The archive must be, byte for byte, what reader_kit.py writes for this SHA."""
+    files = entries(raw)
+    need(set(catalog.FILES) <= files.keys(), 'Состав комплекта чтения не соответствует штатному')
+    data = {name: files[name] for name in catalog.FILES}
+    need(digest(catalog.canon([[f, digest(data[f])] for f in catalog.FILES])) == catalog.TRUSTED[sha],
+         'Файлы комплекта чтения не соответствуют выбранному SHA')
+    need(kit.pack(kit.contents(catalog, sha, data)[1]) == raw, 'Комплект чтения собран не штатной утилитой для этого SHA')
+    return files
+
+
+def contents(catalog, main, readers):
+    """Outer files. Names do not depend on the names, places or order of the inputs."""
+    own = digest(catalog.canon([[f, digest(main[1][f])] for f in catalog.FILES]))
+    outer, rows, twins = {MAIN_NAME: main[0]}, [], ''
+    for n, sha in enumerate(sorted(readers), 2):
+        name, raw = f'{n} Чтение {sha[:8]}.zip', readers[sha][0]
+        same = [x for x, d in catalog.TRUSTED.items() if x != sha and d == catalog.TRUSTED[sha]]
+        outer[name] = raw
+        rows.append(dict(file=name, sha256=digest(raw), reader=sha, reader_digest=catalog.TRUSTED[sha], same_bytes=same,
+                         same_as_main=catalog.TRUSTED[sha] == own))
+        if same:
+            twins += TWINS.format(sha=sha, names='\n'.join(same))
+    text = TEXT.format(names='\n'.join('   ' + x for x in outer), main=MAIN_NAME, twins=twins, note=NOTE, free=FREE,
+                       readers='\n'.join(f'   {x["reader"]}\n   папка из «{x["file"]}»' for x in rows))
+    outer[GUIDE] = text.replace('\n', '\r\n').encode('utf-8-sig')
+    manifest = dict(format='enot-scout-bundle/1', base=BASE,
+                    main=dict(file=MAIN_NAME, sha256=digest(main[0]), fingerprint=MAIN), readers=rows,
+                    guide=dict(file=GUIDE, sha256=digest(outer[GUIDE])), note=NOTE, not_pinned=FREE)
+    outer[MANIFEST] = (json.dumps(manifest, ensure_ascii=False, indent=1) + '\n').encode()
+    return outer, rows
+
+
+def place(kit, page, catalog, checker, name, inputs):
+    """reader_kit's rule, and also outside a profile and not beside the inputs."""
+    target = kit.place(page, catalog, checker, name, HERE)
+    for p in (target.parent, *target.parent.parents):
+        need(sum(os.path.lexists(p / x) for x in ('sessions', 'receipts', 'disclosures')) < 2 and p.name != 'Enot-M1-v01',
+             'Набор нельзя сохранять внутри учебного профиля')
+    need(not any(os.path.samefile(target.parent, path.parent) for path, _ in inputs),
+         'Для набора нужна папка отдельно от исходных архивов')
+    return target
+
+
+def prove(catalog, checker, archive, outer, main, readers, temp_root):
+    """Unpack the bundle and then each inner ZIP, as the guide says. Nothing is executed."""
+    def unpack(raw, files, folder):
+        need(entries(raw) == files, 'Состав набора не совпал')
+        with zipfile.ZipFile(io.BytesIO(raw)) as z:
+            z.extractall(folder)
+        found = {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob('*') if not p.is_dir()}
+        need(found == files, 'Содержимое после распаковки отличается')
+    with tempfile.TemporaryDirectory(prefix='enot-bundle-', dir=temp_root) as tmp:
+        root = Path(tmp).resolve()
+        unpack(archive, outer, root / 'b')
+        unpack((root / 'b' / MAIN_NAME).read_bytes(), main[1], root / 'm')
+        checker.verify_manifest(root / 'm')
+        for n, sha in enumerate(sorted(readers), 2):
+            unpack((root / 'b' / f'{n} Чтение {sha[:8]}.zip').read_bytes(), readers[sha][1], root / str(n))
+            need(catalog.load_kit(f'{sha}={root / str(n)}')[1] is not None, 'Распакованный комплект чтения не опознан')
+
+
+def main(args):
+    say = lambda stream, text: getattr(sys, stream) and getattr(sys, stream).write(text + '\n')
+    try:
+        first, chosen, out = parse(args)
+        kit, page, catalog, checker = trusted()
+        say = page.say
+        need(all(x[0] in catalog.TRUSTED for x in chosen), 'Неизвестный SHA комплекта, нужен один из полных известных SHA')
+        need(len({x[0] for x in chosen}) == 2, 'Один и тот же SHA комплекта указан дважды')
+        need(len({catalog.TRUSTED[x[0]] for x in chosen}) == 2, 'У выбранных SHA одинаковые байты, по файлам их не различить. '
+             'Оставьте один: с обоими подходящие записи отчёта будут неоднозначны, без денег')
+        given = [first, *(x[1:] for x in chosen)]
+        seen = [observe(catalog, *x) for x in given]
+        inputs = [x[1] for x in seen]
+        target = place(kit, page, catalog, checker, out, inputs)
+        base = seen[0][0], check_main(catalog, checker, seen[0][0])
+        readers = {x[0]: (raw, check_reader(kit, catalog, x[0], raw)) for x, (raw, _) in zip(chosen, seen[1:])}
+        outer, rows = contents(catalog, base, readers)
+        archive = kit.pack(outer)
+        prove(catalog, checker, archive, outer, base, readers, target.parent)
+        need([observe(catalog, *x) for x in given] == seen, 'Вход изменился во время сборки')
+        need(place(kit, page, catalog, checker, out, inputs) == target, 'Путь назначения изменился во время сборки')
+    except Refused as error:
+        say('stderr', f'Набор не создан. {error}')
+        return 2
+    except (Exception, KeyboardInterrupt) as error:
+        say('stderr', f'Набор не создан. Проверка прервана ошибкой {type(error).__name__}')
+        return 2
+    try:
+        page.publish(target, archive)
+    except (Exception, KeyboardInterrupt) as error:
+        say('stderr', f'Набор не записан: {type(error).__name__}')
+        return 3
+    if not kit.confirmed(target, archive):
+        say('stderr', f'Набор не подтверждён: по этому пути другие байты. Не используйте его: {target}')
+        return 3
+    say('stdout', f'Набор создан: {target}\nSHA-256: {digest(archive)}\nБаза основного ZIP: {BASE}')
+    for name, raw in outer.items():
+        say('stdout', f'{digest(raw)}  {name}')
+    for row in rows:
+        for twin in row['same_bytes']:
+            say('stdout', f'Выбран {row["reader"]}. Те же байты у SHA {twin}, он не вложен и не назначен.')
+    return 0
+
+
+if __name__ == '__main__':
+    raise SystemExit(main(sys.argv[1:]))
diff --git a/tools/scout-ui/test_bundle_kit.py b/tools/scout-ui/test_bundle_kit.py
new file mode 100644
index 0000000000000000000000000000000000000000..dc0a0b95d441a362b7dddc2e25a26228756c4f82
--- /dev/null
+++ b/tools/scout-ui/test_bundle_kit.py
@@ -0,0 +1,535 @@
+"""Whole offline bundle: real main ZIP, real reader ZIPs, refusals, then the report from what was unpacked.
+
+python3 -B test_bundle_kit.py OLD_KIT NEW_KIT
+Synthetic profiles only, no network. Folders are the reader sources, as for test_reader_kit.py.
+"""
+import hashlib, importlib.util, io, json, os, re, shutil, stat, subprocess, sys, tempfile, unittest, warnings, zipfile
+from pathlib import Path
+from unittest.mock import patch
+ARGV = sys.argv[:]
+import test_reader_kit as kit_test      # reads the two kit paths from argv
+import history_catalog as catalog
+import manifest_check
+
+d, WATCH = kit_test.d, kit_test.WATCH
+OLD, NEW, SAME, state = d.OLD, d.NEW, d.SAME, d.state
+HERE = Path(__file__).resolve().parent
+TOOL = HERE / 'bundle_kit.py'
+HTML = 'Enot_0.1_Razvedchik.html'
+ISOLATED = [sys.executable, '-I', '-B']
+NAMES = ['1 Разведчик.zip', '2 Чтение 1c77623a.zip', '3 Чтение 8e65772b.zip', 'Начните здесь.txt', 'BUNDLE.json']
+
+
+def sha(raw):
+    return hashlib.sha256(raw).hexdigest()
+
+
+def load():
+    spec = importlib.util.spec_from_file_location('bundle_kit', TOOL)
+    made = importlib.util.module_from_spec(spec)
+    spec.loader.exec_module(made)
+    return made
+
+
+BASE = load().BASE
+
+
+def setUpModule():
+    """One real build of everything; the seven package.py steps run here as well."""
+    global ROOT, INPUT
+    tmp = tempfile.TemporaryDirectory()
+    unittest.addModuleCleanup(tmp.cleanup)
+    ROOT = Path(tmp.name).resolve()
+    home = ROOT / 'входы'
+    home.mkdir()
+    run = lambda *a: subprocess.run([sys.executable, *map(str, a)], check=True, capture_output=True)
+    run('-B', HERE / 'build.py', home / HTML)
+    run('-B', HERE / 'package.py', home / 'main.zip', home / HTML, BASE)
+    INPUT = {'main': home / 'main.zip'}
+    for build, source in ((OLD, OLD), (NEW, NEW), (SAME, NEW)):
+        INPUT[build] = home / f'{build}.zip'
+        run('-I', '-B', HERE / 'reader_kit.py', '--sha', build, '--source', d.t.KITS[source], '--out', INPUT[build])
+
+
+def rezip(raw, edit=lambda files: files, info=lambda x: x, method=zipfile.ZIP_DEFLATED):
+    """The same archive written again after a change of its files or entry headers."""
+    with zipfile.ZipFile(io.BytesIO(raw)) as z:
+        files = edit({x: z.read(x) for x in z.namelist()})
+    out = io.BytesIO()
+    with zipfile.ZipFile(out, 'w', method) as z, warnings.catch_warnings():
+        warnings.simplefilter('ignore')
+        for name, data in (files.items() if isinstance(files, dict) else files):
+            x = zipfile.ZipInfo(name)
+            x.compress_type = method
+            z.writestr(info(x), data)
+    return out.getvalue()
+
+
+def honest(files):
+    """A self-consistent manifest over whatever the files now are."""
+    files = {k: v for k, v in files.items() if k != 'manifest.json'}
+    return {**files, 'manifest.json': json.dumps({k: sha(v) for k, v in files.items()}, ensure_ascii=False, indent=2).encode()}
+
+
+class Case(unittest.TestCase):
+    def setUp(self):
+        tmp = tempfile.TemporaryDirectory()
+        self.addCleanup(tmp.cleanup)
+        self.tmp = Path(tmp.name).resolve()
+        self.dir = self.tmp / 'готовое'
+        self.dir.mkdir()
+        self.out = self.dir / 'набор.zip'
+
+    def args(self, builds=(OLD, NEW), out=None, main=None, **swap):
+        main = main or INPUT['main']
+        row = ['--main', main, sha(main.read_bytes())]
+        for x in builds:
+            path = swap.get('r' + x[:4], INPUT[x])
+            row += ['--reader', x, path, sha(path.read_bytes())]
+        return [str(x) for x in (*row, '--out', out or self.out)]
+
+    def call(self, *args, tool=TOOL, flags=('-I', '-B'), **kw):
+        return subprocess.run([sys.executable, *flags, str(tool), *args], capture_output=True, **kw)
+
+    def refused(self, run, reason, left=()):
+        self.assertEqual(run.returncode, 2, run.stderr.decode())
+        self.assertIn(reason, run.stderr.decode())
+        self.assertNotIn('ошибкой', run.stderr.decode())
+        self.assertEqual(run.stdout, b'')
+        self.assertEqual(sorted(self.dir.iterdir()), sorted(left))
+
+    def write(self, raw, name='вход.zip'):
+        path = Path(tempfile.mkdtemp(dir=self.tmp)) / name
+        path.write_bytes(raw)
+        return path
+
+    def quiet(self):
+        """The tool in this process, so one exact moment can be disturbed."""
+        tool = load()
+        made = tool.trusted()
+        tool.said = []
+        made[1].say = lambda stream, text: tool.said.append((stream, text))
+        tool.trusted = lambda: made
+        return tool, made
+
+
+class Bundle(Case):
+    def test_contents_and_same_bytes_again(self):
+        before = state(INPUT['main'].parent)
+        self.assertEqual(self.call(*self.args()).returncode, 0)
+        # Other names, other places, other order of the options: the same archive.
+        moved = {x: self.write(INPUT[x].read_bytes(), 'другое имя.zip') for x in (OLD, NEW)}
+        again = self.call(*self.args((NEW, OLD), out=self.dir / 'b.zip', main=self.write(INPUT['main'].read_bytes()),
+                                     **{'r' + x[:4]: p for x, p in moved.items()}))
+        self.assertEqual((again.returncode, again.stderr), (0, b''))
+        raw, said = self.out.read_bytes(), again.stdout.decode()
+        self.assertEqual(raw, (self.dir / 'b.zip').read_bytes())
+        self.assertIn(f'SHA-256: {sha(raw)}\n', said)
+        with zipfile.ZipFile(self.out) as z:
+            self.assertEqual(z.namelist(), NAMES)
+            files = {x: z.read(x) for x in NAMES}
+        for name, source in zip(NAMES, ('main', OLD, NEW)):
+            self.assertEqual(files[name], INPUT[source].read_bytes())
+        info, guide = json.loads(files['BUNDLE.json']), files['Начните здесь.txt'].decode('utf-8-sig')
+        self.assertEqual((info['base'], info['main']['sha256']), (BASE, sha(files[NAMES[0]])))
+        self.assertEqual(info['guide']['sha256'], sha(files['Начните здесь.txt']))
+        self.assertEqual([(x['file'], x['sha256'], x['reader'], x['reader_digest'], x['same_bytes'], x['same_as_main'])
+                          for x in info['readers']],
+                         [(NAMES[1], sha(files[NAMES[1]]), OLD, kit_test.DIGEST[OLD], [], False),
+                          (NAMES[2], sha(files[NAMES[2]]), NEW, kit_test.DIGEST[NEW], [SAME], True)])
+        self.assertIn('не доказательство происхождения', ' '.join(info['note'].split()))
+        for text in (OLD, NEW, SAME, 'Для второго SHA папку не назначайте', 'Enot-M1-v01', *NAMES[:3]):
+            self.assertIn(text, guide)
+        self.assertNotIn(str(self.tmp).encode(), raw)
+        self.assertNotIn(str(ROOT).encode(), raw)
+        self.assertEqual(state(INPUT['main'].parent), before)
+
+    def test_twin_is_the_callers_choice(self):
+        run = self.call(*self.args((OLD, SAME)))
+        self.assertEqual(run.returncode, 0, run.stderr)
+        self.assertIn(f'Выбран {SAME}. Те же байты у SHA {NEW}, он не вложен и не назначен.', run.stdout.decode())
+        with zipfile.ZipFile(self.out) as z:
+            row = json.loads(z.read('BUNDLE.json'))['readers'][1]
+            self.assertEqual((row['reader'], row['same_bytes'], row['file']), (SAME, [NEW], '3 Чтение 4aee7535.zip'))
+        self.refused(self.call(*self.args((NEW, SAME), out=self.dir / 'x.zip')), 'одинаковые байты', left=[self.out])
+
+    def test_main_files_are_those_of_this_folder(self):
+        """The pinned fingerprint is not only a number: compare with the sources beside this test."""
+        tool, _ = self.quiet()
+        files = tool.entries(INPUT['main'].read_bytes())
+        for name in manifest_check.module_paths():
+            self.assertEqual(files[name], (HERE.parent.parent / name).read_bytes())
+        for name in manifest_check.ROOT_FILES:
+            if name.endswith(('.py', '.pyw')) and name != 'start.py':
+                self.assertEqual(files[name], (HERE / name).read_bytes())
+        self.assertEqual({x: files[x] for x in catalog.FILES}, {x: (Path(d.t.KITS[NEW]) / x).read_bytes() for x in catalog.FILES})
+
+    def test_nothing_else_is_opened_written_or_started(self):
+        log = self.tmp / 'log'
+        run = subprocess.run([*ISOLATED, '-c', WATCH, str(log), str(TOOL), *self.args()], capture_output=True, cwd=self.dir)
+        self.assertEqual(run.returncode, 0, run.stderr)
+        seen = log.read_text(encoding='utf-8').split('\n')
+        self.assertFalse([x for x in seen if x.startswith('BAD ') or x.startswith('exec ') and str(self.tmp) in x])
+        ours = {x[5:] for x in seen if x.startswith('open /') and str(ROOT) in x}
+        self.assertEqual(ours, {str(INPUT[x]) for x in ('main', OLD, NEW)})
+        self.assertEqual(list(self.dir.iterdir()), [self.out])
+
+    def test_temp_variables_do_not_choose_the_scratch(self):
+        profile = self.tmp / 'профиль'
+        for x in ('sessions', 'receipts', 'disclosures'):
+            (profile / x).mkdir(parents=True)
+        for temp in (profile, INPUT['main'].parent, Path(d.t.KITS[OLD]).resolve()):
+            with self.subTest(temp=temp):
+                self.out.unlink(missing_ok=True)
+                before = state(temp)
+                run = self.call(*self.args(), env={**os.environ, 'TMPDIR': str(temp), 'TEMP': str(temp), 'TMP': str(temp)})
+                self.assertEqual((run.returncode, state(temp)), (0, before), run.stderr)
+                self.assertEqual(list(self.dir.iterdir()), [self.out])
+
+    def test_developer_tool_only(self):
+        self.assertNotIn(TOOL.name, manifest_check.ROOT_FILES)
+        self.assertNotIn(TOOL.stem, (HERE / 'package.py').read_text(encoding='utf-8'))
+
+
+class Refusals(Case):
+    def test_arguments(self):
+        full = self.args()
+        for args in ([], full[:-2], full[:-1], full + full[:3], full + full[3:7], full[:3] + full[7:], full + ['--force'],
+                     ['--main', ' ', *full[2:]], ['--MAIN', *full[1:]]):
+            with self.subTest(args=args):
+                self.refused(self.call(*args), 'Формат команды')
+        self.refused(self.call(*full, flags=('-B',)), '-I -B')
+        self.refused(self.call(*full[:2], full[2].upper(), *full[3:]), '64 знака')
+        self.refused(self.call(*full[:2], full[2][:12], *full[3:]), '64 знака')
+        self.refused(self.call(*full[:4], OLD[:12], *full[5:]), 'Неизвестный SHA')
+        self.refused(self.call(*self.args((OLD, OLD))), 'дважды')
+
+    def test_declared_hash_is_not_the_actual_one(self):
+        for at in (2, 6, 10):
+            args = self.args()
+            args[at] = sha(b'other')
+            with self.subTest(at):
+                self.refused(self.call(*args), 'Заявленный SHA-256 не совпал')
+        # One byte changed in the file, the declared number is the old one.
+        for at, name in ((1, 'main'), (5, OLD), (9, NEW)):
+            raw, args = bytearray(INPUT[name].read_bytes()), self.args()
+            raw[len(raw) // 2] ^= 1
+            args[at] = str(self.write(raw))
+            with self.subTest(name):
+                self.refused(self.call(*args), 'Заявленный SHA-256 не совпал')
+
+    def test_damaged_even_when_the_hash_is_declared_honestly(self):
+        for name in ('main', OLD, NEW):
+            raw = bytearray(INPUT[name].read_bytes())
+            raw[len(raw) // 2] ^= 1
+            path = self.write(raw)
+            with self.subTest(name):
+                swap = {'main': path} if name == 'main' else {'r' + name[:4]: path}
+                run = self.call(*self.args(**swap))
+                self.refused(run, 'Набор не создан.')
+        for raw in (b'', b'not a zip', INPUT['main'].read_bytes()[:-30]):
+            self.refused(self.call(*self.args(main=self.write(raw))), 'повреждён')
+
+    def test_another_build(self):
+        main = INPUT['main'].read_bytes()
+        def edit(name, old, new, fix=honest):
+            return lambda f: fix({**f, name: f[name].replace(old, new, 1)})
+        for label, change, reason in (
+                ('other base', edit('Как открыть.txt', BASE.encode(), OLD.encode()), 'не из принятой базы'),
+                ('other module', edit('tools/enot-eval/costs.py', b'def ', b'def  '), 'не из принятой базы'),
+                ('other root file', edit('Запуск.cmd', b'echo', b'ECHO'), 'не из принятой базы'),
+                ('other page', edit(HTML, b'<title>', b'<title>!'), 'не из принятой базы'),
+                ('page without an id', edit(HTML, b'"id":"', b'"ID":"'), 'не опознана'),
+                ('manifest not updated', edit('tools/enot-eval/costs.py', b'def ', b'def  ', dict), 'Манифест'),
+                ('manifest reordered', lambda f: {**f, 'manifest.json': json.dumps(dict(reversed(json.loads(
+                    f['manifest.json']).items())), ensure_ascii=False, indent=2).encode()}, 'Манифест'),
+                ('extra file', lambda f: honest({**f, 'ключи.txt': b'SECRET'}), 'Состав'),
+                ('lost file', lambda f: honest({k: v for k, v in f.items() if k != 'history_money.py'}), 'Состав')):
+            with self.subTest(label):
+                self.refused(self.call(*self.args(main=self.write(rezip(main, change)))), reason)
+        # Only times and packing differ: an honest build again.
+        self.assertEqual(self.call(*self.args(main=self.write(rezip(main)))).returncode, 0)
+
+    def test_reader_is_not_the_chosen_one(self):
+        old, new, same = (INPUT[x].read_bytes() for x in (OLD, NEW, SAME))
+        claims = lambda f: {**f, 'READER-KIT.json': f['READER-KIT.json'].replace(OLD.encode(), NEW.encode())}
+        stored = zipfile.ZIP_STORED
+        for label, swap, reason in (
+                ('old under new', {'r8e65': INPUT[OLD]}, 'не соответствуют выбранному SHA'),
+                ('new under old', {'r1c77': INPUT[NEW]}, 'не соответствуют выбранному SHA'),
+                ('false self-declaration', {'r8e65': self.write(rezip(old, claims, method=stored))}, 'не соответствуют выбранному SHA'),
+                ('twin with its own choice', {'r8e65': INPUT[SAME]}, 'не штатной утилитой'),
+                ('main as a reader', {'r8e65': INPUT['main']}, 'не штатной утилитой'),
+                ('extra file', {'r8e65': self.write(rezip(new, lambda f: {**f, 'x.txt': b'SECRET'}, method=stored))}, 'не штатной утилитой'),
+                ('lost file', {'r1c77': self.write(rezip(old, lambda f: dict(list(f.items())[1:]), method=stored))}, 'Состав')):
+            with self.subTest(label):
+                self.refused(self.call(*self.args(**swap)), reason)
+        self.refused(self.call(*self.args(main=INPUT[NEW])), 'Состав основного')
+
+    def test_unsafe_archives(self):
+        main = INPUT['main'].read_bytes()
+        add = lambda name, data=b'x': rezip(main, lambda f: [*f.items(), (name, data)])
+        def raw_name(name):         # a name that zipfile itself would tidy up
+            return add('Q' * len(name.encode())).replace(b'Q' * len(name.encode()), name.encode())
+        for name in ('../x', '/x', 'a/../x', './x', 'a//x', 'C:/x', 'C:x', 'x.', 'x ', 'NUL', 'nul.txt', 'a/COM1.py', 'LPT9 .txt',
+                     'a\x01b', 'a*b', 'tools/'):
+            with self.subTest(name):
+                self.refused(self.call(*self.args(main=self.write(raw_name(name)))), 'Небезопасное имя')
+        self.refused(self.call(*self.args(main=self.write(raw_name('a\\b')))), 'Небезопасное имя')
+        self.refused(self.call(*self.args(main=self.write(raw_name('a\0b')))), 'Небезопасное имя')
+        self.refused(self.call(*self.args(main=self.write(add('и\u0306.txt')))), 'Небезопасное имя')
+        for name in ('start.py', 'START.py', 'TOOLS/enot-eval/costs.py'):
+            with self.subTest(name):
+                self.refused(self.call(*self.args(main=self.write(add(name)))), 'Повтор имени')
+        self.refused(self.call(*self.args(main=self.write(add('start.py/x')))), 'и файлом, и папкой')
+        def kind(mode, low=0):
+            def change(x):
+                if x.filename == 'start.py':
+                    x.external_attr = mode << 16 | low
+                return x
+            return rezip(main, info=change)
+        for raw in (kind(stat.S_IFLNK | 0o777), kind(stat.S_IFDIR | 0o755), kind(stat.S_IFIFO), kind(0, 0x400), kind(0, 0x10),
+                    rezip(main, method=zipfile.ZIP_BZIP2)):
+            self.refused(self.call(*self.args(main=self.write(raw))), 'необычная запись')
+
+    def test_limits_before_reading(self):
+        main, tool = INPUT['main'].read_bytes(), load()
+        many = rezip(main, lambda f: {**f, **{f'x{i}': b'' for i in range(20)}})
+        large = rezip(main, lambda f: {**f, 'x': bytes((1 << 20) + 1)})
+        total = rezip(main, lambda f: {**f, **{f'x{i}': bytes(1 << 20) for i in range(4)}})
+        for raw in (many, large, total):
+            with self.subTest(len(raw)), patch.object(zipfile.ZipFile, 'read', side_effect=AssertionError('read')), \
+                    patch.object(tool.zlib, 'decompressobj', side_effect=AssertionError('read')):
+                with self.assertRaisesRegex(tool.Refused, 'размеры'):
+                    tool.entries(raw)
+            self.refused(self.call(*self.args(main=self.write(raw))), 'размеры')
+        huge = self.write(b'')
+        os.truncate(huge, (4 << 20) + 1)
+        with patch('builtins.open', side_effect=AssertionError('opened')), self.assertRaisesRegex(tool.Refused, 'больше'):
+            tool.observe(catalog, huge, '0' * 64)
+
+    def test_hidden_bytes(self):
+        main = INPUT['main'].read_bytes()
+        start = int.from_bytes(main[-6:-2], 'little')
+        def shifted(raw, by):       # the directory offset corrected, so zipfile is content
+            return raw[:-6] + (int.from_bytes(raw[-6:-2], 'little') + by).to_bytes(4, 'little') + raw[-2:]
+        for label, raw in (('before', b'SECRET' + main), ('gap', shifted(main[:start] + b'SECRET' + main[start:], 6)),
+                           ('comment', main[:-2] + b'\6\0SECRET')):
+            with self.subTest(label):
+                with zipfile.ZipFile(io.BytesIO(raw)) as z:
+                    self.assertIsNone(z.testzip())
+                self.refused(self.call(*self.args(main=self.write(raw))), 'неучтённые')
+        def extra(x):
+            x.extra = b'\x99\x99\2\0ab'
+            return x
+        self.refused(self.call(*self.args(main=self.write(rezip(main, info=extra)))), 'неучтённые')
+        # Extra bytes after the end of one compressed stream, both sizes corrected.
+        with zipfile.ZipFile(io.BytesIO(main)) as z:
+            x = z.infolist()[-1]
+        end, size = start, (x.compress_size + 6).to_bytes(4, 'little')
+        raw = bytearray(main[:end] + b'SECRET' + main[end:])
+        raw[x.header_offset + 18:x.header_offset + 22] = size
+        entry = raw.rindex(b'PK\1\2')
+        raw[entry + 20:entry + 24] = size
+        raw = shifted(bytes(raw), 6)
+        with zipfile.ZipFile(io.BytesIO(raw)) as z:
+            self.assertIsNone(z.testzip())
+        self.refused(self.call(*self.args(main=self.write(raw))), 'неучтённые')
+
+    def test_input_places(self):
+        link, folder = self.tmp / 'ссылка.zip', self.tmp / 'папка'
+        link.symlink_to(INPUT['main'])
+        folder.symlink_to(INPUT['main'].parent)
+        number = sha(INPUT['main'].read_bytes())
+        for path, reason in ((link, 'не обычный'), (self.tmp, 'не обычный'), (folder / 'main.zip', 'ссылку'), (self.tmp / 'нет.zip', 'недоступен')):
+            args = self.args()
+            args[1:3] = [str(path), number]
+            with self.subTest(path=path):
+                self.refused(self.call(*args), reason)
+
+    def test_destination(self):
+        profile, unpacked, reader = self.tmp / 'профиль', self.tmp / 'основной', self.tmp / 'чтение'
+        for x in ('sessions/a', 'receipts'):
+            (profile / x).mkdir(parents=True)
+        named = self.tmp / 'Enot-M1-v01'
+        named.mkdir()
+        for path, name in ((unpacked, 'main'), (reader, OLD)):
+            with zipfile.ZipFile(INPUT[name]) as z:
+                z.extractall(path)
+        old, dangling, through = self.dir / 'старый.zip', self.dir / 'пустая.zip', self.dir / 'папка'
+        old.write_bytes(b'OLD')
+        dangling.symlink_to(self.tmp / 'цель.zip')
+        through.symlink_to(profile)
+        left = [old, dangling, through]
+        roots = [profile, named, unpacked, reader, INPUT['main'].parent, HERE]
+        before = [state(x) for x in roots]
+        for out, reason in ((old, 'уже есть'), (dangling, 'уже есть'), (through / 'x.zip', 'ссылку'), (profile / 'x.zip', 'профиля'),
+                            (profile / 'sessions/a/x.zip', 'профиля'), (named / 'x.zip', 'профиля'), (unpacked / 'x.zip', 'внутри'),
+                            (reader / 'tools/brain02/x.zip', 'внутри'), (HERE / 'x.zip', 'внутри'),
+                            (INPUT['main'].parent / 'x.zip', 'отдельно'), (INPUT['main'], 'уже есть'),
+                            (self.dir / 'нет/x.zip', 'недоступна'), (self.dir / 'x.html', 'Имя'), (self.dir / 'NUL.zip', 'Имя')):
+            with self.subTest(out=out):
+                self.refused(self.call(*self.args(out=out)), reason, left=left)
+        self.assertEqual((old.read_bytes(), (self.tmp / 'цель.zip').exists()), (b'OLD', False))
+        self.assertEqual([state(x) for x in roots], before)
+
+    def test_changed_program(self):
+        for name in ('reader_kit.py', 'history_page.py', 'history_catalog.py', 'manifest_check.py'):
+            with self.subTest(name):
+                home = Path(tempfile.mkdtemp(dir=self.tmp))
+                for x in HERE.iterdir():
+                    if x.is_file():
+                        shutil.copy(x, home)
+                marker = home / 'executed'
+                (home / name).write_bytes(f'open({str(marker)!r}, "w").close()\n'.encode() + (home / name).read_bytes())
+                self.refused(self.call(*self.args(), tool=home / TOOL.name), name)
+                self.assertFalse(marker.exists())
+
+
+class Moments(Case):
+    def inputs(self):
+        made = {x: self.write(INPUT[x].read_bytes()) for x in ('main', OLD, NEW)}
+        return made, self.args(main=made['main'], **{'r' + x[:4]: made[x] for x in (OLD, NEW)})
+
+    def test_input_changes_during_the_build(self):
+        def spoil(p): p.write_bytes(p.read_bytes() + b' ')
+        def back(p):                    # the same bytes again: only the file identity tells
+            raw = p.read_bytes()
+            p.unlink()
+            p.write_bytes(raw)
+        for name in ('main', OLD, NEW):
+            for change in (spoil, back, Path.unlink):
+                with self.subTest(name=name, change=change.__name__):
+                    tool, _ = self.quiet()
+                    (made, args), prove = self.inputs(), tool.prove
+                    tool.prove = lambda *a: (prove(*a), change(made[name]))
+                    self.assertEqual(tool.main(args), 2)
+                    self.assertEqual([x for x, _ in tool.said], ['stderr'])
+                    self.assertEqual(list(self.dir.iterdir()), [])
+
+    def test_input_replaced_during_one_reading(self):
+        tool, _ = self.quiet()
+        made, args = self.inputs()
+        real = os.fstat
+        def late(fd):
+            seen = real(fd)
+            raw = made['main'].read_bytes()
+            made['main'].unlink()
+            made['main'].write_bytes(raw)
+            return seen
+        with patch.object(tool.os, 'fstat', late):
+            self.assertEqual(tool.main(args), 2)
+        self.assertIn('во время чтения', tool.said[0][1])
+        self.assertEqual(list(self.dir.iterdir()), [])
+
+    def test_destination_becomes_a_profile_or_a_link(self):
+        tool, _ = self.quiet()
+        prove = tool.prove
+        def changed(*a):
+            prove(*a)
+            for x in ('sessions', 'receipts'):
+                (self.dir / x).mkdir()
+        tool.prove = changed
+        self.assertEqual(tool.main(self.args()), 2)
+        self.assertIn('профиля', tool.said[0][1])
+        self.assertFalse(self.out.exists())
+
+    def test_damaged_bundle_is_not_published(self):
+        cut = lambda pack: lambda files: pack(files)[:-30]
+        swap = lambda pack: lambda files: pack(files).replace(b'enot-scout-bundle/1', b'enot-scout-bundle/2')
+        extra = lambda pack: lambda files: pack({**files, 'x.txt': b'x'} if 'BUNDLE.json' in files else files)
+        less = lambda pack: lambda files: pack({k: v for k, v in files.items() if k != 'BUNDLE.json'})
+        def twice(pack):
+            def made(files):
+                raw = io.BytesIO(pack(files))
+                with zipfile.ZipFile(raw, 'a') as z, warnings.catch_warnings():
+                    warnings.simplefilter('ignore')
+                    z.writestr('BUNDLE.json', files['BUNDLE.json'])
+                return raw.getvalue()
+            return made
+        for damage in (cut, swap, extra, less, twice):
+            with self.subTest(damage):
+                tool, made = self.quiet()
+                pack = made[0].pack
+                calls = []
+                def late(files):        # readers are compared through the same function; only the bundle is spoiled
+                    calls.append(1)
+                    return damage(pack)(files) if len(calls) == 3 else pack(files)
+                made[0].pack = late
+                self.assertEqual(tool.main(self.args()), 2)
+                self.assertEqual(len(calls), 3)
+                self.assertEqual(list(self.dir.iterdir()), [])
+
+    def test_publication(self):
+        for name in ('link', 'fsync'):
+            for error in (OSError('disk'), KeyboardInterrupt()):
+                with self.subTest(name=name, error=error):
+                    tool, _ = self.quiet()
+                    with patch.object(os, name, side_effect=error):
+                        self.assertEqual(tool.main(self.args()), 3)
+                    self.assertEqual(tool.said, [('stderr', f'Набор не записан: {type(error).__name__}')])
+                    self.assertEqual(list(self.dir.iterdir()), [])
+        real = os.link
+        def late(a, b):
+            Path(b).write_bytes(b'OTHER')
+            real(a, b)
+        tool, _ = self.quiet()
+        with patch.object(os, 'link', late):
+            self.assertEqual(tool.main(self.args()), 3)
+        self.assertEqual((self.out.read_bytes(), list(self.dir.iterdir())), (b'OTHER', [self.out]))
+        self.out.unlink()
+        tool, made = self.quiet()
+        publish = made[1].publish
+        made[1].publish = lambda target, raw: (publish(target, raw), target.write_bytes(b'OTHER'))
+        self.assertEqual(tool.main(self.args()), 3)
+        self.assertEqual([x for x, _ in tool.said], ['stderr'])
+        self.assertIn('не подтверждён', tool.said[0][1])
+
+
+class Used(Case):
+    """Follow the guide: unpack the bundle, unpack every inner ZIP, run the packaged report on a mixed profile."""
+    def test_report(self):
+        for twin in (NEW, SAME):
+            out = self.dir / f'{twin[:4]}.zip'
+            self.assertEqual(self.call(*self.args((OLD, twin), out=out)).returncode, 0)
+            root = self.tmp / f'распаковано {twin[:4]}'
+            with zipfile.ZipFile(out) as z:
+                z.extractall(root / 'набор')
+            info = json.loads((root / 'набор/BUNDLE.json').read_text(encoding='utf-8'))
+            place = {}
+            for row in (info['main'], *info['readers']):
+                raw = (root / 'набор' / row['file']).read_bytes()
+                self.assertEqual(sha(raw), row['sha256'])
+                place[row.get('reader', 'main')] = root / Path(row['file']).stem
+                with zipfile.ZipFile(io.BytesIO(raw)) as z:
+                    z.extractall(root / Path(row['file']).stem)
+            home = root / 'учебный профиль'
+            ids = [d.t.make(x, root / x, 'normal/demo') for x in (OLD, NEW)]
+            for x in (OLD, NEW):
+                shutil.copytree(root / x, home, dirs_exist_ok=True)
+            roots = [home, *place.values()]
+            before = [state(x) for x in roots]
+            choices = [((OLD, twin), [0, 2, 0, 0, 0], set(ids))]
+            if twin == NEW:     # one folder under both equal SHA: honest ambiguity, no money
+                place[SAME] = place[NEW]
+                choices.append(((OLD, NEW, SAME), [0, 1, 0, 1, 0], {ids[0]}))
+            for builds, counts, known in choices:
+                with self.subTest(twin=twin[:4], builds=len(builds)):
+                    report = self.dir / 'расходы.html'
+                    run = subprocess.run([*ISOLATED, str(place['main'] / 'history_cost_report.py'), '--out', str(report),
+                                          '--closed', str(home), *(f'{x}={place[x]}' for x in builds)], capture_output=True)
+                    self.assertEqual(run.returncode, 0, run.stderr.decode())
+                    page = d.k.Page(report.read_text(encoding='utf-8'))
+                    self.assertEqual((page.counts, set(page.rows)), (counts, set(ids)))
+                    for name, (kind, cells, _) in page.rows.items():
+                        if name in known:       # 68 - 60 = 8, fees 1 + 1 = 2, net 6
+                            self.assertEqual((kind, cells[1][2:]), ('result', ['60', '68', '8', '1', '1', '2', '6']))
+                        else:
+                            self.assertEqual((kind, cells), ('ambiguous', None))
+                    report.unlink()
+            self.assertEqual([state(x) for x in roots], before)
+
+
+if __name__ == '__main__':
+    sys.argv[:] = ARGV[:1] + ARGV[3:]
+    unittest.main(verbosity=2)
~~~~~

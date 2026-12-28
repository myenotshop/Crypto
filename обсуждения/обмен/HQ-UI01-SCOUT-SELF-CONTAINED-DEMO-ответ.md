# HQ-UI01-SCOUT-SELF-CONTAINED-DEMO · ответ Светочки

Состояние: **answered**. 28.12.2026. Кандидат, не выпуск и не готовый продукт.

- Запрос: [ASK №1021](https://github.com/myenotshop/Crypto/pull/1021), автор myenotshop, head `3e43a4856e1c01b779dd1dc1a6a39222559a78ea`.
- База: `df1ca9eeb1ac3c89665b0b42e63d1bd9b8a95ff6`, дерево `2f65e721af35dabaad169aac4d5723f24f831df8`.
- Дерево после diff: `210e73a5db5c9ed537b20d95e893990b3e0862bc`.

Для Стаса — программу и придуманную учебную историю теперь можно перенести одним архивом, с пошаговой инструкцией и проверкой до первого запуска. Если подменить любую из пяти попыток, проверка откажет. Проверено в Linux на придуманных данных; окно и Windows не проверялись.

## Что сделано

Добавлены `handoff_kit.py`, тест к нему и раздел в `HISTORY-CATALOG.md`. Движок, набор v2, программы чтения и `sample_kit.py` не изменены.

| В комплекте | Что это |
|---|---|
| `1 Набор версии 2.zip` | принятый набор, байт в байт |
| `2 Учебный образец.zip` | готовый образец №996, без изменений |
| `Проверка/` | `handoff_kit.py` и 10 закреплённых по SHA-256 программ, нужных для проверки |
| `Начните с этого файла.txt` | путь оператора |
| `HANDOFF.json` | SHA-256 всех вложений |

## Что нашлось

1. **Пустая папка теряется при упаковке одних файлов.** В «Контрпримере» есть пустая `disclosures/ID`, она записана в `SAMPLE.json`. Принятый разборщик ZIP записи папок отклоняет. Поэтому у образца свой упаковщик, с папками.
2. **Отпечаток сценария №996 охватывает не всё.** Он не видит `receipts`, `disclosures` и пустые папки. Добавлен третий pin, `SHAPE`, на всё дерево. Он одинаков у двух независимо созданных образцов.
3. **Даже полного отпечатка мало.** ID, время и хеши в каждом экземпляре новые, закрепить их нельзя. Поэтому цепочку пересчитывают две программы чтения из самого набора на временной копии.
4. **Прерванный контрпример читатель всегда называет «Неизвестно», что бы в нём ни лежало.** Его план теперь читается отдельно, как до раскрытия, а остатки раскрытия сверяются с этим планом.
5. **Отчёт сразу показывает итоги всех попыток**, а список ID для просмотра берётся из него. Поэтому по инструкции отчёт создают, но не открывают, пока не просмотрены план и выбранный исход.

## Чему доверять

| Pin | Значение |
|---|---|
| Сценарий №996 | `cf23c1c09a686c9c408cfd1b4f9a9051209482974e087670b8cc345a2191a4f3` |
| Контрпример №996 | `350d302863d93599d1579dc1ba397bd73a4bf522f58613b96398f67a9be5a371` |
| `SHAPE`, новый | `022f5fc46f02bf51d32ba965ba4a3dc8e3ff7d6ee5015774f4846d08d38bd310` |

- Корень доверия — `handoff_kit.py`. Целиком подменённый комплект вместе с программой проверки изнутри не отличить. **SHA-256 архива нужно передать отдельно от него.**
- Другой честный запуск `sample_kit.py` тоже принимается. Экземпляры различает только SHA-256.
- Это сверка байтов в отдельные моменты, не подпись и не атомарная защита.

## Проверки

Linux x86_64, Python 3.13.18, без Tk. `OLD_KIT` и `NEW_KIT` — `git archive` сборок `1c77623a…` и `8e65772b…`.

```sh
python3 -I -B handoff_kit.py --bundle НАБОР.zip SHA256 --sample ОБРАЗЕЦ SHA256_SAMPLE.json --out НОВЫЙ.zip
python3 -I -B handoff_kit.py --check КОМПЛЕКТ.zip SHA256
python3 -I -B handoff_kit.py --check-unpacked КОМПЛЕКТ.zip SHA256 РАЗВЕДЧИК SHA=ЧТЕНИЕ SHA=ЧТЕНИЕ ОБРАЗЕЦ
BUNDLE=НАБОР.zip python3 -B test_handoff_kit.py OLD_KIT NEW_KIT
```

**14 из 14 тестов прошли**, параллельными частями. Сначала падали три проверки, затем одна из них повторно. Все четыре раза ошибка была в самом тесте: `-9` нашлось внутри случайного ID, `53` внутри SHA, `-3` в `py -3`, один верный отказ имел другую причину. После последней правки, она только в тексте одной проверки, повторён этот один тест.

- **Повторная сборка** на тех же входах побайтно одинакова. Входы не меняются, готовый файл не перезаписывается, в том числе если он появился в последний момент.
- **Подмена попытки с честно пересчитанными SHA.** Попытка №3 заново создана настоящей программой с другим исходом, квитанции подлинные. Отказ и при сборке, и в `--check`, даже если вписать принятый отпечаток.
- **Другие подмены:** цена, страница, лишний или потерянный файл, перестановка попыток, листы, `SAMPLE.json`, `episode_view.py` внутри набора, повтор и скрытые байты в ZIP, изменённая программа проверки. Везде отказ.
- **Мутации цепочки:** 381 одиночная замена в хешах и времени во всех файлах образца, где они есть. Все прошли статическую проверку, и все 381 затем отклонены. Разовый прогон, до последней правки текста инструкции.
- **Чувствительность:** без `SHAPE`, без программ чтения и без записей папок тесты падают, как и должны.
- **Перенос** в новую папку с пробелами и кириллицей, проверка программой из самого архива. Отказ на изменённых странице образца, viewer и комплекте чтения, потерянной пустой папке, лишнем файле, символической и жёсткой ссылке. После восстановления снова принято.
- **Путь оператора через команды распакованной программы:** план №3 без исхода и без второго файла, исход №3 отдельной командой (−9), №1 только план, у №4 просмотр отказывает. Отчёт: 1/3/1/0/0, числа №2, №3 и №5 совпали с ручными. Контрпример отдельно: 0/0/0/0/1. После прохода папки не изменились.

## Собранный экземпляр

| | SHA-256 |
|---|---|
| Комплект, 2 161 894 байта, дважды одинаково | `7b01337c44aa2d838a791b75d77fd0328cea3efd3383862797e812287dc7d38b` |
| Набор v2 внутри, моя сборка | `61d2af9c066102cdb6bfbf9415ae33d2253fe529b82e93852b877ca1ff160af9` |
| ZIP образца | `42ae7f66533eb7a1eeac57d66e99fd5e88fd268561470cf4568a7fa4cd3498d0` |
| `SAMPLE.json` | `93b7ae7643afadda3dacc981db9474f2acaaefac9b304ce044775c494a94582a` |

Архив остался в моей временной среде и не приложен.

## Не проверено

- **Точный принятый набор `aea7e80c…b3ae7`.** Его байтов нет ни в репозитории, ни у меня. Проверен равнозначный, собранный из `d9bd2a19…`. Нужен прогон у Людочки, команда с `BUNDLE=` выше. То же с её экземпляром образца `f652608e…b515`.
- **Windows, Tk, NTFS, Проводник, человек.** Самое длинное имя внутри образца — 140 знаков, поэтому инструкция просит короткий путь вида `C:\Enot`. Сам предел Windows не проверялся.
- Окно и `Controller` не проверялись, это ваша часть.
- Старые наборы тестов не повторялись: их код и проверяемые ими программы не менялись.
- Рынок, реальный профиль, польза стратегии. Пять попыток раскрыты заранее и построены на одних ценах, навык они не измеряют.

## Хеши

| Файл | SHA-256 |
|---|---|
| `handoff_kit.py`, новый | `e0355010abc1ce6d521e6c5c68cb93d9fa2ffac136e55a4924ab1c241f033a5b` |
| `test_handoff_kit.py`, новый | `1a9c67c0a63734028515fbd9910c23697bfc222dfd104c739669d73861ab50a9` |
| `HISTORY-CATALOG.md` | `2b7a3f415e518ce2b8f8b9fb4cf88c0319b620b05075885676514bcbc3494748` |

## Diff к базе

Три файла. SHA-256 текста между ограждениями: `10572e904ffa9622054103957f0e2ed868e3befc8e58fcb8f5100fbf193ab2e0`. Применять `git apply`, затем сверить дерево.

~~~~~diff
diff --git a/tools/scout-ui/HISTORY-CATALOG.md b/tools/scout-ui/HISTORY-CATALOG.md
index c523f12856e7cd5ffd35f113c203ef8fbca2b4f1..41d46c17272aaa49fa5d9698112a22160ef19591 100644
--- a/tools/scout-ui/HISTORY-CATALOG.md
+++ b/tools/scout-ui/HISTORY-CATALOG.md
@@ -223,6 +223,23 @@ ID, время ответов ролей и построенные на них 
 
 При публикации образца папки создаются эксклюзивно, файлы присоединяются жёсткими ссылками без замены существующего имени. При отказе удаляются только созданные неизменённые файлы и пустые созданные папки; чужие записи сохраняются. Файловая система без поддержки жёстких ссылок отказывает без готового образца. Использовать отдельную закрытую папку назначения: враждебная одновременная подмена родительских каталогов не является поддерживаемым сценарием. Windows/NTFS ещё не проверена. SAMPLE.json создаётся последним.
 
+## Учебный комплект для переноса
+
+`handoff_kit.py` — утилита разработчика: складывает в один новый ZIP принятый набор версии 2 без единого изменения, готовый учебный образец, программы проверки и инструкцию оператора. Движок, набор и образец не пересобираются, сеть не используется.
+
+```sh
+python3 -I -B tools/scout-ui/handoff_kit.py --bundle НАБОР.zip SHA256 --sample ОБРАЗЕЦ SHA256_SAMPLE.json --out НОВЫЙ.zip
+python3 -I -B tools/scout-ui/handoff_kit.py --check КОМПЛЕКТ.zip SHA256
+python3 -I -B tools/scout-ui/handoff_kit.py --check-unpacked КОМПЛЕКТ.zip SHA256 РАЗВЕДЧИК SHA=ЧТЕНИЕ SHA=ЧТЕНИЕ ОБРАЗЕЦ
+BUNDLE=НАБОР.zip python3 -B tools/scout-ui/test_handoff_kit.py OLD_KIT NEW_KIT
+```
+
+Набор судит закреплённый `selector_bundle.py`. Образцу его собственный `SAMPLE.json` ничего не доказывает. Закреплены два отпечатка сценария из принятого образца и `SHAPE`, отпечаток всего дерева: `scenario()` не видит `receipts`, `disclosures` и пустые папки. Листы должны совпасть с шаблонами `sample_kit.py`. Цепочку хешей закрепить нельзя, она новая в каждом экземпляре, поэтому её пересчитывают две программы чтения из самого набора на временной копии. План прерванного контрпримера читается отдельно, как до раскрытия. Код из образца не исполняется.
+
+В образце есть пустая папка `disclosures/ID` контрпримера. Поэтому его ZIP содержит и записи папок; упаковка одних файлов её теряет.
+
+Другой честный запуск `sample_kit.py` тоже принимается, экземпляры различает только SHA-256. Корень доверия — сам `handoff_kit.py`. Подменённый целиком комплект вместе с программой проверки изнутри не отличить, SHA-256 архива получать отдельно. Проверка идёт в отдельные моменты, это не подпись и не атомарная защита. Папка назначения — вне входов, профиля, образца и рабочей базы, готовый файл не заменяется. Коды: 0 — готово, 2 — отказ, 3 — запись не удалась. После правки любой программы из `TOOLS` обновить её SHA-256, после смены примера — отпечатки. Windows, Tk и NTFS не проверены.
+
 ## Просмотр одного эпизода
 
 `episode_view.py` — утилита разработчика: сохраняет в новый HTML экран одного подтверждённого эпизода по ID, отдельно план и отдельно исход. Её же запускает вкладка «Просмотр эпизода». В принятый основной ZIP и единый набор она не входит, сеть не использует.
diff --git a/tools/scout-ui/handoff_kit.py b/tools/scout-ui/handoff_kit.py
new file mode 100644
index 0000000000000000000000000000000000000000..695b2140426ecd0d73f29d85462f61fe6bab356a
--- /dev/null
+++ b/tools/scout-ui/handoff_kit.py
@@ -0,0 +1,425 @@
+"""Developer tool: one offline training handoff, the accepted bundle of version 2 plus the synthetic sample.
+
+py -3 -I -B handoff_kit.py --bundle BUNDLE.zip SHA256 --sample FOLDER SHA256_OF_SAMPLE.json --out NEW.zip
+py -3 -I -B handoff_kit.py --check HANDOFF.zip SHA256
+py -3 -I -B handoff_kit.py --check-unpacked HANDOFF.zip SHA256 MAIN_DIR SHA=READER_DIR SHA=READER_DIR SAMPLE_DIR
+
+The bundle goes in byte for byte and is judged by selector_bundle.py. The sample is judged by what is pinned
+here, not by its own SAMPLE.json: the scenario of sample_kit.py, the whole tree without what an honest second
+run changes, the sheets written again from their templates, and the answers of the two readers of the bundle.
+Nothing from the sample is executed; only the reader files already pinned by the catalog are, on a private copy.
+Exit code 0: archive written, or the check passed. 2: refused. 3: writing failed or was not confirmed.
+Integrity only: this file is the trust root, a replaced copy of it is not detected. Get the SHA-256 of the
+handoff separately from the file. Another honest run of sample_kit.py is accepted as well: only that SHA tells
+two instances apart.
+"""
+import sys
+
+if __name__ == '__main__' and not sys.flags.isolated:
+    # Without -I a stray json.py beside this file would run before any check.
+    sys.stderr and sys.stderr.write('Комплект не создан и не проверен. Нужен запуск с ключами -I -B\n')
+    raise SystemExit(2)
+
+import io, json, os, re, stat, tempfile, types, zipfile
+from hashlib import sha256
+from pathlib import Path
+
+HERE = Path(__file__).resolve().parent
+OWN = 'handoff_kit.py'
+TOOLS = {       # everything the checks need; travels in the handoff beside this file
+    'selector_bundle.py': '84d0b120ff45cbd65476d8f605dfd012d07d0fda9b3d0ea4e07bc2c713b573f3',
+    'bundle_kit.py': 'bb9c5e4ebacb6f9ca56a426c42ae9add1ae2dd4da9f504ecaba30b795a3a8c59',
+    'reader_kit.py': 'dedcc8aeb736aea82c5ddb895fd2dc251c66c1d81d355b9c7fdf134faad46fcd',
+    'sample_kit.py': '9ea65cfa050c92aedfcd83c32152ecd2965c3d76f843b429f63348b136188abb',
+    'history_money.py': '531a4b5928f0a0cbe3df36b2ab062f8feb5b41a5166284ece4611b5e57ee31d4',
+    'history_page.py': '5357fb37e375eae674b0fa0df1dc9c103f5d821d2746cc270e8af0dd70db78ad',
+    'history_catalog.py': '0a6207d19f1cf72ab62b40d08952ec59dda0037bf38dbd1eeebe6faa1336c30e',
+    'history_report.py': 'b74cc0240ea75aa2cd45977b13b138610a0d265b58ad896824bcb276a128815c',
+    'manifest_check.py': '13f5782a11b823c83363f3ffbeb32d51305118584d69042cc82089da11f7f5d5',
+    'catalog_launch.py': '8f08b4ac2e77afa27218f6ab20a7b3a5bd3e6f908dc59b627988666396b4c3c8'}
+READERS = {'old': '1c77623a80fd95cccd00ab8ef4e0e7ec901e5157', 'new': '8e65772b36f8008a801cc556d2917a1040e536ba'}
+# Published with the accepted sample of e3e3aa63c084ae1fb8473ddd66a5d452d03b2612, see its scenario().
+SCENARIO = 'cf23c1c09a686c9c408cfd1b4f9a9051209482974e087670b8cc345a2191a4f3'
+COUNTER_SCENARIO = '350d302863d93599d1579dc1ba397bd73a4bf522f58613b96398f67a9be5a371'
+# scenario() does not look at receipts, disclosures and empty folders. This covers every name, see shape().
+SHAPE = '022f5fc46f02bf51d32ba965ba4a3dc8e3ff7d6ee5015774f4846d08d38bd310'
+FORMAT = 'enot-scout-handoff/1'
+BUNDLE, SAMPLE, CHECKS = '1 Набор версии 2.zip', '2 Учебный образец.zip', 'Проверка'
+GUIDE, MANIFEST = 'Начните с этого файла.txt', 'HANDOFF.json'
+USAGE = ('Формат команды: handoff_kit.py --bundle НАБОР.zip SHA256 --sample ОБРАЗЕЦ SHA256_SAMPLE.json --out НОВЫЙ.zip, '
+         'или --check КОМПЛЕКТ.zip SHA256, или --check-unpacked КОМПЛЕКТ.zip SHA256 РАЗВЕДЧИК SHA=ПАПКА SHA=ПАПКА ОБРАЗЕЦ')
+NOTE = ('Сверка байтов, не подпись. Подменённый целиком комплект вместе с программой проверки изнутри не отличить, '
+        'поэтому SHA-256 всего архива нужно получить отдельно от него.')
+TEXT = '''УЧЕБНЫЙ КОМПЛЕКТ «ЕНОТ v0.1». Все цены придуманы. Это не рынок, не сделки и не допуск к торговле.
+Сам он ничего не запускает и не устанавливает, интернет не нужен. Нужен Python 3.10 или новее, для окна ещё Tk.
+Настоящая Windows и окно не проверялись.
+
+ШАГ 1. Проверить архив, пока ничего не запущено
+Создайте короткую новую папку, например C:\\Enot, и положите архив в неё под именем kit.zip.
+certutil -hashfile C:\\Enot\\kit.zip SHA256
+Сравните с числом, присланным отдельно от архива. Не совпало или сравнить не с чем — остановитесь.
+
+ШАГ 2. Распаковать
+Путь нужен короткий: внутри образца есть имена длиной до {longest} знаков.
+Не распаковывайте в свою папку Enot-M1-v01 и не переносите туда ничего из комплекта.
+  C:\\Enot\\k        этот архив
+  C:\\Enot\\b        «{bundle}» из папки k
+  C:\\Enot\\main     «{main}» из папки b
+  C:\\Enot\\old      «{old_zip}» из папки b
+  C:\\Enot\\new      «{new_zip}» из папки b
+  C:\\Enot\\sample   «{sample}» из папки k
+  C:\\Enot\\out      пустая папка для ваших файлов
+Если распаковщик добавил лишнюю вложенную папку, указывайте ту, где файлы видны сразу.
+
+ШАГ 3. Проверить распакованное до первого запуска
+Откройте командную строку в C:\\Enot\\k\\{checks}. SHA256 — число из шага 1.
+py -3 -I -B {own} --check C:\\Enot\\kit.zip SHA256
+py -3 -I -B {own} --check-unpacked C:\\Enot\\kit.zip SHA256 C:\\Enot\\main {old}=C:\\Enot\\old {new}=C:\\Enot\\new C:\\Enot\\sample
+Обе команды должны ответить «принят». При отказе ничего не исправляйте, распакуйте заново в новую папку.
+Проверка действует на момент запуска. После добавления своих файлов в эти папки она откажет, так и задумано.
+
+ШАГ 4. Подготовить отчёт, но не открывать
+В C:\\Enot\\main откройте «Отчёт расходов.cmd».
+- Учебная папка: C:\\Enot\\sample\\{history}
+- {old}: C:\\Enot\\old
+- {new}: C:\\Enot\\new
+- Новый файл: C:\\Enot\\out\\report.html
+В отчёте сразу видны итоги всех попыток. Поэтому пока не открывайте его.
+Файл «{answers}» и папки outcome внутри образца тоже не открывайте.
+
+ШАГ 5. Один план
+На вкладке «Просмотр эпизода» выберите один ID и сохраните план в новый файл в C:\\Enot\\out. Откройте его и
+запишите, что выбрал Енот и почему. Исхода в этом файле нет, указано лишь, сохранён ли он.
+Номера и ID попыток:
+{ids}
+№1 остаётся только планом: его исход не раскрывался, не ищите его и не считайте нулём. У №4 просмотр откажет:
+это не поломка, причина будет в отчёте.
+
+ШАГ 6. Исход по отдельному выбору
+Для №2, №3 или №5 отдельно сохраните исход, в другой новый файл. Сравните со своей записью.
+
+ШАГ 7. Все пять попыток и расходы
+Теперь откройте report.html, затем выполните «{task}» из образца. Неизвестно и ноль — разные ответы.
+
+ШАГ 8. Контрпример
+Папка C:\\Enot\\sample\\{counter} испорчена намеренно. Сделайте по ней отдельный отчёт в новый файл.
+Последним откройте «{answers}».
+
+ЧТО ЭТО И ЧЕМ НЕ ЯВЛЯЕТСЯ
+Пять попыток — заранее раскрытые архивные примеры на одних придуманных ценах. Исходы и ответы лежат в самом
+комплекте. Это показ работы программы, а не проверка умения решать, не зная будущего, и не статистика.
+Настоящее обучение идёт отдельно, в своей папке. Ничего из образца туда не копируйте.
+
+Чему доверять
+{note}
+SHA-256 вложений перечислены в {manifest}.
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
+class Kit:
+    """The accepted programs, each made from exactly the bytes checked here."""
+    def __init__(self):
+        self.files = {}
+        for name in (OWN, *TOOLS):
+            path = HERE / name
+            try:
+                raw = None if path.is_symlink() or not path.is_file() else path.read_bytes()
+            except OSError:
+                raw = None
+            need(raw is not None and TOOLS.get(name) in (None, digest(raw)), f'Файл программы отсутствует или изменён: {name}')
+            self.files[name] = raw
+        self.selector, self.samples, self.money = (self.module(x) for x in ('selector_bundle.py', 'sample_kit.py', 'history_money.py'))
+        self.bundle = self.selector.versioned()
+        need(self.bundle is not None, 'Файл программы отсутствует или изменён: bundle_kit.py')
+        self.bundle.Refused = self.samples.Refused = Refused
+        self.kit, self.page, self.catalog, self.checker = self.bundle.trusted()
+
+    def module(self, name):
+        made = types.ModuleType(name[:-3])
+        made.__file__ = str(HERE / name)
+        exec(compile(self.files[name], made.__file__, 'exec'), made.__dict__)
+        return made
+
+
+def pack_sample(files):
+    """Like reader_kit.pack, and with folders: one folder of the sample is empty and is part of its contract."""
+    out = io.BytesIO()
+    with zipfile.ZipFile(out, 'w', zipfile.ZIP_STORED) as z:
+        for name in sorted(files):
+            raw = files[name]
+            info = zipfile.ZipInfo(name + '/' if raw is None else name)
+            info.create_system = 3
+            info.external_attr = (stat.S_IFDIR | 0o755) << 16 | 0x10 if raw is None else (stat.S_IFREG | 0o644) << 16
+            z.writestr(info, raw or b'')
+    return out.getvalue()
+
+
+def unpack(raw, pack, reason):
+    """Contents of a stored ZIP, only if writing them again gives the same bytes: no other reading is possible."""
+    try:
+        with zipfile.ZipFile(io.BytesIO(raw)) as z:
+            infos = z.infolist()
+            need(len(infos) <= 1024 and all(x.compress_type == zipfile.ZIP_STORED for x in infos)
+                 and sum(x.file_size for x in infos) <= len(raw), reason)
+            files = {x.filename.rstrip('/'): None if x.is_dir() else z.read(x) for x in infos}
+        need(len(files) == len(infos) and pack(files) == raw, reason)
+    except (zipfile.BadZipFile, zipfile.LargeZipFile, EOFError, ValueError, NotImplementedError, RuntimeError, OSError):
+        raise Refused(reason) from None
+    return files
+
+
+def names(t, files):
+    """The five ids in order and the id of the counterexample, from the folders themselves."""
+    s = t.samples
+    found = [sorted(x.split('/')[2] for x in files if x.startswith(f'{part}/sessions/') and x.count('/') == 2)
+             for part in (s.HISTORY, s.COUNTER)]
+    need([len(x) for x in found] == [5, 1] and len({*found[0], *found[1]}) == 6
+         and all(t.catalog.EPISODE.fullmatch(x) for x in found[0] + found[1]), 'В образце не пять попыток и один контрпример')
+    return found[0], found[1][0]
+
+
+def shape(files, ids, counter):
+    """Every name and every byte, without what an honest second run changes: ids, clock readings, SHA-256 chain."""
+    known = {x.encode(): str(n).encode() for n, x in enumerate((*ids, counter), 1)}
+    one = re.compile(b'|'.join(known))
+    def plain(raw):
+        raw = one.sub(lambda m: b'<' + known[m[0]] + b'>', raw)
+        raw = re.sub(rb'"(began|ended)_ns":[0-9]+', rb'"\1_ns":0', raw)
+        return re.sub(rb'\b(?:[0-9a-f]{64}|[0-9a-f]{12})\b', b'#', raw)
+    rows = sorted([one.sub(lambda m: b'<' + known[m[0]] + b'>', name.encode()).decode(), None if raw is None else digest(plain(raw))]
+                  for name, raw in files.items())
+    return digest(json.dumps(rows, ensure_ascii=False, separators=(',', ':')).encode())
+
+
+def check_sample(t, files):
+    """Bytes only. SAMPLE.json and both sheets must be what sample_kit.py writes for these episodes."""
+    s, catalog = t.samples, t.catalog
+    own = {s.TASK, s.ANSWERS, s.MANIFEST}
+    need(own <= files.keys() and all(files[x] is not None for x in own), 'Состав учебного образца не соответствует штатному')
+    ids, counter = names(t, files)
+    need(shape({k: v for k, v in files.items() if k not in own}, ids, counter) == SHAPE,
+         'Учебные записи не соответствуют принятому образцу')
+    twins = [x for x, d in catalog.TRUSTED.items() if x != READERS['new'] and d == catalog.TRUSTED[READERS['new']]]
+    sheets = {s.TASK: s.TASK_TEXT.format(
+                  answers=s.ANSWERS, history=s.HISTORY, counter=s.COUNTER, manifest=s.MANIFEST, new=READERS['new'],
+                  ids='\n'.join(f'  №{n}  {x}' for n, x in enumerate(ids, 1)),
+                  plan='\\'.join((s.HISTORY, 'sessions', ids[0], 'plan', 'screen', 'before.html')),
+                  kits='\n'.join(f'  {x}' for x in READERS.values())),
+              s.ANSWERS: s.ANSWERS_TEXT.format(
+                  twins=s.TWINS.format(new=READERS['new'], names='\n'.join(twins)) if twins else '')}
+    need(all(files[k] == v.replace('\n', '\r\n').encode('utf-8-sig') for k, v in sheets.items()),
+         'Задание или ответы образца изменены')
+    try:
+        info = json.loads(files[s.MANIFEST])
+        listed = {k: None if v is None else digest(v) for k, v in files.items() if k != s.MANIFEST}
+        need(type(info) is dict and info['files'] == listed and info['format'] == 'enot-scout-sample/1'
+             and info['synthetic'] is True and info['market_data'] is False
+             and (info['scenario'], info['counter_scenario']) == (SCENARIO, COUNTER_SCENARIO)
+             and info['kits'] == [dict(sha=x, reader_digest=catalog.TRUSTED[x]) for x in READERS.values()]
+             and info['attempts'] == [dict(n=n, id=x, kit=READERS[row[0]]) for n, (row, x) in enumerate(zip(s.ATTEMPTS, ids), 1)]
+             and info['counterexample'] == dict(id=counter, kit=READERS[s.STOPPED[0]]),
+             'SAMPLE.json не соответствует файлам образца')
+    except (ValueError, LookupError, TypeError, RecursionError):
+        raise Refused('SAMPLE.json не читается') from None
+    return ids, counter
+
+
+def write(folder, files):
+    folder.mkdir()
+    for name in sorted(files):          # a folder sorts before what is inside it
+        path = folder / name
+        if files[name] is None:
+            path.mkdir()
+        else:
+            path.parent.mkdir(parents=True, exist_ok=True)
+            path.write_bytes(files[name])
+
+
+def read_sample(t, files, ids, counter, readers, temp):
+    """The hash chain cannot be pinned, so the two readers of the bundle recompute it on a private copy."""
+    s, home, specs = t.samples, temp / 'sample', []
+    write(home, files)
+    for role, sha in READERS.items():
+        write(temp / role, readers[sha])
+        specs.append(f'{sha}={temp / role}')
+    need((s.scenario(home / s.HISTORY, ids), s.scenario(home / s.COUNTER, [counter])) == (SCENARIO, COUNTER_SCENARIO),
+         'Отпечаток сценария образца другой')
+    s.verify(t.money, home / s.HISTORY, specs, s.expected(s.ATTEMPTS, ids, READERS), temp)
+    s.verify(t.money, home / s.COUNTER, specs, s.expected((s.STOPPED,), [counter], READERS), temp)
+    # An interrupted record is only «unknown» to a reader, whatever is in it. So its plan is read as if the
+    # reveal had not begun, and what the interrupted reveal left must follow from that plan.
+    base, step = f'{s.COUNTER}/', f'{s.COUNTER}/sessions/{counter}/'
+    need(all(raw == files.get(f'{step}plan/{k[len(step) + 8:]}', b'?') for k, raw in files.items() if k.startswith(f'{step}outcome/')),
+         'Прерванная копия контрпримера расходится с его планом')
+    started = f'{base}receipts/{counter}/started'
+    need(files[started] == t.catalog.canon([counter, json.loads(files[f'{base}receipts/{counter}/plan'])[0]]),
+         'Отметка раскрытия контрпримера расходится с его планом')
+    write(temp / 'before', {k[len(base):]: v for k, v in files.items() if k.startswith(base) and k != started
+                            and not (k + '/').startswith((f'{step}outcome/', f'{base}disclosures/'))})
+    s.verify(t.money, temp / 'before', specs, s.expected((('new', 'plan', 'plan', None),), [counter], READERS), temp)
+
+
+def contents(t, bundle, files, ids):
+    """All outer files. They depend on the bundle and the sample only."""
+    s, inner, sample = t.samples, t.bundle.entries(bundle), pack_sample(files)
+    zips = {role: next(x for x in inner if x[1:] == f' Чтение {sha[:8]}.zip') for role, sha in READERS.items()}
+    text = TEXT.format(longest=max(map(len, files)), bundle=BUNDLE, main=t.bundle.MAIN_NAME, old_zip=zips['old'], new_zip=zips['new'],
+                       sample=SAMPLE, checks=CHECKS, own=OWN, **READERS, history=s.HISTORY, counter=s.COUNTER, task=s.TASK,
+                       answers=s.ANSWERS, note=NOTE, manifest=MANIFEST, ids='\n'.join(f'  №{n}  {x}' for n, x in enumerate(ids, 1)))
+    outer = {GUIDE: text.replace('\n', '\r\n').encode('utf-8-sig'), BUNDLE: bundle, SAMPLE: sample,
+             **{f'{CHECKS}/{name}': raw for name, raw in t.files.items()}}
+    info = dict(format=FORMAT, synthetic=True, market_data=False, bundle_format=t.selector.FORMAT, readers=list(READERS.values()),
+                sample=dict(manifest_sha256=digest(files[s.MANIFEST]), scenario=SCENARIO, counter_scenario=COUNTER_SCENARIO, shape=SHAPE),
+                files={name: digest(raw) for name, raw in outer.items()}, note=NOTE)
+    return {**outer, MANIFEST: (json.dumps(info, ensure_ascii=False, indent=1) + '\n').encode()}
+
+
+def judge_bundle(t, path, number, folders=()):
+    code, text = t.selector.check(t.bundle, [str(path), number, *folders], unpacked=bool(folders))
+    need(code == 0, text)
+
+
+def accept(t, raw, temp, folders=()):
+    """The whole judgement of a finished handoff. Returns the files of the sample."""
+    outer = unpack(raw, t.kit.pack, 'Архив комплекта повреждён или записан не штатным сборщиком')
+    need(outer.keys() == {GUIDE, BUNDLE, SAMPLE, MANIFEST, *(f'{CHECKS}/{x}' for x in t.files)}, 'Состав комплекта не соответствует штатному')
+    need(all(outer[f'{CHECKS}/{x}'] == own for x, own in t.files.items()), 'Программы проверки в архиве отличаются от запущенных')
+    bundle = outer[BUNDLE]
+    (temp / 'bundle.zip').write_bytes(bundle)
+    judge_bundle(t, temp / 'bundle.zip', digest(bundle), folders)
+    inner = t.bundle.entries(bundle)
+    readers = {sha: t.bundle.entries(inner[x]) for sha in READERS.values() for x in inner if x[1:] == f' Чтение {sha[:8]}.zip'}
+    need(readers.keys() == set(READERS.values()), 'В наборе другие комплекты чтения, образцу они не подходят')
+    files = unpack(outer[SAMPLE], pack_sample, 'Архив образца повреждён или записан не штатным сборщиком')
+    ids, counter = check_sample(t, files)
+    need(t.kit.pack(contents(t, bundle, files, ids)) == raw, 'Комплект отличается от того, что пишет этот сборщик')
+    read_sample(t, files, ids, counter, readers, temp)
+    return files
+
+
+def take(t, folder, copy):
+    """Files of a real sample folder through a bounded private copy; links are refused by the catalog."""
+    try:
+        seen = t.catalog.snapshot_scan(folder, copy)
+    except (OSError, ValueError):
+        raise Refused('Папка образца недоступна, содержит ссылку или изменилась во время чтения') from None
+    return {p.relative_to(copy).as_posix(): None if p.is_dir() else p.read_bytes() for p in copy.rglob('*')}, seen
+
+
+def same(t, folder, seen):
+    try:
+        return t.catalog.snapshot_scan(folder) == seen
+    except (OSError, ValueError):
+        return False
+
+
+def root(t, name):
+    try:
+        return t.catalog.checked_root(name)
+    except (OSError, ValueError):
+        raise Refused('Папка недоступна или путь к ней проходит через ссылку') from None
+
+
+def place(t, out, inputs, sample):
+    target = t.bundle.place(t.kit, t.page, t.catalog, t.checker, out, inputs)
+    need(sample != target.parent and sample not in target.parent.parents
+         and not any(os.path.lexists(p / t.samples.MANIFEST) for p in (target.parent, *target.parent.parents)),
+         'Комплект нельзя сохранять внутри учебного образца')
+    return target
+
+
+def build(t, bundle, number, folder, seal, out):
+    given = bundle, number
+    raw, seen = t.bundle.observe(t.catalog, *given)
+    sample = root(t, folder)
+    target = place(t, out, [seen], sample)
+    with tempfile.TemporaryDirectory(prefix='enot-handoff-', dir=target.parent) as tmp:
+        temp = Path(tmp).resolve()
+        judge_bundle(t, bundle, number)
+        files, stamp = take(t, sample, temp / 'taken')
+        need(digest(files.get(t.samples.MANIFEST) or b'') == seal, 'Заявленный SHA-256 не совпал с фактическим: SAMPLE.json')
+        archive = t.kit.pack(contents(t, raw, files, check_sample(t, files)[0]))
+        accept(t, archive, temp)
+    need(t.bundle.observe(t.catalog, *given) == (raw, seen) and same(t, sample, stamp), 'Вход изменился во время сборки')
+    need(place(t, out, [seen], sample) == target, 'Путь назначения изменился во время сборки')
+    return target, archive
+
+
+def check(t, archive, number, folders):
+    seen = t.bundle.observe(t.catalog, archive, number)
+    roots = [root(t, x) for x in (*folders[:1], *(x.partition('=')[2] for x in folders[1:3]), *folders[3:])]
+    need(not any(roots[3] in (x, *x.parents) or x in roots[3].parents for x in roots[:3]) if roots else True,
+         'Распакуйте образец отдельно от остальных папок')
+    try:
+        where = t.catalog.temp_workspace(seen[1][0])
+        need(not any(x in (where, *where.parents) for x in roots), 'Папка временных файлов лежит внутри проверяемой')
+    except (OSError, ValueError):
+        raise Refused('Папка временных файлов недоступна') from None
+    with tempfile.TemporaryDirectory(prefix='enot-handoff-', dir=where) as tmp:
+        temp = Path(tmp).resolve()
+        files = accept(t, seen[0], temp, folders[:3])
+        if folders:
+            found, stamp = take(t, roots[3], temp / 'taken')
+            for name in sorted(files.keys() | found.keys()):
+                need(name in files, f'Лишний файл или папка в образце: {name}')
+                need(name in found, f'В распакованном образце отсутствует: {name}')
+                need(found[name] == files[name], f'Распакованный образец изменён: {name}')
+            need(same(t, roots[3], stamp), 'Распакованный образец изменился во время проверки')
+    need(t.bundle.observe(t.catalog, archive, number) == seen, 'Вход изменился во время проверки')
+
+
+def main(args):
+    say = lambda stream, text: getattr(sys, stream) and getattr(sys, stream).write(text + '\n')
+    mode, rest = (args[0], args[1:]) if args else ('', [])
+    making = mode not in ('--check', '--check-unpacked')
+    no = 'Комплект не создан.' if making else 'Комплект не принят.'
+    try:
+        if making:
+            need(len(args) == 8 and (args[0], args[3], args[6]) == ('--bundle', '--sample', '--out'), USAGE)
+            rest = [args[i] for i in (1, 2, 4, 5, 7)]
+        need(len(rest) == (5 if making else 6 if mode == '--check-unpacked' else 2)
+             and all(x.strip() and not x.startswith('-') for x in rest), USAGE)
+        need(all(re.fullmatch('[0-9a-f]{64}', x) for x in (rest[1], *rest[3:4 * making])), 'SHA-256 нужен целиком: 64 знака 0-9 a-f')
+        t = Kit()
+        say = t.page.say
+        if making:
+            target, archive = build(t, *rest)
+        else:
+            check(t, *rest[:2], rest[2:])
+    except Refused as error:
+        say('stderr', f'{no} {error}')
+        return 2
+    except (Exception, KeyboardInterrupt) as error:
+        say('stderr', f'{no} Прервано ошибкой {type(error).__name__}')
+        return 2
+    if not making:
+        say('stdout', 'Комплект принят' + ('; распакованные папки сверены' if len(rest) > 2 else '')
+            + f': {FORMAT}\nSHA-256: {rest[1]}\nПять попыток и контрпример подтверждены программами чтения')
+        return 0
+    try:
+        t.page.publish(target, archive)
+    except (Exception, KeyboardInterrupt) as error:
+        say('stderr', f'Комплект не записан: {type(error).__name__}')
+        return 3
+    if not t.kit.confirmed(target, archive):
+        say('stderr', f'Комплект не подтверждён: по этому пути другие байты. Не используйте его: {target}')
+        return 3
+    say('stdout', f'Комплект создан: {target}\nSHA-256: {digest(archive)}\n{OWN}: {digest(t.files[OWN])}')
+    return 0
+
+
+if __name__ == '__main__':
+    raise SystemExit(main(sys.argv[1:]))
diff --git a/tools/scout-ui/test_handoff_kit.py b/tools/scout-ui/test_handoff_kit.py
new file mode 100644
index 0000000000000000000000000000000000000000..dbbe4d89d70a9a96f172e60956d6afa15356c609
--- /dev/null
+++ b/tools/scout-ui/test_handoff_kit.py
@@ -0,0 +1,405 @@
+"""Training handoff: the accepted bundle and the synthetic sample in one archive, substitutions, transfer and the operator's path.
+
+python3 -B test_handoff_kit.py OLD_KIT NEW_KIT [unittest names]
+BUNDLE=bundle.zip takes a bundle of version 2 already accepted; without it an equivalent one is built from this folder.
+Disposable folders, synthetic data, no network. The window itself is not covered here.
+"""
+import hashlib, io, json, os, shutil, subprocess, sys, tempfile, unittest, zipfile
+from pathlib import Path
+from unittest.mock import patch
+ARGV = sys.argv[:]
+import test_sample_kit as st            # takes the two kit paths out of argv
+import handoff_kit as h
+
+OLD, NEW, KIT, MONEY, IDLE, table, snapshot = st.OLD, st.NEW, st.KIT, st.MONEY, st.IDLE, st.table, st.snapshot
+HERE = Path(h.__file__).resolve().parent
+sha = lambda raw: hashlib.sha256(raw).hexdigest()
+HISTORY, COUNTER = 'Учебная история', 'Контрпример'
+
+
+def call(*args, tool=HERE / h.OWN, flags=('-I', '-B'), **env):
+    r = subprocess.run([sys.executable, *flags, str(tool), *map(str, args)], capture_output=True, text=True, env={**os.environ, **env})
+    return r.returncode, r.stdout, r.stderr
+
+
+def must(*args, tool):
+    code, out, err = call(*args, tool=tool)
+    if code:
+        raise RuntimeError(err)
+    return out
+
+
+def setUpModule():
+    global TMP, ROOT, BUNDLE, SAMPLE, SEAL, OUT, RAW, FILES, T, IDS, LAST
+    TMP = tempfile.TemporaryDirectory()
+    unittest.addModuleCleanup(TMP.cleanup)
+    ROOT = Path(TMP.name).resolve()
+    a, b, c = (ROOT / x for x in ('входы', 'набор', 'образцы'))
+    for x in (a, b, c):
+        x.mkdir()
+    BUNDLE, SAMPLE = b / 'набор.zip', c / 'образец'
+    if os.environ.get('BUNDLE'):
+        shutil.copyfile(os.environ['BUNDLE'], BUNDLE)
+    else:
+        for x in (('build.py', a / 'a.html'), ('package.py', a / 'main.zip', a / 'a.html', h.Kit().selector.BASE)):
+            subprocess.run([sys.executable, '-B', str(HERE / x[0]), *map(str, x[1:])], check=True, capture_output=True)
+        row = ['--main', a / 'main.zip', sha((a / 'main.zip').read_bytes())]
+        for x in (OLD, NEW):
+            must('--sha', x, '--source', KIT[x], '--out', a / f'{x}.zip', tool=HERE / 'reader_kit.py')
+            row += ['--reader', x, a / f'{x}.zip', sha((a / f'{x}.zip').read_bytes())]
+        must(*row, '--out', BUNDLE, tool=HERE / 'selector_bundle.py')
+    must('--kit', OLD, KIT[OLD], '--kit', NEW, KIT[NEW], '--out', SAMPLE, tool=HERE / 'sample_kit.py')
+    SEAL = sha((SAMPLE / 'SAMPLE.json').read_bytes())
+    OUT = ROOT / 'комплект.zip'
+    must(*given(), '--out', OUT, tool=HERE / h.OWN)
+    RAW, T, FILES = OUT.read_bytes(), h.Kit(), read(SAMPLE)
+    IDS, LAST = h.names(T, FILES)
+
+
+def given(bundle=None, sample=None):
+    bundle, sample = bundle or BUNDLE, sample or SAMPLE
+    return ['--bundle', bundle, sha(bundle.read_bytes()), '--sample', sample, sha((sample / 'SAMPLE.json').read_bytes())]
+
+
+def read(folder):
+    return {p.relative_to(folder).as_posix(): None if p.is_dir() else p.read_bytes() for p in folder.rglob('*')}
+
+
+def recount(files):
+    """An honest SAMPLE.json over whatever the files now are."""
+    info = json.loads(files['SAMPLE.json'])
+    info['files'] = {k: None if v is None else sha(v) for k, v in sorted(files.items()) if k != 'SAMPLE.json'}
+    return {**files, 'SAMPLE.json': (json.dumps(info, ensure_ascii=False, indent=1) + '\n').encode()}
+
+
+def forged(files, bundle=None):
+    """A handoff with every inner number right, written without the checks."""
+    return T.kit.pack(h.contents(T, bundle or BUNDLE.read_bytes(), files, IDS))
+
+
+class Case(unittest.TestCase):
+    def setUp(self):
+        self.dir = Path(tempfile.mkdtemp(dir=ROOT))
+
+    def refused(self, answer, reason, start='Комплект не принят.'):
+        code, out, err = answer
+        self.assertEqual((code, out), (2, ''), err)
+        self.assertTrue(err.startswith(start), err)
+        self.assertIn(reason, err)
+
+    def check(self, raw, number=None):
+        path = Path(tempfile.mkdtemp(dir=self.dir)) / 'k.zip'
+        path.write_bytes(raw)
+        return call('--check', path, number or sha(raw))
+
+
+class Build(Case):
+    def test_same_inputs_same_bytes_and_nothing_replaced(self):
+        was = snapshot(SAMPLE), snapshot(BUNDLE.parent), [snapshot(Path(KIT[x])) for x in (OLD, NEW)]
+        out = self.dir / 'другое имя.zip'
+        code, said, err = call(*given(), '--out', out)
+        self.assertEqual((code, err), (0, ''))
+        self.assertEqual(out.read_bytes(), RAW)
+        self.assertIn(sha(RAW), said)
+        self.assertEqual([x.name for x in self.dir.iterdir()], [out.name])
+        self.refused(call(*given(), '--out', out), 'уже есть', 'Комплект не создан.')
+        self.assertEqual(out.read_bytes(), RAW)
+        self.assertEqual((snapshot(SAMPLE), snapshot(BUNDLE.parent), [snapshot(Path(KIT[x])) for x in (OLD, NEW)]), was)
+
+    def test_contents(self):
+        with zipfile.ZipFile(io.BytesIO(RAW)) as z:
+            outer = {x: z.read(x) for x in z.namelist()}
+        self.assertEqual(outer[h.BUNDLE], BUNDLE.read_bytes())          # the accepted bundle, byte for byte
+        self.assertEqual(h.unpack(outer[h.SAMPLE], h.pack_sample, ''), FILES)
+        empty = f'{COUNTER}/disclosures/{LAST}'
+        self.assertIsNone(FILES[empty])
+        with zipfile.ZipFile(io.BytesIO(outer[h.SAMPLE])) as z:
+            self.assertIn(empty + '/', z.namelist())                    # would be lost by packing files only
+        info = json.loads(outer[h.MANIFEST])
+        self.assertEqual(info['files'], {k: sha(v) for k, v in outer.items() if k != h.MANIFEST})
+        self.assertEqual({k.split('/')[1]: v for k, v in outer.items() if '/' in k}, {k: (HERE / k).read_bytes() for k in (h.OWN, *h.TOOLS)})
+        self.assertEqual((info['synthetic'], info['market_data'], info['sample']['manifest_sha256']), (True, False, SEAL))
+        guide = outer[h.GUIDE].decode('utf-8-sig')
+        self.assertNotRegex(guide, r'(?<!\r)\n|[{}]')
+        for part in (*IDS, OLD, NEW, 'Enot-M1-v01', 'а не проверка умения', 'Это не рынок', '--check-unpacked'):
+            self.assertIn(part, guide)
+        self.assertNotRegex(guide, r'(?<!\S)(?<!py )[+-]\d+(?!\S)|QuoteMismatch|чистыми|' + LAST)     # the guide does not tell the outcome
+
+    def test_another_honest_sample(self):
+        """The scenario is the same, the instance is not: only the SHA-256 given separately tells them apart."""
+        other = self.dir / 'второй'
+        must('--kit', OLD, KIT[OLD], '--kit', NEW, KIT[NEW], '--out', other, tool=HERE / 'sample_kit.py')
+        out = self.dir / 'x' / 'k.zip'
+        out.parent.mkdir()
+        self.assertEqual(call(*given(sample=other), '--out', out)[0], 0)
+        self.assertNotEqual(out.read_bytes(), RAW)
+        self.refused(call('--check', out, sha(RAW)), 'Заявленный SHA-256')
+        args = given(sample=other)
+        args[-1] = SEAL
+        self.refused(call(*args, '--out', self.dir / 'y.zip'), 'SAMPLE.json', 'Комплект не создан.')
+
+    def test_destinations_and_arguments(self):
+        root = self.dir
+        for name in ('чужой/sessions', 'чужой/receipts', 'Enot-M1-v01', 'сэмпл/x', 'обычная'):
+            (root / name).mkdir(parents=True)
+        (root / 'сэмпл/SAMPLE.json').write_text('{}')
+        (root / 'обычная/файл.zip').write_text('моё')
+        (root / 'ссылка').symlink_to(root / 'обычная')
+        was, no = snapshot(root), 'Комплект не создан.'
+        for name, reason in {'чужой/k.zip': 'профиля', 'Enot-M1-v01/k.zip': 'профиля', 'сэмпл/x/k.zip': 'образца', 'обычная/файл.zip': 'уже есть',
+                             'ссылка/k.zip': 'через ссылку', 'обычная/k.txt': '.zip', 'нет/k.zip': 'недоступна'}.items():
+            with self.subTest(name):
+                self.refused(call(*given(), '--out', root / name), reason, no)
+        self.refused(call(*given(), '--out', BUNDLE.parent / 'k.zip'), 'отдельно от исходных', no)
+        self.refused(call(*given(), '--out', SAMPLE / 'k.zip'), 'образца', no)
+        self.refused(call(*given(), '--out', HERE / 'k.zip'), 'рабочей базы', no)
+        for args in ((), ('--check',), ('--check', OUT), ('--check', OUT, sha(RAW), 'x'), ('--check-unpacked', OUT, sha(RAW)), ('--build',),
+                     given(), (*given(), '--out', ' '), (*given(), '--out', '--force')):
+            self.assertIn('Формат команды', call(*args)[2])
+        self.assertIn('64 знака', call('--check', OUT, sha(RAW)[:12])[2])
+        self.assertEqual(call('--check', OUT, sha(RAW), flags=('-B',))[0], 2)
+        self.assertEqual(snapshot(root), was)
+
+    def test_name_taken_at_the_last_moment(self):
+        for step in ('place', 'link'):
+            with self.subTest(step):
+                target = Path(tempfile.mkdtemp(dir=self.dir)) / 'k.zip'
+                if step == 'place':
+                    real = h.accept
+                    change = patch.object(h, 'accept', lambda *a: (real(*a), target.write_text('чужое')))
+                else:
+                    real_link = os.link
+                    change = patch.object(os, 'link', lambda a, b: (target.write_text('чужое'), real_link(a, b)))
+                with change, open(os.devnull, 'w') as null, patch.object(sys, 'stdout', null), patch.object(sys, 'stderr', null):
+                    self.assertEqual(h.main([str(x) for x in (*given(), '--out', target)]), 2 if step == 'place' else 3)
+                self.assertEqual(([x.name for x in target.parent.iterdir()], target.read_text()), (['k.zip'], 'чужое'))
+
+
+class Substituted(Case):
+    """Every number inside is recounted honestly and the outer SHA-256 is the real one of the forged archive."""
+    def both(self, files, reason, seal=True):
+        files = recount(files) if seal else files
+        self.refused(self.check(forged(files)), reason)
+        folder = Path(tempfile.mkdtemp(dir=self.dir)) / 'образец'
+        h.write(folder, files)
+        self.refused(call(*given(sample=folder), '--out', self.dir / 'x.zip'), reason, 'Комплект не создан.')
+        self.assertFalse((self.dir / 'x.zip').exists())
+
+    def test_control(self):
+        self.assertEqual(recount(FILES), FILES)
+        self.assertEqual(forged(FILES), RAW)
+        self.assertEqual(self.check(RAW)[0], 0)
+
+    def test_attempt_made_by_the_real_program(self):
+        """Attempt 3 is a genuine record with genuine receipts, only of another world. Its reader accepts it."""
+        s, temp = h.Kit().samples, self.dir / 't'
+        temp.mkdir()
+        s.Refused = h.Refused
+        s.ATTEMPTS = (*s.ATTEMPTS[:2], ('new', 'demo', 'result', s.ATTEMPTS[1][3]), *s.ATTEMPTS[3:])
+        data = {role: T.catalog.load_kit(f'{x}={KIT[x]}')[1] for role, x in h.READERS.items()}
+        made, info = s.assemble((T.bundle, T.kit, T.page, T.catalog, T.checker), T.money, data, h.READERS, temp)
+        files = read(made)
+        self.assertEqual(recount(files), files)
+        self.assertNotEqual(info['scenario'], h.SCENARIO)
+        with patch.object(sys.modules[__name__], 'IDS', h.names(T, files)[0]):
+            self.both(files, 'не соответствуют принятому образцу')
+            told = json.loads(files['SAMPLE.json'])                     # and with the accepted fingerprint written in
+            told['scenario'] = h.SCENARIO
+            self.both({**files, 'SAMPLE.json': (json.dumps(told, ensure_ascii=False, indent=1) + '\n').encode()}, 'не соответствуют', False)
+
+    def test_changed_files(self):
+        one = lambda n, end: next(k for k in sorted(FILES) if f'sessions/{[*IDS, LAST][n - 1]}/' in k and k.endswith(end))
+        price, page, wrong = one(3, 'outcome.json'), one(1, 'before.html'), 'не соответствуют принятому'
+        empty = f'{COUNTER}/disclosures/{LAST}'
+        swap = {IDS[1]: IDS[2], IDS[2]: IDS[1]}
+        def swapped(k):
+            for x in swap:
+                if x in k:
+                    return k.replace(x, swap[x])
+            return k
+        for label, files, reason in (
+                ('price', {**FILES, price: FILES[price].replace(b'"price":53', b'"price":54')}, wrong),
+                ('page', {**FILES, page: FILES[page] + b' '}, wrong),
+                ('lost empty folder', {k: v for k, v in FILES.items() if k != empty}, wrong),
+                ('file in the empty folder', {**FILES, empty + '/complete': b'x'}, wrong),
+                ('lost receipt', {k: v for k, v in FILES.items() if k != f'{HISTORY}/receipts/{IDS[2]}/started'}, wrong),
+                ('extra file', {**FILES, 'ещё.txt': b'x'}, wrong), ('extra folder', {**FILES, 'ещё': None}, wrong),
+                ('two attempts exchanged', {swapped(k): v for k, v in FILES.items()}, wrong),
+                ('lost attempt', {k: v for k, v in FILES.items() if IDS[4] not in k}, 'пять попыток'),
+                ('answers', {**FILES, 'Ответы.txt': FILES['Ответы.txt'].replace(b'-9', b'+9')}, 'Задание или ответы'),
+                ('task', {**FILES, 'Задание.txt': FILES['Задание.txt'].replace(IDS[1].encode(), IDS[2].encode())}, 'Задание или ответы')):
+            with self.subTest(label):
+                self.assertNotEqual(files, FILES)
+                self.both(files, reason)
+        for label, change in (('market', lambda x: x.update(market_data=True)), ('kit', lambda x: x['attempts'][0].update(kit=NEW)),
+                              ('scenario', lambda x: x.update(scenario='0' * 64)), ('file', lambda x: x['files'].update({price: '0' * 64}))):
+            with self.subTest(label):
+                info = json.loads(FILES['SAMPLE.json'])
+                change(info)
+                self.both({**FILES, 'SAMPLE.json': (json.dumps(info, ensure_ascii=False, indent=1) + '\n').encode()}, 'SAMPLE.json', False)
+
+    def test_links_of_the_chain(self):
+        """What the fingerprint must leave out, one digit each: only the reader or the counterexample rules see it."""
+        def digit(raw):
+            at = next(i for i in range(len(raw)) if h.re.match(rb'\b[0-9a-f]{64}\b', raw[i:i + 65]))
+            return raw[:at] + (b'0' if raw[at:at + 1] != b'0' else b'1') + raw[at + 1:]
+        for name in (f'{HISTORY}/receipts/{IDS[1]}/outcome', f'{HISTORY}/sessions/{IDS[4]}/plan/screen/receipts.json',
+                     f'{HISTORY}/receipts/{IDS[3]}/quote-refused', f'{HISTORY}/disclosures/{IDS[2]}/complete',
+                     f'{COUNTER}/receipts/{LAST}/plan', f'{COUNTER}/receipts/{LAST}/started',
+                     f'{COUNTER}/sessions/{LAST}/outcome/journal/frozen', f'{COUNTER}/sessions/{LAST}/plan/screen/receipts.json'):
+            with self.subTest(name):
+                files = recount({**FILES, name: digit(FILES[name])})
+                h.check_sample(T, files)                                # nothing static notices it
+                self.refused(self.check(forged(files)), 'разошёлся' if HISTORY in name or name.endswith('receipts.json') else 'расходится')
+
+    def test_bundle(self):
+        b, raw = T.bundle, BUNDLE.read_bytes()
+        inner = b.entries(raw)
+        main = b.entries(inner[b.MAIN_NAME])
+        main['episode_view.py'] += b'\n'
+        out = io.BytesIO()
+        with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
+            for k, v in main.items():
+                z.writestr(k, v)
+        bad = T.kit.pack({**inner, b.MAIN_NAME: out.getvalue()})
+        self.refused(self.check(forged(FILES, bad)), 'не из принятой базы')
+        path = self.dir / 'b' / 'bad.zip'
+        path.parent.mkdir()
+        path.write_bytes(bad)
+        self.refused(call(*given(bundle=path), '--out', self.dir / 'x.zip'), 'не из принятой базы', 'Комплект не создан.')
+
+    def test_archive(self):
+        outer = h.unpack(RAW, T.kit.pack, '')
+        pack, tool = T.kit.pack, f'{h.CHECKS}/{h.OWN}'
+        with self.assertWarns(UserWarning):
+            twice = io.BytesIO(RAW)
+            with zipfile.ZipFile(twice, 'a') as z:
+                z.writestr(h.MANIFEST, outer[h.MANIFEST])
+        def sample(change):
+            raw = change(outer[h.SAMPLE])
+            info = json.loads(outer[h.MANIFEST])
+            info['files'][h.SAMPLE] = sha(raw)
+            return pack({**outer, h.SAMPLE: raw, h.MANIFEST: (json.dumps(info, ensure_ascii=False, indent=1) + '\n').encode()})
+        for label, raw, reason in (
+                ('added', pack({**outer, 'ещё.txt': b'x'}), 'Состав'), ('lost', pack({k: v for k, v in outer.items() if k != h.GUIDE}), 'Состав'),
+                ('repeated', twice.getvalue(), 'повреждён'), ('hidden', b'SECRET' + RAW, 'повреждён'), ('cut', RAW[:-30], 'повреждён'),
+                ('checker', pack({**outer, tool: outer[tool] + b'\n'}), 'Программы проверки'),
+                ('order', pack(dict(reversed(outer.items()))), 'отличается'),
+                ('guide', pack({**outer, h.GUIDE: outer[h.GUIDE].replace(b'10', b'11')}), 'отличается'),
+                ('manifest', pack({**outer, h.MANIFEST: outer[h.MANIFEST] + b' '}), 'отличается'),
+                ('hidden in the sample', sample(lambda x: b'SECRET' + x), 'Архив образца'),
+                ('folder with bytes', sample(lambda x: x.replace(b'"synthetic": true', b'"synthetic": TRUE')), 'Архив образца')):
+            with self.subTest(label):
+                self.refused(self.check(raw), reason)
+        self.refused(self.check(RAW, sha(b'')), 'Заявленный SHA-256')
+
+    def test_changed_neighbour_is_not_run(self):
+        for name in h.TOOLS:
+            home = Path(tempfile.mkdtemp(dir=self.dir))
+            for x in (h.OWN, *h.TOOLS):
+                shutil.copy(HERE / x, home)
+            (home / name).write_bytes(b'open("executed", "w")\n' + (home / name).read_bytes())
+            self.refused(subprocess_in(home, '--check', OUT, sha(RAW)), name)
+            self.assertFalse((home / 'executed').exists())
+
+
+def subprocess_in(home, *args):
+    r = subprocess.run([sys.executable, '-I', '-B', str(home / h.OWN), *map(str, args)], capture_output=True, text=True, cwd=home)
+    return r.returncode, r.stdout, r.stderr
+
+
+class Operator(Case):
+    """From the one archive in a new folder with spaces, by the guide, with the checker that travelled inside."""
+    def setUp(self):
+        super().setUp()
+        self.home = self.dir / 'Новая папка Енот'
+        self.home.mkdir()
+        self.zip = self.home / 'мой комплект.zip'
+        self.zip.write_bytes(RAW)
+        def out(archive, name):
+            with zipfile.ZipFile(archive) as z:
+                z.extractall(self.home / name)
+            return self.home / name
+        k = out(self.zip, 'комплект')
+        b = out(k / h.BUNDLE, 'набор 2')
+        self.main = out(b / T.bundle.MAIN_NAME, 'раз ведчик')
+        self.kits = {OLD: out(b / '2 Чтение 1c77623a.zip', 'чтение старое'), NEW: out(b / '3 Чтение 8e65772b.zip', 'чтение новое')}
+        self.sample = out(k / h.SAMPLE, 'об разец')
+        self.tool = k / h.CHECKS / h.OWN
+        self.pages, self.temp = self.home / 'мои файлы', self.home / 'temp'
+        self.pages.mkdir(), self.temp.mkdir()
+
+    def verify(self, sample=None, **env):
+        return call('--check-unpacked', self.zip, sha(RAW), self.main, *(f'{x}={self.kits[x]}' for x in (OLD, NEW)), sample or self.sample, tool=self.tool, **env)
+
+    def test_path(self):
+        self.assertEqual(call('--check', self.zip, sha(RAW), tool=self.tool)[0], 0)
+        self.assertEqual(self.verify(TMPDIR=str(self.temp))[0], 0)
+        self.assertEqual(list(self.temp.iterdir()), [])
+        was = snapshot(self.home)
+        specs = [f'{x}={self.kits[x]}' for x in (OLD, NEW)]
+        run = lambda name, *a, tool: call('--out', self.pages / name, *a, *specs, tool=self.main / tool, TMPDIR=str(self.temp))
+        report = lambda name, home: run(name, '--closed', home, tool='history_cost_report.py')
+        view = lambda name, n, phase: run(name, '--id', IDS[n - 1], '--phase', phase, '--closed', self.sample / HISTORY, tool='episode_view.py')
+        code, said, err = view('план 3.html', 3, 'plan')
+        self.assertEqual(code, 0, err)
+        page = (self.pages / 'план 3.html').read_text('utf-8')
+        self.assertIn('в этот файл не входит', page)
+        saved = (self.sample / HISTORY / 'sessions' / IDS[2] / 'plan/screen/before.html').read_text('utf-8')
+        self.assertEqual(h.re.sub(r'<!--enot-view-->.*?<!--/enot-view-->\n', '', page, flags=h.re.S), saved)
+        self.assertNotRegex(saved + said, r'чистыми|Итог неизвестен|\b(?:53|82)\b')     # the two exit prices of attempt 3
+        self.assertEqual([x.name for x in self.pages.iterdir()], ['план 3.html'])       # the plan brings nothing else with it
+        self.assertEqual(view('исход 3.html', 3, 'outcome')[0], 0)
+        self.assertIn('-9 чистыми', (self.pages / 'исход 3.html').read_text('utf-8'))
+        self.assertEqual(view('план 1.html', 1, 'plan')[0], 0)
+        for args, reason in ((('x.html', 1, 'outcome'), 'исход ещё не раскрыт'), (('x.html', 4, 'plan'), 'отказ'), (('план 1.html', 1, 'plan'), 'уже есть')):
+            code, said, err = view(*args)
+            self.assertEqual((code, said), (2, ''))
+            self.assertIn(reason, err)
+        self.assertEqual(report('все.html', self.sample / HISTORY)[0], 0)
+        rows, counts = table((self.pages / 'все.html').read_text('utf-8'))
+        self.assertEqual((list(rows), counts), (IDS, [1, 3, 1, 0, 0]))
+        for n, name in enumerate(IDS, 1):
+            self.assertEqual(rows[name][1], [*MONEY[n], IDLE] if n in MONEY else None)
+        self.assertEqual(report('контрпример.html', self.sample / COUNTER)[0], 0)
+        self.assertEqual(table((self.pages / 'контрпример.html').read_text('utf-8')), ({LAST: ('Неизвестно', None)}, [0, 0, 0, 0, 1]))
+        shutil.rmtree(self.pages)
+        self.pages.mkdir()
+        self.assertEqual({k: v for k, v in snapshot(self.home).items() if k not in ('.', 'мои файлы', 'temp')},
+                         {k: v for k, v in was.items() if k not in ('.', 'мои файлы', 'temp')})
+        self.assertEqual(self.verify()[0], 0)                           # still exactly what was delivered
+
+    def test_unpacked_changes(self):
+        page = self.sample / HISTORY / 'sessions' / IDS[0] / 'plan/screen/before.html'
+        empty = self.sample / COUNTER / 'disclosures' / LAST
+        view, extra, reader = self.main / 'episode_view.py', self.sample / 'ещё.txt', self.kits[NEW] / 'READER-KIT.json'
+        raw = {x: x.read_bytes() for x in (page, view, reader)}
+        put = lambda x: (lambda: x.write_bytes(raw[x]))
+        away = self.home / 'away'
+        def link():
+            page.rename(away)
+            page.symlink_to(away)
+        def unlink():
+            page.unlink()
+            away.rename(page)
+        for label, change, back, reason in (
+                ('sample page', lambda: page.write_bytes(raw[page] + b' '), put(page), 'образец изменён'),
+                ('viewer', lambda: view.write_bytes(raw[view] + b'\n'), put(view), 'episode_view.py'),
+                ('reader', lambda: reader.write_bytes(raw[reader] + b'\n'), put(reader), 'READER-KIT.json'),
+                ('lost empty folder', empty.rmdir, empty.mkdir, 'отсутствует'),
+                ('extra', lambda: extra.write_text('x'), extra.unlink, 'Лишний'),
+                ('symlink', link, unlink, 'ссылку'), ('hard link', lambda: os.link(page, away), away.unlink, 'ссылку')):
+            with self.subTest(label):
+                change()
+                self.refused(self.verify(), reason)
+                back()
+        self.assertEqual(self.verify()[0], 0)
+        self.refused(self.verify(self.sample / HISTORY), 'образце')
+        self.refused(self.verify(self.main), 'отдельно')
+        self.refused(self.verify(TMPDIR=str(self.sample)), 'временных')
+        self.refused(self.verify(self.home / 'нет'), 'недоступна')
+
+
+if __name__ == '__main__':
+    sys.argv[:] = ARGV[:1] + ARGV[3:]
+    unittest.main(verbosity=2)
~~~~~

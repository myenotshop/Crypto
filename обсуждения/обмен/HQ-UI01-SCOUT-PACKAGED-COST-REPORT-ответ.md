# HQ-UI01-SCOUT-PACKAGED-COST-REPORT · ответ Светочки

Состояние: **answered**. 28.12.2026.

- Запрос: [ASK №949](https://github.com/myenotshop/Crypto/pull/949), автор myenotshop, head `d76d8bc481cc2c0eb9be868c61bb889a7d549e17`.
- Рабочая база: `98889d8876211c8ce6911f8837da2ef0cbfffe82`, дерево `6646bc4a40b45bde7e99f8c99ada63cb59d7df6c` (сверено).
- Дерево после diff: `09b0db37b9f914c553dbcb3fb2ae47eee16032c9` (совпало при применении к чистой базе).

Для Стаса — из распакованного архива теперь одной командой сохраняется страница со всеми видимыми учебными попытками и доказанными расходами. Проверили на примере — собрали настоящий ZIP, распаковали, получили отчёт и девять ожидаемых отказов, лишних файлов не осталось. Это учебные данные в Linux. Windows и рынок не проверялись.

## Команда

В папке распакованного комплекта:

~~~text
py -3 -I -B history_cost_report.py --out "ПАПКА\расходы.html" --closed "УЧЕБНАЯ_ПАПКА" SHA=КОМПЛЕКТ [SHA=КОМПЛЕКТ ...]
~~~

Код 0: файл создан, на экране путь и SHA-256. Код 2: отказ, файла нет. Код 3: запись не удалась, нового отчёта нет.

## Решение

Свой вариант до правок: не писать вторую публикацию и не добавлять ключ «с деньгами» в старую команду. `history_cost_report.py` получает `--out` и передаёт свою сборку страницы в уже проверенный `save` из закреплённого `history_page.py`. Проверка папки, временный файл, жёсткая ссылка и поздний сбой остаются в одном месте.

Отклонено: провести деньги через `catalog_launch.py`. Он печатает ответ без проводок, пришлось бы менять запускатель или читать профиль второй раз.

1. **До профиля** закреплённый `manifest_check.py` сверяет весь комплект. Записи манифеста о семи программах сравниваются с SHA, закреплёнными в коде. После чтения всё повторяется.
2. **Неизвестный SHA** отклоняется до обхода профиля и указанной папки.
3. **В ZIP добавлены** `history_cost_report.py` и `history_money.py`. В манифесте 49 записей вместо 47.
4. **Старая команда** `history_page.py --out` работает как раньше и денег не показывает. В её файле изменилась одна строка: SHA `manifest_check.py`.

**Исправлен дефект базы.** Без ключа `-I` прежний `history_cost_report.py` сначала загружал модули и только потом отказывал. Посторонний `json.py` рядом успевал выполниться, это воспроизведено. Теперь отказ идёт до загрузки, как в `history_page.py`.

Не менялись: 35 модулей reader, каталог, запускатель, `history_money.py`, `history_report.py`, формат эпизода, риск, торговля, окно. Кнопки нет.

## Smoke настоящего ZIP

`build.py`, затем `package.py` со всеми семью штатными шагами. Новым reader служил сам распакованный ZIP, старым `1c77623a…`.

| Сценарий | Код | Результат |
|---|---|---|
| mixed, 6 попыток, два reader | 0 | планы 1, результаты 3, отказы 1, неоднозначные 0, не подтверждены 1 |
| обычный результат | 0 | local 60 → 68, комиссии 1+1, итог 6; A 70 → 65, итог −7; B без покупки |
| пропуск цены выхода | 0 | local «неизвестно» во всех строках, A −7 |
| повреждённая квитанция | 0 | «не подтверждены», денег нет |
| ambiguity, третий SHA `4aee7535…` | 0 | 0 / 1 / 0 / 4 / 1, у спорных денег нет |
| старая команда того же ZIP | 0 | денег нет |
| неизвестный SHA | 2 | файла нет |
| имя уже занято | 2 | прежний файл цел |
| внутри профиля, внутри ZIP-папки, bind-алиас профиля | 2 | файла нет |
| нет папки назначения | 2 | файла нет |
| папка без права создания (`/proc`) | 3 | файла нет |
| изменена программа | 2 | файла нет |
| программа и манифест изменены согласованно | 2 | файла нет |

Профиль, ZIP-папка и оба reader до и после совпали по байтам, правам и времени изменения.

## Тесты

Python 3.13.18, Linux, reader `1c77623a80fd95cccd00ab8ef4e0e7ec901e5157` и `8e65772b36f8008a801cc556d2917a1040e536ba`.

- **Новый набор `test_history_cost_save.py`: 13 тестов, OK.** Работает с распакованным ZIP. На 14 попытках счётчики 2/9/2/0/1, с третьим SHA 1/3/0/9/1. Каждый ID прочитан каждым reader один раз.
- **Ложная денежная проекция** (другие цены с тем же итогом, согласованная прибыль, скрытый исход, скрытые деньги): код 2, файла нет. Регрессии №944 сохранены.
- **Во время работы** менялись источник, программа, файл комплекта, манифест, занималось имя: код 2. Reader не ответил: код 2.
- **Запись:** прерывание после готовой ссылки даёт код 0 и целый файл. Нет жёстких ссылок, сбой sync, чужой файл в последний момент: код 3.
- **Прежние наборы, OK:** catalog 5, report 14, compare 21, page 9, save 11, money 17, cost_report 15, package 7, catalog_launch 11, accounting 12, snapshot_catalog 11.
- **Чувствительность:** 5 намеренных ошибок (нет первой сверки, нет повторной, нет сравнения с SHA, нет проверки `-I`, нет сверки с проводками), все пойманы.

Изменены два старых теста. В `test_package.py` число записей 47 стало 49 и добавлены два имени. Из `test_history_cost_report.py` убран случай, где `--out` считался неверным аргументом; теперь это рабочий режим, он проверяется в новом наборе.

## SHA-256

| Файл | SHA-256 |
|---|---|
| ZIP из smoke | `d62552358f5181e63d81ec692f59f849f6ad5428038b30844cb72646a99f51d8` |
| `manifest.json` в нём | `7d2d192f34aabf6faf87a3b503d4975e83b683af8900c0522e44e060e6d2574b` |
| `history_cost_report.py`, корень доверия | `1b2e76422b3302d5bbb881bfdca6a7434e8596de396836c73dd683b8bbb4e7a1` |
| `history_page.py` | `bb58423f29c2be7fd90f53821b3dc4abf53fcc81f64747863125ccdc50cac085` |
| `manifest_check.py` | `fab7a79ec26d188cda0b56170e8b7d0a86ee90e9613c83b3b6cf1992c2b2ae6f` |
| `history_money.py`, без изменений | `531a4b5928f0a0cbe3df36b2ab062f8feb5b41a5166284ece4611b5e57ee31d4` |
| `history_report.py`, без изменений | `b74cc0240ea75aa2cd45977b13b138610a0d265b58ad896824bcb276a128815c` |
| `history_catalog.py`, без изменений | `0a6207d19f1cf72ab62b40d08952ec59dda0037bf38dbd1eeebe6faa1336c30e` |
| `catalog_launch.py`, без изменений | `8f08b4ac2e77afa27218f6ab20a7b3a5bd3e6f908dc59b627988666396b4c3c8` |

ZIP не приложен. При новой сборке его SHA будет другим, потому что внутри записано время. SHA программ не меняются.

## Ограничения

- Windows, NTFS, `py`, Tk, настоящий профиль и рынок не проверялись. Smoke ZIP не означает готовый продукт.
- Подмену самого `history_cost_report.py` вместе с манифестом команда не обнаружит. Его SHA сверяют с числом не из архива.
- `--closed` остаётся обещанием пользователя. Копия не мгновенная, изменение с возвратом между двумя сканами не видно. Согласованную подделку всего профиля отчёт не отличит, сохранённая страница ничего не доказывает.
- Все пять ненулевых категорий сразу в одном настоящем прогоне не получены, как и в №944.
- Лабораторный режим без `--out` манифест не сверяет, только закреплённые SHA. Это написано в файле программы.
- В описании `history_money.py` осталась устаревшая фраза «not in the ZIP». Байты намеренно не тронуты, оговорка внесена в `HISTORY-CATALOG.md`.
- Только комиссии примера. Funding, спред и проскальзывание не моделировались.
- Расход квоты из этого запуска не виден. Доплат, новых ASK и повторных запусков не было.

## Воспроизведение

Ниже полный diff от точной базы. SHA-256 `r.patch`: `3219b62f0dd4e31f6f93a73c62251b6f991730db544ff5d054467fb83fed9732`.

~~~sh
git fetch origin enot-ui01-cost-history-ack944
git worktree add --detach ../packed 98889d8876211c8ce6911f8837da2ef0cbfffe82
sed -n '/^~~~~~diff$/,/^~~~~~$/p' "обсуждения/обмен/HQ-UI01-SCOUT-PACKAGED-COST-REPORT-ответ.md" | sed '1d;$d' > r.patch
sha256sum r.patch && git -C ../packed apply "$PWD/r.patch"
# OLD_KIT и NEW_KIT: git archive SHA tools/enot-eval tools/brain02, распакованный в отдельную папку
cd ../packed/tools/scout-ui && python3 -B test_history_cost_save.py OLD_KIT NEW_KIT
python3 -B build.py "ПРИМЕР.html" && python3 -B package.py "КОМПЛЕКТ.zip" "ПРИМЕР.html" ack949
~~~

~~~~~diff
diff --git a/tools/scout-ui/HISTORY-CATALOG.md b/tools/scout-ui/HISTORY-CATALOG.md
index b12ca4b..3efab73 100644
--- a/tools/scout-ui/HISTORY-CATALOG.md
+++ b/tools/scout-ui/HISTORY-CATALOG.md
@@ -86,7 +86,7 @@ SHA-256 четырёх программ закреплены в `history_page.py
 
 Отказ здесь означает проверенное основание отказа, **не доказательство отсутствия виртуального входа либо остатка**. Например, `TapeConflict` может возникнуть при раскрытии после плана; итог скрыт, остаток возможен. Это видно и при неоднозначном комплекте. Структурные пары «целая запись / специальный отказ» требуют объектов в обеих папках sessions и receipts; противоречащий им JSON не отображается как сводка. Отчёт явно обозначен как учебный: происхождение от рыночного наблюдения не подтверждено.
 
-## Исход и расходы подтверждённого результата (лаборатория, не в ZIP)
+## Исход и расходы подтверждённого результата (JSON для лаборатории)
 
 `history_money.py` отдаёт JSON по контракту `enot-scout-cost-detail/1`. Каталог, reader и отчёт не меняются: закреплённые байты каталога выполняются как есть, но его единственное проверенное чтение дополнительно передаёт проводки счетов.
 
@@ -99,15 +99,26 @@ python3 -B tools/scout-ui/test_history_money.py OLD_KIT NEW_KIT
 
 Уточнение проверки: совпадение только net/fees не доказывает те же цены и инструмент. Сверяются также исполненные проводки входа и выхода каждого варианта резерва (ключ, остатки, цены, комиссии); некорректный остаток или противоречивый пропуск отвергается. Повторная проверка комплекта при чтении каталога обязательна и для пустого профиля.
 
-## Один отчёт: все попытки и доказанные деньги (лаборатория, не в ZIP)
+## Один отчёт: все попытки и доказанные деньги
 
 `history_cost_report.py` за один проход каталога собирает страницу с пятью счётчиками, состоянием папок, каждой видимой попыткой и деньгами по контракту `enot-scout-cost-detail/1`.
 
+Из распакованного ZIP, новым файлом:
+
+```sh
+python3 -I -B PACKAGE/history_cost_report.py --out НОВЫЙ.html --closed PROFILE SHA=KIT [SHA=KIT ...]
+python3 -B tools/scout-ui/test_history_cost_save.py OLD_KIT NEW_KIT
+```
+
+Коды, проверка папки назначения и публикация те же, что у `history_page.py --out`: используется его закреплённый код. До обращения к профилю и ещё раз после чтения сверяется весь манифест, а его записи о программах сравниваются с закреплёнными SHA. Корень доверия этой команды — сам `history_cost_report.py`, его SHA-256 печатает `package.py`. `history_money.py` в ZIP нужен только ей; строка «not in the ZIP» в его описании устарела, байты намеренно не менялись.
+
+В лаборатории, страница в stdout, без сверки манифеста:
+
 ```sh
 python3 -I -B tools/scout-ui/history_cost_report.py --closed PROFILE SHA=KIT [SHA=KIT ...] > REPORT.html
 python3 -B tools/scout-ui/test_history_cost_report.py OLD_KIT NEW_KIT
 ```
 
-`REPORT.html` указывать вне профиля и комплектов: файл создаёт оболочка до запуска программы. Доверять странице только при коде 0. Код 2 — отказ без счётчиков и чисел, код 3 — страница не записана целиком. Несошедшиеся проводки одной записи дают «Деньги неизвестны» в её строке. Противоречие между каталогом и детализацией или молчание reader отменяет весь отчёт. После правки `history_money.py`, `history_report.py` или `history_page.py` обновить их SHA-256 в `history_cost_report.py`.
+`REPORT.html` указывать вне профиля и комплектов: файл создаёт оболочка до запуска программы. Доверять странице только при коде 0. Код 2 — отказ без счётчиков и чисел, код 3 — страница не записана целиком. Несошедшиеся проводки одной записи дают «Деньги неизвестны» в её строке. Противоречие между каталогом и детализацией или молчание reader отменяет весь отчёт. После правки `history_money.py`, `history_report.py` или `history_page.py` обновить их SHA-256 в `history_cost_report.py`. Правка `manifest_check.py` меняет закрепление в `history_page.py`, а значит и здесь.
 
 Перед отображением детализация повторно выводится из тех же байтов ответа каталога в памяти. Совпадение ID, SHA, категории и внутренней арифметики само по себе недостаточно: согласованная подмена цен, итога или состояния (включая сокрытие известного результата) отменяет всю страницу. Дополнительного чтения профиля или запуска reader нет.
diff --git a/tools/scout-ui/history_cost_report.py b/tools/scout-ui/history_cost_report.py
index 1dedde9..13b843e 100644
--- a/tools/scout-ui/history_cost_report.py
+++ b/tools/scout-ui/history_cost_report.py
@@ -1,19 +1,31 @@
-"""One readable page: every visible attempt, and money only where it is proven. Laboratory tool, not in the ZIP.
+"""One readable page: every visible attempt, and money only where it is proven.
 
-python3 -I -B history_cost_report.py --closed PROFILE SHA=KIT [SHA=KIT ...] > REPORT.html
+py -3 -I -B history_cost_report.py --out NEW.html --closed PROFILE SHA=KIT [SHA=KIT ...]
 
+Run from the unpacked ZIP: its manifest must name exactly the pinned programs. history_page.py checks
+the destination and publishes; NEW.html appears complete or not at all.
 One catalog run feeds both the counts and the cost detail: one snapshot, one read per ID and kit.
-Keep REPORT.html outside PROFILE, the shell creates it before this program starts.
-Exit code 0: report. 2: a refusal page with no counts and no numbers. 3: the page was not written completely.
+Exit code 0: report written. 2: refused, no file. 3: writing failed, no file.
+Laboratory form, page on stdout and no manifest check: the same without --out NEW.html.
+There 2 is a refusal page and 3 an incomplete one; keep a redirected file outside PROFILE.
+Integrity only: this file is the trust root, a replaced copy of it is not detected.
 """
-import contextlib, io, json, sys, types
+import sys
+
+if __name__ == '__main__' and not sys.flags.isolated:
+    # Without -I a stray json.py beside this file would run before any check.
+    sys.stderr and sys.stderr.write('Отчёт не создан. Нужен запуск с ключами -I -B\n')
+    raise SystemExit(2)
+
+import contextlib, io, json, types
 from hashlib import sha256
 from pathlib import Path
 
 PINNED = {
     'history_money.py': '531a4b5928f0a0cbe3df36b2ab062f8feb5b41a5166284ece4611b5e57ee31d4',   # pins the catalog
     'history_report.py': 'b74cc0240ea75aa2cd45977b13b138610a0d265b58ad896824bcb276a128815c',
-    'history_page.py': 'aa2b735864ce94c1f97d4bd08554cbf507960c8bc02854a68bf1e570324d0065'}
+    'history_page.py': 'bb58423f29c2be7fd90f53821b3dc4abf53fcc81f64747863125ccdc50cac085'}
+SAVE_USAGE = 'Формат команды: history_cost_report.py --out НОВЫЙ.html --closed PROFILE SHA=KIT [SHA=KIT ...]'
 USAGE = 'Формат команды: history_cost_report.py --closed PROFILE SHA=KIT [SHA=KIT ...]'
 CONTRACT = 'enot-scout-cost-detail/1'
 UNITS = dict(money='synthetic_integer_unit', quantity='one_synthetic_unit', real_currency=None)
@@ -229,21 +241,51 @@ def build(args):
         raise Refused('Ответ каталога не соответствует схеме') from None
 
 
+def package(writer):
+    """The unpacked ZIP is whole and its manifest names exactly the programs pinned here."""
+    home = Path(__file__).resolve().parent
+    files = writer.program(home)        # pinned bytes only, nothing is run yet
+    pins = {**writer.PINNED, **PINNED,
+            'history_cost_report.py': sha256(Path(__file__).resolve().read_bytes()).hexdigest()}
+    try:
+        entries = writer.module('manifest_check', files['manifest_check.py']).verify_manifest(home)
+    except (OSError, ValueError, RecursionError) as error:
+        raise Refused(f'Комплект не прошёл сверку: {error}') from None
+    for name, digest in pins.items():
+        need(entries.get(name) == digest, f'Манифест не совпадает с закреплённым SHA-256: {name}')
+
+
 def main(args):
-    # history_page.py already knows how to write one page completely or report code 3.
+    # history_page.py already knows how to publish one new file, or to write one page completely.
     writer = pinned('history_page.py')
-    writer.build, writer.Refused = build, Refused
-    return writer.main(args if args[:1] == ['--closed'] else [])
+    writer.Refused, writer.SAVE_USAGE = Refused, SAVE_USAGE
+    if args[:1] != ['--out']:
+        writer.build = build
+        return writer.main(args if args[:1] == ['--closed'] else [])
+
+    def whole(given, own):
+        made = build(given[2:])         # without --package HOME: the pins are already here
+        package(writer)                 # a file lost or changed during the run voids it
+        return made
+
+    writer.build = whole
+    try:
+        writer.gate(args, '--out', SAVE_USAGE)
+        package(writer)                 # before any look at the profile, the kits or the destination
+    except Refused as error:
+        writer.say('stderr', f'Отчёт не создан. {error}')
+        return 2
+    except (Exception, KeyboardInterrupt) as error:
+        writer.say('stderr', f'Отчёт не создан. Проверка прервана ошибкой {type(error).__name__}')
+        return 2
+    return writer.main(args)
 
 
 if __name__ == '__main__':
-    if sys.stdout is None:
+    if sys.stdout is None and sys.argv[1:2] != ['--out']:
         raise SystemExit(3)
-    if not sys.flags.isolated:
-        sys.stderr and sys.stderr.write('Run with: python3 -I -B\n')
-        raise SystemExit(2)
     try:
         raise SystemExit(main(sys.argv[1:]))
     except (Refused, OSError) as error:
-        sys.stderr and sys.stderr.write(f'Report was not made: {ascii(str(error))}\n')
+        sys.stderr and sys.stderr.write(f'Отчёт не создан. {error}\n')
         raise SystemExit(2)
diff --git a/tools/scout-ui/history_page.py b/tools/scout-ui/history_page.py
index 68e4918..c26e2ba 100644
--- a/tools/scout-ui/history_page.py
+++ b/tools/scout-ui/history_page.py
@@ -38,7 +38,7 @@ from pathlib import Path
 # Everything executed here, besides the 35 kit modules that the catalog pins itself.
 PINNED = {
     'catalog_launch.py': '8f08b4ac2e77afa27218f6ab20a7b3a5bd3e6f908dc59b627988666396b4c3c8',
-    'manifest_check.py': '5fe96ce17c78669197ad151a06d92b91294f10ba62db4c09aed4d2b99e1bd6de',
+    'manifest_check.py': 'fab7a79ec26d188cda0b56170e8b7d0a86ee90e9613c83b3b6cf1992c2b2ae6f',
     'history_catalog.py': '0a6207d19f1cf72ab62b40d08952ec59dda0037bf38dbd1eeebe6faa1336c30e'}
 REPORT = 'b74cc0240ea75aa2cd45977b13b138610a0d265b58ad896824bcb276a128815c'
 USAGE = 'Формат команды: history_page.py --package PACKAGE --closed PROFILE SHA=KIT [SHA=KIT ...]'
diff --git a/tools/scout-ui/manifest_check.py b/tools/scout-ui/manifest_check.py
index 4ab48b0..df8f631 100644
--- a/tools/scout-ui/manifest_check.py
+++ b/tools/scout-ui/manifest_check.py
@@ -13,7 +13,8 @@ test_intent test_listing_radar test_m1_turnover test_trial test_verified_radar t
 }
 ROOT_FILES = {'Разведчик.pyw', 'Как открыть.txt', 'Запуск.cmd', 'start.py', 'manifest_check.py',
               'history_catalog.py', 'catalog_launch.py', 'Каталог истории.txt',
-              'history_page.py', 'history_report.py', 'Отчёт истории.txt'}
+              'history_page.py', 'history_report.py', 'Отчёт истории.txt',
+              'history_cost_report.py', 'history_money.py'}
 
 
 def module_paths():
diff --git a/tools/scout-ui/package.py b/tools/scout-ui/package.py
index ca97349..c2b5c93 100644
--- a/tools/scout-ui/package.py
+++ b/tools/scout-ui/package.py
@@ -31,6 +31,9 @@ def pack(path, html, rev):
     # Optional HTML report, also manual. history_page.py is its trust root.
     files['history_page.py'] = (here / 'history_page.py').read_bytes()
     files['history_report.py'] = (here / 'history_report.py').read_bytes()
+    # The same with proven costs, also manual. history_cost_report.py is its own trust root.
+    files['history_cost_report.py'] = (here / 'history_cost_report.py').read_bytes()
+    files['history_money.py'] = (here / 'history_money.py').read_bytes()
     files['Отчёт истории.txt'] = (here / 'Отчёт истории.txt').read_text(encoding='utf8').replace(
         '\r\n', '\n').replace('\n', '\r\n').encode('utf-8-sig')
     files[html.name] = html.read_bytes()
@@ -60,7 +63,8 @@ def pack(path, html, rev):
         size = candidate.stat().st_size
         os.replace(candidate, path)
     print('OK', len(files), size)
-    print('history_page.py', sha256(files['history_page.py']).hexdigest())
+    for name in ('history_page.py', 'history_cost_report.py'):
+        print(name, sha256(files[name]).hexdigest())
 
 
 if __name__ == '__main__':
diff --git a/tools/scout-ui/test_history_cost_report.py b/tools/scout-ui/test_history_cost_report.py
index 58e2dcb..63303e1 100644
--- a/tools/scout-ui/test_history_cost_report.py
+++ b/tools/scout-ui/test_history_cost_report.py
@@ -319,7 +319,7 @@ class Whole(unittest.TestCase):
         code, html = self.cli('--closed', empty, NEW)
         self.assertEqual((code, Page(html).counts), (0, [0] * 5))
         self.assertIn('Это не доказывает, что попыток не было', html)
-        for args in ((self.home, NEW), ('--closed', self.home), ('--closed', '', NEW), ('--out', 'x.html', '--closed', self.home, NEW),
+        for args in ((self.home, NEW), ('--closed', self.home), ('--closed', '', NEW),
                      ('--closed', self.root / 'none', NEW), ('--closed', self.home, NEW, f'{t.SAME}={t.KITS[t.OLD]}')):
             with self.subTest(args=args[0]):
                 code, html = self.cli(*args)
diff --git a/tools/scout-ui/test_history_cost_save.py b/tools/scout-ui/test_history_cost_save.py
new file mode 100644
index 0000000..d8a54dc
--- /dev/null
+++ b/tools/scout-ui/test_history_cost_save.py
@@ -0,0 +1,305 @@
+"""Cost report file from a really unpacked package. Synthetic profiles only, no network.
+
+python3 -B test_history_cost_save.py OLD_KIT NEW_KIT
+"""
+import copy, hashlib, importlib.util, json, os, shutil, subprocess, sys, tempfile, unittest, zipfile
+from pathlib import Path
+from unittest.mock import patch
+ARGV = sys.argv[:]
+import test_history_cost_report as k    # both modules read the two kit paths from argv
+sys.argv[:] = ARGV
+import test_history_page as o
+import package
+
+t, OLD, NEW, SAME = k.t, k.OLD, k.NEW, k.SAME
+PROGRAMS = ('history_cost_report.py', 'history_money.py', 'history_report.py', 'history_page.py',
+            'history_catalog.py', 'manifest_check.py', 'catalog_launch.py')
+
+
+def state(root):
+    """Names, bytes, modes and times of a whole tree."""
+    return {str(x.relative_to(root)): (x.lstat().st_mode, x.lstat().st_mtime_ns, x.read_bytes() if x.is_file() else None)
+            for x in (root, *root.rglob('*'))}
+
+
+class CostSave(unittest.TestCase):
+    @classmethod
+    def setUpClass(cls):
+        k.Whole.setUpClass()
+        cls.addClassCleanup(k.Whole.doClassCleanups)
+        cls.whole, cls.home = k.Whole('test_command_line'), k.Whole.home
+        root = k.Whole.root
+        html = root / 'пример.html'
+        html.write_text('<html>synthetic</html>', encoding='utf-8')
+        with patch.object(package.subprocess, 'run'):
+            package.pack(root / 'release.zip', html, 'test')
+        cls.package = root / 'проверенный комплект'
+        with zipfile.ZipFile(root / 'release.zip') as z:
+            z.extractall(cls.package)
+        cls.small, cls.id = cls.whole.single('normal/demo')
+
+    def setUp(self):
+        tmp = tempfile.TemporaryDirectory()
+        self.addCleanup(tmp.cleanup)
+        self.tmp = Path(tmp.name).resolve()
+        self.dir = self.tmp / 'папка отчётов'
+        self.dir.mkdir()
+        self.out = self.dir / 'расходы.html'
+
+    def args(self, *specs, out=None, home=None):
+        return list(map(str, ['--out', out or self.out, '--closed', home or self.small, *(specs or (NEW,))]))
+
+    def call(self, *args, kit=None, script='history_cost_report.py', flags=('-I', '-B'), **kw):
+        kw = {'stdout': subprocess.PIPE, 'stderr': subprocess.PIPE, **kw}
+        return subprocess.run([sys.executable, *flags, str((kit or self.package) / script), *args], **kw)
+
+    def watched(self, *args, kit=None):
+        log = self.tmp / 'log'
+        run = subprocess.run([sys.executable, '-I', '-B', '-c', o.WATCH, str(log),
+                              str((kit or self.package) / 'history_cost_report.py'), *args], capture_output=True)
+        return run, log.read_text(encoding='utf-8').split('\n')
+
+    def nothing(self, run, code=2, reason=''):
+        self.assertEqual(run.returncode, code, run.stderr.decode())
+        self.assertIn(reason, run.stderr.decode())
+        self.assertEqual(run.stdout, b'')
+        self.assertEqual(list(self.dir.iterdir()), [])
+
+    def copy(self):
+        kit = Path(tempfile.mkdtemp(dir=self.tmp)) / 'kit'
+        shutil.copytree(self.package, kit)
+        return kit
+
+    def load(self, kit=None):
+        """The packaged program in this process, so one exact moment can be disturbed."""
+        spec = importlib.util.spec_from_file_location('packaged_cost', (kit or self.package) / 'history_cost_report.py')
+        made = importlib.util.module_from_spec(spec)
+        spec.loader.exec_module(made)
+        said, real = [], made.pinned
+        def pinned(name, **given):
+            module = real(name, **given)
+            if name == 'history_page.py':
+                module.say = lambda stream, text: said.append(text)
+            return module
+        made.pinned = pinned
+        return made, said
+
+    def test_mixed_and_ambiguous_from_zip(self):
+        roots = [self.home, self.package, *map(Path, t.KITS.values())]
+        before = [state(x) for x in roots]
+        for key, specs, counts in (('two', (OLD, NEW), [2, 9, 2, 0, 1]), ('three', (OLD, NEW, SAME), [1, 3, 0, 9, 1])):
+            with self.subTest(key):
+                run, seen = self.watched(*self.args(*specs, home=self.home))
+                self.assertEqual(run.returncode, 0, run.stderr)
+                self.assertEqual(list(self.dir.iterdir()), [self.out])
+                data = self.out.read_bytes()
+                self.assertIn(hashlib.sha256(data).hexdigest(), run.stdout.decode())
+                page = k.Page(data.decode('utf-8'))
+                self.assertEqual(page.counts, counts)
+                self.assertEqual(set(page.rows), set(self.whole.labels))
+                self.assertEqual(page.rows, self.whole.show(key).rows)
+                # One reader process per ID and kit, nothing else is started.
+                runs = [x for x in seen if x.startswith('RUN ')]
+                self.assertEqual(len(runs), len(self.whole.labels) * len(specs))
+                # The logged command spans several lines (reader code); its last line is CODE COPY ID.
+                self.assertEqual({sum(x.endswith('/profile ' + name) for x in seen) for name in self.whole.labels}, {len(specs)})
+                self.out.unlink()
+        self.assertEqual([state(x) for x in roots], before)
+
+    def test_hand_written_numbers_and_unknowns(self):
+        want = {'normal/demo': (['60', '68', '8', '1', '1', '2', '6'], ['70', '65', '-5', '1', '1', '2', '-7']),
+                'normal/gap': (['неизвестно'] * 7, ['70', '65', '-5', '1', '1', '2', '-7'])}
+        for op, (local, leader) in want.items():
+            home, name = self.whole.single(op)
+            self.assertEqual(self.call(*self.args(home=home), env={'PYTHONIOENCODING': 'cp1252', 'LC_ALL': 'C'}).returncode, 0)
+            kind, money, text = k.Page(self.out.read_text(encoding='utf-8')).rows[name]
+            self.assertEqual((kind, money[1][2:], money[2][2:]), ('result', local, leader))
+            self.assertEqual(money[3][2:], ['не было'] * 2 + ['0'] * 5)
+            self.out.unlink()
+
+    def test_old_mode_has_the_same_records_without_money(self):
+        self.assertEqual(self.call(*self.args(OLD, NEW, home=self.home), script='history_page.py').returncode, 0)
+        html = self.out.read_text(encoding='utf-8')
+        self.assertNotIn('После комиссий', html)
+        for name in self.whole.labels:
+            self.assertIn(name, html)
+
+    def test_arguments_before_any_lookup(self):
+        full = self.args()
+        for args in (full[:2] + full[3:], full[:4], full[:1] + full[2:], ['--out', ' '] + full[2:],
+                     full[:3] + [''] + full[4:], full[:4] + ['no-separator'], full + ['--x=1'], ['--out']):
+            with self.subTest(args=args):
+                run, seen = self.watched(*args)
+                self.nothing(run)
+                self.assertFalse([x for x in seen if str(self.small) in x or str(self.dir) in x or x.startswith(('RUN ', 'BAD '))])
+
+    def test_stray_module_never_runs(self):
+        kit, marker = self.copy(), self.tmp / 'executed'
+        (kit / 'json.py').write_text(f'open({str(marker)!r}, "w").close()\n')
+        self.nothing(self.call(*self.args(), kit=kit, flags=('-B',)), 2, '-I -B')
+        self.assertFalse(marker.exists())
+
+    def test_unknown_or_changed_kit(self):
+        fake = self.tmp / 'unrelated'
+        fake.mkdir()
+        run, seen = self.watched(*self.args(NEW, f'unknown={fake}'))
+        self.nothing(run, 2, 'опознанные')
+        self.assertFalse([x for x in seen if str(fake) in x or str(self.small) in x or x.startswith('RUN ')])
+        bad = self.copy()
+        with (bad / 'tools/enot-eval/costs.py').open('ab') as f:
+            f.write(b'#')
+        self.nothing(self.call(*self.args(f'{t.NEW}={bad}')), 2, 'опознанные')
+
+    def test_refused_places(self):
+        link = self.tmp / 'ссылка'
+        link.symlink_to(self.small / 'sessions', target_is_directory=True)
+        cases = {'внутри': [self.small / 'x.html', self.small / 'sessions' / self.id / 'x.html', link / 'x.html',
+                            self.dir / '..' / link.name / 'x.html', self.package / 'x.html',
+                            self.package / 'tools/enot-eval/x.html', Path(t.KITS[t.NEW]) / 'tools/x.html'],
+                 'Имя отчёта': [self.dir / 'x.txt', self.dir / 'NUL.html'], 'недоступна': [self.dir / 'нет/x.html']}
+        before = [state(x) for x in (self.small, self.package)]
+        for reason, places in cases.items():
+            for place in places:
+                with self.subTest(place=place):
+                    run, seen = self.watched(*self.args(out=place))
+                    self.nothing(run, 2, reason)
+                    self.assertFalse([x for x in seen if x.startswith(('RUN ', 'BAD '))])
+        self.assertEqual([state(x) for x in (self.small, self.package)], before)
+
+    def test_existing_names_are_kept(self):
+        victim = next(x for x in self.small.rglob('*') if x.is_file())
+        original = victim.read_bytes()
+        for name, make in {'file': lambda: self.out.write_text('OLD'), 'folder': self.out.mkdir,
+                           'dangling': lambda: self.out.symlink_to(self.small / 'new.html'),
+                           'symlink': lambda: self.out.symlink_to(victim), 'hard link': lambda: os.link(victim, self.out)}.items():
+            with self.subTest(name):
+                make()
+                before = self.out.lstat()
+                run = self.call(*self.args())
+                self.assertEqual((run.returncode, run.stdout), (2, b''))
+                self.assertIn('уже есть', run.stderr.decode())
+                self.assertEqual((self.out.lstat().st_ino, self.out.lstat().st_mtime_ns), (before.st_ino, before.st_mtime_ns))
+                self.assertEqual(list(self.dir.iterdir()), [self.out])
+                self.out.rmdir() if name == 'folder' else self.out.unlink()
+        self.assertEqual(victim.read_bytes(), original)
+        self.assertFalse((self.small / 'new.html').exists())
+
+    def test_changed_package_never_reaches_the_profile(self):
+        kit, marker = self.copy(), self.tmp / 'executed'
+        manifest = (kit / 'manifest.json').read_bytes()
+        def refused(reason):
+            run, seen = self.watched(*self.args(), kit=kit)
+            self.nothing(run, 2, reason)
+            self.assertFalse(marker.exists())
+            self.assertFalse([x for x in seen if str(self.small) in x or x.startswith(('RUN ', 'BAD '))])
+        for name in PROGRAMS:
+            raw = (kit / name).read_bytes()
+            entries = json.loads(manifest)
+            if name != 'history_cost_report.py':        # the entry itself is the trust root
+                with self.subTest(name=name, change='code and manifest together'):
+                    evil = f'open({str(marker)!r}, "w").close()\n'.encode() + raw
+                    (kit / name).write_bytes(evil)
+                    entries[name] = hashlib.sha256(evil).hexdigest()
+                    (kit / 'manifest.json').write_text(json.dumps(entries), encoding='utf-8')
+                    refused(name)
+            with self.subTest(name=name, change='only bytes'):
+                (kit / name).write_bytes(raw + b'#')
+                (kit / 'manifest.json').write_bytes(manifest)
+                refused(name)
+            (kit / name).write_bytes(raw)
+            with self.subTest(name=name, change='not listed'):
+                del entries[name]
+                (kit / 'manifest.json').write_text(json.dumps(entries), encoding='utf-8')
+                refused('Комплект не прошёл сверку')
+        for name in ('tools/enot-eval/costs.py', 'start.py'):
+            with self.subTest(name=name):
+                (kit / 'manifest.json').write_bytes(manifest)
+                raw = (kit / name).read_bytes()
+                (kit / name).write_bytes(raw + b'#')
+                refused(name)
+                (kit / name).write_bytes(raw)
+        for data in (b'', b'[]', b'\xff', manifest[:-1] + b',"start.py":"x"}'):
+            with self.subTest(manifest=data[:3]):
+                (kit / 'manifest.json').write_bytes(data)
+                refused('Комплект не прошёл сверку')
+        (kit / 'manifest.json').unlink()
+        refused('Комплект не прошёл сверку')
+        (kit / 'manifest.json').write_bytes(manifest)
+        self.assertEqual(self.call(*self.args(), kit=kit).returncode, 0)
+
+    def test_false_money_makes_no_file(self):
+        def hide(e):
+            e['accounts']['local'].update(state='withheld', entry=None, exit=None, gross=None, fees=None, other_costs=None, net=None)
+        for label, change in {
+                'same net, other prices': lambda e: e['accounts']['local'].update(entry=70, exit=78),
+                'consistent profit': lambda e: e['accounts']['local'].update(exit=69, gross=9, net=7),
+                'hidden outcome': hide, 'hidden money': lambda e: e.update(detail='not_reconciled', accounts=None)}.items():
+            with self.subTest(label):
+                made, said = self.load()
+                real = made.observe
+                def false(*a):
+                    rules, answer, cost = real(*a)
+                    cost = copy.deepcopy(cost)
+                    change(cost['episodes'][0])
+                    return rules, answer, cost
+                made.observe = false
+                self.assertEqual(made.main(self.args()), 2)
+                self.assertIn('не следует из проводок', said[0])
+                self.assertEqual(list(self.dir.iterdir()), [])
+
+    def test_change_during_the_run(self):
+        home, name = self.whole.single('normal/demo')
+        kit = self.copy()
+        victims = {'source': home / 'sessions' / name / 'late', 'package program': kit / 'history_money.py',
+                   'package file': kit / 'start.py', 'manifest': kit / 'manifest.json', 'name taken': self.out}
+        real = subprocess.run
+        for label, victim in victims.items():
+            with self.subTest(label):
+                raw = victim.read_bytes() if victim.exists() else None
+                def during(*a, **kw):
+                    victim.write_bytes((raw or b'') + b' #')
+                    return real(*a, **kw)
+                made, said = self.load(kit)
+                with patch.object(subprocess, 'run', during):
+                    self.assertEqual(made.main(self.args(home=home)), 2, said)
+                self.assertEqual(list(self.dir.iterdir()), [self.out] if label == 'name taken' else [])
+                victim.unlink() if raw is None else victim.write_bytes(raw)
+        made, said = self.load(kit)
+        with patch.object(subprocess, 'run', side_effect=subprocess.TimeoutExpired('reader', 1)):
+            self.assertEqual(made.main(self.args(home=home)), 2)
+        self.assertIn('не ответила', said[0])
+        self.assertEqual(list(self.dir.iterdir()), [])
+
+    def test_commit_decides_the_code(self):
+        real_link, broken = os.link, OSError('broken')
+        def late(src, dst):
+            real_link(src, dst)
+            raise KeyboardInterrupt
+        def foreign(src, dst):
+            self.out.write_text('FOREIGN')
+            return real_link(src, dst)
+        for label, name, effect, code in (('late interrupt', 'link', late, 0), ('no hard links', 'link', broken, 3),
+                                          ('stopped', 'link', KeyboardInterrupt, 3), ('sync', 'fsync', broken, 3),
+                                          ('foreign file', 'link', foreign, 3)):
+            with self.subTest(label):
+                made, said = self.load()
+                with patch.object(os, name, side_effect=effect):
+                    self.assertEqual(made.main(self.args()), code, said)
+                self.assertEqual(list(self.dir.iterdir()), [self.out] if label in ('late interrupt', 'foreign file') else [])
+                if code == 0:
+                    self.assertIn(hashlib.sha256(self.out.read_bytes()).hexdigest(), said[0])
+                    self.assertEqual(k.Page(self.out.read_text(encoding='utf-8')).counts, [0, 1, 0, 0, 0])
+                elif label == 'foreign file':
+                    self.assertEqual(self.out.read_text(), 'FOREIGN')
+                self.out.unlink(missing_ok=True)
+
+    @unittest.skipUnless(os.path.exists('/dev/full'), 'Linux only')
+    def test_dead_console_and_unwritable_folder(self):
+        self.nothing(self.call(*self.args(out='/proc/x.html')), 3, 'не записан')
+        with open('/dev/full', 'wb') as full:
+            self.assertEqual(self.call(*self.args(), stdout=full, stderr=full).returncode, 0)
+        self.assertEqual(list(self.dir.iterdir()), [self.out])
+
+
+if __name__ == '__main__':
+    unittest.main(verbosity=2)
diff --git a/tools/scout-ui/test_package.py b/tools/scout-ui/test_package.py
index b14ff58..d319987 100644
--- a/tools/scout-ui/test_package.py
+++ b/tools/scout-ui/test_package.py
@@ -56,9 +56,9 @@ class ReleaseGuard(unittest.TestCase):
         self.target.write_bytes(b'prior')
         self.pack_without_smoke()
         dest = self.unpack()
-        self.assertEqual(len(verify_manifest(dest)), 47)
+        self.assertEqual(len(verify_manifest(dest)), 49)
         (dest / 'unrelated-profile-file').write_text('not a package dependency')
-        self.assertEqual(len(verify_manifest(dest)), 47)
+        self.assertEqual(len(verify_manifest(dest)), 49)
         self.assertIn(self.html.name, (dest / 'Как открыть.txt').read_text(encoding='utf-8-sig'))
 
     def test_missing_modified_and_untrusted_paths(self):
@@ -69,7 +69,8 @@ class ReleaseGuard(unittest.TestCase):
         base = json.loads(original)
         for name in ('tools/enot-eval/costs.py', 'start.py', self.html.name,
                      'history_catalog.py', 'catalog_launch.py', 'Каталог истории.txt',
-                     'history_page.py', 'history_report.py', 'Отчёт истории.txt'):
+                     'history_page.py', 'history_report.py', 'Отчёт истории.txt',
+                     'history_cost_report.py', 'history_money.py'):
             with self.subTest(name=name):
                 file = dest / name
                 raw = file.read_bytes()
@@ -146,7 +147,7 @@ class ReleaseGuard(unittest.TestCase):
         def check():
             return subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(dest / 'manifest_check.py')],
                                   capture_output=True, encoding='utf-8')
-        self.assertEqual((check().returncode, check().stdout), (0, 'OK 47\n'))
+        self.assertEqual((check().returncode, check().stdout), (0, 'OK 49\n'))
         with (dest / 'history_catalog.py').open('ab') as file:
             file.write(b'#')
         self.assertNotEqual(check().returncode, 0)
diff --git a/tools/scout-ui/verify.py b/tools/scout-ui/verify.py
index 63098d8..95b3edc 100644
--- a/tools/scout-ui/verify.py
+++ b/tools/scout-ui/verify.py
@@ -87,7 +87,7 @@ elif step=='restart':
 elif step=='catalog':
     import json, subprocess
     # Starting the app must not load the manual tool.
-    assert not {'history_catalog','catalog_launch','history_page','history_report'} & set(sys.modules)
+    assert not {'history_catalog','catalog_launch','history_page','history_report','history_cost_report','history_money'} & set(sys.modules)
     profile=root/'Профиль'
     snapshot=app.inventory(profile)
     for args in ([],[str(profile)],[str(profile),'--closed']):
@@ -139,13 +139,16 @@ elif step=='catalog':
         assert run.returncode==2 and not marker.exists(), 'unverified catalog executed'
         assert json.loads(run.stdout.decode('utf-8'))['precondition']=='kit_not_verified'
     # The report command writes one new file outside the profile and the kit, or nothing.
-    with tempfile.TemporaryDirectory() as tmp:
-        page=Path(tmp)/'report.html'
-        run=call(root/'history_page.py','--out',str(page),'--closed',str(profile),spec)
-        assert run.returncode==0 and page.read_text(encoding='utf-8').endswith('</html>\n'), run.stderr
-        assert [x.name for x in Path(tmp).iterdir()]==[page.name]
-    run=call(root/'history_page.py','--out',str(profile/'report.html'),'--closed',str(profile),spec)
-    assert run.returncode==2, run.stderr
+    for script, money in (('history_page.py',False),('history_cost_report.py',True)):
+        with tempfile.TemporaryDirectory() as tmp:
+            page=Path(tmp)/'report.html'
+            run=call(root/script,'--out',str(page),'--closed',str(profile),spec)
+            assert run.returncode==0, run.stderr
+            html=page.read_text(encoding='utf-8')
+            assert html.endswith('</html>\n') and ('После комиссий' in html)==money, script
+            assert [x.name for x in Path(tmp).iterdir()]==[page.name]
+        run=call(root/script,'--out',str(profile/'report.html'),'--closed',str(profile),spec)
+        assert run.returncode==2, run.stderr
     assert app.inventory(profile)==snapshot
 else:
     raise ValueError(step)
diff --git a/tools/scout-ui/Как открыть.txt b/tools/scout-ui/Как открыть.txt
index 71fa390..ed389b4 100644
--- a/tools/scout-ui/Как открыть.txt	
+++ b/tools/scout-ui/Как открыть.txt	
@@ -19,6 +19,6 @@ Tab переключает элементы. Enter нажимает выбран
 
 Рабочая сборка интерфейса Windows — REVISION.
 
-Файл «Каталог истории.txt» описывает отдельную ручную проверку сохранённых записей. При запуске окна она не выполняется. Файл «Отчёт истории.txt» — та же проверка с ответом в виде страницы.
+Файл «Каталог истории.txt» описывает отдельную ручную проверку сохранённых записей. При запуске окна она не выполняется. Файл «Отчёт истории.txt» — та же проверка с ответом в виде страницы, без денег или с учебными расходами.
 
 При запуске Python сверяются обязательные файлы комплекта и SHA-256 манифеста. Это контроль целостности, не цифровая подпись. HTML открывается независимо. Windows/Tk необходимо проверить отдельно; семь Linux-проверок выполняются без реального окна.
diff --git a/tools/scout-ui/Отчёт истории.txt b/tools/scout-ui/Отчёт истории.txt
index aa0dcdb..23151a1 100644
--- a/tools/scout-ui/Отчёт истории.txt	
+++ b/tools/scout-ui/Отчёт истории.txt	
@@ -8,6 +8,13 @@
 
 py -3 -I -B history_page.py --out "ПАПКА_ДЛЯ_ОТЧЁТОВ\отчёт.html" --closed "УЧЕБНАЯ_ПАПКА" 1c77623a80fd95cccd00ab8ef4e0e7ec901e5157="СТАРЫЙ_КОМПЛЕКТ" 8e65772b36f8008a801cc556d2917a1040e536ba="ЭТОТ_КОМПЛЕКТ"
 
+Тот же отчёт с деньгами
+Замени в команде history_page.py на history_cost_report.py, остальное то же:
+
+py -3 -I -B history_cost_report.py --out "ПАПКА_ДЛЯ_ОТЧЁТОВ\расходы.html" --closed "УЧЕБНАЯ_ПАПКА" 1c77623a80fd95cccd00ab8ef4e0e7ec901e5157="СТАРЫЙ_КОМПЛЕКТ" 8e65772b36f8008a801cc556d2917a1040e536ba="ЭТОТ_КОМПЛЕКТ"
+
+Рядом с подтверждённым результатом появятся вход, выход, комиссии и итог после комиссий. Это условные учебные единицы, не валюта. local, A и B — три отдельных варианта, складывать их нельзя. «Неизвестно» не означает ноль. Funding, спред и проскальзывание не считались.
+
 Куда сохранять
 До проверки отчёта источники ограничены 25 000 объектами и глубиной 80.
 Папка для отчёта должна уже существовать, лежать вне учебной папки и вне комплектов и поддерживать жёсткие ссылки (обычно NTFS). Имя нужно новое, с окончанием .html. Существующий файл программа не заменяет.
@@ -21,6 +28,7 @@ py -3 -I -B history_page.py --out "ПАПКА_ДЛЯ_ОТЧЁТОВ\отчёт.h
 При обрыве питания или принудительном закрытии в папке для отчёта может остаться файл .enot-report-….tmp. Это не отчёт, его можно удалить.
 
 Чему здесь доверять
-Все программы и манифест сверяет сам history_page.py, поэтому его подмену он не обнаружит. До первого запуска сравни его SHA-256 с числом, полученным вместе со сборкой, но не из этого же архива:
+Все программы и манифест сверяет та программа, которую ты запускаешь, поэтому подмену самой себя она не обнаружит. До первого запуска сравни её SHA-256 с числом, полученным вместе со сборкой, но не из этого же архива:
 certutil -hashfile history_page.py SHA256
+certutil -hashfile history_cost_report.py SHA256
 Не совпало или сравнить не с чем — не запускай. Сверка не подпись и не защищает от программы, которая меняет файлы во время проверки.
~~~~~

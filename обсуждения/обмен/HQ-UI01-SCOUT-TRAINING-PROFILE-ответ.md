# HQ-UI01-SCOUT-TRAINING-PROFILE · ответ Светочки

Состояние: **answered**. 28.12.2026.

- Запрос: [ASK №990](https://github.com/myenotshop/Crypto/pull/990), автор myenotshop, head `5df403d7960a79ad1d6e305aa31d2587b6afb77d`.
- Рабочая база: `b26a0f4741a293565efda856cc67fe1f9f71d157`, дерево `0724d5870b2e2ad9fd2720e80616a32d17ff1d0c`.
- Дерево после diff: `b3eba4eec42c40c4bc6e8ad4abc9b572deab15e2`.

Для Стаса — теперь можно сделать папку с придуманной историей и попробовать на ней отчёт расходов, не дожидаясь рынка и не трогая свои записи. К ней приложены задание и ответы для сверки. Проверено в Linux, настоящая Windows не проверялась.

## Что появилось

`tools/scout-ui/sample_kit.py`, отдельная утилита разработчика. В основной ZIP и единый набор она не входит.

~~~sh
python3 -I -B tools/scout-ui/sample_kit.py \
  --kit 1c77623a80fd95cccd00ab8ef4e0e7ec901e5157 OLD_KIT \
  --kit 8e65772b36f8008a801cc556d2917a1040e536ba NEW_KIT --out НОВАЯ_ПАПКА
~~~

`OLD_KIT` и `NEW_KIT` — распакованный комплект чтения или `git archive` сборки. В новой папке: `Учебная история`, `Контрпример`, `Задание.txt`, `Ответы.txt`, `SAMPLE.json`.

Записи создаёт, раскрывает и сохраняет класс `Episodes` самой сборки, из отдельной копии сверенных 35 файлов. Файлы результата вручную не собираются.

| № | Сборка | Вариант | Статус в отчёте | Енот (`local`) | Лидер оборота (`A`) |
|---|---|---|---|---|---|
| 1 | OLD | план не раскрыт | проверенный план | — | — |
| 2 | OLD | `demo` | результат | 60 → 68, комиссии 1+1, **+6** | 70 → 65, 1+1, **−7** |
| 3 | NEW | `reverse` | результат | 60 → 53, 1+1, **−9** | 70 → 82, 1+1, **+10** |
| 4 | NEW | второе чтение цены 61 вместо 60 | отказ `QuoteMismatch` | — | — |
| 5 | NEW | `gap` | результат, неполный | **неизвестно**: нет цены выхода | 70 → 65, 1+1, **−7** |
| Контрпример | NEW | раскрытие прервано | неизвестно | — | — |

Вариант «Полный отказ» (`B`) в №2, №3 и №5 — доказанный пропуск: покупки не было, 0.

**Где я отступила от обычного пути окна.** Окно всегда раскрывает `demo`. Утилита передаёт штатной функции раскрытия другие зарегистрированные варианты того же примера. Намеренных вмешательств два: изменённое чтение цены в №4 и прерывание в контрпримере. Оба названы в `Ответы.txt`.

**Ожидаемые числа** посчитаны вручную по ценам примера и записаны в утилите. Пробный отчёт я видела до того, как их внесла, поэтому слепым предсказанием их считать нельзя. Арифметика проверяется отдельно: 68−60−2=6, 53−60−2=−9, 82−70−2=10, 65−70−2=−7. При расхождении с программой чтения образец не создаётся.

## Лист оператора

- **План до исхода.** Задание открывает сохранённую страницу №1: TEST-A 230, TEST-B 287, TEST-C 98 (отсеян, порог 150). Исхода на ней нет.
- **Отчёт.** Оператор записывает статусы и суммы, отличает неизвестность от нуля и пропуска.
- **Возврат к прежней версии.** Сначала отчёт с одной NEW, затем снова с обеими.
- Ожидаемые ответы лежат в отдельном файле. В задании есть запрет переносить образец в `Enot-M1-v01`.

## Сквозной проход

Единый набор собран `bundle_kit.py` и распакован, затем распакованы его вложения. Отчёт создавала команда `history_cost_report.py --out` из распакованного основного ZIP.

| Указаны комплекты | План / результат / отказ / неоднозначно / неизвестно | Что видно |
|---|---|---|
| OLD + NEW | 1/3/1/0/0 | все пять ID, числа из таблицы выше |
| только NEW | 0/2/1/0/2 | №1 и №2 неизвестны, без денег |
| снова OLD + NEW | 1/3/1/0/0 | те же ID, статусы и числа |
| OLD + NEW + двойник `4aee7535…` | 1/1/0/3/0 | №3–5 неоднозначны, без денег |
| Контрпример, OLD + NEW | 0/0/0/0/1 | неизвестно, без денег |

Байты, права и время изменения образца, набора и распакованных папок не изменились. №1, 2, 3 и 5 дополнительно дважды открыты своей сборкой в новых процессах: ответ одинаков и равен квитанции.

## Хеши

| Что | Значение |
|---|---|
| **Отпечаток сценария**, должен повториться | `cf23c1c09a686c9c408cfd1b4f9a9051209482974e087670b8cc345a2191a4f3` |
| **Отпечаток контрпримера**, должен повториться | `350d302863d93599d1579dc1ba397bd73a4bf522f58613b96398f67a9be5a371` |
| `SAMPLE.json` моего экземпляра | `f81a7ad21473a88b4eb9c6785e30fff61a3a90611923c03afeae3426e0812a68` |
| `Задание.txt` моего экземпляра | `35e8ea13d66f02c5eae2ea1eca0439ee97ac90280207bb990ad3f8394d7e822c` |
| `Ответы.txt`, одинаков для NEW | `9b8bfc1dc48aa61c6b5a436ff66b7ef3e6456bcad40b3ea7329c9fa17b2765ab` |

**По байтам экземпляр не повторяется.** Меняются ID, время ответов ролей (`began_ns`, `ended_ns`) и построенные на них хеши. В отпечатке сценария эти значения заменены, остальное содержимое записей учтено. Он совпал на Python 3.11, 3.12 и 3.13. Полный список файлов с SHA-256 лежит в `SAMPLE.json` каждого экземпляра.

Сам образец в PR не вложен: по правилам обмена здесь один файл. Его нужно создать командой выше.

## Проверки

Linux x86_64, Python 3.13.18.

- **Новый `test_sample_kit.py`: 18 тестов OK** (7 + 4 + 7).
- **Отказы:** существующая папка или файл, ссылка, профиль, `Enot-M1-v01` в любом регистре, комплект чтения, рабочая база, другой образец, чужой SHA, изменённый комплект, изменённая соседняя программа. Папки при этом не изменились.
- **Сбои:** прерывание на каждом из пяти переносов не оставляет следов. Чужой файл, появившийся во время записи, не заменяется и не удаляется. TMPDIR/TEMP/TMP, указывающие на профиль, не используются.
- **Чувствительность:** 17 намеренных ошибок. 15 пойманы сразу. Одну тест пропустил, он усилен, и теперь она ловится. Ещё одна была безвредной заменой, вместо неё проверена настоящая, поймана.
- **Соседние наборы OK:** bundle_kit 24, reader_kit 20, package 7. Остальные не запускались: их файлы не менялись.

## Ограничения

- **Windows и Tk не проверены:** окно, `.cmd`, Проводник, NTFS. Самый длинный путь внутри образца 154 знака, на Windows лучше короткая папка.
- **Реальный пользователь задание не проходил.** Понятность листа не подтверждена.
- Окно «Разведчика» образец не откроет: оно работает только с `Enot-M1-v01`. План виден как сохранённая страница.
- Все попытки построены на одном примере. Они не являются независимыми наблюдениями и ничего не говорят о рынке.
- Отчёт показывает сразу все попытки, поэтому исход №2 подсказывает возможный исход №1.
- Профиль узнаётся по имени `Enot-M1-v01` или по двум папкам из `sessions`, `receipts`, `disclosures`. Пустой профиль с другим именем не распознать.
- Проверки делаются в отдельные моменты и не атомарны. При аварийном завершении рядом с назначением может остаться `enot-sample-…`. Папка без `SAMPLE.json` не закончена.

## Повторить

В копии базы с применённым diff. `main.zip` — основной ZIP из `package.py`; без `MAIN_ZIP` тест с пакетом пропускается.

~~~sh
MAIN_ZIP=main.zip python3 -B tools/scout-ui/test_sample_kit.py OLD_KIT NEW_KIT
~~~

## Diff к базе

SHA-256 текста между ограждениями: `042f78dbdc3ad37709f6bdbfc10139b4f8517d0efec51bafefae83fe8ae12a5b`. Применять `git apply`, затем сверить дерево.

~~~~~diff
diff --git a/tools/scout-ui/HISTORY-CATALOG.md b/tools/scout-ui/HISTORY-CATALOG.md
index 04679b2eefd932dee77a4d03c5c61de2632985fa..6eecea58f46d70ffedc1d1f38a1529e50ce5999b 100644
--- a/tools/scout-ui/HISTORY-CATALOG.md
+++ b/tools/scout-ui/HISTORY-CATALOG.md
@@ -170,3 +170,20 @@ python3 -B tools/scout-ui/test_bundle_kit.py OLD_KIT NEW_KIT
 Папка назначения — существующая, вне профиля, комплектов и рабочей базы и не та, где лежат входы. Пробная распаковка идёт только в ней, не по TMPDIR/TEMP/TMP. Одинаковые входы дают одинаковые байты. Сам основной ZIP при новой сборке другой, поэтому его нужно сохранить вместе с SHA-256. Коды: 0 — записан, 2 — отказ, 3 — запись не удалась или не подтверждена. Это проверка в отдельные моменты, не атомарная защита.
 
 Корень доверия — сам `bundle_kit.py`. После правки `reader_kit.py` обновить `KIT`, после смены файлов основного ZIP или базы — `BASE` и `MAIN` (значение даёт `fingerprint()` для проверенной сборки).
+
+## Учебный образец
+
+`sample_kit.py` — утилита разработчика: создаёт новую папку с придуманной историей, чтобы проверить отчёт расходов без реальных записей. В основной ZIP и в единый набор она не входит, сеть не использует.
+
+```sh
+python3 -I -B tools/scout-ui/sample_kit.py --kit SHA ПАПКА --kit SHA ПАПКА --out НОВАЯ_ПАПКА
+MAIN_ZIP=main.zip python3 -B tools/scout-ui/test_sample_kit.py OLD_KIT NEW_KIT
+```
+
+Нужны две разные сборки: `1c77623a…` и одна более новая. SHA указывает человек, двойник только называется. Записи создаёт, раскрывает и сохраняет класс `Episodes` самой сборки в новом процессе, из отдельной копии сверенных 35 файлов. Окно всегда раскрывает вариант `demo`; утилита передаёт штатной функции другие зарегистрированные варианты: `demo`, `reverse`, `gap`. Намеренных вмешательств два: в попытке 4 второе чтение цены TEST-A изменено с 60 на 61, в «Контрпримере» раскрытие прервано.
+
+В папке: `Учебная история` (пять попыток), `Контрпример`, `Задание.txt`, `Ответы.txt`, `SAMPLE.json` со списком и SHA-256 файлов. Ожидаемые числа записаны в утилите вручную по ценам примера. При расхождении с ответом программы чтения образец не создаётся.
+
+ID, время ответов ролей и построенные на них хеши при каждом запуске новые. Поэтому SHA-256 `SAMPLE.json` относится к одному экземпляру, а сценарий сравнивается по полю `scenario`: в нём эти значения заменены.
+
+Папка назначения — новая, вне комплектов, рабочей базы, профиля и другого образца, не `Enot-M1-v01`. Временные файлы создаются только рядом с ней, не по TMPDIR/TEMP/TMP. Коды: 0 — готово, 2 — отказ, 3 — запись не удалась или не подтверждена. `SAMPLE.json` переносится последним: папка без него не закончена. После правки `bundle_kit.py` или `history_money.py` обновить `PINNED`.
diff --git a/tools/scout-ui/sample_kit.py b/tools/scout-ui/sample_kit.py
new file mode 100644
index 0000000000000000000000000000000000000000..a43bcc46ce127e824da007edb68241f8c961ec95
--- /dev/null
+++ b/tools/scout-ui/sample_kit.py
@@ -0,0 +1,411 @@
+"""Developer tool: one new folder with a clearly synthetic training history for trying the cost report.
+
+py -3 -I -B tools/scout-ui/sample_kit.py --kit SHA FOLDER --kit SHA FOLDER --out NEW_FOLDER
+
+Each FOLDER holds tools/enot-eval and tools/brain02 of a known build; one must be OLD, the other a newer one.
+Every episode is created, revealed and saved by that build's own Episodes class, run from a private copy of
+the checked bytes. This tool only picks which registered fixture variant the class receives; the two deliberate
+exceptions (attempt 4 and the counterexample) are named in ATTEMPTS and in the answers sheet.
+NEW_FOLDER must not exist. SAMPLE.json is put there last: a folder without it is unfinished.
+Exit code 0: folder ready. 2: refused, nothing at that path. 3: writing failed or was not confirmed.
+Ids, clock readings and receipts differ between runs; the scenario fingerprint does not.
+"""
+import sys
+
+if __name__ == '__main__' and not sys.flags.isolated:
+    # Without -I a stray json.py beside this file would run before any check.
+    sys.stderr and sys.stderr.write('Образец не создан. Нужен запуск с ключами -I -B\n')
+    raise SystemExit(2)
+
+import json, os, re, subprocess, tempfile, time, types
+from hashlib import sha256
+from pathlib import Path
+
+HERE = Path(__file__).resolve().parent
+PINNED = {'bundle_kit.py': 'bb9c5e4ebacb6f9ca56a426c42ae9add1ae2dd4da9f504ecaba30b795a3a8c59',      # pins reader_kit.py and, through it, the catalog
+          'history_money.py': '531a4b5928f0a0cbe3df36b2ab062f8feb5b41a5166284ece4611b5e57ee31d4'}
+OLD = '1c77623a80fd95cccd00ab8ef4e0e7ec901e5157'
+USAGE = 'Формат команды: sample_kit.py --kit SHA ПАПКА --kit SHA ПАПКА --out НОВАЯ_ПАПКА'
+HISTORY, COUNTER, TASK, ANSWERS, MANIFEST = 'Учебная история', 'Контрпример', 'Задание.txt', 'Ответы.txt', 'SAMPLE.json'
+
+# Runs inside a private copy of one build. new(), reveal() and every receipt are the build's own.
+MAKE = r'''
+import sys
+code, home, variant = sys.argv[1:]
+sys.path.insert(0, code + '/tools/enot-eval')
+import case_desktop as d
+store, reveal, obs = d.Episodes(home), d.case.reveal, d.case.fx.obs
+class Stopped(Exception): pass
+def world(journal, pin, _):
+    if variant == 'stopped':
+        raise Stopped
+    return reveal(journal, pin, variant)        # a registered fixture name; the window always passes "demo"
+d.case.reveal = world
+if variant == 'quote':                          # the second price reading of TEST-A says 61 instead of 60
+    d.case.fx.obs = lambda v, at, *a, **k: obs(61 if (v, at) == (60, d.case.T + 1100) else v, at, *a, **k)
+name = None
+try:
+    name = store.new()
+    if variant != 'plan':
+        store.reveal(name)
+except Stopped:
+    pass
+except getattr(d, 'QuoteMismatch', Stopped) as refusal:
+    if variant != 'quote':
+        raise
+    name = refusal.name
+print(name)
+'''
+
+
+def closed(entry, out, net):
+    return dict(state='closed', entry=entry, exit=out, gross=out - entry, fees=dict(entry=1, exit=1, total=2),
+                other_costs=dict(funding=None, spread=None, slippage=None, state='not_modelled'), net=net)
+
+
+# Worked out by hand from the fixture's price lists, not taken from a reader's answer.
+# Start 101, one unit, fee 1 per side. TEST-A 60: 101-60-1 = 40 left, TEST-B needs 70+1 = 71, so it is skipped.
+IDLE = dict(state='pass', entry=None, exit=None, gross=0, fees=dict(entry=0, exit=0, total=0),
+            other_costs=dict(funding=None, spread=None, slippage=None, state='not_modelled'), net=0)
+LOST = dict(state='missing_exit', entry=None, exit=None, gross=None, fees=None, other_costs=None, net=None)
+ATTEMPTS = (    # build role, variant, evidence, accounts of local and A; B never buys
+    ('old', 'plan', 'plan', None),
+    ('old', 'demo', 'result', (closed(60, 68, 6), closed(70, 65, -7))),
+    ('new', 'reverse', 'result', (closed(60, 53, -9), closed(70, 82, 10))),
+    ('new', 'quote', 'refusal', None),
+    ('new', 'gap', 'result', (LOST, closed(70, 65, -7))))
+STOPPED = ('new', 'stopped', 'unconfirmed', None)
+
+TASK_TEXT = '''УЧЕБНЫЙ ОБРАЗЕЦ. Все цены придуманы. Это не рынок, не сделки и не проверка пригодности к торговле.
+
+Зачем: попробовать отчёт расходов и пройти путь «план — исход — деньги», не имея своей истории.
+Ничего не покупается, интернет не нужен.
+
+До начала
+- Ничего не переносите в свою папку Enot-M1-v01 и не открывайте этот образец окном «Разведчика»:
+  окно всегда работает только со своей папкой. Здесь нужны браузер и «Отчёт расходов.cmd».
+- Файлы образца не меняйте. Отчёты сохраняйте в другую папку.
+- Файл «{answers}» откройте в самом конце.
+
+Попытки (номер, ID)
+{ids}
+
+Шаг 1. План до исхода
+Откройте в браузере:
+{plan}
+Запишите:
+1) какие инструменты были в исходном списке и какой оборот M1 у каждого;
+2) какой из них отсеян и почему;
+3) что выбрал Енот, а что правило «лидер оборота»;
+4) почему Енот не купил оба;
+5) виден ли на этой странице исход.
+
+Шаг 2. Отчёт
+Из набора «Разведчика» откройте «Отчёт расходов.cmd».
+- Учебная папка: «{history}» из этого образца, не весь образец.
+- Папка чтения для каждого точного SHA:
+{kits}
+- Новый файл отчёта: вне образца, вне набора и вне комплектов чтения.
+Подтвердите, что все программы закрыты, создайте отчёт и откройте его сами.
+По каждой попытке 1–5 запишите статус, итог Енота после комиссий и итог лидера оборота после комиссий.
+Где чисел нет, запишите словами, что именно написано в отчёте.
+
+Шаг 3. Подумайте
+1) В какой попытке деньги неизвестны и чем это отличается от нуля?
+2) В какой попытке входа не было и что послужило причиной?
+3) У варианта «Полный отказ» стоит 0. Это неизвестность или доказанный пропуск?
+4) Можно ли сложить итоги трёх вариантов или пяти попыток?
+
+Шаг 4. Возврат к прежней версии
+1) Создайте второй отчёт под новым именем, указав только папку для
+   {new}
+   Что стало с попытками 1 и 2?
+2) Создайте третий отчёт снова с обеими папками. Вернулись ли прежние ID, статусы и числа?
+
+Шаг 5. Отдельно: намеренный контрпример
+Папка «{counter}» специально испорчена: раскрытие прервано на середине. Штатным примером она не является.
+Создайте по ней отдельный отчёт с обеими папками чтения. Что написано о записи и о деньгах?
+
+Теперь сверьтесь с файлом «{answers}».
+Проверка на настоящей Windows пока не проводилась. Если окно не открылось или ответ другой, ничего
+не исправляйте: сохраните отчёт и покажите его вместе с файлом {manifest}.
+'''
+
+ANSWERS_TEXT = '''ОТВЕТЫ К УЧЕБНОМУ ОБРАЗЦУ. Все цены придуманы, выводов о рынке отсюда делать нельзя.
+Числа посчитаны вручную по придуманным ценам, а не взяты из ответа программы.
+
+Шаг 1
+1) Оборот M1 — сумма «цена × количество», количество везде 1. Порог 150.
+   TEST-A#1: 55+58+57+60 = 230
+   TEST-B#1: 75+70+72+70 = 287
+   TEST-C#1: 24+25+25+24 = 98
+2) Отсеян TEST-C#1: 98 меньше 150.
+3) Енот выбрал TEST-A#1: открытый интерес 900 против 700. Лидер оборота — TEST-B#1.
+4) На счёте 101. После покупки за 60 и комиссии 1 осталось 40, а на TEST-B#1 нужно 70+1 = 71.
+5) Нет. План сохранён, исход ещё не раскрыт.
+
+Шаг 2
+Ожидаемые числа вверху отчёта: планы 1, результаты 3, отказы 1, неоднозначные 0, не подтверждены 0.
+
+№1  проверенный план. Денег нет: план не сделка.
+№2  проверенный результат.
+    Енот   60 -> 68: +8, комиссии 1+1, итог +6
+    Лидер  70 -> 65: -5, комиссии 1+1, итог -7
+№3  проверенный результат, другой исход того же плана.
+    Енот   60 -> 53: -7, комиссии 1+1, итог -9
+    Лидер  70 -> 82: +12, комиссии 1+1, итог +10
+№4  проверенный отказ, QuoteMismatch. Перед планом цена TEST-A#1 читалась дважды: 60 и 61. Цены
+    не совпали, программа отказалась записать план, покупки не было. Исход не раскрывался.
+    Второе чтение изменено намеренно, отказ записала сама программа.
+№5  проверенный результат, но неполный.
+    Енот   вход был, подтверждённой цены выхода нет: «неизвестно» во всех строках
+    Лидер  70 -> 65: -5, комиссии 1+1, итог -7
+Вариант «Полный отказ» в №2, №3 и №5: покупки не было, 0.
+
+Шаг 3
+1) В №5 у Енота. Позиция могла остаться открытой, поэтому итог неизвестен. Ноль означал бы известный итог.
+2) В №4: два чтения одной цены разошлись. В №1 исход просто ещё не раскрыт, это не отказ.
+3) Доказанный пропуск: решение не покупать записано заранее.
+4) Нет. Это варианты одного решения с отдельными счетами. Все попытки построены на одном и том же
+   примере и не являются независимыми наблюдениями. Funding, спред и проскальзывание не считались.
+
+Шаг 4
+1) Обе стали «Неизвестно», денег нет: их создала другая версия программы. №3, №4 и №5 не изменились.
+   Счётчики: планы 0, результаты 2, отказы 1, неоднозначные 0, не подтверждены 2.
+2) Да, ID, статусы и числа те же, что на шаге 2. Чтение ничего не меняет в папке.
+
+Шаг 5
+Одна запись «Неизвестно», денег нет. Раскрытие началось, результата нет. Это не отказ и не ноль.
+Счётчики: планы 0, результаты 0, отказы 0, неоднозначные 0, не подтверждены 1.
+{twins}'''
+TWINS = '''
+Версии с одинаковыми файлами
+{new}
+не отличить по файлам от:
+{names}
+Для этого образца выбран первый SHA. Если указать в отчёте оба, попытки 3, 4 и 5 станут неоднозначными,
+без денег. Попытки 1 и 2 не изменятся.
+'''
+
+
+def checked(name):
+    """The exact bytes that were checked, or None."""
+    path = HERE / name
+    try:
+        raw = None if path.is_symlink() or not path.is_file() else path.read_bytes()
+    except OSError:
+        raw = None
+    return raw if raw is not None and sha256(raw).hexdigest() == PINNED[name] else None
+
+
+def load(name):
+    raw = checked(name)
+    if raw is None:
+        raise Refused(f'Файл программы отсутствует или изменён: {name}')
+    made = types.ModuleType(name[:-3])
+    made.__file__ = str(HERE / name)
+    exec(compile(raw, made.__file__, 'exec'), made.__dict__)
+    return made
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
+def parse(args):
+    kits, out, rest = [], [], list(args)
+    while rest:
+        n = {'--kit': 2, '--out': 1}.get(rest[0])
+        need(n, USAGE)
+        values = rest[1:n + 1]
+        need(len(values) == n and all(x.strip() and not x.startswith('-') for x in values), USAGE)
+        (kits if n == 2 else out).append(values)
+        rest = rest[n + 1:]
+    need((len(kits), len(out)) == (2, 1), USAGE)
+    return kits, out[0][0]
+
+
+def place(tools, name, sources):
+    """The rules already used for archives, plus those that matter for a folder."""
+    bundle, kit, page, catalog, checker = tools
+    path = Path(name)
+    need(checker.html_name(path.name + '.html') and path.name[-1] not in '. ', 'Нужно обычное имя новой папки')
+    need(not os.path.lexists(path), 'По этому пути уже что-то есть, оно не изменено')
+    probe = str(path.parent / (path.name + '.zip'))     # the shared rule judges the parent and wants .zip
+    parent = bundle.place(kit, page, catalog, checker, probe, []).parent
+    for source in sources:
+        kit.place(page, catalog, checker, probe, source)
+    need(not any(p.name.casefold() == 'enot-m1-v01' or os.path.lexists(p / MANIFEST)
+                 for p in (parent / path.name, parent, *parent.parents)),
+         'Нельзя создавать образец на месте рабочей папки Enot-M1-v01, внутри неё или внутри другого образца')
+    return parent / path.name
+
+
+def listing(folder):
+    """Every file with its SHA-256 and every folder with null, SAMPLE.json itself excluded."""
+    return {p.relative_to(folder).as_posix(): None if p.is_dir() else sha256(p.read_bytes()).hexdigest()
+            for p in sorted(folder.rglob('*')) if p != folder / MANIFEST}
+
+
+def make(code, home, variant, temp):
+    """One episode in a new process. Its id carries the creation second, so a new second keeps the order."""
+    second = int(time.time())
+    while int(time.time()) == second:
+        time.sleep(.02)
+    env = {**os.environ, **dict.fromkeys(('TMPDIR', 'TEMP', 'TMP'), str(temp))}
+    done = subprocess.run([sys.executable, '-I', '-B', '-c', MAKE, str(code), str(home), variant],
+                          capture_output=True, text=True, timeout=120, cwd=code, env=env)
+    need(done.returncode == 0, 'Штатная программа не создала учебную запись: '
+         + (done.stderr.strip().splitlines() or ['без пояснения'])[-1])
+    return done.stdout.strip()
+
+
+def expected(rows, names, shas):
+    out = []
+    for (role, _, evidence, accounts), name in zip(rows, names, strict=True):
+        out.append(dict(id=name, evidence=evidence, kit=None if evidence == 'unconfirmed' else shas[role],
+                        detail='recalculated' if accounts else 'not_applicable',
+                        accounts=accounts and dict(local=accounts[0], A=accounts[1], B=IDLE)))
+    return out
+
+
+def verify(money, home, specs, answer, temp):
+    """The usual reader answers in new processes; it must agree with the hand-written numbers."""
+    keep = {k: os.environ.get(k) for k in ('TMPDIR', 'TEMP', 'TMP')}
+    os.environ.update(dict.fromkeys(keep, str(temp)))
+    try:
+        got = money.run(str(home), specs)['episodes']
+    except money.Refused as error:
+        raise Refused(f'Проверка образца: {error}') from None
+    finally:
+        for k, v in keep.items():
+            os.environ.pop(k) if v is None else os.environ.__setitem__(k, v)
+    exact = lambda x: json.dumps(x, sort_keys=True)
+    need(exact(got) == exact(answer), 'Ответ штатной программы разошёлся с записанным заранее ожиданием')
+
+
+def scenario(home, names):
+    """Every file of each episode without what an honest second run changes: ids, clock readings of the role
+    answers and the SHA-256 chain built on them (whole, or its first 12 signs on the pages)."""
+    def plain(raw):
+        raw = re.sub(rb'"(began|ended)_ns":[0-9]+', rb'"\1_ns":0', raw)
+        return re.sub(rb'\b(?:[0-9a-f]{64}|[0-9a-f]{12})\b', b'#', raw)
+    rows = []
+    for n, name in enumerate(names, 1):
+        root = home / 'sessions' / name
+        rows += [[n, path, digest and sha256(plain((root / path).read_bytes())).hexdigest()]
+                 for path, digest in listing(root).items()]
+    return sha256(json.dumps(rows, separators=(',', ':')).encode()).hexdigest()
+
+
+def assemble(tools, money, data, shas, temp):
+    """The complete sample in a private folder. Returns that folder and its manifest."""
+    catalog, sample = tools[3], temp / 'sample'
+    code = {}
+    for role, files in data.items():
+        code[role] = temp / role
+        for name, raw in files.items():
+            (code[role] / name).parent.mkdir(parents=True, exist_ok=True)
+            (code[role] / name).write_bytes(raw)
+    specs = [f'{shas[role]}={code[role]}' for role in ('old', 'new')]
+    sample.mkdir()
+    names = {}
+    for folder, rows in ((HISTORY, ATTEMPTS), (COUNTER, (STOPPED,))):
+        names[folder] = [make(code[role], sample / folder, variant, temp) for role, variant, _, _ in rows]
+        need(sorted(set(names[folder])) == names[folder], 'Часы сдвинулись во время создания, порядок записей нарушен')
+        verify(money, sample / folder, specs, expected(rows, names[folder], shas), temp)
+    ids = names[HISTORY]
+    twins = [x for x, d in catalog.TRUSTED.items() if x != shas['new'] and d == catalog.TRUSTED[shas['new']]]
+    text = {TASK: TASK_TEXT.format(
+                answers=ANSWERS, history=HISTORY, counter=COUNTER, manifest=MANIFEST, new=shas['new'],
+                ids='\n'.join(f'  №{n}  {x}' for n, x in enumerate(ids, 1)),
+                plan='\\'.join((HISTORY, 'sessions', ids[0], 'plan', 'screen', 'before.html')),
+                kits='\n'.join(f'  {shas[r]}' for r in ('old', 'new'))),
+            ANSWERS: ANSWERS_TEXT.format(
+                twins=TWINS.format(new=shas['new'], names='\n'.join(twins)) if twins else '')}
+    for name, value in text.items():
+        (sample / name).write_bytes(value.replace('\n', '\r\n').encode('utf-8-sig'))
+    manifest = dict(
+        format='enot-scout-sample/1', synthetic=True, market_data=False,
+        note='Придуманные цены. Сверка байтов, не подпись. SHA комплектов выбрал человек.',
+        kits=[dict(sha=shas[r], reader_digest=catalog.TRUSTED[shas[r]]) for r in ('old', 'new')], same_bytes=twins,
+        attempts=[dict(n=n, id=x, kit=shas[row[0]]) for n, (row, x) in enumerate(zip(ATTEMPTS, ids), 1)],
+        counterexample=dict(id=names[COUNTER][0], kit=shas[STOPPED[0]]),
+        scenario=scenario(sample / HISTORY, ids), counter_scenario=scenario(sample / COUNTER, names[COUNTER]),
+        files=listing(sample))
+    (sample / MANIFEST).write_bytes((json.dumps(manifest, ensure_ascii=False, indent=1) + '\n').encode())
+    return sample, manifest
+
+
+def publish(sample, target):
+    """Claim the name, then move the parts, SAMPLE.json last. mkdir and rename here never replace anything."""
+    os.mkdir(target)
+    moved = []
+    try:
+        for name in (HISTORY, COUNTER, TASK, ANSWERS, MANIFEST):
+            need(not os.path.lexists(target / name), 'В новую папку пишет кто-то ещё')
+            os.rename(sample / name, target / name)
+            moved.append(name)
+    except BaseException:
+        for name in reversed(moved):        # only our own parts; anything foreign stays and keeps the folder
+            os.rename(target / name, sample / name)
+        try:
+            os.rmdir(target)
+        except OSError:
+            pass
+        raise
+
+
+def main(args):
+    say = lambda stream, text: getattr(sys, stream) and getattr(sys, stream).write(text + '\n')
+    writing = False
+    try:
+        kits, out = parse(args)
+        bundle, money = load('bundle_kit.py'), load('history_money.py')
+        bundle.Refused = Refused
+        tools = bundle, *bundle.trusted()
+        _, kit, page, catalog, _ = tools
+        say = page.say
+        need(all(sha in catalog.TRUSTED for sha, _ in kits), 'Неизвестный SHA комплекта, нужен один из полных известных SHA')
+        shas = {'old' if sha == OLD else 'new': sha for sha, _ in kits}
+        need(len(shas) == 2, f'Нужны две разные сборки: {OLD} и одна более новая')
+        sources = {}
+        for sha, folder in kits:
+            try:
+                sources['old' if sha == OLD else 'new'] = catalog.checked_root(folder)
+            except (OSError, ValueError):
+                raise Refused('Папка комплекта недоступна или путь к ней проходит через ссылку') from None
+        where = tools, out, list(sources.values())
+        target = place(*where)
+        seen = {role: kit.observe(catalog, shas[role], source) for role, source in sources.items()}
+        with tempfile.TemporaryDirectory(prefix='enot-sample-', dir=target.parent) as tmp:
+            sample, manifest = assemble(tools, money, {r: x[0] for r, x in seen.items()}, shas, Path(tmp).resolve())
+            need({r: kit.observe(catalog, shas[r], s) for r, s in sources.items()} == seen, 'Комплект изменился во время сборки')
+            need(place(*where) == target, 'Путь назначения изменился во время сборки')
+            seal = sha256((sample / MANIFEST).read_bytes()).hexdigest()
+            writing = True
+            publish(sample, target)
+            need(listing(target) == manifest['files']
+                 and sha256((target / MANIFEST).read_bytes()).hexdigest() == seal, 'Записанные файлы отличаются')
+    except Refused as error:
+        say('stderr', f'Образец не {"подтверждён" if writing else "создан"}. {error}')
+        return 3 if writing else 2
+    except (Exception, KeyboardInterrupt) as error:
+        say('stderr', f'Образец не {"записан" if writing else "создан"}. Прервано ошибкой {type(error).__name__}')
+        return 3 if writing else 2
+    say('stdout', f'Образец создан: {target}\nSHA-256 {MANIFEST}: {seal}\n'
+                  f'Отпечаток сценария: {manifest["scenario"]}\nОтпечаток контрпримера: {manifest["counter_scenario"]}')
+    for row in manifest['attempts']:
+        say('stdout', f'№{row["n"]} {row["id"]} {row["kit"]}')
+    for twin in manifest['same_bytes']:
+        say('stdout', f'Выбран {shas["new"]}. Те же байты у SHA {twin}, он не назначен.')
+    return 0
+
+
+if __name__ == '__main__':
+    raise SystemExit(main(sys.argv[1:]))
diff --git a/tools/scout-ui/test_sample_kit.py b/tools/scout-ui/test_sample_kit.py
new file mode 100644
index 0000000000000000000000000000000000000000..7b2bf5c21f9b3bc4aed2d92eff826e0e9f751d00
--- /dev/null
+++ b/tools/scout-ui/test_sample_kit.py
@@ -0,0 +1,383 @@
+"""Synthetic training sample. Disposable folders, no network.
+
+python3 -B test_sample_kit.py OLD_KIT NEW_KIT [unittest names]
+MAIN_ZIP=main.zip adds the walk through the real unpacked programs.
+"""
+import json, os, re, shutil, subprocess, sys, tempfile, unittest, zipfile
+from hashlib import sha256
+from html import unescape
+from pathlib import Path
+from unittest.mock import patch
+import sample_kit as s
+
+OLD = '1c77623a80fd95cccd00ab8ef4e0e7ec901e5157'
+NEW = '8e65772b36f8008a801cc556d2917a1040e536ba'
+SAME = '4aee75359d90ca00f182d3037f091897ee05bd15'
+KIT = {OLD: str(Path(sys.argv[1]).resolve()), NEW: str(Path(sys.argv[2]).resolve())}
+KIT[SAME] = KIT[NEW]
+del sys.argv[1:3]
+TOOL = Path(s.__file__).resolve()
+UNKNOWN = ['неизвестно'] * 7
+# Typed here from the price lists: entry, exit, before fees, fee in, fee out, fees, after fees.
+MONEY = {2: (['60', '68', '8', '1', '1', '2', '6'], ['70', '65', '-5', '1', '1', '2', '-7']),
+         3: (['60', '53', '-7', '1', '1', '2', '-9'], ['70', '82', '12', '1', '1', '2', '10']),
+         5: (UNKNOWN, ['70', '65', '-5', '1', '1', '2', '-7'])}
+IDLE = ['не было', 'не было', '0', '0', '0', '0', '0']
+
+
+def snapshot(root):
+    """Bytes, mode and mtime of everything, the root included."""
+    out = {}
+    for p in (root, *sorted(root.rglob('*'))):
+        st = p.lstat()
+        out[str(p.relative_to(root))] = (st.st_mode, st.st_mtime_ns, p.read_bytes() if p.is_file() else None)
+    return out
+
+
+def tool(*args, script=TOOL, flags=('-I', '-B'), **env):
+    r = subprocess.run([sys.executable, *flags, str(script), *map(str, args)], capture_output=True, text=True,
+                       env={**os.environ, **env})
+    return r.returncode, r.stdout, r.stderr
+
+
+def make(out, new=NEW, **env):
+    return tool('--kit', OLD, KIT[OLD], '--kit', new, KIT[new], '--out', out, **env)
+
+
+def table(page):
+    """{id: (status, columns of money or None)} and the five counters, from the page itself."""
+    rows = {}
+    for body in re.findall(r'<tr class="\w+">(.*?)(?=<tr class="|</main>)', page, re.S):
+        name = re.search(r'<code>(\d{8}-\d{6}-[0-9a-f]{10})</code>', body)[1]
+        status = re.search(r'<td><b>(.*?)</b>', body)[1]
+        cells = re.findall(r'<tr><th scope="row">[^<]*</th>((?:<td>.*?</td>){3})</tr>', body, re.S)
+        cells = [[unescape(re.sub('<[^>]+>', '', x)) for x in re.findall('<td>(.*?)</td>', c, re.S)] for c in cells]
+        rows[name] = status, [list(x) for x in zip(*cells[1:])] or None
+    return rows, [int(x) for x in re.findall(r'<dd>(\d+)</dd>', page)]
+
+
+class Base(unittest.TestCase):
+    @classmethod
+    def setUpClass(cls):
+        tmp = tempfile.TemporaryDirectory()
+        cls.addClassCleanup(tmp.cleanup)
+        cls.root = Path(tmp.name).resolve()
+
+    def fresh(self):
+        return Path(tempfile.mkdtemp(dir=self.root))
+
+
+class Sample(Base):
+    @classmethod
+    def setUpClass(cls):
+        super().setUpClass()
+        cls.kits = {k: snapshot(Path(KIT[k])) for k in (OLD, NEW)}
+        cls.out = cls.root / 'Учебный образец'
+        cls.done = make(cls.out)
+        cls.info = json.loads((cls.out / 'SAMPLE.json').read_text('utf-8'))
+        cls.ids = [x['id'] for x in cls.info['attempts']]
+        cls.home = cls.out / 'Учебная история'
+
+    def test_made_once_and_sources_untouched(self):
+        self.assertEqual((self.done[0], self.done[2]), (0, ''))
+        self.assertIn(sha256((self.out / 'SAMPLE.json').read_bytes()).hexdigest(), self.done[1])
+        self.assertEqual([p.name for p in self.root.iterdir()], [self.out.name])     # no temporary leftovers
+        self.assertEqual({k: snapshot(Path(KIT[k])) for k in self.kits}, self.kits)
+        was = snapshot(self.out)
+        code, out, err = make(self.out)
+        self.assertEqual((code, out), (2, ''))
+        self.assertIn('уже что-то есть', err)
+        self.assertEqual(snapshot(self.out), was)
+
+    def test_manifest_covers_everything(self):
+        found = {p.relative_to(self.out).as_posix(): None if p.is_dir() else sha256(p.read_bytes()).hexdigest()
+                 for p in self.out.rglob('*') if p.name != 'SAMPLE.json'}
+        self.assertEqual(self.info['files'], found)
+        self.assertEqual((self.info['synthetic'], self.info['market_data']), (True, False))
+        self.assertEqual([x['kit'] for x in self.info['attempts']], [OLD, OLD, NEW, NEW, NEW])
+        self.assertEqual(self.info['same_bytes'], [SAME])
+        self.assertEqual(sorted(self.ids), self.ids)
+        for part in ('sessions', 'receipts'):
+            self.assertEqual(sorted(p.name for p in (self.home / part).iterdir()), self.ids)
+
+    def test_second_run_same_scenario_other_instance(self):
+        out = self.fresh() / 'второй'
+        self.assertEqual(make(out)[0], 0)
+        other = json.loads((out / 'SAMPLE.json').read_text('utf-8'))
+        for key in ('scenario', 'counter_scenario', 'kits'):
+            self.assertEqual(other[key], self.info[key])
+        self.assertNotEqual(other['files'], self.info['files'])
+        self.assertFalse({x['id'] for x in other['attempts']} & set(self.ids))
+        # The fingerprint is not blind: one changed price in one episode moves it.
+        home, names = out / 'Учебная история', [x['id'] for x in other['attempts']]
+        self.assertEqual(s.scenario(home, names), other['scenario'])
+        tape = home / 'sessions' / names[2] / 'outcome/journal/trial/outcome.json'
+        raw = tape.read_bytes()
+        self.assertIn(b'"price":53', raw)
+        tape.write_bytes(raw.replace(b'"price":53', b'"price":54'))
+        self.assertNotEqual(s.scenario(home, names), other['scenario'])
+
+    def test_plan_was_saved_without_outcome(self):
+        plan = self.home / 'sessions' / self.ids[0]
+        self.assertEqual([p.name for p in plan.iterdir()], ['plan'])
+        self.assertFalse((self.home / 'disclosures' / self.ids[0]).exists())
+        for n in (2, 3, 5):     # the outcome carries the same plan record, not a rewritten one
+            folder = self.home / 'sessions' / self.ids[n - 1]
+            self.assertEqual((folder / 'plan/journal/frozen').read_bytes(), (folder / 'outcome/journal/frozen').read_bytes())
+            self.assertEqual((folder / 'plan/screen/before.html').read_bytes(), (folder / 'outcome/screen/before.html').read_bytes())
+
+    def test_sheets_against_the_saved_page(self):
+        task = (self.out / 'Задание.txt').read_bytes().decode('utf-8-sig')
+        answers = (self.out / 'Ответы.txt').read_bytes().decode('utf-8-sig')
+        for text in (task, answers):
+            self.assertNotRegex(text, r'(?<!\r)\n|[{}]')
+            self.assertIn('Все цены придуманы', text.splitlines()[0])
+            self.assertNotRegex(text, r'BTC|ETH|USDT|USDC')
+        for n, name in enumerate(self.ids, 1):
+            self.assertIn(f'№{n}  {name}\r\n', task)
+        for sha in (OLD, NEW):
+            self.assertIn(sha, task)
+        for leak in ('+6', '+10', 'QuoteMismatch', 'отсеян TEST', '230', SAME):
+            self.assertNotIn(leak, task)
+        place, = re.findall(r'^Учебная история\\.*before\.html(?=\r)', task, re.M)
+        page = unescape(re.sub('<[^>]+>', ' ', self.out.joinpath(*place.split('\\')).read_text('utf-8')))
+        for fact in ('TEST-A#1 · оборот 230', 'TEST-B#1 · оборот 287', 'TEST-C#1 · оборот 98', 'объём ниже порога',
+                     'Оборот от 150', 'старт 101', 'Если купить A, останется 40, на B нужно 71', 'Исход не раскрыт'):
+            self.assertIn(fact, page)
+        for fact in ('= 230', '= 287', '= 98', 'Порог 150', '900 против 700', '70+1 = 71', SAME):
+            self.assertIn(fact, answers)
+
+    @unittest.skipUnless(os.environ.get('MAIN_ZIP'), 'нужен MAIN_ZIP')
+    def test_real_package_walk(self):
+        """The operator's steps with the unpacked main ZIP and unpacked reader ZIPs."""
+        work = self.fresh()
+        with zipfile.ZipFile(os.environ['MAIN_ZIP']) as z:
+            z.extractall(work / 'программа')
+        kits = {}
+        for sha in (OLD, NEW, SAME):
+            code, _, err = tool('--sha', sha, '--source', KIT[sha], '--out', work / f'{sha[:8]}.zip',
+                                script=TOOL.with_name('reader_kit.py'))
+            self.assertEqual(code, 0, err)
+            with zipfile.ZipFile(work / f'{sha[:8]}.zip') as z:
+                z.extractall(work / f'чтение {sha[:8]}')
+            kits[sha] = work / f'чтение {sha[:8]}'
+        temp, pages = work / 'temp', work / 'отчёты'
+        temp.mkdir(), pages.mkdir()
+        was = snapshot(self.out), snapshot(work / 'программа'), [snapshot(x) for x in kits.values()]
+
+        def report(home, *shas):
+            out = pages / f'{len(list(pages.iterdir()))}.html'
+            code, _, err = tool('--out', out, '--closed', home, *(f'{x}={kits[x]}' for x in shas),
+                                script=work / 'программа/history_cost_report.py', TMPDIR=str(temp))
+            self.assertEqual(code, 0, err)
+            return table(out.read_text('utf-8'))
+
+        rows, counts = first = report(self.home, OLD, NEW)
+        self.assertEqual((list(rows), counts), (self.ids, [1, 3, 1, 0, 0]))
+        self.assertEqual([rows[x][0] for x in self.ids], ['Проверенный план', 'Проверенный результат',
+                         'Проверенный результат', 'Проверенный отказ', 'Проверенный результат'])
+        for n, name in enumerate(self.ids, 1):
+            self.assertEqual(rows[name][1], [*MONEY[n], IDLE] if n in MONEY else None)
+
+        only_new, counts = report(self.home, NEW)
+        self.assertEqual(counts, [0, 2, 1, 0, 2])
+        self.assertEqual([only_new[x] for x in self.ids[:2]], [('Неизвестно', None)] * 2)
+        self.assertEqual([only_new[x] for x in self.ids[2:]], [rows[x] for x in self.ids[2:]])
+        self.assertEqual(report(self.home, OLD, NEW), first)            # back to both versions: nothing was lost
+        self.assertEqual(report(self.home, OLD, SAME), first)           # the twin alone reads the same
+
+        both, counts = report(self.home, OLD, NEW, SAME)
+        self.assertEqual(counts, [1, 1, 0, 3, 0])
+        self.assertEqual([both[x] for x in self.ids[2:]], [('Неоднозначно', None)] * 3)
+        self.assertEqual([both[x] for x in self.ids[:2]], [rows[x] for x in self.ids[:2]])
+
+        broken, counts = report(self.out / 'Контрпример', OLD, NEW)
+        self.assertEqual((broken, counts), ({self.info['counterexample']['id']: ('Неизвестно', None)}, [0, 0, 0, 0, 1]))
+        self.assertEqual((snapshot(self.out), snapshot(work / 'программа'), [snapshot(x) for x in kits.values()]), was)
+        self.assertEqual(list(temp.iterdir()), [])
+
+    def test_reopen_by_the_saving_build(self):
+        """Its own store.read in new processes, twice: same pin, same outcome, no trace in the folder."""
+        read = ("import sys, json; sys.path.insert(0, sys.argv[1] + '/tools/enot-eval'); import case_desktop as d; "
+                "print(json.dumps(d.Episodes(sys.argv[2]).read(sys.argv[3])[:2]))")
+        was = snapshot(self.out)
+        for n in (1, 2, 3, 5):
+            with self.subTest(n):
+                name = self.ids[n - 1]
+                ask = [sys.executable, '-I', '-B', '-c', read, KIT[self.info['attempts'][n - 1]['kit']], str(self.home), name]
+                one, two = (subprocess.run(ask, capture_output=True, text=True) for _ in range(2))
+                self.assertEqual((one.returncode, one.stdout), (0, two.stdout), one.stderr)
+                pin, result = json.loads(one.stdout)
+                saved = json.loads((self.home / 'receipts' / name / ('plan' if n == 1 else 'outcome')).read_bytes())
+                self.assertEqual([pin, result], saved[:2])
+        self.assertEqual(snapshot(self.out), was)
+
+
+class Refusals(Base):
+    def refused(self, out, want, **env):
+        code, said, err = make(out, **env)
+        self.assertEqual((code, said), (2, ''), err)
+        self.assertIn(want, err)
+
+    def test_destinations(self):
+        root = self.fresh()
+        for name in ('kit/tools/enot-eval', 'чужой/sessions', 'чужой/receipts', 'чужой/глубже', 'Enot-M1-v01/x',
+                     'enot-m1-V01/x', 'образец/x', 'есть', 'обычная', 'код'):
+            (root / name).mkdir(parents=True)
+        (root / 'образец/SAMPLE.json').write_text('{}')
+        (root / 'файл').write_text('моё')
+        (root / 'ссылка').symlink_to(root / 'обычная')
+        (root / 'висячая').symlink_to(root / 'нет')
+        repo = TOOL.parents[2]
+        was, base = snapshot(root), snapshot(repo / 'tools')
+        cases = {'есть': 'уже что-то', 'файл': 'уже что-то', 'висячая': 'уже что-то', 'ссылка': 'уже что-то',
+                 'ссылка/новая': 'через ссылку', 'нет/новая': 'недоступна', 'kit/новая': 'внутри', 'kit/tools/enot-eval/новая': 'внутри',
+                 'чужой/новая': 'профиля', 'чужой/sessions/новая': 'профиля', 'чужой/глубже/новая': 'профиля',
+                 'Enot-M1-v01/новая': 'профиля', 'enot-m1-V01/x/новая': 'Enot-M1-v01', 'обычная/ENOT-m1-v01': 'Enot-M1-v01',
+                 'образец/x/новая': 'другого образца', 'обычная/CON': 'обычное имя', 'обычная/a.': 'обычное имя',
+                 'обычная/a:b': 'обычное имя'}
+        for name, want in cases.items():
+            with self.subTest(name):
+                self.refused(root / name, want)
+        self.refused(repo / 'новая', 'рабочей базы')
+        self.refused(TOOL.parent / 'новая', 'рабочей базы')
+        self.refused(Path(KIT[OLD]) / 'новая', 'внутри')
+        self.assertEqual((snapshot(root), snapshot(repo / 'tools')), (was, base))
+
+    def test_arguments_and_kits(self):
+        root = self.fresh()
+        bad = shutil.copytree(KIT[NEW], root / 'bad')
+        path = bad / 'tools/enot-eval/capital.py'
+        path.write_bytes(path.read_bytes() + b'\n')
+        out, a, b = root / 'x', ('--kit', OLD, KIT[OLD]), ('--kit', NEW, KIT[NEW])
+        was = snapshot(root)
+        for args, want in (((), 'Формат'), ((*a, *b), 'Формат'), ((*a, '--out', out), 'Формат'), ((*a, *b, '--out', ' '), 'Формат'),
+                           ((*a, *b, '--out', out, '--out', out), 'Формат'), ((*a, *a, '--out', out), 'две разные'),
+                           ((*b, '--kit', SAME, KIT[SAME], '--out', out), 'две разные'),
+                           ((*a, '--kit', 'f' * 40, KIT[NEW], '--out', out), 'Неизвестный SHA'),
+                           ((*a, '--kit', NEW[:8], KIT[NEW], '--out', out), 'Неизвестный SHA'),
+                           ((*a, '--kit', NEW, KIT[OLD], '--out', out), 'не соответствуют'),
+                           ((*a, '--kit', NEW, bad, '--out', out), 'не соответствуют'),
+                           ((*a, '--kit', NEW, root / 'none', '--out', out), 'недоступна')):
+            with self.subTest(args[-3:]):
+                code, said, err = tool(*args)
+                self.assertEqual((code, said), (2, ''))
+                self.assertIn(want, err)
+        self.assertEqual(tool(*a, *b, '--out', out, flags=('-B',))[0], 2)
+        self.assertEqual(snapshot(root), was)
+
+    def test_changed_neighbour_is_not_run(self):
+        root = self.fresh()
+        for name in s.PINNED:
+            with self.subTest(name):
+                folder = root / name / 'scout-ui'
+                shutil.copytree(TOOL.parent, folder, ignore=shutil.ignore_patterns('__pycache__'))
+                (folder / name).write_bytes((folder / name).read_bytes() + b'\nraise SystemExit(7)\n')
+                code, _, err = tool('--kit', OLD, KIT[OLD], '--kit', NEW, KIT[NEW], '--out', root / 'x', script=folder / TOOL.name)
+                self.assertEqual((code, (root / 'x').exists()), (2, False))
+                self.assertIn(name, err)
+
+    def test_temporary_variables_are_ignored(self):
+        root = self.fresh()
+        for name in ('p/sessions', 'p/receipts', 'out'):
+            (root / name).mkdir(parents=True)
+        was = snapshot(root / 'p')
+        code, _, err = make(root / 'out/новый', **dict.fromkeys(('TMPDIR', 'TEMP', 'TMP'), str(root / 'p')))
+        self.assertEqual((code, err), (0, ''))
+        self.assertEqual(snapshot(root / 'p'), was)
+        self.assertEqual([x.name for x in (root / 'out').iterdir()], ['новый'])
+
+
+class Publication(Base):
+    """main() in this process, with a ready small sample instead of the slow creation."""
+    def run_main(self, out, **patches):
+        def assemble(tools, money, data, shas, temp):
+            sample = temp / 'sample'
+            for name in (s.HISTORY, s.COUNTER):
+                (sample / name).mkdir(parents=True)
+            for name in (s.TASK, s.ANSWERS):
+                (sample / name).write_text(name)
+            made = dict(files=s.listing(sample), scenario='-', counter_scenario='-', attempts=[], same_bytes=[])
+            (sample / s.MANIFEST).write_text(json.dumps(made))
+            if 'during' in patches:
+                patches['during']()
+            return sample, made
+        with open(os.devnull, 'w') as null, patch.object(s, 'assemble', assemble), \
+                patch.object(s.os, 'rename', patches.get('rename', os.rename)), \
+                patch.object(sys, 'stdout', null), patch.object(sys, 'stderr', null):
+            return s.main(['--kit', OLD, KIT[OLD], '--kit', NEW, KIT[NEW], '--out', str(out)])
+
+    def test_plain(self):
+        root = self.fresh()
+        self.assertEqual(self.run_main(root / 'x'), 0)
+        self.assertEqual([p.name for p in root.iterdir()], ['x'])
+
+    def test_name_taken_during_the_build(self):
+        for kind in ('folder', 'file', 'full'):
+            with self.subTest(kind):
+                root = self.fresh()
+                def during():
+                    (root / 'x').write_text('чужое') if kind == 'file' else (root / 'x').mkdir()
+                    if kind == 'full':
+                        (root / 'x/чужое').write_text('1')
+                    self.was = snapshot(root / 'x')
+                self.assertEqual(self.run_main(root / 'x', during=during), 2)
+                self.assertEqual(snapshot(root / 'x'), self.was)
+                self.assertEqual([p.name for p in root.iterdir()], ['x'])
+
+    def test_failure_at_every_move(self):
+        real = os.rename
+        for stop in range(1, 6):
+            for error in (OSError, KeyboardInterrupt):
+                with self.subTest(stop=stop, error=error.__name__):
+                    root, calls = self.fresh(), []
+                    def rename(a, b):
+                        calls.append(b)
+                        if len(calls) == stop:
+                            raise error
+                        return real(a, b)
+                    self.assertEqual(self.run_main(root / 'x', rename=rename), 3)
+                    self.assertEqual(list(root.iterdir()), [])
+
+    def test_foreign_file_survives(self):
+        """A stranger's file of the same name is neither replaced by a move nor removed by the rollback."""
+        real = os.rename
+        for error in (None, OSError):
+            with self.subTest(error):
+                root = self.fresh()
+                def rename(a, b):
+                    if Path(b) == root / 'x' / s.TASK:
+                        (root / 'x' / s.ANSWERS).write_text('чужое')
+                        if error:
+                            raise error
+                    return real(a, b)
+                self.assertEqual(self.run_main(root / 'x', rename=rename), 3)
+                self.assertEqual({p.name: p.read_text() for p in (root / 'x').iterdir()}, {s.ANSWERS: 'чужое'})
+
+    def test_changed_after_writing_is_not_confirmed(self):
+        root, real = self.fresh(), os.rename
+        def rename(a, b):
+            real(a, b)
+            if Path(b).name == s.MANIFEST and Path(b).parent == root / 'x':
+                (root / 'x' / s.TASK).write_text('другое')
+        self.assertEqual(self.run_main(root / 'x', rename=rename), 3)
+
+    def test_kit_changed_during_the_build(self):
+        root = self.fresh()
+        with patch.dict(KIT, {NEW: str(shutil.copytree(KIT[NEW], root / 'kit'))}):
+            path = root / 'kit/tools/enot-eval/capital.py'
+            self.assertEqual(self.run_main(root / 'x', during=lambda: path.write_bytes(path.read_bytes() + b'\n')), 2)
+        self.assertFalse((root / 'x').exists())
+
+    def test_wrong_expectation_stops_the_sample(self):
+        """The hand-written numbers really judge the reader's answer."""
+        root = self.fresh()
+        rows = list(s.ATTEMPTS)
+        rows[1] = (*rows[1][:3], (s.closed(60, 68, 7), rows[1][3][1]))
+        with open(os.devnull, 'w') as null, patch.object(s, 'ATTEMPTS', tuple(rows)), patch.object(sys, 'stderr', null):
+            self.assertEqual(s.main(['--kit', OLD, KIT[OLD], '--kit', NEW, KIT[NEW], '--out', str(root / 'x')]), 2)
+        self.assertEqual(list(root.iterdir()), [])
+
+
+if __name__ == '__main__':
+    unittest.main(verbosity=2)
~~~~~

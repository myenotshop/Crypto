# HQ-UI01-SCOUT-VERIFIED-EPISODE-VIEW · ответ Светочки

Состояние: **answered**. 28.12.2026.

- Запрос: [ASK №1000](https://github.com/myenotshop/Crypto/pull/1000), автор myenotshop, head `eb38442d97484101258f06f9f88a524f4f275dd1`.
- Рабочая база: `e3e3aa63c084ae1fb8473ddd66a5d452d03b2612`, дерево `2d9cf36c01add1a0661cf9c9a5f6caa8782bb600`.
- Дерево после diff: `ae3e9d2070b43e048a9bf1569e45ab5ecd29e317`.

Для Стаса — теперь можно открыть в браузере сохранённый план одной учебной попытки по её номеру, а потом отдельно её исход. Если запись не подтверждена, вместо экрана будет причина словами, без ложного нуля. Проверено в Linux на придуманных данных; настоящая Windows не проверялась.

## Что появилось

`tools/scout-ui/episode_view.py`, отдельная утилита разработчика. В основной ZIP и единый набор не входит.

~~~sh
python3 -I -B tools/scout-ui/episode_view.py --out НОВЫЙ.html --id ID --phase plan \
  --closed PROFILE 1c77623a80fd95cccd00ab8ef4e0e7ec901e5157=OLD_KIT 8e65772b36f8008a801cc556d2917a1040e536ba=NEW_KIT
~~~

Для исхода — та же команда с `--phase outcome` и другим именем файла.

## Почему архивный HTML можно выводить

1. Закреплённый каталог делает частную копию закрытого профиля и сверяет источник до и после.
2. Штатный `Episodes.read` подошедшей сборки проверяет только указанный ID. Он **заново строит экран из журнала и сравнивает с сохранённым побайтно**. До этого утилита HTML не использует.
3. После этого байты берутся из той же копии.
4. Второй барьер в самой утилите: только статическая разметка из списка разрешённых тегов и атрибутов, исходная политика CSP без скриптов, верная фаза. Три итога на экране исхода должны совпасть с пересчётом `history_money.py`.

Поэтому реконструкция не понадобилась. Результат — **исходные байты плюс одна отмеченная пометка** с ID, версией программы и SHA-256 экранов. Без пометки файл побайтно равен сохранённому, это проверяет тест.

**План не раскрывает исход.** Для фазы `plan` процесс чтения не передаёт утилите ни суммы, ни экран исхода, ни его хеш. Указано только, сохранён ли исход.

**Находка.** В NEW сохранённый экран плана подписан «Эпизод без кода». У попыток №3 и №5 он совпал побайтно. По одной такой странице нельзя понять, чей это план, поэтому ID пишет пометка. SHA-256 экрана плана есть в обеих фазах и показывает оператору их связь.

## Что видно на образце №990

Экземпляр создан `sample_kit.py`; отпечатки сценария `cf23c1c0…` и контрпримера `350d3028…` совпали с прежними.

| Попытка | План | Исход: Енот / лидер оборота / отказ |
|---|---|---|
| №1, OLD | экран | нет экрана: исход ещё не раскрыт |
| №2, OLD | экран | 68−60−2 = **+6** / 65−70−2 = **−7** / 0 |
| №3, NEW | экран | 53−60−2 = **−9** / 82−70−2 = **+10** / 0 |
| №4, NEW | нет экрана: проверенный отказ `QuoteMismatch` | нет экрана: то же |
| №5, NEW | экран | **неизвестен** / **−7** / 0 |
| Контрпример | нет экрана: раскрытие прервано | нет экрана: то же |

Ожидания записаны до первого запуска утилиты по ценам примера. Сам образец и его ответы я уже знала, поэтому слепым предсказанием это не считать.

| Указаны версии | №2 (OLD) | №3 (NEW) |
|---|---|---|
| OLD | открыт | не подтверждён |
| NEW или SAME | не подтверждён | открыт |
| OLD + SAME | открыт | открыт |
| NEW + SAME | не подтверждён | неоднозначно, без экрана и сумм |
| OLD + NEW + SAME | открыт | неоднозначно, без экрана и сумм |

## Проверки

Linux x86_64, Python 3.13.18.

- **Новый `test_episode_view.py`: 19 тестов OK**, четырьмя параллельными частями (6 + 8 + 4 + 1).
- **Подделка со всеми квитанциями.** Экран изменён, затем пересчитаны его список, квитанция этапа и завершающая печать. Структура каталога при этом «целая», но программа чтения отказала. Проверены вставка `<script>`, замена названия и лишний пробел, в плане и в исходе. Та же переподпись без изменения содержимого запись не ломает.
- **Подстановка:** экран исхода другой попытки, весь чужой исход с квитанциями, переименованный ID, потерянные части. Везде отказ в обеих фазах.
- **ID:** неизвестный, пустой, с `..`, с переводом строки, с разметкой и управляющими символами. Неверный ID в ответ не копируется.
- **Назначение:** существующий файл, ссылка в пути, профиль, комплект, рабочая база, образец, `Enot-M1-v01`, временная папка внутри источника. Чужой файл, появившийся в момент публикации, сохранён.
- **Источники:** байты, права и mtime образца и обоих комплектов после всех тестов прежние. Изменение профиля во время чтения даёт отказ.
- **Другие варианты примера** `even`, `mid-gap`, `gap-b`, `gap-both` открываются в обеих сборках. На `even` тест поймал мою ошибку: утилита не знала подпись NEW «0 · сделка» и напрасно отказывала. Исправлено; ноль сделки отличается от «без входа».
- **Чувствительность:** 16 намеренных ошибок, все 16 пойманы.
- **Chromium:** №3 план и №5 исход, у плана также ширина 390. Скриптов 0, внешних запросов нет, горизонтальной прокрутки нет.
- **Соседние наборы OK:** package 7, history_money 17. Остальные не запускались: их файлы не менялись.

## Ограничения

- **Windows, Tk, NTFS и реальный человек не проверены.** Публикация использует жёсткую ссылку, без её поддержки будет отказ.
- Сохранённая страница NEW длинная: до графиков идёт около тридцати строк пояснений. Менять её нельзя, это архив.
- На архивной странице остались слова «запустите reveal» и «Открыть прежний». Пометка говорит, что выполнять их не нужно.
- Готовый HTML сам ничего не доказывает: проверка действительна на момент создания, пометку в файле можно подделать.
- Полностью и согласованно созданную чужую запись утилита от настоящей не отличит: подписи происхождения в профиле нет.
- Подмена плана на побайтно такой же план другой попытки невидима и ничего не меняет на экране.
- Исход, зависящий от способа расчёта или не доказанный программой, не показывается, хотя сама запись может быть цела. В образце таких нет.
- Временная копия профиля создаётся по TMPDIR/TEMP/TMP. Проверки не атомарны, враждебная одновременная подмена папок не поддерживается.
- Все попытки построены на одном примере и ничего не говорят о рынке.

## Хеши и повтор

| Файл | SHA-256 |
|---|---|
| `episode_view.py` | `cf386fa2237d4c874b0e6e2db3e5344c50dc0466f1708cada4ce8b3576319cd6` |
| `test_episode_view.py` | `4681365adeae078e61824ca1548561e1371a513c4614d42fa94d83f87222eb94` |

~~~sh
python3 -B tools/scout-ui/test_episode_view.py OLD_KIT NEW_KIT
~~~

Целиком около двух минут; имена классов `View`, `Changed`, `Inside`, `Places` можно передать последним аргументом и запустить параллельно.

## Diff к базе

Три файла: два новых и раздел в `HISTORY-CATALOG.md`. SHA-256 текста между ограждениями: `aa592d5bda52b11cf1261ef45dbbbe6396e663d948f63e37563d77b631e69e5a`. Применять `git apply`, затем сверить дерево.

~~~~~diff
diff --git a/tools/scout-ui/HISTORY-CATALOG.md b/tools/scout-ui/HISTORY-CATALOG.md
index d98f4af1ef162f8eed0a9f2af704fcf1f456a16c..968d904f624f5dab2c31a5c399e053588a55cd9d 100644
--- a/tools/scout-ui/HISTORY-CATALOG.md
+++ b/tools/scout-ui/HISTORY-CATALOG.md
@@ -189,3 +189,19 @@ ID, время ответов ролей и построенные на них 
 Папка назначения — новая, вне комплектов, рабочей базы, профиля и другого образца, не `Enot-M1-v01`. Временные файлы создаются только рядом с ней, не по TMPDIR/TEMP/TMP. Коды: 0 — готово, 2 — отказ, 3 — запись не удалась или не подтверждена. `SAMPLE.json` переносится последним: папка без него не закончена. После правки `bundle_kit.py` или `history_money.py` обновить `PINNED`.
 
 При публикации образца папки создаются эксклюзивно, файлы присоединяются жёсткими ссылками без замены существующего имени. При отказе удаляются только созданные неизменённые файлы и пустые созданные папки; чужие записи сохраняются. Файловая система без поддержки жёстких ссылок отказывает без готового образца. Использовать отдельную закрытую папку назначения: враждебная одновременная подмена родительских каталогов не является поддерживаемым сценарием. Windows/NTFS ещё не проверена. SAMPLE.json создаётся последним.
+
+## Просмотр одного эпизода
+
+`episode_view.py` — утилита разработчика: сохраняет в новый HTML экран одного подтверждённого эпизода по ID, отдельно план и отдельно исход. В основной ZIP и в единый набор она не входит, сеть не использует.
+
+```sh
+python3 -I -B tools/scout-ui/episode_view.py --out НОВЫЙ.html --id ID --phase plan --closed PROFILE SHA=KIT [SHA=KIT ...]
+python3 -I -B tools/scout-ui/episode_view.py --out ДРУГОЙ.html --id ID --phase outcome --closed PROFILE SHA=KIT [SHA=KIT ...]
+python3 -B tools/scout-ui/test_episode_view.py OLD_KIT NEW_KIT
+```
+
+Каталог копирует закрытый профиль, программа чтения подошедшей сборки проверяет только указанный ID: заново строит экран из журнала и сравнивает его с сохранённым побайтно. Лишь после этого байты берутся из той же копии. Затем утилита ещё раз проверяет, что разметка статическая, экран относится к нужной фазе, а три итога равны пересчёту из проводок.
+
+Результат — сохранённая страница без изменений плюс одна пометка между `<!--enot-view-->` и `<!--/enot-view-->` с ID, версией программы и SHA-256 экранов. Если вырезать пометку вместе с её последним переводом строки, получатся исходные байты. SHA-256 экрана плана есть в обеих фазах и связывает их. На `--phase plan` исход не печатается и в файл не попадает, указано только, сохранён ли он.
+
+Экран и суммы не показываются, если ID нет, запись неполная или изменена, это отказ, исход ещё не раскрыт, ни одна версия не подошла или подошли несколько. Причина пишется словами, это не ноль. Файл создаётся только новый, в существующей папке без ссылок в пути, вне профиля, комплектов, рабочей базы, `Enot-M1-v01` и учебного образца. Временная копия профиля создаётся по TMPDIR/TEMP/TMP. Коды: 0 — готово, 2 — отказ, 3 — запись не удалась. После правки `history_money.py` или `history_page.py` обновить `PINNED`.
diff --git a/tools/scout-ui/episode_view.py b/tools/scout-ui/episode_view.py
new file mode 100644
index 0000000000000000000000000000000000000000..1a7ec5292e5aeea7b118346e10791ee7d07486ba
--- /dev/null
+++ b/tools/scout-ui/episode_view.py
@@ -0,0 +1,255 @@
+"""One saved screen of one confirmed episode: its plan, or separately its outcome.
+
+py -3 -I -B tools/scout-ui/episode_view.py --out NEW.html --id ID --phase plan|outcome --closed PROFILE SHA=KIT [SHA=KIT ...]
+
+The catalog copies the closed profile and lets the matching build read that ID. That reader draws the
+screen again from the journal and compares it byte for byte with the saved one; only then are the saved
+bytes taken from the same private copy. NEW.html is those bytes plus one marked notice, nothing else.
+With --phase plan no part of the outcome is written or printed, only whether one is saved.
+Exit code 0: page written. 2: refused, no file. 3: writing failed.
+Developer tool, not in the ZIP. This file is the trust root, a replaced copy of it is not detected.
+"""
+import sys
+
+if __name__ == '__main__' and not sys.flags.isolated:
+    # Without -I a stray json.py beside this file would run before any check.
+    sys.stderr and sys.stderr.write('Экран не создан. Нужен запуск с ключами -I -B\n')
+    raise SystemExit(2)
+
+import contextlib, io, json, os, re, types
+from hashlib import sha256
+from html import escape
+from html.parser import HTMLParser
+from pathlib import Path
+
+HERE = Path(__file__).resolve().parent
+PINNED = {'history_money.py': '531a4b5928f0a0cbe3df36b2ab062f8feb5b41a5166284ece4611b5e57ee31d4',    # pins the catalog
+          'history_page.py': '5357fb37e375eae674b0fa0df1dc9c103f5d821d2746cc270e8af0dd70db78ad'}     # pins manifest_check
+USAGE = 'Формат команды: episode_view.py --out НОВЫЙ.html --id ID --phase plan|outcome --closed PROFILE SHA=KIT [SHA=KIT ...]'
+BEGIN, END = '<!--enot-view-->', '<!--/enot-view-->\n'
+ANCHOR = '<main>\n<header>'
+CSP = "default-src 'none'; style-src 'unsafe-inline'"
+TAGS = set('''html meta title style main header div h1 h2 h3 strong b br section p small article footer span ul li
+table caption thead tbody tr th td svg g path polyline circle text rect line'''.split())
+ATTRS = set('''lang charset name content http-equiv class viewbox role aria-label scope colspan d stroke stroke-width
+stroke-dasharray stroke-linejoin stroke-linecap fill points cx cy r x y x1 x2 y1 y2 rx width height transform opacity
+font-family font-size font-weight text-anchor data-symbol data-count data-seq data-qty data-ms'''.split())
+
+# Added to the pinned child after store.read(name) succeeded. A plan request replaces the money probe
+# altogether, so the outcome never leaves the reader's process.
+SHOWN = r'''
+    def shown(step, file):
+        screen = folder / step / 'screen'
+        raw, receipt = (screen / file).read_bytes(), json.loads((screen / 'receipts.json').read_bytes())
+        if receipt['files'][file] != app.digest(raw) or receipt['decision'] != checked[0]:
+            raise Blocked('screen')
+        return raw.decode('utf-8')
+    out['plan'] = shown('plan', 'before.html')
+'''
+PLAN = "    checked = store.read(name)\n    out['read'] = 'result' if checked[1] else 'plan'\n" + SHOWN
+OUTCOME = SHOWN + r'''
+    if checked[1]:
+        out.update(outcome=shown('outcome', 'after.html'), pin=checked[0], result=checked[1])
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
+def load(name):
+    """A private module made from exactly the checked bytes."""
+    path = HERE / name
+    try:
+        raw = None if path.is_symlink() or not path.is_file() else path.read_bytes()
+    except OSError:
+        raw = None
+    need(raw is not None and sha256(raw).hexdigest() == PINNED[name], f'Файл программы отсутствует или изменён: {name}')
+    made = types.ModuleType(name[:-3])
+    made.__file__ = str(path)
+    exec(compile(raw, str(path), 'exec'), made.__dict__)
+    made.Refused = Refused
+    return made
+
+
+def parse(args):
+    need(len(args) >= 9 and args[0:7:2] == ['--out', '--id', '--phase', '--closed'], USAGE)
+    # --closed has no value: PROFILE follows it.
+    out, name, phase, home, specs = args[1], args[3], args[5], args[7], args[8:]
+    need(all(x.strip() and not x.startswith('-') for x in (out, home, *specs)), USAGE)
+    need(phase in ('plan', 'outcome'), 'Фаза должна быть plan или outcome')
+    return out, name, phase, home, specs
+
+
+def inside(path, roots):
+    """Is this folder one of the roots or below one? Compared by identity, not by spelling."""
+    return any(os.path.samestat(os.stat(p), os.stat(root)) for p in (path, *path.parents) for root in roots)
+
+
+def place(page, catalog, checker, name, sources, base):
+    """A new .html name in an existing, link-free folder outside everything that is read."""
+    path = Path(name)
+    try:
+        parent = catalog.checked_root(path.parent)
+        need(not inside(parent, [*sources, base]), 'Экран нельзя сохранять внутри профиля, комплекта или папки программы')
+    except (OSError, ValueError):
+        raise Refused('Папка назначения недоступна или путь к ней проходит через ссылку') from None
+    need(not any(p.name.casefold() == 'enot-m1-v01' or os.path.lexists(p / 'SAMPLE.json')
+                 for p in (parent, *parent.parents)),
+         'Экран нельзя сохранять в рабочей папке Enot-M1-v01 или внутри учебного образца')
+    return page.destination(str(parent / path.name), sources, checker.html_name)
+
+
+def observe(money, space, name, phase, home, specs):
+    """One catalog run in which only the wanted episode is read. Return its row, or None."""
+    source = space['CHILD']
+    need(source.count(money.PROBE) == 1, 'В каталоге нет ожидаемой точки чтения')
+    space['CHILD'] = source.replace(money.PROBE, PLAN if phase == 'plan' else money.PROBE + OUTCOME)
+    read, load_kit = space['ask'], space['load_kit']
+
+    def known(spec):
+        sha, data = load_kit(spec)
+        need(data is not None, 'Нужны только опознанные комплекты SHA=KIT')
+        return sha, data
+
+    for spec in specs:
+        known(spec)
+    space['load_kit'] = known
+    space['ask'] = lambda code, copy, other: read(code, copy, other) if other == name else None
+    stream = io.StringIO()
+    with contextlib.redirect_stdout(stream):
+        code = space['main'](home, specs, closed=True)
+    answer = json.loads(stream.getvalue())
+    need(code == 0 and answer['observed_same'] is True, 'Каталог отказал: профиль недоступен или изменился')
+    return next((row for row in answer['episodes'] if row['id'] == name), None)
+
+
+NOT_ZERO = 'Экран и суммы не показаны. Это не ноль и не вывод о результате'
+RECORDS = {'неполная': 'запись неполная, например раскрытие прервано', 'повреждённая': 'запись не совпадает со своими квитанциями',
+           'целая': 'папки целы, но указанные версии программы её не подтвердили', 'неизвестно': 'вид записи не распознан'}
+
+
+def confirmed(money, row, phase):
+    """The answer of the only build that confirmed the record, or the reason why there is none."""
+    need(row is not None, 'Такого ID в этой папке нет. Это не доказывает, что попытки не было')
+    found = money.episode(row)
+    kind, fits = found['evidence'], [k for k in row['kits'] if k['state'] in money.FITS]
+    need(kind != 'ambiguous', 'Запись подтверждают сразу несколько указанных версий, выбрать одну нельзя: '
+         + ', '.join(k['sha'] for k in fits) + f'. {NOT_ZERO}')
+    if kind == 'unconfirmed':
+        need(all(k['raw'] is not None for k in row['kits']), f'Программа чтения не ответила. {NOT_ZERO}')
+        raise Refused(f'Неизвестно: {RECORDS[row["record"]]}. {NOT_ZERO}')
+    got = fits[0]['raw']
+    need(kind != 'refusal', f'Это проверенный отказ ({got["refusal"]}), подтверждённой пары «план и исход» у него нет. '
+         f'{NOT_ZERO}')
+    need(phase == 'plan' or kind == 'result', f'План подтверждён, исход ещё не раскрыт. {NOT_ZERO}')
+    if phase == 'outcome':
+        need(found['detail'] == 'recalculated', f'Проводки не сошлись при пересчёте. {NOT_ZERO}')
+        need(not {'basis_dependent', 'outcome_unproven'} & {a['state'] for a in found['accounts'].values()},
+             f'Исход не доказан или зависит от способа расчёта. {NOT_ZERO}')
+    return got, found
+
+
+# Newer builds say on the card why a known total is zero.
+ZERO = {'closed': '0 · сделка', 'pass': '0 · без входа', 'capital': '0 · мало средств', 'denied': '0 · вход запрещён'}
+
+
+class Static(HTMLParser):
+    """A second barrier: even confirmed bytes are shown only if they are plain static markup."""
+    def __init__(self, text):
+        super().__init__()
+        self.ok, self.policy = True, []
+        self.feed(text)
+        self.close()
+
+    def handle_starttag(self, tag, attrs):
+        given = dict(attrs)
+        self.ok &= tag in TAGS and given.keys() <= ATTRS and len(given) == len(attrs)
+        if 'http-equiv' in given:
+            self.policy.append((given['http-equiv'], given.get('content')))
+
+
+def screen(got, found, phase):
+    """The saved text, checked again here: static, of the right phase, and with the recalculated totals."""
+    text = got[phase]
+    checked = Static(text)
+    need(checked.ok and checked.policy == [('Content-Security-Policy', CSP)] and text.count(ANCHOR) == 1
+         and BEGIN not in text and END not in text, 'Сохранённый экран содержит непредусмотренную разметку')
+    ending = 'Исход не раскрыт' if phase == 'plan' else f'Срез {got["pin"]}<br>Исход {got["result"]}'
+    need(text.count(f'<br>{ending}<br>') == 1, 'Сохранённый экран относится к другой фазе или записи')
+    if phase == 'outcome':
+        totals = re.findall(r'<p class="(?:good|bad)?"><strong>([^<]*)</strong></p>', text)
+        need(len(totals) == 3, 'На сохранённом экране нет трёх итогов')
+        for role, total in zip(('local', 'A', 'B'), totals):
+            state, net = (found['accounts'][role][k] for k in ('state', 'net'))
+            need(total in (('Итог неизвестен',) if net is None else (f'{net:+d} чистыми',) if net
+                           else ('0 чистыми', ZERO.get(state))), 'Итог на сохранённом экране не совпал с пересчётом')
+    return text
+
+
+def notice(name, sha, phase, got):
+    plan = sha256(got['plan'].encode()).hexdigest()
+    rows = [f'Эпизод <b>{escape(name)}</b>. Учебные придуманные цены, не рынок и не сделки.']
+    if phase == 'plan':
+        title = 'Просмотр сохранённого плана'
+        rows += ['Это экран, записанный до исхода. '
+                 + ('Исход этого эпизода сохранён, но в этот файл не входит. Откройте его отдельно.'
+                    if got['read'] == 'result' else 'Исход этого эпизода ещё не раскрыт.'),
+                 f'SHA-256 экрана плана: {plan}']
+    else:
+        title = 'Просмотр сохранённого исхода'
+        rows += ['План и исход подтверждены как одна запись. «Итог неизвестен» не означает ноль.',
+                 f'SHA-256 экрана плана этого эпизода: {plan}',
+                 f'SHA-256 экрана исхода: {sha256(got["outcome"].encode()).hexdigest()}']
+    rows += [f'Подтвердила версия программы {escape(sha)}.',
+             'Ниже сохранённая страница без изменений. Команды и кнопки, которые в ней названы, здесь выполнять не нужно. '
+             'Сам этот файл ничего не доказывает: проверка была только в момент его создания.']
+    return (f'{BEGIN}<section class="alert" style="margin-bottom:12px"><h2>{title}</h2>'
+            + ''.join(f'<p style="overflow-wrap:anywhere">{x}</p>' for x in rows) + f'</section>{END}')
+
+
+def main(args):
+    say = lambda stream, text: getattr(sys, stream) and getattr(sys, stream).write(text + '\n')
+    writing = False
+    try:
+        out, name, phase, home, specs = parse(args)
+        money, page = load('history_money.py'), load('history_page.py')
+        say = page.say
+        checker = page.module('manifest_check', page.checked(HERE / 'manifest_check.py', page.PINNED['manifest_check.py']))
+        space = money.catalog()
+        catalog = types.SimpleNamespace(**space)
+        need(catalog.EPISODE.fullmatch(name), 'ID записан неверно, нужен вид 20260101-120000-0123456789')
+        base = HERE.parent.parent if HERE.parts[-2:] == ('tools', 'scout-ui') else HERE
+        try:
+            root = catalog.checked_root(home)
+            sources = [root, HERE, *(catalog.checked_root(x.partition('=')[2]) for x in specs)]
+            need(not inside(catalog.temp_workspace(root), [*sources, base]), 'Папка временных файлов лежит внутри профиля, комплекта или папки программы')
+        except (OSError, ValueError):
+            raise Refused('Профиль, комплект или папка временных файлов недоступны либо путь к ним проходит через ссылку') from None
+        where = page, catalog, checker, out, sources, base
+        target = place(*where)
+        got, found = confirmed(money, observe(money, space, name, phase, str(root), specs), phase)
+        text = screen(got, found, phase)
+        note = notice(name, found['kit'], phase, got)
+        data = text.replace(ANCHOR, '<main>\n' + note + '<header>').encode('utf-8')
+        need(place(*where) == target, 'Путь назначения изменился во время проверки')
+        writing = True
+        page.publish(target, data)
+    except Refused as error:
+        say('stderr', f'Экран не создан. {error}.')
+        return 2
+    except (Exception, KeyboardInterrupt) as error:
+        say('stderr', f'Экран не {"записан" if writing else "создан"}. Прервано ошибкой {type(error).__name__}.')
+        return 3 if writing else 2
+    say('stdout', f'Экран создан: {target}\nID: {name}\nФаза: {phase}\nВерсия программы: {found["kit"]}\n'
+                  f'SHA-256 сохранённого экрана: {sha256(text.encode()).hexdigest()}\nSHA-256 файла: {sha256(data).hexdigest()}')
+    return 0
+
+
+if __name__ == '__main__':
+    raise SystemExit(main(sys.argv[1:]))
diff --git a/tools/scout-ui/test_episode_view.py b/tools/scout-ui/test_episode_view.py
new file mode 100644
index 0000000000000000000000000000000000000000..0d3300eb55f3adf7c792f7dea5940633a22983a5
--- /dev/null
+++ b/tools/scout-ui/test_episode_view.py
@@ -0,0 +1,376 @@
+"""Saved screen of one episode. Disposable folders, no network.
+
+python3 -B test_episode_view.py OLD_KIT NEW_KIT [unittest names]
+"""
+import contextlib, io, json, os, re, shutil, subprocess, sys, tempfile, unittest
+from hashlib import sha256
+from pathlib import Path
+from unittest.mock import patch
+import episode_view as v
+import sample_kit
+
+OLD = '1c77623a80fd95cccd00ab8ef4e0e7ec901e5157'
+NEW = '8e65772b36f8008a801cc556d2917a1040e536ba'
+SAME = '4aee75359d90ca00f182d3037f091897ee05bd15'
+KIT = {OLD: str(Path(sys.argv[1]).resolve()), NEW: str(Path(sys.argv[2]).resolve())}
+KIT[SAME] = KIT[NEW]
+del sys.argv[1:3]
+TOOL = Path(v.__file__).resolve()
+# By hand from the fixture's prices: exit - entry - 2 fees. None is unknown, not zero.
+TOTALS = {2: (68-60-2, 65-70-2, 0), 3: (53-60-2, 82-70-2, 0), 5: (None, 65-70-2, 0)}
+LEAKS = ('чистыми</strong>', 'Итог неизвестен', 'class="good"', 'class="bad"', 'Зачислено', 'выход 6', 'выход 5', 'выход 8')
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
+def shown(page):
+    """Totals as an operator sees them."""
+    out = []
+    for x in re.findall(r'<p class="\w*"><strong>(.*?)</strong></p>', page):
+        out.append(None if x == 'Итог неизвестен' else int(x.split()[0]))
+    return tuple(out)
+
+
+class Base(unittest.TestCase):
+    @classmethod
+    def setUpClass(cls):
+        tmp = tempfile.TemporaryDirectory()
+        cls.addClassCleanup(tmp.cleanup)
+        cls.root = Path(tmp.name).resolve()
+        cls.sample = cls.root / 'sample'
+        done = subprocess.run([sys.executable, '-I', '-B', str(TOOL.with_name('sample_kit.py')), '--kit', OLD, KIT[OLD],
+                               '--kit', NEW, KIT[NEW], '--out', str(cls.sample)], capture_output=True, text=True)
+        assert done.returncode == 0, done.stderr
+        info = json.loads((cls.sample / 'SAMPLE.json').read_text('utf-8'))
+        cls.ids = {x['n']: x['id'] for x in info['attempts']}
+        cls.home, cls.counter = cls.sample / 'Учебная история', cls.sample / 'Контрпример'
+        cls.counter_id = info['counterexample']['id']
+        cls.was = snapshot(cls.sample), {k: snapshot(Path(KIT[k])) for k in (OLD, NEW)}
+
+    @classmethod
+    def tearDownClass(cls):
+        assert cls.was == (snapshot(cls.sample), {k: snapshot(Path(KIT[k])) for k in (OLD, NEW)}), 'A source changed'
+
+    def fresh(self):
+        return Path(tempfile.mkdtemp(dir=self.root))
+
+    def args(self, out, name, phase, home=None, kits=(OLD, NEW)):
+        return ['--out', str(out), '--id', name, '--phase', phase, '--closed', str(home or self.home),
+                *(f'{k}={KIT[k]}' for k in kits)]
+
+    def run_tool(self, args, flags=('-I', '-B'), script=TOOL, **env):
+        r = subprocess.run([sys.executable, *flags, str(script), *args], capture_output=True, text=True, env={**os.environ, **env})
+        return r.returncode, r.stdout, r.stderr
+
+    def good(self, name, phase, home=None, kits=(OLD, NEW)):
+        out = self.fresh() / 'view.html'
+        code, said, err = self.run_tool(self.args(out, name, phase, home, kits))
+        self.assertEqual((code, err), (0, ''))
+        self.assertEqual([p.name for p in out.parent.iterdir()], ['view.html'])
+        raw = out.read_bytes()
+        self.assertIn(sha256(raw).hexdigest(), said)
+        return raw.decode(), said
+
+    def bad(self, name, phase, reason, home=None, kits=(OLD, NEW)):
+        folder = self.fresh()
+        code, said, err = self.run_tool(self.args(folder / 'view.html', name, phase, home, kits))
+        self.assertEqual((code, said, list(folder.iterdir())), (2, '', []))
+        self.assertIn(reason, err)
+        self.assertNotRegex(err, r'[+−-]\d+ чистыми|Traceback')
+        return err
+
+
+class View(Base):
+    def saved(self, name, phase):
+        return (self.home / 'sessions' / name / phase / 'screen' / dict(plan='before.html', outcome='after.html')[phase]).read_bytes()
+
+    def test_every_attempt(self):
+        for n, name in self.ids.items():
+            for phase in ('plan', 'outcome'):
+                with self.subTest(n=n, phase=phase):
+                    if n == 4:
+                        self.assertIn('Это не ноль', self.bad(name, phase, 'проверенный отказ (QuoteMismatch)'))
+                        continue
+                    if (n, phase) == (1, 'outcome'):
+                        self.assertIn('Это не ноль', self.bad(name, phase, 'исход ещё не раскрыт'))
+                        continue
+                    page, said = self.good(name, phase)
+                    # Exactly the saved bytes plus the marked notice.
+                    a, b = page.index(v.BEGIN), page.index(v.END) + len(v.END)
+                    self.assertEqual((page[:a] + page[b:]).encode(), self.saved(name, phase))
+                    self.assertIn(f'<b>{name}</b>', page[a:b])
+                    self.assertIn(sha256(self.saved(name, 'plan')).hexdigest(), page[a:b])      # the link between phases
+                    self.assertIn(OLD if n < 3 else NEW, page[a:b])
+                    self.assertEqual(shown(page), TOTALS[n] if phase == 'outcome' else ())
+                    if phase == 'plan':
+                        self.assertIn('ещё не раскрыт' if n == 1 else 'в этот файл не входит', page[a:b])
+                        for leak in LEAKS:
+                            self.assertNotIn(leak, page + said)
+                        if n != 1:
+                            for text in (sha256(self.saved(name, 'outcome')).hexdigest(),
+                                         json.loads((self.home / 'receipts' / name / 'outcome').read_bytes())[1]):
+                                self.assertNotIn(text[:12], page + said)
+
+    def test_interrupted_disclosure(self):
+        for phase in ('plan', 'outcome'):
+            self.assertIn('Это не ноль', self.bad(self.counter_id, phase, 'раскрытие прервано', self.counter))
+
+    def test_versions(self):
+        """Which kits open attempts 2 (OLD) and 3 (NEW)."""
+        for kits, old, new in (((OLD,), OLD, None), ((NEW,), None, NEW), ((SAME,), None, SAME), ((OLD, SAME), OLD, SAME),
+                               ((NEW, SAME), None, 'twins'), ((OLD, NEW, SAME), OLD, 'twins'), ((NEW, NEW), None, NEW)):
+            for n, who in ((2, old), (3, new)):
+                for phase in ('plan', 'outcome'):
+                    with self.subTest(kits=kits, n=n, phase=phase):
+                        if who in KIT:
+                            self.assertIn(who, self.good(self.ids[n], phase, kits=kits)[0])
+                        else:
+                            self.bad(self.ids[n], phase, 'сразу несколько' if who else 'не подтвердили', kits=kits)
+
+    def test_ids(self):
+        for name in ('20200101-000000-0123456789',):
+            self.bad(name, 'plan', 'Такого ID в этой папке нет')
+        for name in ('', '..', '../' + self.ids[2], self.ids[2] + '/', self.ids[2] + '\n', self.ids[2].upper() + 'A', '<script>', '\x1b[31m'):
+            self.assertNotIn('\x1b', self.bad(name, 'plan', 'ID записан неверно'))
+        self.bad(self.ids[2], 'both', 'Фаза должна быть')
+
+    def test_other_registered_variants(self):
+        home = self.fresh() / 'home'
+        want = {'even': (68-60-2, 72-70-2, 0), 'mid-gap': (68-60-2, 65-70-2, 0), 'gap-b': (68-60-2, None, 0), 'gap-both': (None, None, 0)}
+        for sha in (OLD, NEW):
+            for variant, totals in want.items():
+                with self.subTest(sha=sha[:8], variant=variant):
+                    name = sample_kit.make(Path(KIT[sha]), home, variant, self.root)
+                    self.assertEqual(shown(self.good(name, 'outcome', home)[0]), totals)
+                    self.assertEqual(shown(self.good(name, 'plan', home)[0]), ())
+
+
+class Changed(Base):
+    def copy(self):
+        return Path(shutil.copytree(self.home, self.fresh() / 'home'))
+
+    def reseal(self, home, name, step, screen=True):
+        """Forge every digest that can be recomputed without the program: screen list, receipt, final seal."""
+        catalog = v.types.SimpleNamespace(**v.load('history_money.py').catalog())
+        stage, receipt = home / 'sessions' / name / step, home / 'receipts' / name / step
+        if screen:
+            path = stage / 'screen/receipts.json'
+            rows = json.loads(path.read_bytes())
+            rows['files'] = {f: sha256((stage / 'screen' / f).read_bytes()).hexdigest() for f in rows['files']}
+            path.write_bytes((json.dumps(rows, sort_keys=True, indent=2) + '\n').encode())
+        row = json.loads(receipt.read_bytes())
+        row[2] = catalog.tree(stage)
+        receipt.write_bytes(catalog.canon(row))
+        if step == 'outcome':
+            started = home / 'receipts' / name / 'started'
+            (home / 'disclosures' / name / 'complete').write_bytes((b'started\n' if started.exists() else b'') + receipt.read_bytes())
+        self.assertEqual(catalog.integrity(home, name)[0], 'целая')      # the structure alone looks perfect
+
+    def test_reseal_is_a_real_forgery(self):
+        """Resealing unchanged files keeps the episode readable, so the refusals below are about the content."""
+        for n in (2, 3):
+            home = self.copy()
+            self.reseal(home, self.ids[n], 'plan')
+            self.reseal(home, self.ids[n], 'outcome')
+            self.good(self.ids[n], 'outcome', home)
+
+    def test_changed_screen(self):
+        for n in (2, 3):
+            for step, file in (('plan', 'before.html'), ('outcome', 'after.html')):
+                for old, new in (('</main>', '<script>alert(1)</script></main>'), ('TEST-A#1', 'TEST-X#1'), ('</main>', ' </main>')):
+                    for forged in (False, True):
+                        with self.subTest(n=n, step=step, new=new, forged=forged):
+                            home = self.copy()
+                            path = home / 'sessions' / self.ids[n] / step / 'screen' / file
+                            path.write_bytes(path.read_bytes().replace(old.encode(), new.encode(), 1))
+                            if forged:
+                                self.reseal(home, self.ids[n], step)
+                            for phase in ('plan', 'outcome'):
+                                self.bad(self.ids[n], phase, 'Неизвестно: ' + ('папки целы' if forged else 'запись не совпадает'), home)
+
+    def test_foreign_screen(self):
+        for a, b in ((3, 5), (5, 3), (2, 3), (3, 2)):
+            with self.subTest(a=a, b=b):
+                home = self.copy()
+                screen = home / 'sessions' / self.ids[a] / 'outcome/screen'
+                shutil.rmtree(screen)
+                shutil.copytree(home / 'sessions' / self.ids[b] / 'outcome/screen', screen)
+                self.reseal(home, self.ids[a], 'outcome', screen=False)
+                for phase in ('plan', 'outcome'):
+                    self.bad(self.ids[a], phase, 'папки целы', home)
+
+    def test_foreign_outcome(self):
+        """The whole outcome of attempt 5 with its receipts under the ID of attempt 3."""
+        home, a, b = self.copy(), self.ids[3], self.ids[5]
+        for section, step in (('sessions', 'outcome'), ('receipts', 'outcome'), ('disclosures', '')):
+            target, source = home / section / a / step, home / section / b / step
+            shutil.rmtree(target) if target.is_dir() else target.unlink()
+            shutil.copytree(source, target) if source.is_dir() else shutil.copy2(source, target)
+        for phase in ('plan', 'outcome'):
+            self.bad(a, phase, 'запись не совпадает', home)
+
+    def test_renamed_episode_and_lost_parts(self):
+        home, other = self.copy(), '20200101-000000-0123456789'
+        for section in ('sessions', 'receipts', 'disclosures'):
+            (home / section / self.ids[3]).rename(home / section / other)
+        self.bad(other, 'plan', 'Неизвестно', home)
+        for part in ('sessions/%s/outcome', 'receipts/%s/outcome', 'disclosures/%s', 'receipts/%s/plan'):
+            home = self.copy()
+            path = home / (part % self.ids[3])
+            shutil.rmtree(path) if path.is_dir() else path.unlink()
+            for phase in ('plan', 'outcome'):
+                with self.subTest(part=part, phase=phase):
+                    self.bad(self.ids[3], phase, 'Неизвестно', home)
+
+    def test_damaged_neighbour_does_not_matter(self):
+        home = self.copy()
+        (home / 'receipts' / self.ids[5] / 'plan').write_bytes(b'{')
+        self.assertEqual(shown(self.good(self.ids[3], 'outcome', home)[0]), TOTALS[3])
+
+
+class Inside(Base):
+    """In-process: moments and answers that cannot be arranged from outside."""
+    def main(self, out, name=None, phase='outcome', home=None):
+        err, said = io.StringIO(), io.StringIO()
+        err.reconfigure = said.reconfigure = lambda **k: None
+        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(said):
+            code = v.main(self.args(out, name or self.ids[3], phase, home))
+        return code, said.getvalue(), err.getvalue()
+
+    def test_profile_or_kit_changes_during_the_run(self):
+        home = Path(shutil.copytree(self.home, self.fresh() / 'home'))
+        out, real = self.fresh() / 'x.html', subprocess.run
+        def run(*a, **k):
+            (home / 'receipts' / self.ids[1] / 'plan').touch()
+            return real(*a, **k)
+        with patch.object(subprocess, 'run', run):
+            code, said, err = self.main(out, home=home)
+        self.assertEqual((code, said, out.exists()), (2, '', False))
+        self.assertIn('изменился', err)
+
+    def test_name_taken_at_the_last_moment(self):
+        out, real = self.fresh() / 'x.html', os.link
+        def link(a, b, **k):
+            Path(b).write_bytes(b'foreign')
+            return real(a, b, **k)
+        with patch.object(os, 'link', link):
+            self.assertEqual(self.main(out)[0], 3)
+        self.assertEqual([(p.name, p.read_bytes()) for p in out.parent.iterdir()], [('x.html', b'foreign')])
+
+    def test_only_the_wanted_episode_is_read(self):
+        asked, real = [], subprocess.run
+        def run(cmd, *a, **k):
+            asked.append(cmd[-1])
+            return real(cmd, *a, **k)
+        with patch.object(subprocess, 'run', run):
+            self.assertEqual(self.main(self.fresh() / 'x.html')[0], 0)
+        self.assertEqual(asked, [self.ids[3]] * 2)      # one read per kit
+
+    def test_plan_reader_hands_over_nothing_of_the_outcome(self):
+        answers, real = [], subprocess.run
+        def run(*a, **k):
+            answers.append(real(*a, **k))
+            return answers[-1]
+        with patch.object(subprocess, 'run', run):
+            self.assertEqual(self.main(self.fresh() / 'x.html', phase='plan')[0], 0)
+        keys = [json.loads(a.stdout).keys() - set('registration read reason refusal future writes'.split()) for a in answers]
+        self.assertEqual(keys, [set(), {'plan'}])
+
+    def test_second_barrier(self):
+        """Markup and totals are judged again even when the reader has confirmed the bytes."""
+        account = lambda net, state='closed': dict(net=net, state=state)
+        found = dict(accounts=dict(local=account(-9), A=account(10), B=account(0, 'pass')))
+        text = (self.home / 'sessions' / self.ids[3] / 'outcome/screen/after.html').read_bytes().decode()
+        row = json.loads((self.home / 'receipts' / self.ids[3] / 'outcome').read_bytes())
+        got = dict(outcome=text, pin=row[0], result=row[1])
+        self.assertEqual(v.screen(got, found, 'outcome'), text)
+        for bad in ('<script>1</script>', '<img src=x>', '<p onclick=x>', '<a href="http://x">', '<iframe>', '<svg><script/></svg>',
+                    '<p style="x">', '<meta http-equiv="refresh" content="0">', '<main>\n<header>', v.BEGIN, '<p class=a class=b>',
+                    '<foreignobject>', '<link>', '<form>'):
+            with self.subTest(bad=bad), self.assertRaisesRegex(v.Refused, 'разметку'):
+                v.screen(dict(got, outcome=text.replace('</main>', bad + '</main>')), found, 'outcome')
+        self.assertEqual(v.screen(dict(got, outcome=text.replace('</main>', '&lt;script&gt;</main>')), found, 'outcome').count('&lt;script'), 1)
+        with self.assertRaisesRegex(v.Refused, 'разметку'):
+            v.screen(dict(got, outcome=text.replace(v.CSP, v.CSP + "; script-src 'unsafe-inline'")), found, 'outcome')
+        for role, net in (('local', None), ('local', 9), ('A', -10), ('B', None), ('local', 0)):
+            wrong = dict(accounts={**found['accounts'], role: account(net)})
+            with self.subTest(role=role, net=net), self.assertRaisesRegex(v.Refused, 'не совпал с пересчётом'):
+                v.screen(got, wrong, 'outcome')
+        wrong = dict(accounts={**found['accounts'], 'B': account(0, 'closed')})     # a trade with zero is not "no entry"
+        with self.assertRaisesRegex(v.Refused, 'не совпал с пересчётом'):
+            v.screen(got, wrong, 'outcome')
+        for key in ('pin', 'result'):
+            with self.assertRaisesRegex(v.Refused, 'другой фазе'):
+                v.screen({**got, key: '0' * 64}, found, 'outcome')
+        with self.assertRaisesRegex(v.Refused, 'другой фазе'):
+            v.screen(dict(plan=text), None, 'plan')
+
+    def test_notice_escapes(self):
+        note = v.notice('<b>&"', '<script>', 'plan', dict(plan='', read='plan'))
+        self.assertNotIn('<script>', note)
+        self.assertIn('&lt;b&gt;&amp;&quot;', note)
+
+
+class Places(Base):
+    def test_destination(self):
+        kits, name = (OLD, NEW), self.ids[2]
+        free = self.fresh()
+        (free / 'real').mkdir()
+        (free / 'link').symlink_to(free / 'real')
+        (free / 'busy.html').write_bytes(b'mine')
+        (free / 'dangling.html').symlink_to(free / 'nowhere')
+        (free / 'Enot-M1-v01/sub').mkdir(parents=True)
+        home = Path(shutil.copytree(self.home, free / 'home'))
+        kit = Path(shutil.copytree(KIT[OLD], free / 'kit'))
+        was = snapshot(free)
+        for out, reason in ((free / 'busy.html', 'уже есть'), (free / 'dangling.html', 'уже есть'), (free / 'link/x.html', 'через ссылку'),
+                            (free / 'link/../x.html', 'через ссылку'), (free / 'no/x.html', 'через ссылку'), (free / 'x.txt', '.html'),
+                            (home / 'x.html', 'внутри'), (home / 'sessions/x.html', 'внутри'), (home / '../home/receipts/x.html', 'внутри'),
+                            (kit / 'tools/x.html', 'внутри'), (TOOL.parent / 'x.html', 'внутри'), (TOOL.parent.parent.parent / 'x.html', 'внутри'),
+                            (free / 'Enot-M1-v01/sub/x.html', 'Enot-M1-v01'), (self.sample / 'x.html', 'образца')):
+            with self.subTest(out=str(out)):
+                code, said, err = self.run_tool([*self.args(out, name, 'plan', home, ()), f'{OLD}={kit}', f'{NEW}={KIT[NEW]}'])
+                self.assertEqual((code, said), (2, ''))
+                self.assertIn(reason, err)
+        for temp in (home, kit):
+            code, _, err = self.run_tool([*self.args(free / 'x.html', name, 'plan', home, ()), f'{OLD}={kit}'], TMPDIR=str(temp))
+            self.assertEqual(code, 2)
+        (free / 'alias').symlink_to(home)
+        code, _, err = self.run_tool(self.args(free / 'x.html', name, 'plan', free / 'alias'))
+        self.assertEqual(code, 2)
+        self.assertIn('через ссылку', err)
+        (free / 'alias').unlink()
+        os.utime(free, ns=(was['.'][1], was['.'][1]))
+        self.assertEqual(snapshot(free), was)
+
+    def test_command_and_programs(self):
+        out = self.fresh() / 'x.html'
+        args = self.args(out, self.ids[2], 'plan')
+        i = args.index('--closed')
+        for bad in (args[:i] + args[i+1:], args[:i+2], [], ['--help'], args + ['-x']):
+            code, said, err = self.run_tool(bad)
+            self.assertEqual((code, said), (2, ''))
+            self.assertIn('Формат команды', err)
+        self.assertIn('-I -B', self.run_tool(args, flags=('-B',))[2])
+        code, _, err = self.run_tool([*args[:i+2], f'{OLD}={KIT[NEW]}'])
+        self.assertEqual(code, 2)
+        self.assertIn('опознанные комплекты', err)
+        for changed in ('history_money.py', 'history_page.py', 'history_catalog.py', 'manifest_check.py'):
+            folder = self.fresh()
+            for name in ('episode_view.py', 'history_money.py', 'history_page.py', 'history_catalog.py', 'manifest_check.py'):
+                shutil.copy2(TOOL.with_name(name), folder / name)
+            with open(folder / changed, 'ab') as f:
+                f.write(b'\n')
+            self.assertEqual(self.run_tool(args, script=folder / 'episode_view.py')[0], 2, changed)
+        self.assertFalse(out.exists())
+
+
+if __name__ == '__main__':
+    unittest.main(verbosity=2)
~~~~~

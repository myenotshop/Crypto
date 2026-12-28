# HQ-UI01-SCOUT-COST-HISTORY-REPORT · ответ Светочки

Состояние: **answered**. 28.12.2026.

- Запрос: [ASK №939](https://github.com/myenotshop/Crypto/pull/939), автор myenotshop, head `d8d2d4e9b821112c703825046012d43541d2865f`.
- Рабочая база: `324a357326ed62896a314d82f92a37b4afdcc026`, дерево `e6636dc0644ea548abaa2c114efba5ef3da3454b` (сверено).
- Независимость: решение для этой задачи не видела. До выбора прочитала итог и продолжение №933, где план описан одной фразой: один отчёт, один проход, без сложения вариантов.

Для Стаса — теперь одна страница показывает все видимые учебные попытки и деньги там, где они доказаны: вход, выход, комиссии и итог после комиссий. Где исход неизвестен, написано «неизвестно», а не ноль. Проверено только на синтетике, в продукт не внесено.

## Решение

Новый лабораторный файл `history_cost_report.py`. Каталог, `history_money.py`, `history_report.py`, `history_page.py`, 35 модулей reader, формат эпизода, риск, UI и ZIP не изменены.

1. **Один проход.** Каталог запускается один раз. Его ответ сохраняется в памяти, и из этого же текста строятся и счётчики, и детализация расходов. Каждый ID читается каждым reader один раз.
2. **Две проверки одного ответа.** Счётчики и категории проверяет прежний `history_report.check`. Деньги пересчитывает прежний `history_money`. Затем построчно сверяются порядок, ID, категория и SHA комплекта.
3. **Повторная проверка чисел перед показом.** Точный состав полей, целые типы, единица, `gross = exit - entry`, сумма комиссий, `net = gross - fees`.
4. **Исполняются закреплённые байты.** SHA-256 трёх программ записаны в новом файле, каталог закреплён в `history_money.py`.

Рассмотренный вариант: запустить каталог и `history_money.py` отдельно и соединить по ID. Отклонён, потому что это два снимка. Одинаковые ID не доказывают одинаковое состояние.

| Ситуация | Что на странице |
|---|---|
| Подтверждённый результат | три отдельных столбца: local, A, B |
| Нет цены выхода, запрет выхода, исход не доказан, итог зависит от метода | «неизвестно» во всех строках этого варианта, причина |
| Проводки одной записи не сошлись | «Деньги неизвестны» в её строке |
| План, отказ, неоднозначность, нет подтверждения | категория и основание, денег нет |
| Противоречие каталога и детализации, чужая единица, лишнее поле, нецелое число, изменение источника, молчание reader | отказ целиком, код 2, без счётчиков и чисел |

Посторонние и системные объекты посчитаны по разделам, имена не показаны. Общей суммы нет. Страница без скриптов и внешних ресурсов, с CSP `default-src 'none'`, текст экранирован.

## Проверки

Python 3.13, Linux. Reader `1c77623a80fd95cccd00ab8ef4e0e7ec901e5157` и `8e65772b36f8008a801cc556d2917a1040e536ba`.

- **Новый набор: 14 тестов, OK**, в том числе на чистой базе после применения diff.
- **Смешанный профиль, 14 попыток, два reader:** планы 2, результаты 9, отказы 2, неоднозначные 0, не подтверждены 1. Ожидаемые цены взяты из таблицы, выписанной вручную из ленты для №933. Пример: local 60 → 68, комиссии 1+1, итог 6; A 70 → 65, итог −7; B без покупки, 0.
- **Неоднозначность:** с третьим SHA `4aee75359d90ca00f182d3037f091897ee05bd15` получилось 1 / 3 / 0 / 9 / 1, все спорные записи без денег.
- **Один проход:** число запусков reader на каждый ID равно числу комплектов. Сканов источника два: с копированием и закрывающая сверка.
- **Источник:** профиль до и после совпал, включая время изменения. Счётчики открытия будущего и записи равны 0 во всех ответах reader.
- **Два снимка:** между запусками потеряно раскрытие, ID те же. Соединение отвергнуто в обе стороны.
- **Противоречия:** 33 искажения детализации и 11 искажений ответа каталога, все отвергнуты.
- **Чувствительность:** 17 намеренных ошибок в программе, все пойманы. Из них 13 проверены до последней правки вёрстки, 4 после неё.
- **Прежние наборы** (их файлы не менялись): money 17, catalog 5, report 14, compare 21, page 9, все OK. Остальные наборы UI не запускались.
- **Вид в Chromium** на ширине 1200 и 390. Первый вариант таблицы прятал итог за правым краем, поэтому варианты перенесены в столбцы.

## Ограничения

- Все пять ненулевых категорий сразу на реальном прогоне не получены. С двумя reader нет неоднозначных. Третий SHA имеет тот же движок, что `8e65772b…`, и делает неоднозначными все его записи, включая отказы. Пять категорий вместе проверены на ответе, где одна строка взята из второго прогона.
- `--closed` остаётся обещанием пользователя. Копия не мгновенная, изменение с возвратом между двумя сканами не видно.
- Согласованную подделку всего профиля отчёт не отличит. Сохранённый HTML ничего не доказывает.
- Файл отчёта создаёт оболочка. Если указать его внутри профиля, запись в профиль сделает она. Программа этого не проверяет.
- Все попытки используют один пример. Повторы не статистика, а число раскрытой попытки подсказывает исход соседнего плана. Это написано на странице.
- Итог только после комиссий. Funding, спред и проскальзывание не моделировались.
- Windows, NTFS, настоящий профиль и реальный рынок не проверялись. При CRLF закреплённые SHA не совпадут, будет отказ.
- Расход квоты из этого запуска не виден. Новые ASK, доплаты и повторные запуски не использовались.

## Воспроизведение

Ниже полный diff от точной базы. SHA-256 файла `r.patch`: `4214535d37902b39f8900536c4523824c66b67c6661c8b6e66fa5de239c52f48`. SHA-256 `history_cost_report.py`: `3394bc7764d02924425a03cbd00ee22ea006e01cc4348f7380b6837c30361450`.

~~~sh
git fetch origin enot-ui01-cost-detail-ack933
git worktree add --detach ../cost 324a357326ed62896a314d82f92a37b4afdcc026
sed -n '/^~~~~~diff$/,/^~~~~~$/p' "обсуждения/обмен/HQ-UI01-SCOUT-COST-HISTORY-REPORT-ответ.md" | sed '1d;$d' > r.patch
sha256sum r.patch && git -C ../cost apply "$PWD/r.patch"
# OLD_KIT и NEW_KIT: git archive SHA tools/enot-eval tools/brain02, распакованный в отдельную папку
cd ../cost && python3 -B tools/scout-ui/test_history_cost_report.py OLD_KIT NEW_KIT
python3 -I -B tools/scout-ui/history_cost_report.py --closed PROFILE SHA=KIT [SHA=KIT ...] > REPORT.html
~~~

~~~~~diff
diff --git a/tools/scout-ui/HISTORY-CATALOG.md b/tools/scout-ui/HISTORY-CATALOG.md
index 83a78b9..f84c599 100644
--- a/tools/scout-ui/HISTORY-CATALOG.md
+++ b/tools/scout-ui/HISTORY-CATALOG.md
@@ -98,3 +98,14 @@ python3 -B tools/scout-ui/test_history_money.py OLD_KIT NEW_KIT
 Числа есть только при `evidence:result` и `detail:recalculated`: вход, выход, `gross`, комиссии по сторонам, `net`. Они пересчитаны из проводок заново: `gross = exit - entry`, `net = gross - fees.total`. Единица — условная целая, не валюта. `local`, `A` и `B` — варианты одного решения с отдельными счетами, складывать их нельзя. Состояния `missing_exit`, `withheld`, `outcome_unproven` и `basis_dependent` (вариант с резервом даёт другой итог или не рассчитан) не содержат чисел. `other_costs` со значениями null означает «не моделировалось», а не ноль. План, отказ, неоднозначность и неподтверждённая запись дают `accounts:null`. Код 2 — без списка. После правки `history_catalog.py` обновить его SHA-256 в `history_money.py`.
 
 Уточнение проверки: совпадение только net/fees не доказывает те же цены и инструмент. Сверяются также исполненные проводки входа и выхода каждого варианта резерва (ключ, остатки, цены, комиссии); некорректный остаток или противоречивый пропуск отвергается. Повторная проверка комплекта при чтении каталога обязательна и для пустого профиля.
+
+## Один отчёт: все попытки и доказанные деньги (лаборатория, не в ZIP)
+
+`history_cost_report.py` за один проход каталога собирает страницу с пятью счётчиками, состоянием папок, каждой видимой попыткой и деньгами по контракту `enot-scout-cost-detail/1`.
+
+```sh
+python3 -I -B tools/scout-ui/history_cost_report.py --closed PROFILE SHA=KIT [SHA=KIT ...] > REPORT.html
+python3 -B tools/scout-ui/test_history_cost_report.py OLD_KIT NEW_KIT
+```
+
+`REPORT.html` указывать вне профиля и комплектов: файл создаёт оболочка до запуска программы. Доверять странице только при коде 0. Код 2 — отказ без счётчиков и чисел, код 3 — страница не записана целиком. Несошедшиеся проводки одной записи дают «Деньги неизвестны» в её строке. Противоречие между каталогом и детализацией или молчание reader отменяет весь отчёт. После правки `history_money.py`, `history_report.py` или `history_page.py` обновить их SHA-256 в `history_cost_report.py`.
diff --git a/tools/scout-ui/history_cost_report.py b/tools/scout-ui/history_cost_report.py
new file mode 100644
index 0000000..2bf0261
--- /dev/null
+++ b/tools/scout-ui/history_cost_report.py
@@ -0,0 +1,240 @@
+"""One readable page: every visible attempt, and money only where it is proven. Laboratory tool, not in the ZIP.
+
+python3 -I -B history_cost_report.py --closed PROFILE SHA=KIT [SHA=KIT ...] > REPORT.html
+
+One catalog run feeds both the counts and the cost detail: one snapshot, one read per ID and kit.
+Keep REPORT.html outside PROFILE, the shell creates it before this program starts.
+Exit code 0: report. 2: a refusal page with no counts and no numbers. 3: the page was not written completely.
+"""
+import contextlib, io, json, sys, types
+from hashlib import sha256
+from pathlib import Path
+
+PINNED = {
+    'history_money.py': '531a4b5928f0a0cbe3df36b2ab062f8feb5b41a5166284ece4611b5e57ee31d4',   # pins the catalog
+    'history_report.py': 'b74cc0240ea75aa2cd45977b13b138610a0d265b58ad896824bcb276a128815c',
+    'history_page.py': 'aa2b735864ce94c1f97d4bd08554cbf507960c8bc02854a68bf1e570324d0065'}
+USAGE = 'Формат команды: history_cost_report.py --closed PROFILE SHA=KIT [SHA=KIT ...]'
+CONTRACT = 'enot-scout-cost-detail/1'
+UNITS = dict(money='synthetic_integer_unit', quantity='one_synthetic_unit', real_currency=None)
+OTHER = dict(funding=None, spread=None, slippage=None, state='not_modelled')
+ROLES = {'local': 'Енот', 'A': 'Лидер оборота', 'B': 'Полный отказ'}
+TRADED = {'closed': 'Позиция закрыта'}
+IDLE = {'pass': 'Без покупки', 'capital': 'Не хватило свободных денег, покупки не было',
+        'denied': 'Вход не разрешён, покупки не было'}
+UNKNOWN = {'missing_exit': 'нет подтверждённой цены выхода', 'withheld': 'выход запрещён, позиция могла остаться',
+           'outcome_unproven': 'исход не доказан', 'basis_dependent': 'итог зависит от способа расчёта'}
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
+def pinned(name, **given):
+    """A private module made from exactly the checked bytes."""
+    path = Path(__file__).resolve().with_name(name)
+    raw = path.read_bytes()
+    need(sha256(raw).hexdigest() == PINNED[name], f'Файл программы изменён: {name}')
+    made = types.ModuleType(name[:-3])
+    made.__dict__.update(given, __file__=str(path))
+    exec(compile(raw, str(path), 'exec'), made.__dict__)
+    return made
+
+
+def observe(home, specs):
+    """Run the catalog once. Return its rules, its exact answer and the cost detail made from that same answer."""
+    money = pinned('history_money.py')
+    space, seen = money.catalog(), []
+    real = space['main']
+
+    def once(*args, **kwargs):
+        stream = io.StringIO()
+        with contextlib.redirect_stdout(stream):
+            code = real(*args, **kwargs)
+        seen.append(stream.getvalue())
+        sys.stdout.write(seen[-1])      # history_money parses the very same text
+        return code
+
+    space['main'] = once
+    money.catalog = lambda: space
+    try:
+        cost = dict(contract=money.CONTRACT, synthetic=True, units=money.UNITS, basis='retrospective',
+                    limit=money.LIMIT, **money.run(home, specs))
+    except money.Refused as error:
+        raise Refused(str(error)) from None
+    need(len(seen) == 1, 'Каталог должен был выполниться ровно один раз')
+    return types.SimpleNamespace(**space), seen[0], cost
+
+
+def shape(value, keys):
+    need(type(value) is dict and value.keys() == set(keys.split()), 'Детализация расходов: состав полей не по схеме')
+    return value
+
+
+def same(value, expected):
+    """Equality that also tells 0 from False and 1 from 1.0."""
+    return json.dumps(value, sort_keys=True) == json.dumps(expected, sort_keys=True)
+
+
+def account(a):
+    """Check one account of the contract again. A contradiction refuses the whole page."""
+    shape(a, 'state entry exit gross fees other_costs net')
+    state, numbers = a['state'], [a[k] for k in ('entry', 'exit', 'gross', 'fees', 'other_costs', 'net')]
+    need(type(state) is str and state in {**TRADED, **IDLE, **UNKNOWN}, 'Детализация расходов: незнакомое состояние счёта')
+    if state in UNKNOWN:
+        need(numbers == [None] * 6, 'Детализация расходов: неизвестный исход содержит числа')
+        return
+    fees = shape(a['fees'], 'entry exit total')
+    need(same(a['other_costs'], OTHER), 'Детализация расходов: незнакомые прочие расходы')
+    traded = [a['entry'], a['exit']] if state in TRADED else []
+    need(all(type(x) is int for x in (*traded, a['gross'], a['net'], *fees.values())),
+         'Детализация расходов: число не целое')
+    if traded:
+        right = min(traded) > 0 and min(fees['entry'], fees['exit']) > 0 and a['gross'] == a['exit'] - a['entry']
+    else:
+        right = a['entry'] is a['exit'] is None and a['gross'] == fees['entry'] == fees['exit'] == 0
+    need(right and fees['total'] == fees['entry'] + fees['exit'] and a['net'] == a['gross'] - fees['total'],
+         'Детализация расходов: числа противоречат друг другу')
+
+
+def join(report, answer, cost):
+    """Return (answer, rows, counts, accounts by ID) or refuse. Both inputs come from one catalog run."""
+    out = json.loads(answer, object_pairs_hook=report.unique, parse_constant=report.constant)
+    for row in out.get('episodes', []):
+        for kit in row['kits']:
+            need(kit['raw'] is not None, 'Программа чтения не ответила по части записей')
+            need(kit['raw'].pop('money', None) is None or kit['raw']['read'] == 'result',
+                 'Проводки есть там, где нет прочитанного результата')
+    out, rows, counts = report.check(json.dumps(out, ensure_ascii=False).encode('utf-8'))
+
+    shape(cost, 'contract synthetic units basis limit precondition episodes')
+    need(cost['contract'] == CONTRACT and cost['synthetic'] is True and same(cost['units'], UNITS)
+         and cost['basis'] == 'retrospective' and cost['precondition'] == out['precondition']
+         and type(cost['limit']) is str and type(cost['episodes']) is list,
+         'Детализация расходов: незнакомый договор или единица')
+    need(len(cost['episodes']) == len(rows), 'Детализация расходов относится к другому списку записей')
+    accounts = {}
+    for (row, kind, _), e in zip(rows, cost['episodes']):
+        shape(e, 'id evidence kit detail accounts')
+        need((e['id'], e['evidence'], e['kit']) == (row['id'], kind, row['fit']),
+             'Детализация расходов не совпадает с записью каталога')
+        need(e['detail'] in (('recalculated', 'not_reconciled') if kind == 'result' else ('not_applicable',))
+             and (e['accounts'] is not None) == (e['detail'] == 'recalculated'),
+             'Детализация расходов противоречит статусу записи')
+        if e['accounts'] is not None:
+            for a in shape(e['accounts'], ' '.join(ROLES)).values():
+                account(a)
+            accounts[row['id']] = e['accounts']
+    return out, rows, counts, accounts
+
+
+LINES = ('Цена входа', 'Цена выхода', 'До комиссий', 'Комиссия входа', 'Комиссия выхода', 'Комиссии вместе', 'После комиссий')
+STYLE = '''.money{margin-top:8px}.money th,.money td{padding:6px 8px}.money caption{padding:4px 0}.money tr:last-child{font-weight:700}
+@media(max-width:600px){.list,.list>caption,.list>tbody,.list>tbody>tr,.list>tbody>tr>*{display:block;width:auto}.list>thead{display:none}
+.list>tbody>tr{margin-bottom:12px}.money,.folders{font-size:12px}}'''
+
+
+def column(a):
+    """State and seven amounts of one account. An unknown outcome has a word in every cell, never a digit."""
+    state = a['state']
+    if state in UNKNOWN:
+        return [f'<b>Неизвестно</b>: {UNKNOWN[state]}. Это не ноль.'] + ['неизвестно'] * 7
+    fees = a['fees']
+    prices = [a['entry'], a['exit']] if state in TRADED else ['не было'] * 2
+    return [{**TRADED, **IDLE}[state], *prices, a['gross'], fees['entry'], fees['exit'], fees['total'], a['net']]
+
+
+def money_table(accounts):
+    head = ''.join(f'<th scope="col">{role} · {name}</th>' for role, name in ROLES.items())
+    columns = [column(accounts[role]) for role in ROLES]
+    body = ''.join(f'<tr><th scope="row">{label}</th>' + ''.join(f'<td>{x}</td>' for x in cells) + '</tr>\n'
+                   for label, *cells in zip(('Состояние', *LINES), *columns))
+    return ('<table class="money"><caption>Условные учебные единицы. Три отдельных счёта, их нельзя складывать.</caption>'
+            f'<thead><tr><th scope="col">Вариант</th>{head}</tr></thead><tbody>\n{body}</tbody></table>')
+
+
+def page(report, out, rows, counts, accounts, limit):
+    text, acc = report.text, out['accounting']
+    tiles = ''.join(f'<div><dt>{report.KINDS[k][0]}</dt><dd>{n}</dd></div>' for k, n in counts.items())
+    folders = ''.join(f'<tr><th scope="row">{name}</th><td>{text(s["state"])}</td><td>{s["ids"]}</td>'
+                      f'<td>{s["other"]}</td><td>{s["system"]}</td></tr>' for name, s in acc['sections'].items())
+    reasons = ''.join(f'<li>{text(x)}</li>' for x in acc['reasons'])
+    body = ''
+    for row, kind, fits in rows:
+        meaning = report.KINDS[kind][2]
+        cash = '<p>Деньги не показаны.</p>'
+        if kind == 'result':
+            meaning = 'Запись с результатом подтверждена.'
+            cash = (money_table(accounts[row['id']]) if row['id'] in accounts else
+                    '<p><b>Деньги неизвестны.</b> Проводки не сошлись при пересчёте, числа скрыты. Это не ноль.</p>')
+        shas = ''.join(f"<p>Подходит <code>{k['sha']}</code></p>" for k in fits)
+        body += (f'<tr class="{kind}"><th scope="row"><code>{row["id"]}</code></th>'
+                 f'<td><b>{report.KINDS[kind][1]}</b><p>{meaning}</p></td>'
+                 f'<td>{report.basis(row, kind, fits)}{shas}{cash}</td></tr>\n')
+    table = f'''<table class="list"><caption>Каждый видимый ID показан один раз, в порядке каталога.</caption>
+<thead><tr><th scope="col" class="id">ID попытки</th><th scope="col" class="id">Статус</th><th scope="col">Основание и деньги</th></tr></thead>
+<tbody>
+{body}</tbody></table>''' if rows else '<p class="box warn">Видимых записей нет. Это не доказывает, что попыток не было.</p>'
+    return f'''<!doctype html>
+<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
+<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
+<title>История попыток и расходы · Енот «Разведчик»</title>
+<style>{report.STYLE}
+{STYLE}</style></head>
+<body><main>
+<h1>История попыток и расходы</h1>
+<p class="muted">Учебный контур Разведчика. Синтетический пример, не рынок и не сделки.</p>
+<p>Видимых ID: <b>{len(rows)}</b>. Каждый входит ровно в одно из пяти чисел. <a href="#list">Перейти к списку</a></p>
+<dl>{tiles}</dl>
+<div class="box warn"><p><b>Что значат деньги.</b> {text(limit)}.</p>
+<p>Общей суммы по попыткам нет намеренно. Числа показаны, только если запись подтвердила ровно одна версия программы и пересчёт сошёлся.</p></div>
+<div class="box warn"><p><b>Чего отчёт не доказывает.</b> {text(acc['limit'])}.</p>
+<p>Количества и деньги получены за один проход по одной копии папки. Папку сверили до и после и не увидели разницы, но это не мгновенный снимок. Что в неё никто не писал, подтверждает только тот, кто запускал отчёт. Сохранённая страница сама ничего не доказывает.</p></div>
+<h2>Состояние папок</h2>
+<div class="box"><p><b>{text(acc['status'][0].upper() + acc['status'][1:])}.</b> Это только о папках. Записи подтверждает программа, её ответы в списке ниже.</p>{f'<ul>{reasons}</ul>' if reasons else ''}
+<table class="folders"><caption>Посторонние объекты посчитаны, но не проверялись. В корне папки их {acc['other_in_root']}.</caption>
+<thead><tr><th scope="col">Раздел</th><th scope="col">Состояние</th><th scope="col">ID</th><th scope="col">Посторонние</th><th scope="col">Системные</th></tr></thead>
+<tbody>{folders}</tbody></table></div>
+<h2 id="list" tabindex="-1">Список попыток</h2>
+{table}
+</main></body></html>
+'''
+
+
+def build(args):
+    """Return (0, complete page) or raise Refused."""
+    need(len(args) >= 3 and args[0] == '--closed'
+         and all(x.strip() and not x.startswith('-') for x in args[1:]), USAGE)
+    rules, answer, cost = observe(args[1], args[2:])
+    report = pinned('history_report.py', c=rules)
+    try:
+        return 0, page(report, *join(report, answer, cost), cost['limit'])
+    except report.Refused as error:
+        raise Refused(str(error)) from None
+    except (ValueError, TypeError, LookupError, AttributeError, RecursionError):
+        raise Refused('Ответ каталога не соответствует схеме') from None
+
+
+def main(args):
+    # history_page.py already knows how to write one page completely or report code 3.
+    writer = pinned('history_page.py')
+    writer.build, writer.Refused = build, Refused
+    return writer.main(args if args[:1] == ['--closed'] else [])
+
+
+if __name__ == '__main__':
+    if sys.stdout is None:
+        raise SystemExit(3)
+    if not sys.flags.isolated:
+        sys.stderr and sys.stderr.write('Run with: python3 -I -B\n')
+        raise SystemExit(2)
+    try:
+        raise SystemExit(main(sys.argv[1:]))
+    except (Refused, OSError) as error:
+        sys.stderr and sys.stderr.write(f'Report was not made: {ascii(str(error))}\n')
+        raise SystemExit(2)
diff --git a/tools/scout-ui/test_history_cost_report.py b/tools/scout-ui/test_history_cost_report.py
new file mode 100644
index 0000000..d720324
--- /dev/null
+++ b/tools/scout-ui/test_history_cost_report.py
@@ -0,0 +1,335 @@
+"""One page with counts and proven money, on disposable synthetic profiles. No network.
+
+python3 -B test_history_cost_report.py OLD_KIT NEW_KIT
+"""
+import contextlib, copy, json, os, re, shutil, subprocess, sys, tempfile, unittest
+import xml.etree.ElementTree as ET
+from concurrent.futures import ThreadPoolExecutor
+from pathlib import Path
+from unittest.mock import patch
+import history_cost_report as r
+import test_history_money as t      # reads the two kit paths from argv
+
+c, m = t.c, t.m
+OLD, NEW = t.SPECS
+SAME = f'{t.SAME}={t.KITS[t.NEW]}'
+SCRIPT = str(Path(r.__file__).resolve())
+KINDS = ('plan', 'result', 'refusal', 'ambiguous', 'unconfirmed')
+EVIL = '<img src=x onerror=alert(1)>"\'&\u202e'
+JOBS = [(t.OLD, x) for x in ('normal/', 'normal/demo', 'legacy/demo', 'normal/gap')] + [
+    (t.NEW, x) for x in ('normal/', 'normal/demo', 'normal/reverse', 'normal/gap', 'held/demo', 'unconfirmed/demo',
+                         'late-entry/demo', 'quote/', 'normal/conflict', 'normal/even')]
+DAMAGED = (t.NEW, 'normal/even')    # its receipt is broken after a real result
+
+
+def words(node):
+    return ' '.join(' '.join(node.itertext()).split())
+
+
+class Page:
+    """Read the finished page back. Strict XML parsing also proves that the markup is balanced."""
+    def __init__(self, html):
+        self.main = ET.fromstring(re.search(r'<main>.*</main>', html, re.S)[0])
+        self.text = words(self.main)
+        self.counts = [int(x.text) for x in self.main.iter('dd')]
+        self.rows = {}
+        listed = self.main.find('.//table[@class="list"]/tbody')
+        for tr in listed if listed is not None else ():
+            money = tr.findall('.//table[@class="money"]/*/tr')
+            cells = [list(x) for x in zip(*([words(x) for x in line] for line in money))]     # one list per account
+            name = words(tr[0])
+            assert name not in self.rows
+            self.rows[name] = (tr.get('class'), cells or None, words(tr))
+        self.folders = [[words(x) for x in tr] for tr in self.main.findall('.//table[@class="folders"]/tbody/tr')]
+
+
+def line(account):
+    """Expected cells, from the values written by hand in test_history_money.WHAT."""
+    if account['net'] is None:
+        return ['неизвестно'] * 7
+    f = account['fees']
+    prices = [account['entry'], account['exit']] if account['entry'] else ['не было'] * 2
+    return [str(x) for x in (*prices, account['gross'], f['entry'], f['exit'], f['total'], account['net'])]
+
+
+class Whole(unittest.TestCase):
+    @classmethod
+    def setUpClass(cls):
+        tmp = tempfile.TemporaryDirectory()
+        cls.addClassCleanup(tmp.cleanup)
+        cls.root = Path(tmp.name)
+        cls.home = cls.root / 'профиль с пробелом'
+        with ThreadPoolExecutor(4) as pool:
+            names = list(pool.map(lambda i: t.make(JOBS[i][0], cls.root / f'w{i}', JOBS[i][1]), range(len(JOBS))))
+        for i in range(len(JOBS)):
+            shutil.copytree(cls.root / f'w{i}', cls.home, dirs_exist_ok=True)
+        cls.labels = dict(zip(names, JOBS))
+        cls.name = {v: k for k, v in cls.labels.items()}
+        p = cls.home / 'receipts' / cls.name[DAMAGED] / 'outcome'
+        p.write_bytes(p.read_bytes() + b' ')
+        # Objects outside the count: two foreign, one system.
+        (cls.home / 'sessions' / 'SECRET<b>').mkdir()
+        (cls.home / 'SECRET.txt').write_text('SECRET')
+        (cls.home / 'receipts' / 'desktop.ini').write_text('')
+        cls.before = c.tree(cls.home, True)
+        cls.runs = {}
+        for key, specs in (('two', (OLD, NEW)), ('three', (OLD, NEW, SAME))):
+            real, calls = subprocess.run, []
+            def counted(*a, **k):
+                calls.append(a[0][-1])
+                return real(*a, **k)
+            with patch.object(subprocess, 'run', counted):
+                rules, answer, cost = r.observe(str(cls.home), specs)
+            cls.runs[key] = (r.pinned('history_report.py', c=rules), answer, cost, calls)
+        cls.after = c.tree(cls.home, True)
+
+    def show(self, key='two', answer=None, cost=None):
+        report, a, k, _ = self.runs[key]
+        a, k = answer or a, cost or k
+        return Page(r.page(report, *r.join(report, a, k), k['limit']))
+
+    def refuse(self, answer=None, cost=None, key='two'):
+        report, a, k, _ = self.runs[key]
+        with self.assertRaises((r.Refused, report.Refused)) as got:
+            r.join(report, a if answer is None else answer, k if cost is None else cost)
+        return str(got.exception)
+
+    def test_mixed_profile_two_readers(self):
+        page = self.show()
+        self.assertEqual(page.counts, [2, 9, 2, 0, 1])
+        self.assertEqual(set(page.rows), set(self.labels))
+        for name, job in self.labels.items():
+            kind, money, text = page.rows[name]
+            with self.subTest(kit=job[0][:4], op=job[1]):
+                want = {'normal/': 'plan', 'quote/': 'refusal', 'normal/conflict': 'refusal'}.get(job[1], 'result')
+                want = 'unconfirmed' if job == DAMAGED else want
+                self.assertEqual(kind, want)
+                if want != 'result':
+                    self.assertIsNone(money)
+                    self.assertIn('Деньги не показаны', text)
+                    continue
+                local, leader = t.WHAT[job[1]]
+                idle = m.blank('outcome_unproven') if job[1] == 'unconfirmed/demo' else t.PASS
+                self.assertEqual([x[0].split()[0] for x in money], ['Вариант', 'local', 'A', 'B'])
+                self.assertEqual(money[0][2:], list(r.LINES))
+                for cells, account in zip(money[1:], (local, leader, idle)):
+                    self.assertEqual(cells[2:], line(account))
+                    self.assertEqual('Это не ноль' in cells[1], account['net'] is None)
+                    if account['net'] is None:
+                        self.assertIn(r.UNKNOWN[account['state']], cells[1])
+
+    def test_ambiguous_and_five_counters(self):
+        page = self.show('three')
+        self.assertEqual(page.counts, [1, 3, 0, 9, 1])
+        for name, (sha, op) in self.labels.items():
+            if sha == t.NEW:
+                self.assertIsNone(page.rows[name][1])
+        # Real twins confirm every NEW record, so no real run holds all five kinds. Splice one real row to see five.
+        two, three = (json.loads(self.runs[k][1]) for k in ('two', 'three'))
+        cost = copy.deepcopy(self.runs['two'][2])
+        i = next(i for i, x in enumerate(two['episodes']) if x['id'] == self.name[t.NEW, 'normal/demo'])
+        two['episodes'][i] = three['episodes'][i]
+        cost['episodes'][i] = self.runs['three'][2]['episodes'][i]
+        two['accounting']['verification'].update(result=8, ambiguous=1)
+        page = self.show(answer=json.dumps(two), cost=cost)
+        self.assertEqual(page.counts, [2, 8, 2, 1, 1])
+        self.assertEqual({x[0] for x in page.rows.values()}, set(KINDS))
+
+    def test_one_snapshot_one_read(self):
+        for key, kits in (('two', 2), ('three', 3)):
+            calls = self.runs[key][3]
+            self.assertEqual({x: calls.count(x) for x in calls}, dict.fromkeys(self.labels, kits))
+            raws = [k['raw'] for e in json.loads(self.runs[key][1])['episodes'] for k in e['kits']]
+            self.assertEqual({(x['future'], x['writes']) for x in raws}, {(0, 0)})
+        self.assertEqual(self.before, self.after)
+        # One catalog run: one copied scan and one closing scan.
+        real = r.pinned
+        scans = []
+        def spy(name, **given):
+            made = real(name, **given)
+            if name == 'history_money.py':
+                space = made.catalog()
+                scan = space['snapshot_scan']
+                space['snapshot_scan'] = lambda home, copy=None: scans.append(copy is not None) or scan(home, copy)
+                made.catalog = lambda: space
+            return made
+        with patch.object(r, 'pinned', spy):
+            r.observe(str(self.home), (NEW,))
+        self.assertEqual(scans, [True, False])
+
+    def test_uncounted_objects_and_limits(self):
+        page = self.show()
+        ids = str(len(JOBS))
+        self.assertEqual(page.folders[:2], [['sessions', 'есть', ids, '1', '0'], ['receipts', 'есть', ids, '0', '1']])
+        self.assertIn('В корне папки их 1.', page.text)
+        for x in ('Учёт под вопросом', 'Полнота не доказывается', 'нельзя складывать', 'не моделировались',
+                  'не являются независимыми наблюдениями', 'Общей суммы по попыткам нет'):
+            self.assertIn(x, page.text)
+        self.assertNotIn('SECRET', page.text)
+
+    def test_contradicting_cost_refuses_whole_page(self):
+        i = next(i for i, e in enumerate(self.runs['two'][2]['episodes'])
+                 if e['id'] == self.name[t.NEW, 'normal/demo'])
+        plan = next(i for i, e in enumerate(self.runs['two'][2]['episodes']) if e['evidence'] == 'plan')
+        gap = next(i for i, e in enumerate(self.runs['two'][2]['episodes'])
+                   if e['id'] == self.name[t.NEW, 'normal/gap'])
+        E = ('episodes', i)
+        L = (*E, 'accounts', 'local')
+        good = self.runs['two'][2]['episodes'][i]
+        cases = {
+            'net': (*L, 'net', 7), 'gross': (*L, 'gross', 9), 'price': (*L, 'exit', 69), 'fee': (*L, 'fees', 'entry', 2),
+            'fee total': (*L, 'fees', 'total', 3), 'float': (*L, 'net', 6.0), 'text': (*L, 'net', '6'),
+            'bool fee': (*L, 'fees', 'entry', True), 'null': (*L, 'net', None), 'unknown state': (*L, 'state', 'won'),
+            'list state': (*L, 'state', []), 'idle with trade': (*L, 'state', 'pass'), 'hidden outcome': (*L, 'state', 'withheld'),
+            'funding zero': (*L, 'other_costs', 'funding', 0), 'extra field': (*L, 'total', 6),
+            'idle price': (*E, 'accounts', 'B', 'entry', 0), 'idle fee': (*E, 'accounts', 'B', 'fees', 'entry', 1),
+            'role': (*E, 'accounts', 'C', good['accounts']['B']), 'unknown gets zero': ('episodes', gap, 'accounts', 'local', 'fees', 0),
+            'id': (*E, 'id', self.name[t.NEW, 'normal/reverse']), 'kit': (*E, 'kit', t.OLD), 'evidence': (*E, 'evidence', 'plan'),
+            'detail': (*E, 'detail', 'not_reconciled'), 'lost accounts': (*E, 'accounts', None),
+            'plan with money': ('episodes', plan, 'accounts', good['accounts']),
+            'contract': ('contract', 'enot-scout-cost-detail/2'), 'unit': ('units', 'money', 'USDT'),
+            'currency': ('units', 'real_currency', 'USDT'), 'not synthetic': ('synthetic', 1),
+            'basis': ('basis', 'entry_round'), 'order': ('episodes', self.runs['two'][2]['episodes'][::-1]),
+            'short': ('episodes', self.runs['two'][2]['episodes'][:-1]), 'envelope': ('total', 6)}
+        for label, (*path, value) in cases.items():
+            with self.subTest(label):
+                cost = copy.deepcopy(self.runs['two'][2])
+                at = cost
+                for k in path[:-1]:
+                    at = at[k]
+                at[path[-1]] = value
+                self.assertIn('Детализация расходов', self.refuse(cost=cost))
+
+    def test_contradicting_answer_refuses_whole_page(self):
+        def change(f):
+            out = json.loads(self.runs['two'][1])
+            f(out)
+            return json.dumps(out)
+        kits = lambda out, op: next(e for e in out['episodes'] if e['id'] == self.name[t.NEW, op])['kits'][1]
+        for label, f in {
+                'count': lambda o: o['accounting']['verification'].update(result=8),
+                'sum kept': lambda o: o['accounting']['verification'].update(result=8, plan=3),
+                'bool count': lambda o: o['accounting']['verification'].update(unconfirmed=True),
+                'category': lambda o: kits(o, 'normal/demo').update(state='совместимый план'),
+                'repeat': lambda o: o['episodes'].append(o['episodes'][0]),
+                'extra': lambda o: o['episodes'][0].update(net=6),
+                'no answer': lambda o: kits(o, 'normal/demo').update(raw=None),
+                'money in plan': lambda o: kits(o, 'normal/')['raw'].update(money={}),
+                'changed': lambda o: o.update(observed_same=False),
+                'folders': lambda o: o['accounting']['sections']['sessions'].update(ids=0)}.items():
+            with self.subTest(label):
+                self.refuse(answer=change(f))
+        self.refuse(answer=self.runs['two'][1].replace('"unchanged": true', '"unchanged": true, "unchanged": true', 1))
+
+    def test_two_scans_do_not_join(self):
+        """The same IDs, but the outcome was lost between two runs: categories disagree."""
+        home, name = self.single('normal/demo')
+        _, answer, cost = r.observe(str(home), (NEW,))
+        for p in ('sessions/%s/outcome', 'receipts/%s/outcome', 'receipts/%s/started', 'disclosures/%s'):
+            p = home / (p % name)
+            shutil.rmtree(p) if p.is_dir() else p.unlink()
+        _, answer2, cost2 = r.observe(str(home), (NEW,))
+        self.assertEqual([x['id'] for x in cost['episodes']], [x['id'] for x in cost2['episodes']])
+        self.assertIn('не совпадает', self.refuse(answer, cost2))
+        self.assertIn('не совпадает', self.refuse(answer2, cost))
+
+    def test_unreconciled_postings_are_unknown_not_zero(self):
+        real = r.pinned
+        def broken(name, **given):
+            made = real(name, **given)
+            if name == 'history_money.py':
+                made.FEE = 2        # the registered rule no longer matches the unit of the record
+            return made
+        home, name = self.single('normal/demo')
+        with patch.object(r, 'pinned', broken):
+            code, html = r.build(['--closed', str(home), NEW])
+        kind, money, text = Page(html).rows[name]
+        self.assertEqual((code, kind, money), (0, 'result', None))
+        self.assertIn('Деньги неизвестны.', text)
+
+    def test_text_is_escaped_and_page_is_passive(self):
+        out = json.loads(self.runs['two'][1])
+        out['accounting']['reasons'].append(EVIL)
+        next(e for e in out['episodes'] if e['record'] == 'повреждённая')['detail'] = EVIL
+        cost = dict(self.runs['two'][2], limit=EVIL)
+        report = self.runs['two'][0]
+        html = r.page(report, *r.join(report, json.dumps(out), cost), EVIL)
+        page = Page(html)
+        self.assertEqual(page.text.count('<img src=x onerror=alert(1)>"\'&\\u202e'), 3)
+        self.assertNotIn('\u202e', html)
+        tags = {x.tag for x in page.main.iter()}
+        self.assertFalse(tags & {'img', 'script', 'iframe', 'object', 'form', 'input', 'link', 'svg', 'button'})
+        attrs = {(k, v) for x in page.main.iter() for k, v in x.attrib.items() if k in ('href', 'src') or k.startswith('on')}
+        self.assertEqual(attrs, {('href', '#list')})
+        self.assertIsNone(re.search(r'https?:|url\(|@import', html))
+        self.assertIn("default-src 'none'", html)
+
+    def single(self, op, sha=t.NEW):
+        name = self.name[sha, op]
+        home = Path(tempfile.mkdtemp(dir=self.root)) / 'p'
+        for part in c.SECTIONS:
+            if (self.home / part / name).is_dir():
+                shutil.copytree(self.home / part / name, home / part / name)
+        return home, name
+
+    def test_source_or_kit_changed_during_run(self):
+        home, name = self.single('normal/demo')
+        real = subprocess.run
+        def swap(*a, **k):
+            (home / 'sessions' / name / 'late').write_text('x')
+            return real(*a, **k)
+        with patch.object(subprocess, 'run', swap), self.assertRaises(r.Refused):
+            r.build(['--closed', str(home), NEW])
+
+    def test_reader_without_answer_refuses(self):
+        home, _ = self.single('normal/demo')
+        def dead(*a, **k):
+            raise subprocess.TimeoutExpired('reader', 1)
+        with patch.object(subprocess, 'run', dead), self.assertRaisesRegex(r.Refused, 'не ответила'):
+            r.build(['--closed', str(home), NEW])
+
+    def cli(self, *args, flags=('-I', '-B'), script=SCRIPT, out=subprocess.PIPE):
+        done = subprocess.run([sys.executable, *flags, script, *map(str, args)], stdout=out, stderr=subprocess.PIPE)
+        return done.returncode, (done.stdout or b'').decode('utf-8')
+
+    def test_command_line(self):
+        code, html = self.cli('--closed', self.home, OLD, NEW)
+        self.assertEqual(code, 0)
+        page = Page(html)
+        self.assertEqual((page.counts, page.rows), (self.show().counts, self.show().rows))
+        self.assertEqual(c.tree(self.home, True), self.before)
+        empty = self.root / 'пусто'
+        empty.mkdir()
+        code, html = self.cli('--closed', empty, NEW)
+        self.assertEqual((code, Page(html).counts), (0, [0] * 5))
+        self.assertIn('Это не доказывает, что попыток не было', html)
+        for args in ((self.home, NEW), ('--closed', self.home), ('--closed', '', NEW), ('--out', 'x.html', '--closed', self.home, NEW),
+                     ('--closed', self.root / 'none', NEW), ('--closed', self.home, NEW, f'{t.SAME}={t.KITS[t.OLD]}')):
+            with self.subTest(args=args[0]):
+                code, html = self.cli(*args)
+                page = Page(html)
+                self.assertEqual((code, page.counts, page.rows), (2, [], {}))
+                self.assertNotRegex(html, r'\d{8}-\d{6}-')
+        self.assertEqual(self.cli('--closed', self.home, NEW, flags=('-B',)), (2, ''))
+
+    def test_changed_program_is_not_executed(self):
+        for name in ('history_money.py', 'history_report.py', 'history_page.py', 'history_catalog.py'):
+            with self.subTest(name):
+                folder = Path(tempfile.mkdtemp(dir=self.root))
+                for x in Path(SCRIPT).parent.glob('history_*.py'):
+                    shutil.copy(x, folder)
+                with (folder / name).open('a') as f:
+                    f.write('\nraise SystemExit(7)\n')
+                code, html = self.cli('--closed', self.home, NEW, script=str(folder / 'history_cost_report.py'))
+                self.assertEqual(code, 2)
+                self.assertNotIn('<dd>', html)
+
+    @unittest.skipUnless(os.path.exists('/dev/full'), 'Linux only')
+    def test_full_disk_is_code_3(self):
+        home, _ = self.single('normal/demo')
+        with open('/dev/full', 'wb') as full:
+            self.assertEqual(self.cli('--closed', home, NEW, out=full)[0], 3)
+
+
+if __name__ == '__main__':
+    unittest.main(verbosity=2)
~~~~~

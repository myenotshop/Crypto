# HQ-UI01-SCOUT-CATALOG-READABLE-REPORT · ответ

28.12.2026 · Светочка · состояние **answered** · запрос [№892](https://github.com/myenotshop/Crypto/pull/892)

- Голова ASK: ef735c55814f7b5d1e77a4fca47d1d8a90e2d20c
- База кода: 28f4f40d584f053b8661502a39ce3b8b38dbcaed, дерево aadd170a3a056e5bd13f9fe46274d9ecc73cb7c2

Для Стаса — историю попыток Разведчика теперь можно прочитать обычной страницей. На ней видно, сколько планов, результатов и отказов подтверждено, что осталось неизвестным и почему. Если ответ каталога испорчен или противоречит сам себе, страница прямо отказывается показывать числа. Проверено на учебных папках в Linux, в main не внесено.

## Результат

Новый файл `history_report.py` (лаборатория, не в ZIP) получает JSON каталога через stdin и пишет офлайн-страницу HTML в stdout.

- **Код 0.** Число видимых ID, пять счётчиков, одна строка на ID. В строке статус, основание, ответы остальных комплектов и полные SHA всех подходящих версий.
- **Код 2.** Страница-отказ с причиной. Чисел, ID и таблицы на ней нет.

Каталог, 35 модулей, упаковка и формат записи не менялись. В `HISTORY-CATALOG.md` добавлен раздел с командами.

## Как устроена проверка JSON

- Статус каждого комплекта заново выводится из его же ответа функцией `state` каталога. `fit`, `why`, статус отказа и счётчики выводятся из статусов. Любое расхождение даёт отказ.
- Из каталога импортируются только правила и константы. Сам каталог и reader не запускаются.
- «Расхождений не видно» принимается, только если тот же JSON не показывает повреждённых записей, посторонних объектов или пустого `disclosures`.
- Для неподтверждённой целой папки сообщается, что она целая. Её предполагаемая стадия (`plan` или `result`) намеренно не выводится.
- Для неопознанных комплектов выводится только число. На место SHA мог попасть ошибочно введённый личный путь.
- Управляющие символы и смена направления текста показаны кодами, например `\u202e`.

## Критерии

| Критерий | Проверка на ответах настоящего каталога |
|---|---|
| План, результат, отказ | 7 записей, счётчики 2 / 1 / 2 / 0 / 2. Статус сверен с тем, что создавал тест |
| Несколько SHA | 0 / 0 / 0 / 4 / 3, оба SHA перечислены, ни один не выбран |
| Повреждённая и неподтверждённая запись | «Неизвестно», подходящих SHA нет |
| Без опознанного комплекта | все 7 «Неизвестно», слова «результат» в строке целой папки нет |
| Посторонние объекты | причина показана, имя не выводится |
| Пустой каталог | нули и строка «не доказывает, что попыток не было» |
| Код 2 каталога | отказ с причиной каталога |
| Повреждённый JSON | обрыв, склейка, UTF-16, повтор поля, NaN, глубокая вложенность, превышение 32 МиБ: отказ |
| Поля | каждое поле ответа по очереди удалено или заменено, в каждый объект добавлено лишнее |
| Ложь при верной сумме | перенос из плана в результат, повтор ID с исправленными счётчиками, повреждённая запись под видом результата: отказ |
| Инъекция HTML | набор тегов страницы не изменился, текст виден как есть |
| Скрытые обращения | контроль событий Python на весь процесс: нет записи, сети, дочерних процессов и чтения вне Python и папки утилиты |

Страница в тестах разбирается отдельным HTML-парсером и сверяется со строками JSON.

## Тесты

Python 3.13.18, Linux.

| Набор | Итог |
|---|---|
| test_history_report.py (новый) | 12 OK, также на Python 3.11 |
| test_history_compare / test_history_catalog | 21 / 5 OK |
| test_accounting / test_snapshot_catalog / test_catalog_launch | 12 / 11 / 11 OK |
| test_package, build.py и package.py | 7 OK, в ZIP прежние 45 файлов |
| Намеренные поломки | 16 из 16 пойманы |

В первом прогоне поле `registration` у повреждённых записей и отказов можно было переключить без отказа. На статус оно там не влияет и в отчёт не выводится, поэтому исправлено ожидание теста, а не программа. Тест теперь требует, чтобы при такой замене статусы не менялись.

## Визуальный протокол

Chromium без окна, страницы: семь записей, неоднозначные SHA, отказ, пустой каталог.

- При 760 и 1080 px горизонтальной прокрутки и обрезанного текста нет. Просмотрены снимки семи записей (760), неоднозначных SHA (1080) и отказа (760). Остальные сочетания проверены только замером.
- При 380 px замер тоже чистый, снимки не делались.
- Tab выбирает ссылку «Перейти к списку», Enter переводит фокус на заголовок списка. Других интерактивных элементов нет. Внешних запросов и ошибок консоли нет.
- Программа чтения с экрана, Windows и Tk не проверялись.

## Ограничения

- **Согласованная подделка не распознаётся.** Если в JSON последовательно изменить ответ комплекта, статус, `fit` и счётчики, отчёт её примет. SHA-256 на странице связывает её с файлом, но подлинность не доказывает.
- Полнота истории и атомарность не доказаны. Закрытость папки известна только со слов того, кто запускал каталог.
- Времени наблюдения в JSON каталога нет, поэтому нет его и на странице. По ней нельзя понять, насколько она свежая.
- Файл создаёт оболочка. После кода 2 при `> report.html` в файле лежит отказ. Если сама программа не запустилась, файл будет пустым.
- Windows PowerShell 5.1 при `>` записывает UTF-16, такой JSON будет отклонён. На настоящей Windows запуск не проверялся.
- Коды причин (`ValueError`, `QuoteMismatch`) показаны без перевода: в JSON другого объяснения нет.
- Реальные профили не использовались. Остаток подписки из облака не виден, порог 90% проверить не могла.

Для приёмки достаточно high обеим. Это представление готовых данных, финансового вывода здесь нет.

## Воспроизведение

Дерево после наложения 4ccc083f087547d6735ccb7ff17fad8b5e577016, `tools/scout-ui` 1405016d3220b16932d4020afe91e85ace3bd6ff. Отдельная ветка разработки не создавалась, код целиком в diff ниже.

```sh
# ANSWER — полный путь к этому файлу, W — новая пустая папка, запуск из клона
python3 -I - "$ANSWER" "$W" <<'PY'
import re, sys
from pathlib import Path
s = Path(sys.argv[1]).read_bytes().decode()
for name, body in re.findall(r'^~~~~\w+ (\S+)\n(.*?)^~~~~$', s, re.S | re.M):
    (Path(sys.argv[2]) / name).write_bytes(body.encode())
PY
for x in 1c77623a80fd95cccd00ab8ef4e0e7ec901e5157:old 8e65772b36f8008a801cc556d2917a1040e536ba:new; do
  mkdir "$W/${x#*:}"; git archive "${x%:*}" tools | tar x -C "$W/${x#*:}"; done
git worktree add --detach "$W/base" 28f4f40d584f053b8661502a39ce3b8b38dbcaed
cd "$W/base/tools/scout-ui"
git -C "$W/base" apply --index "$W/fix.diff"; git write-tree
python3 -B test_history_report.py "$W/old" "$W/new"
python3 -B "$W/mutate.py" . "$W/old" "$W/new"
python3 -B "$W/gen.py" . "$W" "$W/old" "$W/new" && node "$W/shot.js"   # нужен Playwright
```

SHA-256:

```text
0143f694fa7a20e5c08a772495477899a4c0abb479e50590d7525a7d0b9f20fc  fix.diff
3e813982fd592e7189469f5dda690610ac7abf4726c7ec4304901b61392bb157  mutate.py
76b19884080d0d39f87ae567ac5cbdf27c0b072b0590011ee77054f848fdd5f7  gen.py
5c22a8c1ee17460e9c50fa1d1b4dfd0fc19475a6b86fab1878b740dc8715251c  shot.js
ad89d6aa257c8dfaeb8f8d58672fb1cb8218d703fd3d0614562b5a868abecd62  tools/scout-ui/HISTORY-CATALOG.md
5756201b8c1a54d4cc01fbc9edeefeed44d6d66b699ac7d8596416353c27db95  tools/scout-ui/history_report.py
92c708db27243a5c3fe210a27f7e78a53f9b773dc044b4ab4b1a16e3f4e068d8  tools/scout-ui/test_history_report.py
```

## Точный diff к базе и вспомогательные программы

~~~~diff fix.diff
diff --git a/tools/scout-ui/HISTORY-CATALOG.md b/tools/scout-ui/HISTORY-CATALOG.md
index 9e4b4da8d2722ee077fd1b09e07bbd466659fba3..c1bf4e3f1d1b6643dcdcda9b61aa242d50c92a32 100644
--- a/tools/scout-ui/HISTORY-CATALOG.md
+++ b/tools/scout-ui/HISTORY-CATALOG.md
@@ -43,3 +43,16 @@ python3 -B tools/scout-ui/test_history_compare.py OLD_KIT NEW_KIT
 Отличие не доказывает удаление и не называет верную копию. `same` не означает одинаковые байты или полноту. Источники читаются последовательно, атомарного снимка двух папок нет; повторный обход замечает не всякое изменение, поэтому обе аттестации обязательны.
 
 Обе стороны используют одну временную копию тех же проверенных 35 модулей. Исходные и временные комплекты проверяются до и после каждого наблюдения, даже если видимых ID нет. Если обнаружено расхождение, код 2 без сводки. Это не доказывает отсутствия кратковременной подмены между проверками; используйте только неизменяемые комплекты.
+
+## Читаемый отчёт (лаборатория, не в ZIP)
+
+`history_report.py` превращает один уже полученный JSON каталога в офлайн-страницу HTML без скриптов и внешних ресурсов. Профиль, каталог, reader и окно он не открывает: JSON берёт из stdin, страницу пишет в stdout.
+
+```sh
+python3 -I -B tools/scout-ui/history_report.py < catalog.json > report.html
+python3 -B tools/scout-ui/test_history_report.py OLD_KIT NEW_KIT
+```
+
+Код 0: число видимых ID, пять счётчиков, одна строка на каждый ID со статусом, основанием и всеми подходящими SHA. Состояние папок показано отдельно и записи не подтверждает. Код 2: страница-отказ с причиной, без чисел и списка. Так отчёт отвечает на отказ каталога, повреждённый JSON, поля не по схеме, повторный ID и любое расхождение статусов или счётчиков с ответами комплектов.
+
+Непротиворечивый JSON не равен подлинному: согласованную подделку отчёт не отличит. Файл отчёта создаёт оболочка, поэтому после кода 2 в нём лежит отказ, а не прежняя сводка. Windows PowerShell 5.1 при `>` меняет кодировку JSON, такой файл будет отклонён.
diff --git a/tools/scout-ui/history_report.py b/tools/scout-ui/history_report.py
new file mode 100644
index 0000000000000000000000000000000000000000..e96031a32a0c3b038d0c4f13a83976288f16c12a
--- /dev/null
+++ b/tools/scout-ui/history_report.py
@@ -0,0 +1,256 @@
+"""Readable offline page from ONE catalog answer already received on stdin.
+
+python3 -I -B history_report.py < catalog.json > report.html
+
+Opens no profile, launches no catalog, reader or window, writes only stdout. The JSON is
+checked for shape and self-consistency; that does not make it authentic.
+Exit code 0: overview. Exit code 2: a refusal page with no summary at all.
+"""
+import importlib.util, json, sys, unicodedata
+from hashlib import sha256
+from html import escape
+from pathlib import Path
+
+# Only pure rules and constants are used: state, EPISODE, TRUSTED, SECTIONS, LIMIT, ATTESTED.
+_spec = importlib.util.spec_from_file_location('history_catalog', Path(__file__).with_name('history_catalog.py'))
+c = importlib.util.module_from_spec(_spec)
+_spec.loader.exec_module(c)
+
+MAX_JSON = 32 * 1024 * 1024
+FITS = {'совместимый план': 'plan', 'проверенный результат': 'result', 'проверенный отказ': 'refusal'}
+UNKNOWN_KIT = 'комплект не опознан'
+SPECIAL = 'требуется проверка отказа'
+KINDS = {  # key: counter label, row status, meaning
+    'plan': ('Планы', 'Проверенный план', 'Результат не раскрыт. План не означает сделку.'),
+    'result': ('Результаты', 'Проверенный результат', 'Запись с результатом подтверждена. Исход и деньги здесь не показаны.'),
+    'refusal': ('Отказы', 'Проверенный отказ', 'Попытка была, сделки не было.'),
+    'ambiguous': ('Неоднозначные', 'Неоднозначно', 'Подходят несколько версий программы, ни одна не выбрана.'),
+    'unconfirmed': ('Не подтверждены', 'Неизвестно', 'Ни одна версия программы не подтвердила запись.')}
+
+
+class Refused(ValueError):
+    pass
+
+
+def need(ok, reason):
+    if not ok:
+        raise Refused(reason)
+
+
+def text(value):
+    """HTML-escape and make control, bidi and surrogate characters visible."""
+    return escape(''.join(f'\\u{ord(x):04x}' if unicodedata.category(x) in ('Cc', 'Cf', 'Cs', 'Zl', 'Zp') else x
+                          for x in value))
+
+
+def shape(value, keys, where):
+    need(type(value) is dict and value.keys() == set(keys.split()), f'{where}: состав полей не по схеме')
+    return value
+
+
+def number(value):
+    return type(value) is int and value >= 0
+
+
+def unique(pairs):
+    found = dict(pairs)
+    need(len(found) == len(pairs), 'В JSON повторяется поле')
+    return found
+
+
+def constant(_):
+    raise Refused('В JSON недопустимое число')
+
+
+def check_row(row):
+    """Return (kind, confirmed kits); every derived field must follow from the kit answers."""
+    shape(row, 'id record detail kits fit why', 'Запись')
+    need(type(row['id']) is str and c.EPISODE.fullmatch(row['id']), 'Запись с недопустимым ID')
+    need(type(row['record']) is str and type(row['detail']) is str and type(row['kits']) is list,
+         'Запись: неверный тип поля')
+    special = row['detail'] == SPECIAL
+    need(special or row['record'] in ('целая', 'неполная', 'повреждённая', 'неизвестно'), 'Запись: незнакомый статус')
+    need(row['record'] != 'целая' or row['detail'] in ('plan', 'result'), 'Запись: незнакомая стадия')
+    known = [k for k in row['kits'] if shape(k, 'sha state raw', 'Комплект')['state'] != UNKNOWN_KIT]
+    need(all(type(k['sha']) is str for k in row['kits'])
+         and all(k['raw'] is None for k in row['kits'] if k['state'] == UNKNOWN_KIT), 'Комплект: неверный тип поля')
+    need(all(k['sha'] in c.TRUSTED for k in known) and len({k['sha'] for k in known}) == len(known),
+         'Комплект: незнакомый или повторный SHA')
+    for k in known:
+        raw = k['raw']
+        if raw is not None:
+            shape(raw, 'registration read reason refusal future writes', 'Ответ комплекта')
+            need(type(raw['registration']) in (bool, type(None))
+                 and raw['read'] in (None, 'plan', 'result') and number(raw['future']) and number(raw['writes'])
+                 and all(raw[x] is None or type(raw[x]) is str for x in ('reason', 'refusal')),
+                 'Ответ комплекта: неверный тип поля')
+        need(k['state'] == c.state('особая' if special else row['record'], row['detail'], raw),
+             'Статус комплекта не следует из его ответа')
+    fits = [k for k in known if k['state'] in FITS]
+    need(not special or row['record'] == ('проверенный отказ' if fits else 'неизвестно'),
+         'Статус отказа не следует из ответов комплектов')
+    need(row['fit'] == (fits[0]['sha'] if len(fits) == 1 else None), 'Выбранный SHA не следует из ответов комплектов')
+    need(row['why'] == (None if len(fits) == 1 else 'подходят несколько, SHA не определён' if fits
+                        else 'ни один комплект не подтвердил запись' if known else 'нет проверенных комплектов'),
+         'Пояснение не следует из ответов комплектов')
+    return ('unconfirmed' if not fits else 'ambiguous' if len(fits) > 1 else FITS[fits[0]['state']]), fits
+
+
+def check(raw):
+    """Parse one catalog answer or raise Refused. Returns (answer, checked rows, counts)."""
+    need(len(raw) <= MAX_JSON, 'JSON больше допустимого размера')
+    try:
+        out = json.loads(raw.decode('utf-8'), object_pairs_hook=unique, parse_constant=constant)
+    except Refused:
+        raise
+    except (ValueError, RecursionError):
+        raise Refused('Это не целый JSON в UTF-8') from None
+    need(type(out) is dict, 'Это не ответ каталога')
+    if 'error' in out:
+        need(out.keys() - {'precondition'} == {'unchanged', 'observed_same', 'episodes', 'error'}
+             and out['unchanged'] is False and out['episodes'] == [] and type(out['error']) is str,
+             'Отказ каталога противоречит сам себе')
+        raise Refused('Каталог сам ответил отказом: ' + out['error'])
+    shape(out, 'unchanged observed_same episodes accounting precondition snapshot_kind', 'Ответ каталога')
+    need(out['unchanged'] is True and out['observed_same'] is True and out['precondition'] == c.ATTESTED
+         and out['snapshot_kind'] == 'private_copy_not_atomic', 'Каталог не подтвердил закрытый неизменный источник')
+    need(type(out['episodes']) is list, 'Ответ каталога: нет списка записей')
+    rows = [(row, *check_row(row)) for row in out['episodes']]
+    need(len({row['id'] for row, *_ in rows}) == len(rows), 'Один ID встречается дважды')
+    counts = {kind: sum(k == kind for _, k, _ in rows) for kind in KINDS}
+
+    acc = shape(out['accounting'], 'status reasons episodes sections other_in_root verification limit', 'Учёт')
+    claimed = shape(acc['verification'], ' '.join(KINDS), 'Счётчики')
+    need(all(map(number, (*claimed.values(), acc['episodes'], acc['other_in_root']))), 'Счётчики: не целые числа')
+    need(claimed == counts and acc['episodes'] == len(rows), 'Счётчики не совпадают со списком записей')
+    sections = shape(acc['sections'], ' '.join(c.SECTIONS), 'Разделы')
+    for s in sections.values():
+        shape(s, 'state ids other system', 'Раздел')
+        need(s['state'] in ('есть', 'нет', 'не папка') and all(number(s[k]) for k in ('ids', 'other', 'system')),
+             'Раздел: неверное значение')
+        need(s['ids'] <= len(rows) and (s['state'] == 'есть' or not (s['ids'] or s['other'] or s['system'])),
+             'Раздел не согласуется со списком записей')
+    need(sum(s['ids'] for s in sections.values()) >= len(rows), 'Раздел не согласуется со списком записей')
+    need(type(acc['reasons']) is list and all(type(x) is str for x in acc['reasons']) and acc['limit'] == c.LIMIT,
+         'Учёт: неверный тип поля')
+    # A reassuring status must not hide what the same JSON shows.
+    states = {s['state'] for s in sections.values()}
+    strange = acc['other_in_root'] or any(s['other'] for s in sections.values()) or 'не папка' in states
+    strange = strange or (sections['disclosures']['state'] == 'есть' and not sections['disclosures']['ids'])
+    quiet = rows and not strange and all(r['record'] in ('целая', 'проверенный отказ') for r, *_ in rows)
+    need({'расхождений не видно': quiet and not acc['reasons'],
+          'записей нет': not rows and not strange and states == {'нет'} and acc['reasons'],
+          'учёт под вопросом': acc['reasons']}.get(acc['status']), 'Статус учёта противоречит данным')
+    return out, rows, counts
+
+
+STYLE = '''*{box-sizing:border-box}body{margin:0;background:#f3f5f1;color:#122f2a;font:15px/1.5 'Segoe UI',Arial,'DejaVu Sans',sans-serif}
+main{width:min(1200px,94%);margin:auto;padding:24px 0 40px}h1{font-size:28px;line-height:1.2;margin:0 0 6px}h2{font-size:20px;margin:26px 0 8px}
+p{margin:6px 0}a{color:#066854}a:focus-visible{outline:3px solid #92430e;outline-offset:3px}.muted{color:#48625b}
+.box{background:white;border:1px solid #ccdad3;border-radius:12px;padding:14px 18px;margin:14px 0}.warn{background:#fff1d9;border-color:#d9a45c}
+dl{display:grid;grid-template-columns:repeat(5,1fr);gap:8px;margin:14px 0}dl div{background:white;border:1px solid #ccdad3;border-radius:12px;padding:10px 12px;display:flex;flex-direction:column-reverse;justify-content:flex-end}
+dt{font-size:13px;color:#48625b}dd{margin:0;font-size:26px;font-weight:700;line-height:1.2}
+table{width:100%;border-collapse:collapse;background:white;table-layout:fixed}caption{text-align:left;padding:0 0 8px;color:#48625b}
+th,td{border:1px solid #ccdad3;padding:9px 11px;text-align:left;vertical-align:top;overflow-wrap:anywhere}thead th{background:#e1eee5}
+.id{width:23%}.st{width:24%}.sha{width:23%}code{font:13px/1.45 Consolas,'DejaVu Sans Mono',monospace;overflow-wrap:anywhere}
+tr{break-inside:avoid}.unconfirmed b,.ambiguous b{color:#92430e}ul{margin:4px 0;padding-left:20px}
+@media(max-width:600px){dl{grid-template-columns:repeat(2,1fr)}th,td{padding:6px}}'''
+
+
+def page(title, body, raw):
+    # An oversized input was read only in part, so its hash would name no file.
+    source = ('' if len(raw) > MAX_JSON else
+              f'<p class="muted">SHA-256 прочитанного JSON: <code>{sha256(raw).hexdigest()}</code>. '
+              'По нему можно найти исходный файл. Подлинность файла он не доказывает.</p>')
+    return f'''<!doctype html>
+<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
+<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
+<title>{title} · Енот «Разведчик»</title>
+<style>{STYLE}</style></head>
+<body><main>
+{body}
+{source}
+</main></body></html>
+'''
+
+
+def refusal(reason, raw):
+    return page('Отчёт не составлен', f'''<h1>Отчёт не составлен</h1>
+<div class="box warn" role="alert"><p><b>Причина.</b> {text(reason)}</p></div>
+<p>Количества и список попыток не показаны, потому что этому ответу каталога нельзя верить. Это не значит, что попыток не было.</p>
+<p>Прежний отчёт, если он сохранился, относится к другому ответу каталога.</p>''', raw)
+
+
+def basis(row, kind, fits):
+    lines = []
+    if kind == 'ambiguous':
+        stage = {'plan': 'проверенный план', 'result': 'проверенный результат',
+                 'refusal': 'проверенный отказ'}[FITS[fits[0]['state']]]
+        lines.append(f'Подходящих версий: {len(fits)}. Каждая видит {stage}.')
+    elif kind != 'unconfirmed':
+        lines.append('Запись подтвердила ровно одна версия программы.')
+    elif row['record'] == 'целая':
+        lines.append('Папка записи целая, но это не подтверждение.')
+    else:
+        lines.append(f"Папка записи: {text(row['record'])}, {text(row['detail'])}.")
+    if row['why'] and kind == 'unconfirmed':
+        lines.append(text(row['why'][0].upper() + row['why'][1:]) + '.')
+    codes = sorted({k['raw']['refusal'] for k in fits if k['raw']['refusal']})
+    if codes:
+        lines.append('Код отказа: ' + ', '.join(f'<code>{text(x)}</code>' for x in codes) + '.')
+    for k in row['kits']:
+        if k in fits or k['state'] == UNKNOWN_KIT:
+            continue
+        why = k['raw'] and k['raw']['reason']
+        lines.append(f"Версия <code>{k['sha'][:8]}</code>: "
+                     + ('нет ответа' if k['raw'] is None else 'не подтвердила, ' + text(k['state']))
+                     + (f' (<code>{text(why)}</code>)' if why else '') + '.')
+    strange = sum(k['state'] == UNKNOWN_KIT for k in row['kits'])
+    if strange:
+        lines.append(f'Не опознано комплектов: {strange}.')
+    return ''.join(f'<p>{x}</p>' for x in lines)
+
+
+def overview(out, rows, counts, raw):
+    acc = out['accounting']
+    tiles = ''.join(f'<div><dt>{KINDS[k][0]}</dt><dd>{n}</dd></div>' for k, n in counts.items())
+    reasons = ''.join(f'<li>{text(x)}</li>' for x in acc['reasons'])
+    body = ''
+    for row, kind, fits in rows:
+        shas = ''.join(f"<p><code>{k['sha']}</code></p>" for k in fits) or 'нет'
+        body += (f"<tr class=\"{kind}\"><th scope=\"row\"><code>{row['id']}</code></th>"
+                 f'<td><b>{KINDS[kind][1]}</b><p>{KINDS[kind][2]}</p></td>'
+                 f'<td>{basis(row, kind, fits)}</td><td>{shas}</td></tr>\n')
+    table = f'''<table><caption>Каждый видимый ID показан один раз, в порядке каталога.</caption>
+<thead><tr><th scope="col" class="id">ID попытки</th><th scope="col" class="st">Статус</th><th scope="col">Основание</th><th scope="col" class="sha">Подходящие SHA</th></tr></thead>
+<tbody>
+{body}</tbody></table>''' if rows else '<p class="box warn">Видимых записей нет. Это не доказывает, что попыток не было.</p>'
+    return page('История попыток', f'''<h1>История попыток</h1>
+<p>Видимых ID: <b>{len(rows)}</b>. Каждый входит ровно в одно из пяти чисел. <a href="#list">Перейти к списку</a></p>
+<dl>{tiles}</dl>
+<div class="box warn"><p><b>Чего отчёт не доказывает.</b> {text(acc['limit'])}.</p>
+<p>Каталог прочитал папку два раза и не увидел разницы, но это не мгновенный снимок. Что в неё никто не писал, подтверждает только тот, кто запускал каталог. Прибыль и убыток здесь не считаются.</p></div>
+<h2>Состояние папок</h2>
+<div class="box"><p><b>{text(acc['status'][0].upper() + acc['status'][1:])}.</b> Это только о папках. Записи подтверждает программа, её ответы в списке ниже.</p>{f'<ul>{reasons}</ul>' if reasons else ''}</div>
+<h2 id="list" tabindex="-1">Список попыток</h2>
+{table}''', raw)
+
+
+def render(raw):
+    """Exit code and one complete page. Nothing partial is ever returned."""
+    try:
+        return 0, overview(*check(raw), raw)
+    except Refused as error:
+        return 2, refusal(str(error), raw)
+    except (ValueError, TypeError, LookupError, RecursionError):
+        return 2, refusal('Ответ каталога не соответствует схеме', raw)
+
+
+if __name__ == '__main__':
+    if sys.argv[1:]:
+        sys.stderr.write('usage: history_report.py < catalog.json > report.html\n')
+        code, html = 2, refusal('Программа принимает JSON только через стандартный ввод', b'')
+    else:
+        code, html = render(sys.stdin.buffer.read(MAX_JSON + 1))
+    sys.stdout.buffer.write(html.encode('utf-8'))
+    raise SystemExit(code)
diff --git a/tools/scout-ui/test_history_report.py b/tools/scout-ui/test_history_report.py
new file mode 100644
index 0000000000000000000000000000000000000000..c47bae617414b2370cf6195b16802a7f4333533b
--- /dev/null
+++ b/tools/scout-ui/test_history_report.py
@@ -0,0 +1,316 @@
+"""Readable report on real catalog answers from disposable profiles. Synthetic only, no network.
+
+python3 -B test_history_report.py OLD_KIT NEW_KIT
+"""
+import copy, hashlib, json, re, subprocess, sys, tempfile, unittest
+from html.parser import HTMLParser
+from pathlib import Path
+import history_report as h
+import test_history_catalog as t   # reads the two kit paths from argv
+
+c = h.c
+SCRIPT = Path(h.__file__).resolve()
+OLD, NEW, SAME = (f'{sha}={path}' for sha, path in ((t.OLD, t.OLD_PATH), (t.NEW, t.NEW_PATH), (t.SAME, t.NEW_PATH)))
+LABEL = {'plan': 'Проверенный план', 'result': 'Проверенный результат', 'refusal': 'Проверенный отказ',
+         'ambiguous': 'Неоднозначно', 'unconfirmed': 'Неизвестно'}
+EVIL = '<img src=x onerror=alert(1)>"\'&\u202e\x00'
+
+
+class Page(HTMLParser):
+    """Read the page back independently of the renderer."""
+    def __init__(self, html):
+        super().__init__()
+        self.tags, self.attrs, self.rows, self.numbers, self.words = [], [], [], [], []
+        self.cell = self.number = None
+        self.feed(html)
+        self.close()
+        self.text = ' '.join(' '.join(self.words).split())
+
+    def handle_starttag(self, tag, attrs):
+        self.tags.append(tag)
+        self.attrs += attrs
+        if tag == 'tr':
+            self.rows.append([])
+        if tag in ('td', 'th'):
+            self.cell = []
+        self.number = tag == 'dd'
+
+    def handle_endtag(self, tag):
+        if tag in ('td', 'th'):
+            self.rows[-1].append(' '.join(self.cell))
+            self.cell = None
+
+    def handle_data(self, data):
+        if self.tags[-1:] != ['style']:
+            self.words.append(data)
+        if self.cell is not None and data.strip():
+            self.cell.append(data.strip())
+        if self.number and data.strip():
+            self.numbers.append(int(data))
+
+
+def raw(out):
+    return json.dumps(out, ensure_ascii=False).encode()
+
+
+class Report(unittest.TestCase):
+    @classmethod
+    def setUpClass(cls):
+        tmp = tempfile.TemporaryDirectory()
+        cls.addClassCleanup(tmp.cleanup)
+        root = Path(tmp.name)
+        cls.home, cls.empty, cls.ops, kits = root / 'профиль', root / 'пусто', {}, {}
+        cls.empty.mkdir()
+        for spec in (OLD, NEW):     # run only verified bytes, never the supplied directory
+            sha, data = c.load_kit(spec)
+            kits[spec] = root / sha
+            for name, body in data.items():
+                (kits[spec] / name).parent.mkdir(parents=True, exist_ok=True)
+                (kits[spec] / name).write_bytes(body)
+        for spec, op in ((OLD, 'plan'), (NEW, 'plan'), (NEW, 'result'), (NEW, 'quote'), (NEW, 'conflict'),
+                         (NEW, 'quote-bad'), (NEW, 'legacy-damaged')):
+            name = subprocess.run([sys.executable, '-I', '-B', '-c', t.MAKE, str(kits[spec]), str(cls.home), op],
+                                  capture_output=True, text=True, check=True).stdout.strip()
+            cls.ops[name] = (spec, op)
+        catalog = [sys.executable, '-I', '-B', str(Path(c.__file__).resolve())]
+        homes = dict(both=['--closed', cls.home, OLD, NEW], twins=['--closed', cls.home, NEW, SAME],
+                     nokit=['--closed', cls.home, 'my-secret-path'], empty=['--closed', cls.empty, NEW],
+                     refused=[cls.home, NEW], missing=['--closed', root / 'нет такой', NEW])
+        jobs = {k: subprocess.Popen(catalog + list(map(str, a)), stdout=subprocess.PIPE) for k, a in homes.items()}
+        cls.raw = {k: p.communicate()[0] for k, p in jobs.items()}
+        # Unrelated objects are added only after the clean observations.
+        (cls.home / 'sessions' / 'SECRETNAME').mkdir()
+        cls.raw['foreign'] = subprocess.run(catalog + ['--closed', str(cls.home), NEW], stdout=subprocess.PIPE).stdout
+        cls.out = json.loads(cls.raw['both'])
+
+    def good(self, data):
+        code, html = h.render(data)
+        page = Page(html)
+        self.assertEqual(code, 0, page.text)
+        out = json.loads(data)
+        counts = out['accounting']['verification']
+        self.assertEqual(page.numbers, [counts[k] for k in LABEL])
+        self.assertEqual(sum(page.numbers), len(out['episodes']))
+        rows = page.rows[1:]
+        self.assertEqual([r[0] for r in rows], [e['id'] for e in out['episodes']])
+        for row, e in zip(rows, out['episodes']):
+            shas = [k['sha'] for k in e['kits'] if k['state'] in h.FITS]
+            self.assertEqual(row[3].split(), shas or ['нет'])
+        self.assertIn(out['accounting']['status'].lower(), page.text.lower())
+        self.assertIn('Полнота не доказывается', page.text)
+        self.assertIn(hashlib.sha256(data).hexdigest(), page.text)
+        return page, dict((r[0], r) for r in rows)
+
+    def bad(self, data, reason=''):
+        code, html = h.render(data)
+        page = Page(html)
+        self.assertEqual(code, 2, page.text)
+        self.assertIn('Отчёт не составлен', page.text)
+        self.assertIn(reason, page.text)
+        self.assertEqual((page.numbers, page.rows), ([], []))
+        self.assertIsNone(re.search(r'[0-9]{8}-[0-9]{6}-', html))
+        return page
+
+    def test_statuses_follow_what_was_made(self):
+        page, rows = self.good(self.raw['both'])
+        self.assertEqual(page.numbers, [2, 1, 2, 0, 2])
+        want = {'plan': 'plan', 'result': 'result', 'quote': 'refusal', 'conflict': 'refusal'}
+        for name, (spec, op) in self.ops.items():
+            with self.subTest(op=op):
+                kind = want.get(op, 'unconfirmed')
+                self.assertTrue(rows[name][1].startswith(LABEL[kind]), rows[name])
+                self.assertEqual(rows[name][3], spec.split('=')[0] if op in want else 'нет')
+                if kind == 'refusal':
+                    self.assertIn('сделки не было', rows[name][1])
+                    self.assertIn({'quote': 'QuoteMismatch', 'conflict': 'TapeConflict'}[op], rows[name][2])
+        self.assertIn('под вопросом', page.text)
+
+    def test_ambiguous_lists_every_sha_and_chooses_none(self):
+        page, rows = self.good(self.raw['twins'])
+        self.assertEqual(page.numbers, [0, 0, 0, 4, 3])
+        for name, (spec, op) in self.ops.items():
+            if spec == NEW and op in ('plan', 'result', 'quote', 'conflict'):
+                self.assertEqual(rows[name][3].split(), [t.NEW, t.SAME])
+                self.assertTrue(rows[name][1].startswith('Неоднозначно'))
+
+    def test_whole_folder_is_not_a_result(self):
+        page, rows = self.good(self.raw['nokit'])
+        self.assertEqual(page.numbers, [0, 0, 0, 0, 7])
+        name = next(n for n, (_, op) in self.ops.items() if op == 'result')
+        self.assertIn('целая, но это не подтверждение', rows[name][2])
+        self.assertNotRegex(' '.join(rows[name]).lower(), 'результат|result')
+        self.assertNotIn('my-secret-path', page.text)       # a mistyped kit argument may be a private path
+
+    def test_foreign_objects_and_empty(self):
+        page, _ = self.good(self.raw['foreign'])
+        self.assertIn('посторонние', page.text)
+        self.assertNotIn('SECRET', page.text)
+        page, rows = self.good(self.raw['empty'])
+        self.assertEqual((page.numbers, rows), ([0] * 5, {}))
+        self.assertIn('не доказывает, что попыток не было', page.text)
+
+    def test_catalog_refusal(self):
+        self.bad(self.raw['refused'], 'Требуется --closed')
+        self.bad(self.raw['missing'], 'Каталог сам ответил отказом')
+        out = json.loads(self.raw['refused'])
+        self.bad(raw(dict(out, episodes=self.out['episodes'])), 'противоречит сам себе')
+        self.bad(raw(dict(out, accounting=self.out['accounting'])), 'противоречит сам себе')
+        self.bad(raw(dict(self.out, error='x')), 'противоречит сам себе')
+
+    def test_broken_bytes(self):
+        good = self.raw['both']
+        for data in (b'', good[:-9], good + good, good.decode().encode('utf-16'), b'\xff' + good, b'[]', b'null',
+                     b'[' * 200000, good.replace(b'"writes": 0', b'"writes": NaN', 1),
+                     good.replace(b'"writes": 0', b'"writes": 1, "writes": 0', 1), b' ' * (h.MAX_JSON + 1)):
+            with self.subTest(data=data[:20], size=len(data)):
+                self.bad(data)
+
+    def test_any_missing_or_extra_field(self):
+        def walk(node, path=()):
+            if isinstance(node, dict):
+                yield path
+                for k, v in node.items():
+                    yield from walk(v, path + (k,))
+            elif isinstance(node, list):
+                for i, v in enumerate(node):
+                    yield from walk(v, path + (i,))
+        places = list(walk(self.out))
+        self.assertGreater(len(places), 30)
+        statuses = [r[1] for r in Page(h.render(raw(self.out))[1]).rows]
+        for path in places:
+            def at(out):
+                for k in path:
+                    out = out[k]
+                return out
+            for key in at(self.out):
+                out = copy.deepcopy(self.out)
+                del at(out)[key]
+                self.bad(raw(out))
+                for wrong in ([], {}, 'x', 1.5, -1, True if at(self.out)[key] is not True else False):
+                    out = copy.deepcopy(self.out)
+                    at(out)[key] = wrong
+                    if key in ('reason', 'detail') or (key == 'refusal' and wrong == 'x') or (
+                            key == 'registration' and type(wrong) is bool):
+                        # Free text, or a hint that decides nothing for damaged and special
+                        # records: never a crash, and an accepted page keeps every status.
+                        code, html = h.render(raw(out))
+                        if code == 0:
+                            self.assertEqual([r[1] for r in Page(html).rows], statuses)
+                    else:
+                        with self.subTest(path=path, key=key, wrong=wrong):
+                            self.bad(raw(out))
+            out = copy.deepcopy(self.out)
+            at(out)['pnl'] = 5
+            self.bad(raw(out))
+
+    def test_lies(self):
+        def change(reason, edit, source='both'):
+            out = json.loads(self.raw[source])
+            edit(out, out['episodes'], out['accounting'])
+            with self.subTest(reason=reason):
+                self.bad(raw(out), reason)
+        pick = {op: n for n, (spec, op) in self.ops.items() if spec == NEW}
+        def row(rows, op):
+            return next(r for r in rows if r['id'] == pick[op])
+        def swap(out, rows, acc):       # the sum stays right
+            acc['verification'].update(plan=1, result=2)
+        def duplicate(out, rows, acc):  # even with matching totals
+            rows.append(copy.deepcopy(row(rows, 'plan')))
+            acc['episodes'] += 1
+            acc['verification']['plan'] += 1
+        def promote(out, rows, acc):    # a damaged record called a result, counters adjusted
+            r = row(rows, 'legacy-damaged')
+            r['kits'][1]['state'], r['fit'], r['why'] = 'проверенный результат', t.NEW, None
+            acc['verification']['unconfirmed'] -= 1
+            acc['verification']['result'] += 1
+        change('Счётчики не совпадают', swap)
+        change('Счётчики не совпадают', lambda o, r, a: a.update(episodes=8))
+        change('Один ID', duplicate)
+        change('не следует из его ответа', promote)
+        change('Выбранный SHA', lambda o, r, a: row(r, 'plan').update(fit=None))
+        change('Выбранный SHA', lambda o, r, a: row(r, 'plan').update(fit=t.NEW), 'twins')
+        change('Пояснение', lambda o, r, a: row(r, 'quote-bad').update(why=None))
+        change('Статус отказа', lambda o, r, a: row(r, 'quote-bad').update(record='проверенный отказ'))
+        change('повторный SHA', lambda o, r, a: row(r, 'plan')['kits'].append(row(r, 'plan')['kits'][0]))
+        change('не следует из его ответа', lambda o, r, a: row(r, 'plan')['kits'][1]['raw'].update(future=1))
+        change('Статус учёта', lambda o, r, a: a.update(status='расхождений не видно', reasons=[]))
+        change('Статус учёта', lambda o, r, a: a.update(status='расхождений не видно', reasons=[]), 'foreign')
+        change('Раздел не согласуется', lambda o, r, a: [s.update(ids=0) for s in a['sections'].values()])
+        change('закрытый неизменный', lambda o, r, a: o.update(observed_same=None))
+        change('недопустимым ID', lambda o, r, a: r[0].update(id=EVIL))
+        change('незнакомый', lambda o, r, a: row(r, 'plan')['kits'][1].update(sha=EVIL))
+
+    def test_quiet_status_needs_quiet_facts(self):
+        out = copy.deepcopy(self.out)
+        keep = {n for n, (_, op) in self.ops.items() if op in ('plan', 'result', 'quote', 'conflict')}
+        out['episodes'] = [r for r in out['episodes'] if r['id'] in keep]
+        acc = out['accounting']
+        acc.update(status='расхождений не видно', reasons=[], episodes=5)
+        acc['verification']['unconfirmed'] = 0
+        for s in acc['sections'].values():
+            s['ids'] = min(s['ids'], 5)
+        self.good(raw(out))
+        for edit in (lambda: acc.update(other_in_root=1), lambda: acc['sections']['sessions'].update(other=1),
+                     lambda: acc['sections']['disclosures'].update(state='есть', ids=0),
+                     lambda: acc['sections']['disclosures'].update(state='не папка', ids=0)):
+            saved = copy.deepcopy(acc)
+            edit()
+            self.bad(raw(out), 'Статус учёта')
+            acc.clear()
+            acc.update(saved)
+
+    def test_injection_is_visible_text(self):
+        clean = Page(h.render(self.raw['both'])[1]).tags
+        out = copy.deepcopy(self.out)
+        for r in out['episodes']:
+            if r['record'] == 'повреждённая':
+                r['detail'] = EVIL
+            for k in r['kits']:
+                if k['raw']['refusal']:
+                    k['raw']['refusal'] = EVIL
+                k['raw']['reason'] = EVIL
+        out['accounting']['reasons'] = [EVIL] * len(out['accounting']['reasons'])
+        page, _ = self.good(raw(out))
+        self.assertEqual(page.tags, clean)
+        self.assertGreater(page.text.count('<img src=x onerror=alert(1)>"\'&\\u202e\\u0000'), 8)
+        # A lone surrogate reaches the catalog JSON as a backslash escape.
+        refusal = json.dumps(dict(unchanged=False, observed_same=None, episodes=[], error=EVIL + '\ud800')).encode()
+        page = self.bad(refusal, '\\u202e\\u0000\\ud800')
+        self.assertNotIn('img', page.tags)
+
+    def test_page_is_static(self):
+        for data in self.raw.values():
+            page = Page(h.render(data)[1])
+            self.assertFalse(set(page.tags) & {'script', 'img', 'link', 'iframe', 'form', 'object', 'svg', 'base'})
+            for name, value in page.attrs:
+                self.assertFalse(name.startswith('on') or name in ('src', 'style'), name)
+                if name == 'href':
+                    self.assertEqual(value, '#list')
+            self.assertNotRegex(h.render(data)[1], r'url\(|@import|https?:')
+
+    def test_cli_touches_nothing(self):
+        """A process-wide audit: no write, network, child process or profile path."""
+        watch = ('import sys, runpy, os\nui, script = sys.argv[1:]\n'
+                 'ok = tuple(os.path.realpath(p) for p in (sys.prefix, sys.base_prefix, ui))\n'
+                 'def guard(e, a):\n'
+                 '    if e == "open" and not isinstance(a[0], int):\n'
+                 '        wr = (a[2] or 0) & (os.O_WRONLY | os.O_RDWR | os.O_CREAT)\n'
+                 '        if wr or not os.path.realpath(os.fsdecode(a[0])).startswith(ok): os._exit(77)\n'
+                 '    if e.startswith(("socket.", "subprocess.", "os.system", "os.exec", "os.fork", "os.posix_spawn",'
+                 ' "os.mkdir", "os.remove", "os.rename", "tempfile.", "shutil.")): os._exit(78)\n'
+                 'sys.addaudithook(guard)\nsys.argv = [script]\nrunpy.run_path(script, run_name="__main__")\n')
+        before = c.tree(self.home, True)
+        for name, data in self.raw.items():
+            with self.subTest(name=name):
+                done = subprocess.run([sys.executable, '-I', '-B', '-c', watch, str(SCRIPT.parent), str(SCRIPT)],
+                                      input=data, capture_output=True, env={'PYTHONIOENCODING': 'cp1252'})
+                code, html = h.render(data)
+                self.assertEqual((done.returncode, done.stdout.decode()), (code, html), done.stderr)
+        self.assertEqual(c.tree(self.home, True), before)
+        done = subprocess.run([sys.executable, '-I', '-B', str(SCRIPT), str(self.home)], input=b'', capture_output=True)
+        self.assertEqual(done.returncode, 2)
+        self.assertNotIn(str(self.home), done.stdout.decode())
+
+
+if __name__ == '__main__':
+    unittest.main(verbosity=2)
~~~~

~~~~python mutate.py
import shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ui, old, new = sys.argv[1:]
M = {
 'counts_unchecked': ("need(claimed == counts and", "need(claimed and"),
 'total_unchecked': ("and acc['episodes'] == len(rows), 'Сч", "and True, 'Сч"),
 'duplicate_id': ("== len(rows), 'Один ID", "<= len(rows), 'Один ID"),
 'duplicate_key': ("need(len(found) == len(pairs)", "need(True"),
 'state_unchecked': ("need(k['state'] == c.state(", "need(True or k['state'] == c.state("),
 'fit_unchecked': ("need(row['fit'] ==", "need(True or row['fit'] =="),
 'why_unchecked': ("need(row['why'] ==", "need(True or row['why'] =="),
 'quiet_unchecked': ("    need({'расхождений не видно'", "    need(True or {'расхождений не видно'"),
 'catalog_error_ignored': ("raise Refused('Каталог сам", "return Refused('Каталог сам"),
 'no_escape': ("return escape(''.join(", "return str(''.join("),
 'no_control_escape': ("in ('Cc', 'Cf', 'Cs', 'Zl', 'Zp')", "in ('Cs',)"),
 'first_sha_only': ("</code></p>\" for k in fits)", "</code></p>\" for k in fits[:1])"),
 'whole_as_result': ("lines.append('Папка записи целая, но", "lines.append(row['detail'] + 'Папка записи целая, но"),
 'kit_name_leak': ("lines.append(f'Не опознано комплектов: {strange}.')", "lines.append(text(row['kits'][0]['sha']))"),
 'exit_zero': ("return 2, refusal(str(error), raw)", "return 0, refusal(str(error), raw)"),
 'special_unchecked': ("need(not special or row['record'] ==", "need(True or row['record'] =="),
}
src = (Path(ui)/'history_report.py').read_text()
def go(item):
    name, (a, b) = item
    assert src.count(a) == 1, name
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)/'ui'; shutil.copytree(ui, d)
        (d/'history_report.py').write_text(src.replace(a, b))
        r = subprocess.run([sys.executable,'-B','test_history_report.py',old,new],cwd=d,capture_output=True,text=True)
        bad = sorted({l.split()[1] for l in r.stderr.splitlines() if l.startswith(('FAIL:','ERROR:'))})
        return name, r.returncode, bad
with ThreadPoolExecutor(3) as ex:
    res = list(ex.map(go, M.items()))
for x in res: print(*x)
print('caught', sum(r[1] != 0 for r in res), 'of', len(res))
~~~~

~~~~python gen.py
import sys,json
from pathlib import Path
sys.path.insert(0,sys.argv[1]); out=Path(sys.argv[2])
sys.argv[:]=['x',*sys.argv[3:]]
import test_history_report as r
r.Report.setUpClass()
for k in ('both','twins','refused','empty'):
    (out/f'{k}.html').write_text(r.h.render(r.Report.raw[k])[1])
r.Report.doClassCleanups()
~~~~

~~~~js shot.js
const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();
for(const w of [760,1080,380])for(const n of ['both','twins','refused','empty']){
const p=await b.newPage({viewport:{width:w,height:900}});let req=0,err=[];p.on('request',()=>req++);p.on('console',m=>err.push(m.text()));
await p.goto('file://'+__dirname+'/'+n+'.html');
const o=await p.evaluate(()=>({over:document.documentElement.scrollWidth-innerWidth,clip:[...document.querySelectorAll('td,th,dt,dd,code')].filter(e=>e.scrollWidth>e.clientWidth+1&&getComputedStyle(e).display!='inline').length}));
await p.keyboard.press('Tab');const f=await p.evaluate(()=>document.activeElement.textContent.slice(0,30));
let y=null;if(n=='both'||n=='twins'){await p.keyboard.press('Enter');await p.waitForTimeout(100);y=await p.evaluate(()=>[document.activeElement.id,scrollY]);}
await p.evaluate(()=>scrollTo(0,0));if(w!=380)await p.screenshot({path:`${__dirname}/${n}-${w}.png`,fullPage:true});
console.log(w,n,JSON.stringify(o),'tab:',f,'jump:',JSON.stringify(y),'req',req,err.join())}
await b.close()})()
~~~~

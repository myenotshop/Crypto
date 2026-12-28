"""Readable offline page from ONE catalog answer already received on stdin.

python3 -I -B history_report.py < catalog.json > report.html

Opens no profile, launches no catalog, reader or window, writes only stdout. The JSON is
checked for shape and self-consistency; that does not make it authentic.
Exit code 0: overview. Exit code 2: a refusal page with no summary at all.
"""
import importlib.util, json, sys, unicodedata
from hashlib import sha256
from html import escape
from pathlib import Path

# Only pure rules and constants are used: state, EPISODE, TRUSTED, SECTIONS, LIMIT, ATTESTED.
# A caller that already holds checked catalog bytes sets c itself: the import could reopen the file or use a .pyc.
if 'c' not in globals():
    _spec = importlib.util.spec_from_file_location('history_catalog', Path(__file__).with_name('history_catalog.py'))
    c = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(c)

MAX_JSON = 32 * 1024 * 1024
FITS = {'совместимый план': 'plan', 'проверенный результат': 'result', 'проверенный отказ': 'refusal'}
UNKNOWN_KIT = 'комплект не опознан'
SPECIAL = 'требуется проверка отказа'
KINDS = {  # key: counter label, row status, meaning
    'plan': ('Планы', 'Проверенный план', 'Результат не раскрыт. План не означает сделку.'),
    'result': ('Результаты', 'Проверенный результат', 'Запись с результатом подтверждена. Исход и деньги здесь не показаны.'),
    'refusal': ('Отказы', 'Проверенный отказ', 'Подтверждён отказ, а не итог сделки. Наличие входа или остатка этим не устанавливается.'),
    'ambiguous': ('Неоднозначные', 'Неоднозначно', 'Подходят несколько версий программы, ни одна не выбрана.'),
    'unconfirmed': ('Не подтверждены', 'Неизвестно', 'Ни одна версия программы не подтвердила запись.')}


class Refused(ValueError):
    pass


def need(ok, reason):
    if not ok:
        raise Refused(reason)


def text(value):
    """HTML-escape and make control, bidi and surrogate characters visible."""
    return escape(''.join(f'\\u{ord(x):04x}' if unicodedata.category(x) in ('Cc', 'Cf', 'Cs', 'Zl', 'Zp') else x
                          for x in value))


def shape(value, keys, where):
    need(type(value) is dict and value.keys() == set(keys.split()), f'{where}: состав полей не по схеме')
    return value


def number(value):
    return type(value) is int and value >= 0


def unique(pairs):
    found = dict(pairs)
    need(len(found) == len(pairs), 'В JSON повторяется поле')
    return found


def constant(_):
    raise Refused('В JSON недопустимое число')


def check_row(row):
    """Return (kind, confirmed kits); every derived field must follow from the kit answers."""
    shape(row, 'id record detail kits fit why', 'Запись')
    need(type(row['id']) is str and c.EPISODE.fullmatch(row['id']), 'Запись с недопустимым ID')
    need(type(row['record']) is str and type(row['detail']) is str and type(row['kits']) is list,
         'Запись: неверный тип поля')
    special = row['detail'] == SPECIAL
    need(special or row['record'] in ('целая', 'неполная', 'повреждённая', 'неизвестно'), 'Запись: незнакомый статус')
    need(row['record'] != 'целая' or row['detail'] in ('plan', 'result'), 'Запись: незнакомая стадия')
    known = [k for k in row['kits'] if shape(k, 'sha state raw', 'Комплект')['state'] != UNKNOWN_KIT]
    need(all(type(k['sha']) is str for k in row['kits'])
         and all(k['raw'] is None for k in row['kits'] if k['state'] == UNKNOWN_KIT), 'Комплект: неверный тип поля')
    need(all(k['sha'] in c.TRUSTED for k in known) and len({k['sha'] for k in known}) == len(known),
         'Комплект: незнакомый или повторный SHA')
    for k in known:
        raw = k['raw']
        if raw is not None:
            shape(raw, 'registration read reason refusal future writes', 'Ответ комплекта')
            need(type(raw['registration']) in (bool, type(None))
                 and raw['read'] in (None, 'plan', 'result') and number(raw['future']) and number(raw['writes'])
                 and all(raw[x] is None or type(raw[x]) is str for x in ('reason', 'refusal')),
                 'Ответ комплекта: неверный тип поля')
        need(k['state'] == c.state('особая' if special else row['record'], row['detail'], raw),
             'Статус комплекта не следует из его ответа')
    fits = [k for k in known if k['state'] in FITS]
    need(not special or row['record'] == ('проверенный отказ' if fits else 'неизвестно'),
         'Статус отказа не следует из ответов комплектов')
    need(row['fit'] == (fits[0]['sha'] if len(fits) == 1 else None), 'Выбранный SHA не следует из ответов комплектов')
    need(row['why'] == (None if len(fits) == 1 else 'подходят несколько, SHA не определён' if fits
                        else 'ни один комплект не подтвердил запись' if known else 'нет проверенных комплектов'),
         'Пояснение не следует из ответов комплектов')
    return ('unconfirmed' if not fits else 'ambiguous' if len(fits) > 1 else FITS[fits[0]['state']]), fits


def check(raw):
    """Parse one catalog answer or raise Refused. Returns (answer, checked rows, counts)."""
    need(len(raw) <= MAX_JSON, 'JSON больше допустимого размера')
    try:
        out = json.loads(raw.decode('utf-8'), object_pairs_hook=unique, parse_constant=constant)
    except Refused:
        raise
    except (ValueError, RecursionError):
        raise Refused('Это не целый JSON в UTF-8') from None
    need(type(out) is dict, 'Это не ответ каталога')
    if 'error' in out:
        need(out.keys() - {'precondition'} == {'unchanged', 'observed_same', 'episodes', 'error'}
             and out['unchanged'] is False and out['episodes'] == [] and type(out['error']) is str,
             'Отказ каталога противоречит сам себе')
        raise Refused('Каталог сам ответил отказом: ' + out['error'])
    shape(out, 'unchanged observed_same episodes accounting precondition snapshot_kind', 'Ответ каталога')
    need(out['unchanged'] is True and out['observed_same'] is True and out['precondition'] == c.ATTESTED
         and out['snapshot_kind'] == 'private_copy_not_atomic', 'Каталог не подтвердил закрытый неизменный источник')
    need(type(out['episodes']) is list, 'Ответ каталога: нет списка записей')
    rows = [(row, *check_row(row)) for row in out['episodes']]
    need(len({row['id'] for row, *_ in rows}) == len(rows), 'Один ID встречается дважды')
    counts = {kind: sum(k == kind for _, k, _ in rows) for kind in KINDS}

    acc = shape(out['accounting'], 'status reasons episodes sections other_in_root verification limit', 'Учёт')
    claimed = shape(acc['verification'], ' '.join(KINDS), 'Счётчики')
    need(all(map(number, (*claimed.values(), acc['episodes'], acc['other_in_root']))), 'Счётчики: не целые числа')
    need(claimed == counts and acc['episodes'] == len(rows), 'Счётчики не совпадают со списком записей')
    sections = shape(acc['sections'], ' '.join(c.SECTIONS), 'Разделы')
    for s in sections.values():
        shape(s, 'state ids other system', 'Раздел')
        need(s['state'] in ('есть', 'нет', 'не папка') and all(number(s[k]) for k in ('ids', 'other', 'system')),
             'Раздел: неверное значение')
        need(s['ids'] <= len(rows) and (s['state'] == 'есть' or not (s['ids'] or s['other'] or s['system'])),
             'Раздел не согласуется со списком записей')
    need(sum(s['ids'] for s in sections.values()) >= len(rows), 'Раздел не согласуется со списком записей')
    # The catalog's integrity() must see BOTH directories before a whole
    # record or a special refusal can be observed. Counts are lower bounds;
    # the JSON does not bind the individual IDs to each directory.
    paired = sum(row['record'] == 'целая' or row['detail'] == SPECIAL for row, *_ in rows)
    need(all(sections[name]['state'] == 'есть' and sections[name]['ids'] >= paired
             for name in ('sessions', 'receipts')) if paired else True,
         'Раздел не согласуется с целыми записями и отказами')

    need(type(acc['reasons']) is list and all(type(x) is str for x in acc['reasons']) and acc['limit'] == c.LIMIT,
         'Учёт: неверный тип поля')
    # A reassuring status must not hide what the same JSON shows.
    states = {s['state'] for s in sections.values()}
    strange = acc['other_in_root'] or any(s['other'] for s in sections.values()) or 'не папка' in states
    strange = strange or (states != {'нет'} and any(sections[n]['state'] == 'нет' for n in ('sessions', 'receipts')))
    strange = strange or (sections['disclosures']['state'] == 'есть' and not sections['disclosures']['ids'])
    quiet = rows and not strange and all(r['record'] in ('целая', 'проверенный отказ') for r, *_ in rows)
    need({'расхождений не видно': quiet and not acc['reasons'],
          'записей нет': not rows and not strange and states == {'нет'} and acc['reasons'],
          'учёт под вопросом': acc['reasons']}.get(acc['status']), 'Статус учёта противоречит данным')
    return out, rows, counts


STYLE = '''*{box-sizing:border-box}body{margin:0;background:#f3f5f1;color:#122f2a;font:15px/1.5 'Segoe UI',Arial,'DejaVu Sans',sans-serif}
main{width:min(1200px,94%);margin:auto;padding:24px 0 40px}h1{font-size:28px;line-height:1.2;margin:0 0 6px}h2{font-size:20px;margin:26px 0 8px}
p{margin:6px 0}a{color:#066854}a:focus-visible{outline:3px solid #92430e;outline-offset:3px}.muted{color:#48625b}
.box{background:white;border:1px solid #ccdad3;border-radius:12px;padding:14px 18px;margin:14px 0}.warn{background:#fff1d9;border-color:#d9a45c}
dl{display:grid;grid-template-columns:repeat(5,1fr);gap:8px;margin:14px 0}dl div{background:white;border:1px solid #ccdad3;border-radius:12px;padding:10px 12px;display:flex;flex-direction:column-reverse;justify-content:flex-end}
dt{font-size:13px;color:#48625b}dd{margin:0;font-size:26px;font-weight:700;line-height:1.2}
table{width:100%;border-collapse:collapse;background:white;table-layout:fixed}caption{text-align:left;padding:0 0 8px;color:#48625b}
th,td{border:1px solid #ccdad3;padding:9px 11px;text-align:left;vertical-align:top;overflow-wrap:anywhere}thead th{background:#e1eee5}
.id{width:23%}.st{width:24%}.sha{width:23%}code{font:13px/1.45 Consolas,'DejaVu Sans Mono',monospace;overflow-wrap:anywhere}
tr{break-inside:avoid}.unconfirmed b,.ambiguous b{color:#92430e}ul{margin:4px 0;padding-left:20px}
@media(max-width:600px){dl{grid-template-columns:repeat(2,1fr)}th,td{padding:6px}}'''


def page(title, body, raw):
    # An oversized input was read only in part, so its hash would name no file.
    source = ('' if len(raw) > MAX_JSON else
              f'<p class="muted">SHA-256 прочитанного JSON: <code>{sha256(raw).hexdigest()}</code>. '
              'По нему можно найти исходный файл. Подлинность файла он не доказывает.</p>')
    return f'''<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>{title} · Енот «Разведчик»</title>
<style>{STYLE}</style></head>
<body><main>
{body}
{source}
</main></body></html>
'''


def refusal(reason, raw):
    return page('Отчёт не составлен', f'''<h1>Отчёт не составлен</h1>
<div class="box warn" role="alert"><p><b>Причина.</b> {text(reason)}</p></div>
<p>Количества и список попыток не показаны, потому что этому ответу каталога нельзя верить. Это не значит, что попыток не было.</p>
<p>Прежний отчёт, если он сохранился, относится к другому ответу каталога.</p>''', raw)


def basis(row, kind, fits):
    lines = []
    if kind == 'ambiguous':
        stage = {'plan': 'проверенный план', 'result': 'проверенный результат',
                 'refusal': 'проверенный отказ'}[FITS[fits[0]['state']]]
        lines.append(f'Подходящих версий: {len(fits)}. Каждая видит {stage}.')
    elif kind != 'unconfirmed':
        lines.append('Запись подтвердила ровно одна версия программы.')
    elif row['record'] == 'целая':
        lines.append('Папка записи целая, но это не подтверждение.')
    else:
        lines.append(f"Папка записи: {text(row['record'])}, {text(row['detail'])}.")
    if row['why'] and kind == 'unconfirmed':
        lines.append(text(row['why'][0].upper() + row['why'][1:]) + '.')
    codes = sorted({k['raw']['refusal'] for k in fits if k['raw']['refusal']})
    if codes:
        lines.append('Код отказа: ' + ', '.join(f'<code>{text(x)}</code>' for x in codes) + '.')
        if 'TapeConflict' in codes:
            lines.append('Конфликт цен в ленте: исход скрыт, остаток позиции возможен. '
                         'Не считать пропущенной или закрытой сделкой.')

    for k in row['kits']:
        if k in fits or k['state'] == UNKNOWN_KIT:
            continue
        why = k['raw'] and k['raw']['reason']
        lines.append(f"Версия <code>{k['sha'][:8]}</code>: "
                     + ('нет ответа' if k['raw'] is None else 'не подтвердила, ' + text(k['state']))
                     + (f' (<code>{text(why)}</code>)' if why else '') + '.')
    strange = sum(k['state'] == UNKNOWN_KIT for k in row['kits'])
    if strange:
        lines.append(f'Не опознано комплектов: {strange}.')
    return ''.join(f'<p>{x}</p>' for x in lines)


def overview(out, rows, counts, raw):
    acc = out['accounting']
    tiles = ''.join(f'<div><dt>{KINDS[k][0]}</dt><dd>{n}</dd></div>' for k, n in counts.items())
    reasons = ''.join(f'<li>{text(x)}</li>' for x in acc['reasons'])
    body = ''
    for row, kind, fits in rows:
        shas = ''.join(f"<p><code>{k['sha']}</code></p>" for k in fits) or 'нет'
        body += (f"<tr class=\"{kind}\"><th scope=\"row\"><code>{row['id']}</code></th>"
                 f'<td><b>{KINDS[kind][1]}</b><p>{KINDS[kind][2]}</p></td>'
                 f'<td>{basis(row, kind, fits)}</td><td>{shas}</td></tr>\n')
    table = f'''<table><caption>Каждый видимый ID показан один раз, в порядке каталога.</caption>
<thead><tr><th scope="col" class="id">ID попытки</th><th scope="col" class="st">Статус</th><th scope="col">Основание</th><th scope="col" class="sha">Подходящие SHA</th></tr></thead>
<tbody>
{body}</tbody></table>''' if rows else '<p class="box warn">Видимых записей нет. Это не доказывает, что попыток не было.</p>'
    return page('История попыток', f'''<h1>История попыток</h1>
<p class="muted">Учебный контур Разведчика · источник не удостоверен, рыночные наблюдения и сделки не подтверждены.</p>
<p>Видимых ID: <b>{len(rows)}</b>. Каждый входит ровно в одно из пяти чисел. <a href="#list">Перейти к списку</a></p>
<dl>{tiles}</dl>
<div class="box warn"><p><b>Чего отчёт не доказывает.</b> {text(acc['limit'])}.</p>
<p>Каталог прочитал папку два раза и не увидел разницы, но это не мгновенный снимок. Что в неё никто не писал, подтверждает только тот, кто запускал каталог. Прибыль и убыток здесь не считаются.</p></div>
<h2>Состояние папок</h2>
<div class="box"><p><b>{text(acc['status'][0].upper() + acc['status'][1:])}.</b> Это только о папках. Записи подтверждает программа, её ответы в списке ниже.</p>{f'<ul>{reasons}</ul>' if reasons else ''}</div>
<h2 id="list" tabindex="-1">Список попыток</h2>
{table}''', raw)


def render(raw):
    """Exit code and one complete page. Nothing partial is ever returned."""
    try:
        return 0, overview(*check(raw), raw)
    except Refused as error:
        return 2, refusal(str(error), raw)
    except (ValueError, TypeError, LookupError, RecursionError):
        return 2, refusal('Ответ каталога не соответствует схеме', raw)


if __name__ == '__main__':
    if sys.argv[1:]:
        sys.stderr.write('usage: history_report.py < catalog.json > report.html\n')
        code, html = 2, refusal('Программа принимает JSON только через стандартный ввод', b'')
    else:
        code, html = render(sys.stdin.buffer.read(MAX_JSON + 1))
    sys.stdout.buffer.write(html.encode('utf-8'))
    raise SystemExit(code)

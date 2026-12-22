# -*- coding: utf-8 -*-
"""SCR-004 · сводка по записям полного среза (формат SLICE/0.1) для D3 и V3.

Только стандартная библиотека Python, без сети и без установки пакетов.

Запуск (PowerShell, из папки Crypto):
    python tools\\scr-slices-summary.py данные\\срезы
    python tools\\scr-slices-summary.py данные\\срезы --journal данные\\срезы\\scr-002-journal.json
    python tools\\scr-slices-summary.py --selftest

Вход: файлы scr-slices-*.ndjson.gz (или .ndjson), выгруженные кнопкой «Скачать новые срезы»,
и файлы дня из подпапки live/, которые сервер Скринер.cmd пишет сам (scr-slices-ГГГГ-ММ-ДД-kyiv.ndjson).
Повторы записей (одинаковый key) из разных файлов учитываются один раз.

Выход (по умолчанию в <папка>\\сводка\\):
    сводка.md      — период, покрытие наблюдением по дням (Киев), промежутки «не наблюдали», ошибки,
                     причины отсева, идеи, сверка с журналом браузера (если дан --journal);
    границы.csv    — по одной строке на пятиминутную границу периода: наблюдали ли и что увидели;
    идеи.csv       — идеи, восстановленные из срезов по правилу идентичности 0.1 (как в журнале SCR-002),
                     с отметкой, если между появлениями были ненаблюдённые границы;
    пары-по-дням.csv — по паре и дню (Киев): сколько раз детально проверена, сколько раз активна, причины.

Время в файлах — мс UTC сервера Binance; в сводке показано по Киеву (EET/EEST, правило ЕС, без tzdata).
Сводка описывает данные. Она не оценивает полезность отбора и не даёт торговых команд.
"""
import argparse
import csv
import gzip
import io
import json
import os
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

BLOCK_MS = 5 * 60 * 1000
DAY_BOUNDARIES = 288
REASONS = ['gap', 'invalid', 'stale', 'low_24h', 'wide_spread', 'low_5m', 'normal_volume', 'narrow_range', 'no_ticker']


# ---------- время по Киеву без базы часовых поясов ----------
def _last_sunday_utc(year, month):
    d = datetime(year, month + 1, 1, tzinfo=timezone.utc) - timedelta(days=1) if month < 12 else datetime(year, 12, 31, tzinfo=timezone.utc)
    while d.weekday() != 6:
        d -= timedelta(days=1)
    return d.replace(hour=1, minute=0, second=0, microsecond=0)  # переход в 01:00 UTC


def kyiv_offset_h(ms):
    t = datetime.fromtimestamp(ms / 1000, tz=timezone.utc)
    start, end = _last_sunday_utc(t.year, 3), _last_sunday_utc(t.year, 10)
    return 3 if start <= t < end else 2


def kyiv(ms, fmt='%d.%m.%Y %H:%M:%S'):
    if ms is None:
        return ''
    t = datetime.fromtimestamp(ms / 1000, tz=timezone.utc) + timedelta(hours=kyiv_offset_h(ms))
    return t.strftime(fmt)


def kyiv_day(ms):
    return kyiv(ms, '%Y-%m-%d')


def utc(ms):
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime('%Y-%m-%d %H:%M')


def block_label(T):
    return kyiv(T - BLOCK_MS, '%H:%M') + '–' + kyiv(T, '%H:%M')


# ---------- чтение ----------
def read_records(paths):
    recs, files, bad = {}, [], 0
    dirs = []
    for p in paths:
        if os.path.isdir(p):
            dirs.append(p)
            live = os.path.join(p, 'live')  # автосохранение сервером Скринер.cmd (файл на день по Киеву)
            if os.path.isdir(live):
                dirs.append(live)
        else:
            files.append(p)
    for d in dirs:
        for name in sorted(os.listdir(d)):
            if name.startswith('scr-slices-') and (name.endswith('.ndjson') or name.endswith('.ndjson.gz')):
                files.append(os.path.join(d, name))
    for f in files:
        opener = gzip.open if f.endswith('.gz') else open
        with opener(f, 'rt', encoding='utf-8') as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    r = json.loads(line)
                except ValueError:
                    bad += 1
                    continue
                if not str(r.get('v', '')).startswith('SLICE/') or 'key' not in r:
                    bad += 1
                    continue
                recs[r['key']] = r
    return [recs[k] for k in sorted(recs)], files, bad


# ---------- правило идентичности 0.1 с правкой 22.12.2026 (повтор journalApply из scr-core.js) ----------
def usable(r):
    """Срез без единой пары — сбой данных, а не «ноль совпадений»."""
    return bool(r['rows'] or r.get('pre') or r.get('noTicker'))


def data_failures(r):
    """Пары, по которым в срезе нет годных данных: идею не закрываем (повтор dataFailure из scr-core.js)."""
    cols = r['cols']
    i_sym, i_st, i_age = cols.index('symbol'), cols.index('status'), cols.index('quoteAgeS')
    out = set(r.get('noTicker', [])) | set(r.get('unlisted', []))
    for row in r['rows']:
        # stale без возраста котировки — время недостоверно; с возрастом — настоящая причина
        if row[i_st] in ('gap', 'invalid') or (row[i_st] == 'stale' and row[i_age] is None):
            out.add(row[i_sym])
        else:
            out.discard(row[i_sym])
    return out


def rebuild_ideas(oks, observed_T):
    """oks — успешные записи по возрастанию key. observed_T — множество границ, где есть хотя бы одна запись ok."""
    ideas, open_by = [], {}
    oks = [r for r in oks if usable(r)]
    observed_T = observed_T & {r['T'] for r in oks}
    first_at_T = {}
    for r in oks:
        first_at_T.setdefault(r['T'], r['evalAt'])
    last_at = None
    for r in oks:
        at, T = r['evalAt'], r['T']
        if last_at is not None and at <= last_at:
            continue
        last_at = at
        cols = r['cols']
        i_sym, i_st = cols.index('symbol'), cols.index('status')
        status = {row[i_sym]: row[i_st] for row in r['rows']}
        for s, _ in r.get('pre', []):
            status[s] = 'low_24h'
        for s in r.get('noTicker', []):
            status[s] = 'no_ticker'
        active = set(r['active'])
        rowby = {row[i_sym]: row for row in r['rows']}
        failed = data_failures(r)
        for s in r['active']:
            x = open_by.get(s)
            if x:
                x['seen'] += 1
                x['lastSeenAt'], x['lastSeenT'] = at, T
                x['blocks'].add(T)
                continue
            row = rowby.get(s, [])
            m = {c: (row[k] if k < len(row) else None) for k, c in enumerate(cols)}
            # начало неизвестно: обнаружена на первом расчёте границы, а предыдущую границу не наблюдали
            unknown = (T - BLOCK_MS) not in observed_T and at == first_at_T.get(T)
            x = {'symbol': s, 'detectedAt': at, 'T': T, 'insideS': round((at - T) / 1000), 'seen': 1, 'unknownStart': unknown,
                 'lastSeenAt': at, 'lastSeenT': T, 'blocks': {T}, 'noDataT': set(), 'closedAt': None, 'closedT': None, 'reason': None,
                 'rules': r.get('rules'), 'q5': m.get('q5'), 'ratio': m.get('ratio'), 'range': m.get('range'),
                 'spread': m.get('spread'), 'change': m.get('change'), 'turnover24': m.get('turnover24'), 'btcCorr': m.get('btcCorr')}
            ideas.append(x)
            open_by[s] = x
        for s in list(open_by):
            if s in active:
                continue
            if s in failed:
                open_by[s]['noDataT'].add(T)
                continue
            x = open_by.pop(s)
            x['closedAt'], x['closedT'] = at, T
            x['reason'] = status.get(s, 'missing')
    for x in ideas:
        end_T = x['closedT'] if x['closedT'] is not None else x['lastSeenT']
        x['unobserved'] = sum(1 for t in range(x['T'], end_T + 1, BLOCK_MS) if t not in observed_T or (t in x['noDataT'] and t not in x['blocks'] and t != x['closedT']))
    return ideas


# ---------- сводка ----------
def summarize(recs, files, bad, out_dir, journal_path=None):
    oks = [r for r in recs if r.get('kind') == 'ok']
    errs = [r for r in recs if r.get('kind') == 'error']
    if not recs:
        raise SystemExit('Нет записей SLICE в указанных файлах.')
    os.makedirs(out_dir, exist_ok=True)
    by_T = defaultdict(list)
    for r in oks:
        by_T[r['T']].append(r)
    err_T = defaultdict(list)
    for r in errs:
        err_T[r['T']].append(r)
    T_first = min([r['T'] for r in recs])
    T_last = max([r['T'] for r in recs])
    all_T = list(range(T_first, T_last + 1, BLOCK_MS))
    observed = set(by_T)

    # границы.csv
    with open(os.path.join(out_dir, 'границы.csv'), 'w', encoding='utf-8-sig', newline='') as fh:
        w = csv.writer(fh, delimiter=';')
        w.writerow(['T_utc', 'блок_киев', 'день_киев', 'наблюдение', 'расчётов', 'ошибок', 'первый_расчёт_киев', 'через_с',
                    'доступно', 'отсеяно_24ч', 'детально'] + REASONS[:-1] + ['active', 'активные'])
        for T in all_T:
            rs = by_T.get(T, [])
            if rs:
                r = rs[0]
                cols = r['cols']
                st = Counter(row[cols.index('status')] for row in r['rows'])
                w.writerow([utc(T), block_label(T), kyiv_day(T - 1), 'да', len(rs), len(err_T.get(T, [])), kyiv(r['evalAt']),
                            round((r['evalAt'] - T) / 1000), r['checked'], len(r.get('pre', [])), len(r['rows'])]
                           + [st.get(x, 0) for x in REASONS[:-1]] + [st.get('active', 0), ' '.join(r['active'])])
            else:
                w.writerow([utc(T), block_label(T), kyiv_day(T - 1), 'ошибка' if T in err_T else 'нет', 0, len(err_T.get(T, []))]
                           + [''] * (5 + len(REASONS)))

    # пары-по-дням.csv (по первой записи каждой границы — один голос на границу)
    per = defaultdict(lambda: {'detailed': 0, 'active': 0, 'pre': 0, 'st': Counter()})
    for T, rs in by_T.items():
        r = rs[0]
        cols = r['cols']
        d = kyiv_day(T - 1)
        for row in r['rows']:
            k = per[(d, row[0])]
            k['detailed'] += 1
            k['st'][row[cols.index('status')]] += 1
            if row[cols.index('status')] == 'active':
                k['active'] += 1
        for s, _ in r.get('pre', []):
            per[(d, s)]['pre'] += 1
    with open(os.path.join(out_dir, 'пары-по-дням.csv'), 'w', encoding='utf-8-sig', newline='') as fh:
        w = csv.writer(fh, delimiter=';')
        w.writerow(['день_киев', 'пара', 'границ_детально', 'границ_активна', 'границ_отсеяна_24ч'] + REASONS[:-1])
        for (d, s) in sorted(per):
            k = per[(d, s)]
            w.writerow([d, s, k['detailed'], k['active'], k['pre']] + [k['st'].get(x, 0) for x in REASONS[:-1]])

    # идеи.csv
    ideas = rebuild_ideas(oks, observed)
    with open(os.path.join(out_dir, 'идеи.csv'), 'w', encoding='utf-8-sig', newline='') as fh:
        w = csv.writer(fh, delimiter=';')
        w.writerow(['пара', 'обнаружена_киев', 'detectedAt_ms', 'блок_киев', 'через_с', 'появлений', 'блоков', 'закрыта_киев', 'причина',
                    'ненаблюдённых_границ', 'начало_неизвестно', 'q5', 'рост', 'размах_%', 'спред_%', 'изменение_%', 'оборот_24ч', 'корр_btc', 'правила'])
        for x in ideas:
            w.writerow([x['symbol'], kyiv(x['detectedAt']), x['detectedAt'], block_label(x['T']), x['insideS'], x['seen'], len(x['blocks']),
                        kyiv(x['closedAt']), x['reason'] or 'открыта', x['unobserved'], 'да' if x['unknownStart'] else '', x['q5'], x['ratio'], x['range'], x['spread'],
                        x['change'], x['turnover24'], x['btcCorr'], x['rules']])

    # сверка с журналом браузера
    jline = None
    if journal_path:
        with open(journal_path, encoding='utf-8') as fh:
            jd = json.load(fh)
        jj = jd.get('journal', jd)
        jset = {(i['symbol'], i['detectedAt']) for i in jj.get('ideas', [])}
        rmin = oks[0]['evalAt'] if oks else 0
        jset_in = {k for k in jset if k[1] >= rmin}
        rset = {(x['symbol'], x['detectedAt']) for x in ideas if not x['unknownStart']}
        uset = {(x['symbol'], x['detectedAt']) for x in ideas if x['unknownStart']}
        n_unknown = len(uset)
        jset_in -= uset  # у таких идей начало раньше среза — сравнивать не с чем
        jline = (len(jset_in), len(rset), len(jset_in & rset), sorted(jset_in - rset), sorted(rset - jset_in), n_unknown)

    # сводка.md
    days = defaultdict(lambda: {'obs': 0, 'err': 0, 'all': 0})
    for T in all_T:
        d = days[kyiv_day(T - 1)]
        d['all'] += 1
        if T in observed:
            d['obs'] += 1
        elif T in err_T:
            d['err'] += 1
    holes, cur = [], None
    for T in all_T:
        if T not in observed:
            cur = [T, T] if cur is None else [cur[0], T]
        elif cur:
            holes.append(cur)
            cur = None
    if cur:
        holes.append(cur)
    st_all = Counter()
    for T, rs in by_T.items():
        r = rs[0]
        cols = r['cols']
        st_all.update(row[cols.index('status')] for row in r['rows'])
        st_all['low_24h (до свечей)'] += len(r.get('pre', []))
    rules = Counter(r.get('rules') for r in oks)
    thr = Counter(json.dumps(r.get('thresholds'), ensure_ascii=False, sort_keys=True) for r in oks)
    closed = [x for x in ideas if x['closedAt'] is not None]
    reason_cnt = Counter(x['reason'] for x in closed)
    sym_cnt = Counter(x['symbol'] for x in ideas)
    L = []
    L.append('# SCR-004 · сводка полных срезов')
    L.append('')
    L.append('Собрано скриптом `tools/scr-slices-summary.py`. Время — Киев. Описание данных, не оценка отбора и не торговые команды.')
    L.append('')
    L.append('## Источник')
    L.append('')
    L.append('- Файлов: %d; записей: %d (успешных расчётов %d, ошибок %d); нечитаемых строк: %d.' % (len(files), len(recs), len(oks), len(errs), bad))
    L.append('- Период: блоки с %s по %s (%d пятиминутных границ).' % (kyiv(T_first - BLOCK_MS, '%d.%m.%Y %H:%M'), kyiv(T_last, '%d.%m.%Y %H:%M'), len(all_T)))
    L.append('- Версии правил: %s. Наборов порогов: %d.' % (', '.join('%s — %d' % (k, v) for k, v in rules.items()), len(thr)))
    L.append('')
    L.append('## Покрытие наблюдением')
    L.append('')
    L.append('Граница «наблюдалась», если на ней есть хотя бы один успешный расчёт. Остальные — «не наблюдали» (страница закрыта, сон компьютера, сбой). Пропуски нельзя считать отсутствием активности.')
    L.append('')
    L.append('| День (Киев) | Границ в периоде | Наблюдали | Ошибка без расчёта | Не наблюдали | Покрытие |')
    L.append('|---|---:|---:|---:|---:|---:|')
    for d in sorted(days):
        x = days[d]
        L.append('| %s | %d | %d | %d | %d | %.0f%% |' % (d, x['all'], x['obs'], x['err'], x['all'] - x['obs'] - x['err'], 100.0 * x['obs'] / x['all']))
    L.append('')
    if holes:
        L.append('Промежутки без наблюдения (%d):' % len(holes))
        L.append('')
        for a, b in holes[:40]:
            L.append('- %s — %s (%d гр.)' % (kyiv(a - BLOCK_MS, '%d.%m %H:%M'), kyiv(b, '%d.%m %H:%M'), (b - a) // BLOCK_MS + 1))
        if len(holes) > 40:
            L.append('- … ещё %d, полный список — в `границы.csv`' % (len(holes) - 40))
    else:
        L.append('Промежутков без наблюдения нет.')
    L.append('')
    if errs:
        L.append('Ошибки обновления (%d), первые 10:' % len(errs))
        L.append('')
        for r in errs[:10]:
            L.append('- %s: %s' % (kyiv(r['at']), r.get('message', '')))
        L.append('')
    L.append('## Отбор на наблюдённых границах')
    L.append('')
    L.append('Счёт по первому расчёту каждой границы, пара-граница.')
    L.append('')
    L.append('| Статус | Пар-границ |')
    L.append('|---|---:|')
    for k, v in st_all.most_common():
        L.append('| %s | %d |' % (k, v))
    L.append('')
    L.append('## Идеи по правилу идентичности 0.1')
    L.append('')
    L.append('- Восстановлено из срезов: %d, закрыто %d, открыто на конец периода %d.' % (len(ideas), len(closed), len(ideas) - len(closed)))
    L.append('- С ненаблюдёнными границами внутри: %d — их длительность и закрытие ненадёжны.' % sum(1 for x in ideas if x['unobserved']))
    L.append('- С неизвестным началом: %d — обнаружены на первом расчёте после промежутка без наблюдения (или в начале записи), пара могла быть активна раньше.' % sum(1 for x in ideas if x['unknownStart']))
    if reason_cnt:
        L.append('- Причины закрытия: ' + ', '.join('%s — %d' % (k, v) for k, v in reason_cnt.most_common()) + '.')
    if sym_cnt:
        L.append('- Чаще всего: ' + ', '.join('%s — %d' % (k, v) for k, v in sym_cnt.most_common(10)) + '.')
    if jline:
        L.append('- Сверка с журналом браузера (идеи с момента первого среза; из срезов — без идей с неизвестным началом, их %d): в журнале %d, в срезах %d, совпали по паре и моменту %d.' % ((jline[5],) + jline[:3]))
        if jline[3]:
            L.append('  - Только в журнале: ' + ', '.join('%s %s' % (s, kyiv(t)) for s, t in jline[3][:10]))
        if jline[4]:
            L.append('  - Только в срезах: ' + ', '.join('%s %s' % (s, kyiv(t)) for s, t in jline[4][:10]))
    L.append('')
    L.append('## Файлы')
    L.append('')
    L.append('`границы.csv`, `идеи.csv`, `пары-по-дням.csv` — разделитель «;», кодировка UTF-8 (открываются в Excel).')
    L.append('')
    L.append('Прочитанные файлы: ' + ', '.join('`%s`' % os.path.basename(f) for f in files) + '.')
    with open(os.path.join(out_dir, 'сводка.md'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('\n'.join(L) + '\n')
    return {'recs': len(recs), 'ok': len(oks), 'err': len(errs), 'ideas': ideas, 'holes': holes, 'boundaries': len(all_T),
            'observed': len(observed), 'journal': jline, 'days': dict(days)}


# ---------- самопроверка на синтетических данных ----------
def selftest():
    import tempfile
    cols = ['symbol', 'status', 'q5', 'median', 'ratio', 'range', 'spread', 'change', 'turnover24', 'open', 'high', 'low', 'close',
            'bid', 'ask', 'quoteAgeS', 'btcCorr', 'missingMin', 'problems']
    T0 = int(datetime(2026, 12, 21, 18, 0, tzinfo=timezone.utc).timestamp() * 1000)

    def ok(T, at, act, hid):
        rows = [[s, 'active', '400000', '150000', '2.6666666667', '1.2', '0.02', '0.5', '50000000'] + [None] * 7 + [0.1, 0, None] for s in act]
        rows += [[s, st] + [None] * 14 + [None, 0, None] for s, st in hid]
        return {'v': 'SLICE/0.1', 'kind': 'ok', 'key': at, 'T': T, 'evalAt': at, 'asOf': at + 5, 'rules': '0.1', 'thresholds': {'min24': '10000000'},
                'checked': len(rows) + 1, 'detailed': len(rows), 'active': list(act), 'cols': cols, 'rows': rows, 'pre': [['LOWUSDT', '5']], 'noTicker': []}
    B = BLOCK_MS
    recs = [
        ok(T0, T0 + 3000, ['AAA'], [('BBB', 'normal_volume')]),
        ok(T0, T0 + 40000, ['AAA', 'BBB'], []),             # BBB — обнаружение внутри блока
        ok(T0 + B, T0 + B + 3000, ['AAA', 'BBB'], []),
        ok(T0 + 2 * B, T0 + 2 * B + 3000, ['BBB'], [('AAA', 'normal_volume')]),
        # T0+3B не наблюдали
        {'v': 'SLICE/0.1', 'kind': 'error', 'key': T0 + 4 * B + 3000, 'at': T0 + 4 * B + 3000, 'T': T0 + 4 * B, 'shownT': T0 + 2 * B, 'message': 'Нет связи'},
        ok(T0 + 5 * B, T0 + 5 * B + 3000, ['AAA', 'BBB'], []),  # AAA — новая идея, BBB — через пропуск
        ok(T0 + 6 * B, T0 + 6 * B + 3000, [], [('BBB', 'low_5m')]),  # AAA пропала совсем → missing
    ]
    d = tempfile.mkdtemp(prefix='scr-slices-selftest-')
    p1 = os.path.join(d, 'scr-slices-a.ndjson.gz')
    with gzip.open(p1, 'wt', encoding='utf-8') as fh:
        for r in recs[:5]:
            fh.write(json.dumps(r, ensure_ascii=False) + '\n')
    p2 = os.path.join(d, 'scr-slices-b.ndjson')
    with open(p2, 'w', encoding='utf-8') as fh:
        for r in recs[3:]:  # перекрытие с первым файлом — повторы не удваиваются
            fh.write(json.dumps(r, ensure_ascii=False) + '\n')
    # третий источник — папка live/ (запись сервером): повторы с выгрузками не удваиваются,
    # недописанная последняя строка (сервер пишет в эту минуту) считается испорченной и пропускается
    os.makedirs(os.path.join(d, 'live'))
    with open(os.path.join(d, 'live', 'scr-slices-2026-12-21-kyiv.ndjson'), 'w', encoding='utf-8') as fh:
        for r in recs[5:]:
            fh.write(json.dumps(r, ensure_ascii=False) + '\n')
        fh.write('{"v":"SLICE/0.1","kind":"ok","key":')
    jp = os.path.join(d, 'journal.json')
    with open(jp, 'w', encoding='utf-8') as fh:
        json.dump({'journal': {'ideas': [{'symbol': 'AAA', 'detectedAt': T0 + 3000}, {'symbol': 'BBB', 'detectedAt': T0 + 40000},
                                         {'symbol': 'AAA', 'detectedAt': T0 + 5 * B + 3000}]}}, fh)
    rr, files, bad = read_records([d])
    res = summarize(rr, files, bad, os.path.join(d, 'сводка'), jp)
    ideas = [(x['symbol'], x['detectedAt'] - T0, x['seen'], x['reason'], x['unobserved']) for x in res['ideas']]
    checks = [
        (len(files) == 3 and bad == 1 and any(os.sep + 'live' + os.sep in f for f in files), 'папка live/ читается вместе с выгрузками; недописанная строка пропущена'),
        (res['recs'] == 7 and res['ok'] == 6 and res['err'] == 1, 'повторы из трёх файлов не удваиваются: 7 записей, 6 расчётов, 1 ошибка'),
        (res['boundaries'] == 7 and res['observed'] == 5, '7 границ периода, наблюдали 5'),
        (res['holes'] == [[T0 + 3 * B, T0 + 4 * B]], 'промежуток без наблюдения: 2 границы (одна с ошибкой)'),
        (ideas[0] == ('AAA', 3000, 3, 'normal_volume', 0), 'AAA: одна идея на три расчёта, закрыта normal_volume'),
        (ideas[1] == ('BBB', 40000, 4, 'low_5m', 2), 'BBB: обнаружена внутри блока (40 с), идёт через 2 ненаблюдённые границы, закрыта low_5m'),
        (ideas[2] == ('AAA', 5 * B + 3000, 1, 'missing', 0), 'AAA: новое попадание — новая идея; пропала из среза — missing'),
        (len(ideas) == 3, 'всего 3 идеи'),
        (res['journal'][:3] == (1, 1, 1) and res['journal'][5] == 2, 'сверка с журналом: идеи с известным началом совпали (1 из 1), 2 с неизвестным началом исключены с обеих сторон'),
        ([x['unknownStart'] for x in res['ideas']] == [True, False, True], 'начало неизвестно: AAA в начале записи и AAA после пропуска; BBB внутри наблюдаемого блока — известно'),
        (kyiv(T0) == '21.12.2026 20:00:00' and kyiv(int(datetime(2026, 7, 1, 12, tzinfo=timezone.utc).timestamp() * 1000), '%H') == '15', 'Киев: зимой UTC+2, летом UTC+3'),
        (os.path.exists(os.path.join(d, 'сводка', 'сводка.md')) and os.path.exists(os.path.join(d, 'сводка', 'идеи.csv')), 'файлы сводки созданы'),
    ]
    with open(os.path.join(d, 'сводка', 'границы.csv'), encoding='utf-8-sig') as fh:
        gl = list(csv.reader(fh, delimiter=';'))
    checks.append((len(gl) == 8 and gl[4][3] == 'нет' and gl[5][3] == 'ошибка' and gl[1][3] == 'да' and gl[1][4] == '2', 'границы.csv: да / нет / ошибка, два расчёта в первом блоке'))
    # сбой данных не закрывает идею; настоящая причина и нормальный ноль закрывают
    def after(*bad):
        seq = [ok(T0, T0 + 3000, ['AAA'], [('BBB', 'normal_volume')])]
        seq += [dict(b, T=T0 + (i + 1) * B, evalAt=T0 + (i + 1) * B + 3000) for i, b in enumerate(bad)]
        return [(x['seen'], x['reason'], x['unobserved']) for x in rebuild_ideas(seq, {r['T'] for r in seq})]
    good = ok(0, 0, ['AAA'], [('BBB', 'normal_volume')])
    zero = ok(0, 0, [], [('AAA', 'normal_volume'), ('BBB', 'normal_volume')])
    empty = dict(ok(0, 0, [], []), pre=[])
    no_tick = dict(ok(0, 0, [], [('BBB', 'normal_volume')]), noTicker=['AAA'])
    unlisted = dict(ok(0, 0, [], [('BBB', 'normal_volume')]), unlisted=['AAA'])
    aged = ok(0, 0, [], [('AAA', 'stale')])
    aged['rows'][0][cols.index('quoteAgeS')] = '6'
    for name, r in (('gap', ok(0, 0, [], [('AAA', 'gap')])), ('invalid', ok(0, 0, [], [('AAA', 'invalid')])),
                    ('stale без времени', ok(0, 0, [], [('AAA', 'stale')])), ('нет оборота', no_tick),
                    ('вне справочника', unlisted), ('пустой срез', empty)):
        checks.append((after(r, good) == [(2, None, 1)] and after(r, zero) == [(1, 'normal_volume', 1)],
                       'сбой данных (' + name + '): идея ждёт, граница считается ненаблюдённой'))
    checks.append((after(aged) == [(1, 'stale', 0)] and after(zero) == [(1, 'normal_volume', 0)], 'котировка старше порога и нормальный ноль закрывают идею'))
    passed = sum(1 for c, _ in checks if c)
    for c, name in checks:
        print(('OK   ' if c else 'FAIL ') + name)
    print('%d из %d' % (passed, len(checks)))
    import shutil
    shutil.rmtree(d, ignore_errors=True)
    return passed == len(checks)


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description='Сводка полных срезов SCR-004 (SLICE/0.1).')
    ap.add_argument('paths', nargs='*', help='папки или файлы scr-slices-*.ndjson[.gz]')
    ap.add_argument('--out', help='куда писать сводку (по умолчанию <первая папка>/сводка)')
    ap.add_argument('--journal', help='выгрузка журнала SCR-002 (scr-002-journal.json) для сверки')
    ap.add_argument('--selftest', action='store_true', help='самопроверка на синтетических данных')
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if not a.paths:
        ap.error('укажите папку с выгрузками срезов')
    recs, files, bad = read_records(a.paths)
    base = a.paths[0] if os.path.isdir(a.paths[0]) else os.path.dirname(os.path.abspath(a.paths[0]))
    out = a.out or os.path.join(base, 'сводка')
    res = summarize(recs, files, bad, out, a.journal)
    print('Записей %d (расчётов %d, ошибок %d), границ %d, наблюдали %d, идей %d. Сводка: %s' % (
        res['recs'], res['ok'], res['err'], res['boundaries'], res['observed'], len(res['ideas']), os.path.join(out, 'сводка.md')))


if __name__ == '__main__':
    main()

"""python3 -m unittest test_candles — без сети."""
import contextlib
import functools
import hashlib
import io
import json
import os
import random
import tempfile
import unittest
import zipfile
from unittest import mock

import candles as C

M = C.MINUTE
T0 = C.edge('2024-01')[0]


def make(*args, **kw):
    return [list(r) for r in fixed(*args, **kw)]


@functools.lru_cache(None)
def fixed(n, frame='1m', start=T0, seed=1):
    r, price, out, size = random.Random(seed), 100., [], C.SIZE[frame]
    for i in range(n):
        o, c = price, price + r.randint(-9, 9) / 10
        t = start + i * size
        out.append([t, o, max(o, c) + r.randint(0, 5) / 10, min(o, c) - r.randint(0, 5) / 10, c, float(r.randint(0, 999)), t + size - 1])
        price = c
    return out


def check(raw, n=60, frame='1m', listed=None, now=None):
    end = T0 + n * C.SIZE[frame]
    return C.complete(raw, frame, T0, end, end if now is None else now, listed)


class Complete(unittest.TestCase):
    def refuse(self, code, raw, at=None, **k):
        with self.assertRaises(C.Refused) as e:
            check(raw, **k)
        self.assertEqual(e.exception.code, code)
        if at is not None:
            self.assertEqual(e.exception.at, at)

    def test_good(self):
        raw = make(60)
        rows, report = check(raw)
        self.assertEqual(rows, [r[:6] for r in raw])
        self.assertEqual((report['bars'], report['copies_removed'], report['partial_listing_removed']), (60, 0, 0))

    def test_every_missing_bar_and_edges(self):
        raw = make(60)
        for i in range(60):
            self.refuse('missing', raw[:i] + raw[i + 1:], at=raw[i][0])
        for n in (1, 7, 59):
            self.refuse('missing', raw[n:], at=T0)
            self.refuse('missing', raw[:-n], at=raw[-n][0])
        self.refuse('missing', [], at=T0)

    def test_every_copy_and_conflict(self):
        raw = make(60)
        for i in range(60):
            rows, report = check(raw[:i + 1] + [list(raw[i])] + raw[i + 1:])
            self.assertEqual((len(rows), report['copies_removed']), (60, 1))
            for field in range(1, 7):
                twin = list(raw[i])
                twin[field] += 1
                self.refuse('conflict', raw[:i + 1] + [twin] + raw[i + 1:], at=raw[i][0])
        # Копия не закрывает соседнюю дыру.
        self.refuse('missing', raw[:9] + [raw[8]] + raw[10:], at=raw[9][0])

    def test_order_grid_outside(self):
        raw = make(60)
        self.refuse('missing', raw[:5] + [raw[6], raw[5]] + raw[7:])
        self.refuse('order', raw[:9] + [raw[3]] + raw[9:], at=raw[3][0])
        for shift in (1, -1, 1000):
            self.refuse('grid', raw[:9] + [[raw[9][0] + shift, *raw[9][1:]]] + raw[10:])
        self.refuse('grid', [[r[0] * 1000 + 1, *r[1:]] for r in raw])
        self.refuse('grid', [[float(raw[0][0]), *raw[0][1:]]] + raw[1:])
        self.refuse('outside', make(61))
        self.refuse('outside', make(61, start=T0 - M))

    def test_unclosed(self):
        raw = make(60)
        for i in (0, 30, 59):
            for shift in (-1, 1, -30000):
                bad = [list(r) for r in raw]
                bad[i][6] += shift
                self.refuse('unclosed', bad, at=raw[i][0])
        end = raw[-1][0] + M
        self.refuse('window_open', raw, now=end - 1)
        check(raw, now=end)

    def test_values(self):
        raw = make(60)
        nan, inf = float('nan'), float('inf')
        for i in (0, 59):
            for field, values in ((1, (0, -1, nan, inf, 1e9)), (2, (nan, inf, .1)), (3, (0, -1, nan, 1e9)), (4, (0, nan, 1e9)), (5, (-1, nan, inf))):
                for v in values:
                    bad = [list(r) for r in raw]
                    bad[i][field] = v
                    self.refuse('values', bad, at=raw[i][0])

    def test_window(self):
        for a, b in ((T0 + 1, T0 + M), (T0, T0 + 1), (T0, T0), (T0 + M, T0)):
            with self.assertRaises(C.Refused) as e:
                C.complete([], '1m', a, b, b)
            self.assertEqual(e.exception.code, 'window')


class Idle(unittest.TestCase):
    refuse = Complete.refuse

    def test_day_without_trades(self):
        for frame, day in (('1m', 1440), ('15m', 96), ('1d', 1)):
            n = 3 * day
            raw = [[*r[:5], 5., r[6]] for r in make(n, frame)]
            for at in {0, day // 2, n - day}:
                bad = [[*r[:5], 0. if at <= i < at + day else 5., r[6]] for i, r in enumerate(raw)]
                self.refuse('no_trades', bad, at=raw[at][0], n=n, frame=frame)
                bad[at + day - 1][5] = .5                    # на свечу меньше суток
                self.assertEqual(check(bad, n, frame)[1]['longest_idle_hours'], (day - 1) * C.SIZE[frame] / C.HOUR)
        # Два простоя по полсуток не складываются.
        split = [[*r[:5], 5. if i == 48 else 0., r[6]] for i, r in enumerate(make(97, '15m'))]
        self.assertEqual(check(split, 97, '15m')[1]['longest_idle_hours'], 12)


class Ended(unittest.TestCase):
    def test_end(self):
        size, raw = 15 * M, [[*r[:5], 5., r[6]] for r in make(300, '15m')]
        end = T0 + 300 * size
        for k in (1, 40, 299):
            for into in (M, size - M, size):                 # конец внутри свечи k-1 и на её границе
                ended = T0 + (k - 1) * size + into
                dead = raw[:k] + [[*r[:5], 0., r[6]] for r in raw[k:]]
                rows, report = C.complete(dead, '15m', T0, end, end, None, ended)
                self.assertEqual((len(rows), report['dead_removed'], report['ended']), (k, 300 - k, ended))
                C.complete(dead[:k + 3], '15m', T0, end, end, None, ended)      # архив оборван после конца
                for bad, code, at in ((dead[:-1] + [raw[-1]], 'after_end', raw[-1][0]), (dead[:k - 1] + dead[k:], 'missing', raw[k - 1][0])):
                    with self.assertRaises(C.Refused) as e:
                        C.complete(bad, '15m', T0, end, end, None, ended)
                    self.assertEqual((e.exception.code, e.exception.at), (code, at))
        quiet = [[*r[:5], 5. if i < 39 else 0., r[6]] for i, r in enumerate(raw)]
        with self.assertRaises(C.Refused) as e:
            C.complete(quiet, '15m', T0, end, end, None, T0 + 39 * size + M)
        self.assertEqual((e.exception.code, e.exception.at), ('end_mismatch', T0 + 39 * size))
        C.complete(raw[:-1] + [[*raw[-1][:5], 0., raw[-1][6]]], '15m', T0, end, end, None, end + M)   # конец торгов за окном
        with self.assertRaises(C.Refused) as e:
            C.complete(raw, '15m', T0, end, end, T0 + size, T0 + size)
        self.assertEqual(e.exception.code, 'ended_before')


class Listing(unittest.TestCase):
    refuse = Complete.refuse

    def test_partial_first_bar(self):
        raw = make(8, '15m')
        size = 15 * M
        for i in range(8):
            born = T0 + i * size
            rows, report = check(raw[i:], 8, '15m', born)            # ровно на границе свеча полная
            self.assertEqual((len(rows), report['partial_listing_removed']), (8 - i, 0))
            if i < 7:
                for late in (1, M, size - 1):
                    rows, report = check(raw[i:], 8, '15m', born + late)
                    self.assertEqual((rows[0][0], report['partial_listing_removed']), (born + size, 1))
                    check(raw[i + 1:], 8, '15m', born + late)        # неполной свечи может не быть вовсе
        self.refuse('not_listed', raw[7:], n=8, frame='15m', listed=raw[7][0] + 1)

    def test_listing_does_not_hide_loss(self):
        raw, size = make(8, '15m'), 15 * M
        self.refuse('missing', raw[3:], n=8, frame='15m')            # без подтверждения
        born = T0 + 2 * size + M
        self.refuse('missing', raw[4:], at=raw[3][0], n=8, frame='15m', listed=born)
        self.refuse('missing', raw[2:-1], n=8, frame='15m', listed=born)
        self.refuse('before_listing', raw[1:], at=raw[1][0], n=8, frame='15m', listed=born)
        bad = [list(r) for r in raw[2:]]
        bad[0][5] = -1
        self.refuse('values', bad, n=8, frame='15m', listed=born)    # исключаемая свеча тоже читаемая


class Time(unittest.TestCase):
    def test_boundary(self):
        rows, _ = check(make(60))
        for i, r in enumerate(rows):
            end = r[0] + M
            self.assertEqual(len(C.available(rows, '1m', end - 1)), i)
            self.assertEqual(len(C.available(rows, '1m', end)), i + 1)

    def test_no_future(self):
        raw = make(60)
        for n in range(1, 61):
            now = T0 + n * M
            wild = [list(r) for r in raw]
            for r in wild[n:]:
                r[1:6] = [5e5, 9e5, 1e5, 7e5, 1e9]
            self.assertEqual(check(raw[:n], n), check(wild[:n], n))
            a, b = (C.available([r[:6] for r in x], '1m', now) for x in (raw, wild))
            self.assertEqual(a, b)
            self.assertEqual(C.group(a, '1m', '5m'), C.group(b, '1m', '5m'))
            # Старшая свеча видна только вместе со своей последней минутой.
            self.assertEqual(len(C.group(a, '1m', '5m')), n // 5)

    def test_group(self):
        rows = [r[:6] for r in make(47)]
        for cut in range(16):
            got = C.group(rows[cut:], '1m', '15m')
            first = 0 if cut == 0 else 1
            self.assertEqual([g[0] for g in got], [T0 + k * 15 * M for k in range(first, 3)])
            for g in got:
                part = [r for r in rows if g[0] <= r[0] < g[0] + 15 * M]
                self.assertEqual(g, [part[0][0], part[0][1], max(r[2] for r in part), min(r[3] for r in part), part[-1][4], sum(r[5] for r in part)])
        with self.assertRaises(C.Refused):
            C.group(rows[:20] + rows[21:], '1m', '15m')
        for a, b in (('5m', '1m'), ('1m', '1m')):
            with self.assertRaises(C.Refused):
                C.group(rows, a, b)


class Payments(unittest.TestCase):
    """Сутки по 8 ч, потом 4 ч, 1 ч и снова 4 ч. На каждом стыке шаг ещё прежний."""
    END = T0 + 72 * C.HOUR

    def make(self):
        out, at = [], 0
        for hours, until in ((8, 24), (4, 48), (1, 56), (4, 72)):
            while at < until:
                out.append([T0 + at * C.HOUR + len(out) % 7, hours, len(out) / 1e5])
                at += hours
        return out

    def refuse(self, code, raw, at=None, start=T0, listed=None):
        with self.assertRaises(C.Refused) as e:
            C.payments(raw, start, self.END, listed)
        self.assertEqual(e.exception.code, 'funding_' + code)
        if at is not None:
            self.assertEqual(e.exception.at, at)

    def test_good(self):
        raw = self.make()
        rows, report = C.payments(raw, T0, self.END)
        self.assertEqual(rows, [[t, r] for t, _, r in raw])
        self.assertEqual(report, {'payments': len(raw), 'copies_removed': 0, 'interval_change_unsure': [T0 + 24 * C.HOUR, T0 + 48 * C.HOUR]})

    def test_every_loss_copy_conflict(self):
        raw = self.make()
        for i, item in enumerate(raw):
            lost = raw[:i] + raw[i + 1:]
            if item[0] // C.HOUR * C.HOUR == T0 + 55 * C.HOUR:    # перед удлинением шага потерю не отличить: пометка
                self.assertIn(T0 + 56 * C.HOUR, C.payments(lost, T0, self.END)[1]['interval_change_unsure'])
            else:
                self.refuse('missing', lost)
            rows, report = C.payments(raw[:i + 1] + [list(item)] + raw[i + 1:], T0, self.END)
            self.assertEqual((len(rows), report['copies_removed']), (len(raw), 1))
            twin = [item[0], item[1], item[2] + 1e-6]
            self.refuse('conflict', raw[:i + 1] + [twin] + raw[i + 1:], at=item[0])
            for bad in (float('nan'), float('inf'), 1., -1.):
                self.refuse('values', raw[:i] + [[item[0], item[1], bad]] + raw[i + 1:])
            for bad in (0, 3, 12):
                self.refuse('grid', raw[:i] + [[item[0], bad, item[2]]] + raw[i + 1:])
            for shift in (1100, -1100, 30 * M):
                self.refuse('grid', raw[:i] + [[item[0] + shift, item[1], item[2]]] + raw[i + 1:])
        self.refuse('missing', [])
        self.refuse('grid', [[T0 + 4 * C.HOUR, 8, 0.]])

    def test_order_outside_edges(self):
        raw = self.make()
        self.refuse('order', raw[:9] + [raw[2]] + raw[9:], at=raw[2][0])
        self.refuse('outside', raw + [[self.END, 4, 0.]])
        self.refuse('outside', [[T0 - 8 * C.HOUR, 8, 0.]] + raw)
        self.refuse('missing', raw[:-1], at=T0 + 68 * C.HOUR)
        self.refuse('missing', raw[1:], at=T0)

    def test_listing(self):
        raw = self.make()
        for late in (-1, 0):                                 # торги начались не позже окна
            C.payments(raw, T0, self.END, T0 + late)
        for born in (1, 8 * C.HOUR - 1):
            self.assertEqual(len(C.payments(raw[1:], T0, self.END, T0 + born)[0]), len(raw) - 1)
            self.refuse('missing', raw[2:], at=T0 + 8 * C.HOUR, listed=T0 + born)
            self.refuse('missing', raw, listed=T0 + born)
        self.assertEqual(len(C.payments(raw[2:], T0, self.END, T0 + 8 * C.HOUR)[0]), len(raw) - 2)

    def test_no_payment_due(self):
        end = T0 + 24 * C.HOUR
        self.assertEqual(C.payments([], T0, end, T0 + 16 * C.HOUR)[1], {'payments': 0, 'copies_removed': 0, 'interval_change_unsure': [end]})
        for listed in (None, T0, T0 + 16 * C.HOUR - 1):
            with self.assertRaises(C.Refused):
                C.payments([], T0, end, listed)

    def test_interval_change(self):
        h = C.HOUR
        big = [[T0, 8, 0.], [T0 + 8 * h, 4, 0.], [T0 + 12 * h, 4, 0.]]
        self.assertEqual(C.payments(big, T0, T0 + 16 * h)[1]['interval_change_unsure'], [T0 + 8 * h])
        small = [[T0, 8, 0.], [T0 + 4 * h, 4, 0.], [T0 + 8 * h, 4, 0.]]
        self.assertEqual(C.payments(small, T0, T0 + 12 * h)[1]['interval_change_unsure'], [])
        # Шаг стал длиннее: платёж встаёт на ближайшую точку новой сетки, но не дальше.
        for was in range(1, 4):
            raw = [[T0 + i * h, 1, 0.] for i in range(was + 1)] + [[T0 + 4 * h, 4, 0.]]
            self.assertEqual(C.payments(raw, T0, T0 + 8 * h)[1]['interval_change_unsure'], [] if was == 3 else [T0 + 4 * h])
            self.refuse('missing', raw[:-1] + [[T0 + 8 * h, 4, 0.]], at=T0 + (was + 1) * h)
        # Шаг стал короче не в точке прежней сетки: отказ.
        self.refuse('missing', [[T0, 8, 0.], [T0 + 4 * h, 1, 0.]], at=T0 + h)


class Files(unittest.TestCase):
    """Архив подменён словарём url → байты."""

    def setUp(self):
        self.web = {}
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = temp.name
        patch = mock.patch.object(C, 'read', self.read)
        patch.start()
        self.addCleanup(patch.stop)

    def read(self, url):
        if url.startswith(C.INDEX):
            keys = sorted(u.split('vision/')[1] for u in self.web if u.endswith('.zip'))
            name, frame = url.split('klines%2F')[1].split('%2F')[:2]
            return ''.join(f'<Key>{k}</Key>' for k in keys if f'/{name}/{frame}/' in k).encode()
        if url not in self.web:
            raise C.Refused('file', None, '404 ' + url)
        return self.web[url]

    def put(self, symbol, frame, month, rows, member=None):
        name = f'{symbol}-{frame}-{month}'
        lines = ['open_time,open,high,low,close,volume,close_time,quote_volume,count'] + \
                [','.join(map(str, [r[0], *r[1:5], 1, r[6], r[5], 3])) for r in rows]
        self.pack(f'klines/{symbol}/{frame}', name, lines, member)

    def pack(self, kind, name, lines, member=None):
        data = io.BytesIO()
        with zipfile.ZipFile(data, 'w') as z:
            z.writestr(member or name + '.csv', '\n'.join(lines) + '\n')
        url = f'{C.ROOT}{kind}/{name}.zip'
        self.web[url] = data.getvalue()
        self.web[url + '.CHECKSUM'] = f'{hashlib.sha256(data.getvalue()).hexdigest()}  {name}.zip\n'.encode()

    def coin(self, symbol, months=('2024-01', '2024-02'), born=None):
        for m in months:
            a, b = C.edge(m)
            for frame in ('1m', '15m'):
                size, start = C.SIZE[frame], a
                if born and a < born < b:
                    start = born // size * size
                self.put(symbol, frame, m, make((b - start) // size, frame, start))
            begin = a if not (born and a < born < b) else (born // (8 * C.HOUR) + 1) * 8 * C.HOUR
            self.rates(symbol, m, range(begin, b, 8 * C.HOUR))

    def rates(self, symbol, month, times):
        self.pack(f'fundingRate/{symbol}', f'{symbol}-fundingRate-{month}',
                  ['calc_time,funding_interval_hours,last_funding_rate'] + [f'{t + 3},8,0.0001' for t in times])

    def test_lost_payment_writes_nothing(self):
        self.coin('AUSDT'), self.coin('BUSDT')
        times = list(range(*C.edge('2024-02'), 8 * C.HOUR))
        self.rates('BUSDT', '2024-02', times[:40] + times[41:])
        self.assertIn('funding_missing', self.run_main('AUSDT,BUSDT')[0])
        self.assertEqual(os.listdir(self.dir), [])
        self.pack('fundingRate/BUSDT', 'BUSDT-fundingRate-2024-02', ['1,8'])
        self.assertIn('unreadable', self.run_main('BUSDT')[0])

    def run_main(self, symbols, first='2024-01', last='2024-02', name='out'):
        text, folder = io.StringIO(), os.path.join(self.dir, name)
        with contextlib.redirect_stdout(text):
            try:
                C.main(symbols, '15m', first, last, folder)
            except SystemExit as e:
                return str(e) + '\n' + text.getvalue(), folder
        return '', folder

    def report(self, folder):
        with open(os.path.join(folder, 'check.jsonl'), encoding='utf8') as f:
            return json.loads(f.readline())

    def test_written(self):
        self.coin('AUSDT')
        error, folder = self.run_main('AUSDT')
        self.assertEqual(error, '')
        with open(os.path.join(folder, 'AUSDT.json'), encoding='utf8') as f:
            got = json.load(f)
        self.assertEqual(len(got['rows']), 60 * 96)
        self.assertEqual(sorted(got), ['funding', 'rows', 'symbol'])
        self.assertEqual(sorted(os.listdir(folder)), ['AUSDT.json', 'check.jsonl'])
        self.assertEqual(self.report(folder)['funding'], {'payments': 180, 'copies_removed': 0, 'interval_change_unsure': []})
        self.assertEqual(os.listdir(self.dir), ['out'])

    def test_one_bad_coin_writes_nothing(self):
        self.coin('AUSDT'), self.coin('BUSDT')
        a, b = C.edge('2024-02')
        self.put('BUSDT', '15m', '2024-02', make((b - a) // (15 * M) - 1, '15m', a))
        error, folder = self.run_main('AUSDT,BUSDT')
        self.assertIn('missing', error)
        self.assertEqual(os.listdir(self.dir), [])

    def test_existing_folder_untouched(self):
        self.coin('AUSDT')
        os.mkdir(os.path.join(self.dir, 'out'))
        error, folder = self.run_main('AUSDT')
        self.assertIn('Папка уже есть', error)
        self.assertEqual(os.listdir(folder), [])

    def test_listing_from_minutes(self):
        born = C.edge('2024-02')[0] + 100 * M
        self.coin('NEWUSDT', ('2024-02',), born)
        error, folder = self.run_main('NEWUSDT')
        self.assertEqual(error, '')
        report = self.report(folder)
        self.assertEqual((report['listed'], report['first'], report['partial_listing_removed']), (born, born + 5 * M, 1))
        # Потерян первый день M15, минуты на месте.
        size = 15 * M
        start = born // size * size + 96 * size
        self.put('NEWUSDT', '15m', '2024-02', make((C.edge('2024-02')[1] - start) // size, '15m', start))
        self.assertIn('missing', self.run_main('NEWUSDT', name='two')[0])

    def stopped(self, bar, extra=None, cut=None):
        """Последняя сделка во второй минуте свечи bar февраля, дальше пустые свечи."""
        self.coin('OLDUSDT')
        a, b = C.edge('2024-02')
        ended = a + bar * 15 * M + 2 * M
        for frame in ('1m', '15m'):
            size = C.SIZE[frame]
            rows = [[*r[:5], 7. if r[0] < ended or r[0] // size * size == extra else 0., r[6]] for r in make((b - a) // size, frame, a)]
            self.put('OLDUSDT', frame, '2024-02', [r for r in rows if cut is None or r[0] < cut])
        self.rates('OLDUSDT', '2024-02', range(a, ended, 8 * C.HOUR))
        return ended

    def test_delisted(self):
        day = 1440 * M
        ended = self.stopped(1000)
        error, folder = self.run_main('OLDUSDT')
        self.assertEqual(error, '')
        report = self.report(folder)
        self.assertEqual((report['ended'], report['bars'], report['dead_removed']), (ended, 31 * 96 + 1001, 29 * 96 - 1001))
        # Архив оборван ровно через сутки и на минуту раньше.
        self.stopped(1000, cut=ended + day)
        self.assertEqual(self.run_main('OLDUSDT', name='two')[0], '')
        self.stopped(1000, cut=ended + day - M)
        self.assertIn('missing', self.run_main('OLDUSDT', name='three')[0])

    def test_born_and_delisted_in_one_month(self):
        a, b = C.edge('2024-02')
        born, ended = a + 100 * 15 * M, a + 1000 * 15 * M
        self.coin('DUSDT', ('2024-02',), born)
        for frame in ('1m', '15m'):
            size = C.SIZE[frame]
            self.put('DUSDT', frame, '2024-02', [[*r[:5], 7. if r[0] < ended else 0., r[6]] for r in make((b - born) // size, frame, born)])
        self.rates('DUSDT', '2024-02', range((born // (8 * C.HOUR) + 1) * 8 * C.HOUR, ended, 8 * C.HOUR))
        error, folder = self.run_main('DUSDT')
        self.assertEqual(error, '')
        report = self.report(folder)
        self.assertEqual((report['listed'], report['ended'], report['bars']), (born, ended, 900))

    def test_delisted_needs_proof(self):
        a, b = C.edge('2024-02')
        ended = self.stopped(1000, extra=b - 15 * M)                 # торги возобновились
        self.assertIn('no_trades', self.run_main('OLDUSDT')[0])
        self.stopped(1000)
        size = 15 * M                                                 # сделка в M15, которой нет в M1
        rows = [[*r[:5], 7. if r[0] < ended or r[0] == b - size else 0., r[6]] for r in make((b - a) // size, '15m', a)]
        self.put('OLDUSDT', '15m', '2024-02', rows)
        self.assertIn('after_end', self.run_main('OLDUSDT')[0])
        self.stopped(1000)
        self.put('OLDUSDT', '15m', '2024-02', [[*r[:5], 7. if r[0] < ended else 0., r[6]] for i, r in enumerate(make((b - a) // size, '15m', a)) if i != 500])
        self.assertIn('missing', self.run_main('OLDUSDT')[0])
        self.stopped(1000)
        minutes = [[*r[:5], 7. if r[0] < ended else 0., r[6]] for i, r in enumerate(make((b - a) // M, '1m', a)) if i != 20000]
        self.put('OLDUSDT', '1m', '2024-02', minutes)                 # дыра в минутах, которыми доказан конец
        self.assertIn('no_trades', self.run_main('OLDUSDT')[0])
        self.assertEqual(os.listdir(self.dir), [])

    def test_delisted_archive_stops(self):
        """Файлов за последний месяц нет вовсе."""
        self.stopped(1000)
        self.assertEqual(self.run_main('OLDUSDT', last='2024-03')[0], '')
        self.coin('AUSDT')                                            # живая монета без последнего файла
        self.assertIn('missing', self.run_main('AUSDT', last='2024-03', name='two')[0])

    def test_old_coin_needs_every_month(self):
        self.coin('AUSDT', ('2023-12', '2024-02'))
        self.assertIn('404', self.run_main('AUSDT')[0])

    def test_damaged_archive(self):
        self.coin('AUSDT')
        url = C.ROOT + 'klines/AUSDT/15m/AUSDT-15m-2024-01.zip'
        keep = dict(self.web)
        self.web[url] = keep[url][:-1] + b'x'
        self.assertIn('checksum', self.run_main('AUSDT')[0])
        self.web = dict(keep)
        self.web[url + '.CHECKSUM'] = keep[url + '.CHECKSUM'].replace(b'2024-01', b'2024-02')
        self.assertIn('checksum', self.run_main('AUSDT')[0])
        self.web = dict(keep)
        self.put('AUSDT', '15m', '2024-01', make(2976, '15m'), member='other.csv')
        self.assertIn('member', self.run_main('AUSDT')[0])
        self.web = dict(keep)
        self.web[url] = b'not a zip'
        self.web[url + '.CHECKSUM'] = f"{hashlib.sha256(b'not a zip').hexdigest()}  AUSDT-15m-2024-01.zip".encode()
        self.assertIn('member', self.run_main('AUSDT')[0])
        self.web = dict(keep)
        self.pack('klines/AUSDT/15m', 'AUSDT-15m-2024-01', ['1704067200000,1,x'])
        self.assertIn('unreadable', self.run_main('AUSDT')[0])

    def test_closed_period(self):
        for first, last in (('2026-06', '2026-07'), ('2026-12', '2027-01'), ('2024-02', '2024-01'), ('2024-1', '2024-02'), ('2024-01', '2024-13')):
            with self.assertRaises(C.Refused):
                C.span(first, last)
        self.assertEqual(C.span('2023-11', '2024-02'), ['2023-11', '2023-12', '2024-01', '2024-02'])


if __name__ == '__main__':
    unittest.main()

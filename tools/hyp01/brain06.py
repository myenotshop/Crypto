"""BRAIN-06. Single synthetic stream. No trading interface or external calls."""
from contextlib import contextmanager
from dataclasses import asdict
import json
import sqlite3

from radar import read_radar

MODEL = 'brain06/1'
CONTINUE = 'continue'
STOP = 'no_continuation'
PASS = 'unknown'


def encode(data):
    return json.dumps(data, sort_keys=True, separators=(',', ':'), allow_nan=False)


def vote(peers):
    # Chronological pairs of [decision time, continuation flag].
    n = len(peers)
    yes = sum(y for _, y in peers)
    if n < 4:
        return PASS, 'few_examples'
    if 5 * max(yes, n - yes) < 4 * n:
        return PASS, 'mixed_evidence'
    return (CONTINUE if yes > n - yes else STOP), 'majority'


def explain(card):
    if card['group'] is None:
        return 'Воздержание. Радар не подтвердил повторное ускорение (' + card['radar']['reason'] + ').'
    yes = sum(y for _, y in card['peers'])
    n = len(card['peers'])
    head = {'few_examples': 'Мало примеров', 'mixed_evidence': 'Примеры противоречат друг другу',
            'majority': 'Есть устойчивое большинство'}[card['why']]
    answer = {CONTINUE: 'ожидаю продолжение', STOP: 'не ожидаю продолжения',
              PASS: 'воздерживаюсь'}[card['answer']]
    bucket = 'от 3 медиан' if card['group'] == 'high' else 'от двух до трёх медиан (менее трёх)'
    return (f'{head}, {answer}. Оборот за 5 минут — {bucket}. '
            f'Из {n} похожих эпизодов продолжение через 15 минут было в {yes}, '
            f'без продолжения — {n-yes}.')


@contextmanager
def writing(db):
    db.execute('BEGIN IMMEDIATE')
    try:
        yield
        db.commit()
    except BaseException:
        db.rollback()
        raise


class Brain:
    """Append-only API. One local SIM database per experiment, trusted event clock."""
    version = MODEL

    def __init__(self, core, path):
        self.k = core
        self.db = sqlite3.connect(path, isolation_level=None)
        self.db.execute('PRAGMA foreign_keys=ON')
        try:
            with writing(self.db):
                self.db.execute('CREATE TABLE IF NOT EXISTS model(id INTEGER PRIMARY KEY CHECK(id=1), version TEXT NOT NULL)')
                if not self.db.execute('SELECT 1 FROM model').fetchone():
                    old = self.db.execute("SELECT 1 FROM sqlite_master WHERE name='episodes'").fetchone()
                    if old and self.version != MODEL:
                        raise ValueError('use a fresh experiment for a new version')
                    self.db.execute('INSERT INTO model VALUES (1,?)', (self.version,))
                if self.db.execute('SELECT version FROM model').fetchone()[0] != self.version:
                    raise ValueError('different experiment version')
        except BaseException:
            self.db.close()
            raise
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS episodes(
          at INTEGER PRIMARY KEY, family TEXT UNIQUE NOT NULL, bucket TEXT,
          card TEXT NOT NULL, evidence TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS outcomes(
          at INTEGER PRIMARY KEY REFERENCES episodes(at), received INTEGER NOT NULL,
          price TEXT NOT NULL, continued INTEGER NOT NULL CHECK(continued IN (0,1)));
        CREATE INDEX IF NOT EXISTS similar ON episodes(bucket,at);
        """)

    def close(self):
        self.db.close()

    def recall(self, at):
        row = self.db.execute('SELECT card FROM episodes WHERE at=?', (at,)).fetchone()
        if not row:
            raise KeyError(at)
        card = json.loads(row[0])
        if card['model'] != self.version or card['radar']['at'] != at:
            raise ValueError('different version or time')
        return card

    def _clock(self):
        return self.db.execute("""SELECT MAX(t) FROM (
            SELECT MAX(at) t FROM episodes UNION ALL SELECT MAX(received) FROM outcomes
        )""").fetchone()[0]

    def decide(self, family, at, events):
        k = self.k
        if not isinstance(family, str) or not family.strip() or family != family.strip():
            raise ValueError('missing canonical episode family')
        if type(at) is not int or at % k.M5:
            raise ValueError('M5 clock')
        with writing(self.db):
            prior = self.db.execute('SELECT family FROM episodes WHERE at=?', (at,)).fetchone()
            if prior:
                if prior[0] != family:
                    raise ValueError('time already assigned')
                # Retrieval, not a new evaluation. Do not even read a later feed.
                return self.recall(at)
            clock = self._clock()
            if clock is not None and at < clock:
                raise ValueError('cannot backdate decision')
            if self.db.execute('SELECT 1 FROM episodes WHERE family=?', (family,)).fetchone():
                raise ValueError('family already recorded')

            left = at - k.DAY - k.REPEAT + k.M5
            known = []
            for t, received, bar in events:
                if type(t) is not int or type(received) is not int:
                    raise ValueError('unplaceable observation')
                if left <= t < at and received <= at:
                    if bar is not None and (type(bar) is not tuple or len(bar) != 5
                                            or any(type(x) is not int for x in bar)):
                        bar = None
                    known.append((t, received, bar))
            reading = read_radar(k, known, at)
            side = {'up_after_break': 1, 'down_after_break': -1}.get(reading.reason)
            bucket, price, volumes = None, None, None
            peers = []
            answer, why = PASS, 'radar_abstained'
            if reading.verdict == 'REPEAT' and side is not None:
                rows = {t: r for t, _, r in known}
                bars = k.Bars(rows)
                price = rows[at-k.MIN][3]
                recent = bars.turnover(at-k.M5, at)
                prev = sorted(bars.turnover(at-i*k.M5, at-(i-1)*k.M5) for i in range(2, 14))
                twice = prev[5] + prev[6]
                volumes = [2*recent, twice]  # exact ratio, no float rounding
                bucket = 'high' if 2*recent >= 3*twice else 'regular'
                # Non-overlapping target windows, most recent occurrence first.
                boundary = at
                for t, y in self.db.execute("""
                    SELECT e.at, o.continued FROM episodes e JOIN outcomes o USING(at)
                    WHERE e.bucket=? AND o.received<? ORDER BY e.at DESC""", (bucket, at)):
                    if t + 3*k.M5 <= boundary:
                        peers.append([t, y])
                        boundary = t
                    if len(peers) == 6:
                        break
                peers.reverse()
                answer, why = vote(peers)
            card = dict(model=self.version, family=family, radar=asdict(reading), side=side,
                        price=price, group=bucket, ratio=volumes, peers=peers,
                        answer=answer, why=why)
            self.before_save(card)
            self.db.execute('INSERT INTO episodes VALUES (?,?,?,?,?)',
                            (at, family, bucket, encode(card), encode(known)))
            return json.loads(encode(card))

    def before_save(self, card):
        pass

    def verify_radar(self, at):
        card = self.recall(at)
        raw, = self.db.execute('SELECT evidence FROM episodes WHERE at=?', (at,)).fetchone()
        original = ((t, a, None if r is None else tuple(r)) for t,a,r in json.loads(raw))
        return encode(asdict(read_radar(self.k, original, at))) == encode(card['radar'])

    def observe(self, at, family, minute_open, received, price):
        """Commit the close of exactly minute 15. Pass the actual delivery time."""
        if any(type(x) is not int for x in (at, minute_open, received, price)):
            raise ValueError('integer time and scaled close required')
        end = at + 3*self.k.M5
        if minute_open != end-self.k.MIN or received < end or price <= 0:
            raise ValueError('wrong outcome horizon, availability or price')
        with writing(self.db):
            card = self.recall(at)
            if card['family'] != family or card['group'] is None:
                raise ValueError('ineligible or mismatched episode')
            y = int((price-card['price'])*card['side'] > 0)
            record = (received, str(price), y)
            old = self.db.execute('SELECT received,price,continued FROM outcomes WHERE at=?',
                                  (at,)).fetchone()
            if old:
                if old != record:
                    raise ValueError('conflicting outcome')
                return y
            if received < self._clock():
                raise ValueError('cannot backdate delivery')
            self.db.execute('INSERT INTO outcomes VALUES (?,?,?,?)', (at, *record))
            return y

    def mistakes(self):
        for card, actual in self.db.execute(
                'SELECT card,continued FROM episodes JOIN outcomes USING(at) ORDER BY at'):
            original = json.loads(card)
            if original['answer'] not in (PASS, CONTINUE if actual else STOP):
                yield original, actual

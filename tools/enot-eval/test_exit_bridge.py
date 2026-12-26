"""Synthetic sale bridges. Fixture adapted from ACK #313."""
from unittest import TestCase

import capital
import equity_grid as eq
import tick_horizon as tape

P = 1800000000000
STEP, W = 3000, 1000
H0, H1 = P+60000, P+63000              # проверяемый интервал
BUY = dict(A=45, B=40)
TB = P+31000                           # вход B, срок через 60 с, далеко за H1
KEY = {s: ("s"+s, s) for s in "AB"}

def trades(s, inner):
    """inner: (мс от H0, цена, задержка). Базовая сделка за 1 мс до каждой точки сетки."""
    raw = [(P+j*STEP-1, BUY[s], 1) for j in range(32)]+[(H0+t, p, d) for t, p, d in inner]
    if s == "B": raw.append((H0+1700, 40, 5))         # иначе цена B устареет через 2 с
    raw.sort(key=lambda r: r[0])
    return [dict(kind="trade", stream="synthetic/trade/v1/"+s, seq=n, event_ms=e, price=p, received_ms=e+d)
            for n, (e, p, d) in enumerate(raw)]

def mark(s, full, edge, got):
    return dict(kind="mark", stream="synthetic/trade/v1/"+s, through_ms=edge, received_ms=got,
                last_seq=max(r["seq"] for r in full if r["event_ms"] < edge))

class World:
    """Synthetic sale requires both price and permission, each timed from q."""
    def __init__(self, a, b, q=1000, lag=500, permit=1000):
        self.q = H0+q
        self.full = dict(A=trades("A", a), B=trades("B", b))
        base = [P+j*STEP for j in range(32)]
        quiet = [H0+x for x in range(250, 3000, 250)]
        edges = dict(A=[(e, e) for e in base+quiet if e < self.q or e >= H1]+[(self.q, self.q+lag)],
                     B=[(e, e) for e in base+quiet])
        self.rows = {}
        for s in "AB":
            r = self.full[s]+[mark(s, self.full[s], e, g) for e, g in edges[s]]
            self.rows[s] = r
        self.start = dict(A=self.q-60000, B=TB)
        self.cfg = {s: tape.contract(self.start[s], W, [dict(symbol=s)]) for s in "AB"}
        for s in "AB":
            c = self.cfg[s]
            tape.verify_group([(c["streams"][s], c["from_ms"], c["cut_ms"], self.rows[s])])
        price, got, _ = tape.read(self.q, self.cfg["A"]["cut_ms"], self.cfg["A"]["streams"]["A"], self.rows["A"])
        self.sale = price
        self.c = None if price is None or permit is None else max(got, self.q+permit)

    def account(self, close_b=False):
        acc = capital._Account(101)
        for s in "AB": acc.apply(self.start[s], [(KEY[s], (None, BUY[s], None, 1))], [], [])
        if self.c: acc.apply(self.c, [], [capital.Exit(KEY["A"], self.c, self.sale, 1)], [0])
        if close_b: acc.apply(TB+60500, [], [capital.Exit(KEY["B"], TB+60500, 40, 1)], [0])
        return acc.result()

    def curve(self, grid, **kw):
        sess = [(dict(source=[{}, dict(id="s"+s)], tape=self.cfg[s]),
                 dict(future=dict(prices={s: self.sale if s == "A" else 40}, through_ms=self.start[s]+60000),
                      tape_messages={s: self.rows[s]}), None) for s in "AB"]
        return eq._curve(grid, self.account(**kw), *eq._reader(sess))


GRID = eq.Grid(P, P+93000, STEP, W)
SLICE = eq.Grid(H0, H1, STEP, W)


def dip(x, y):
    return [(x, 20, 5), (y, 40, 5)]


class ExitBridge(TestCase):
    def check_slice(self, world, expected):
        coarse = world.curve(SLICE)
        info = coarse["intrastep"]
        self.assertEqual(info["lower"], expected)
        self.assertEqual((info["eligible_ms"], info["exit_intervals"]), (2999, 1))
        return info

    def test_cash_and_net_proceeds(self):
        world = World([], dip(1300, 1600))
        curve = world.curve(GRID, close_b=True)
        account = world.account(close_b=True)
        self.assertEqual((account["cash"], account["net"], account["fees"]), (97, -4, 4))
        self.assertEqual(curve["drawdown"]["exact"], 4)
        self.assertEqual(curve["intrastep"]["lower"], 23)
        trough = self.check_slice(world, 23)["witness"]["trough"]
        self.assertEqual((trough["at_ms"], trough["cash"], trough["equity"]), (H0+1301, 14, 78))
        self.assertEqual(trough["proof_ms"], world.c)
        sales = [m for m in trough["marks"] if m.get("kind") == "receivable"]
        self.assertEqual(sales, [dict(kind="receivable", key=KEY["A"], value=44, proof_ms=world.c)])

    def test_no_phantom_trough_or_peak(self):
        for lag in (0, 1, 1000):
            self.check_slice(World([], [], lag=lag, permit=lag), 3)
        self.check_slice(World([(1100, 1, 5)], []), 3)
        self.check_slice(World([(999, 1, 0)], dip(1300, 1600)), 67)

    def test_proof_boundary_and_missing_sale(self):
        for delay, drop in ((999, 23), (1000, 23), (1001, 3)):
            info = self.check_slice(World([], dip(999, 1000), permit=delay), drop)
            self.assertEqual(info["proven_ms"], 2999 - max(0, delay-W))
        for dip_start, drop in ((1100, 3), (1300, 23)):
            info = self.check_slice(World([], dip(dip_start, dip_start+300), permit=1500), drop)
            self.assertEqual(info["proven_ms"], 2499)
        info = self.check_slice(World([], dip(1300, 1600), permit=None), 2)
        self.assertEqual(info["proven_ms"], 999)

    def test_before_at_after(self):
        for t, expected in ((999, 23), (1000, 3), (1001, 3)):
            self.check_slice(World([(t, 25, 0)], []), expected)
        for t in (1999, 2000, 2001):
            info = self.check_slice(World([], dip(t-1, t)), 23)
            trough = info["witness"]["trough"]
            self.assertEqual(trough["cash"], 14 if t < 2000 else 58)
            self.assertEqual(len(trough["marks"]), 2 if t < 2000 else 1)

    def test_segment_values_and_coverage_against_dense_grid(self):
        for world in (World([], dip(1300, 1600), permit=1500),
                      World([], dip(1300, 1600), permit=None),
                      World([(999, 1, 0)], dip(1300, 1600), permit=1001)):
            books = [(KEY[s], eq._price_spans(world.cfg[s]["streams"][s],
                      world.cfg[s]["cut_ms"], W, world.rows[s])) for s in "AB"]
            exits = {r["key"]:r for r in world.account()["ledger"] if r["action"]=="exit"}
            due = {KEY[s]:world.start[s]+60000 for s in "AB"}
            dense = world.curve(eq.Grid(H0, H1, 1, W))["nodes"][1:-1]
            offset = 0
            for length, point in eq._inside(H0, H1, 14, books, due, exits, W):
                self.assertEqual(point["at_ms"], H0+1+offset)
                for field in ("floor", "equity", "cash"):
                    self.assertTrue(all(n[field] == point[field] for n in dense[offset:offset+length]))
                offset += length
            self.assertEqual(offset, 2999)

    def test_two_credits_do_not_create_fake_peak(self):
        world = World([], [])
        books = [(KEY[s], eq._price_spans(world.cfg[s]["streams"][s],
                  world.cfg[s]["cut_ms"], W, world.rows[s])) for s in "AB"]
        due = {KEY[s]:H0+1000 for s in "AB"}
        for lag in (0, 1, 1500):
            a, b = H0+1000, H0+1000+lag
            exits = {KEY["A"]:dict(at_ms=a, before=14, after=58),
                     KEY["B"]:dict(at_ms=b, before=58, after=97)}
            for _, p in eq._inside(H0,H1,14,books,due,exits,W):
                h = p["at_ms"]
                if h < a:
                    continue
                self.assertEqual(p["cash"], 58 if h < b else 97)
                if h < b-W:
                    self.assertIsNone(p["equity"])
                    self.assertEqual(p["floor"],58)
                else:
                    self.assertEqual(p["equity"],97)
                    self.assertEqual(p["proof_ms"],b)

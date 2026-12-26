"""Synthetic listing fixture adapted from ACK #245. No market orders."""
from dataclasses import replace as rep
from pathlib import Path
from tempfile import TemporaryDirectory
import json
from unittest import TestCase
from unittest.mock import patch
import equity_grid as equity
import listing_radar as lr, radar_rehearsal as radar, trial, volume_scan
from memory import as_bytes
from test_intent import decision
from test_listing_radar import SOURCE, change
from test_m1_turnover import RULE, count, trade
from test_trial import T, ROLES

U = A, B, C = "AAA#1", "BBB#1", "CCC#1"
D1, Q1, D3 = 1500, 61500, 120600          # relative to T, the end of minute 1
now = lambda v, t: dict(source="synthetic", value=v, event_ms=t, available_ms=t, verified_ms=t)
mark = lambda w, n, got: dict(kind="mark", source=SOURCE, through_ms=T+w, last=n, got_ms=T+got)
stop = lambda d2, got: change(1, "stop", B, T+d2, T+got)

def feed_of(special, d2, deny, wait):
    n = int(deny)
    base = [mark(1000, 0, 1000), mark(D1, 0, D1+100), mark(d2-500, 0, d2-500)]
    tail = [mark(D3, n, D3+700)]
    if wait is not None:
        tail.append(mark(D3+60000, n, D3+60100))
    return sorted(base+special+tail, key=lambda r: r["got_ms"])       # stable

def run(special, price_ms, d2=60700, want=90, deny=True, wait=65000, *, restore=False, forge=False, grid=None):
    feed = feed_of(special, d2, deny, wait)
    ds, cost = (D1, d2, D3), (40, 40, want)
    sell = (50, 45, want-10)
    ms = tuple(lr.Moment(f"r{i}:snap", T-10000 if not i else T+ds[i-1], T+d-500, T+d,
                         T+d+(59999 if i < 2 else 5000), rep(RULE, end_ms=T+60000*i))
               for i, d in enumerate(ds))
    plan = lr.Plan("joint", SOURCE, U, ms, True, exit_wait_ms=wait, grid=grid)
    key = lr.pin(plan)
    with TemporaryDirectory() as tmp:
        root = Path(tmp); scans, heads, ids = {}, {}, []
        for i, m in enumerate(ms):
            names, heads[m.snapshot] = lr.before(plan, key, m.snapshot,
                                                 [r for r in feed if r["got_ms"] <= m.at_ms])
            end, tape = m.rule.end_ms, []
            for s in names:
                tape += [trade(1+i, end-1, 1, 100 if s == U[i] else 80, end, rule=m.rule, symbol=s),
                         count(1, rule=m.rule, symbol=s)]
            pick = volume_scan.select(m.rule, m.snapshot, m.at_ms, names, tape)
            assert pick["candidates"] == [U[i]]
            common = dict(session=f"r{i}", mode="fixture", at_ms=m.at_ms)
            roster = dict(common, id=f"r{i}:roster", kind="roster", source=SOURCE, symbols=list(names))
            snap = dict(common, id=m.snapshot, kind="snapshot", roster=roster["id"],
                        source="synthetic-radar", rejected=pick["rejected"],
                        candidates=[dict(symbol=U[i], reason="volume", inputs=dict(
                            price=now(cost[i], m.at_ms), oi=now(900, m.at_ms)))])
            snap = volume_scan.attach(root/f"m1-{i}", snap, pick)
            path = root/f"scan-{i}"
            db = trial.j.Journal(":memory:", clock=lambda: m.at_ms)
            try:
                db.add(roster); db.add(snap); head = db.export(path)
            finally:
                db.close()
            heads[m.snapshot] = lr.seal_snapshot(root, key, m.snapshot, heads[m.snapshot], path, head)
            pin = trial.start(root/f"ideas-{i}", path, head, m.snapshot, m.decision_ms,
                              dict.fromkeys(ROLES, "test"),
                              [dict(now(cost[i], m.at_ms), symbol=U[i])], needs=["oi"])
            for role in ROLES:
                trial.run(root/f"ideas-{i}", pin, role,
                          lambda _: {U[i]: decision("now", m.decision_ms, cost[i])})
            scans[m.snapshot] = radar.Scan(path, head, (root/f"ideas-{i}", pin), root/f"m1-{i}")
            ids.append((m.snapshot, U[i], U[i]))
        raw = as_bytes(feed); trial.persist(root/"feed", raw)
        src = lr.Evidence(root/"feed", trial.digest(raw), heads)
        rc, done = lr.freeze(plan, key, src, scans, ids), []
        for i, m in enumerate(ms):
            q = m.decision_ms+60000
            fact = dict(snapshot=m.snapshot, through_ms=q, prices={U[i]: sell[i]},
                        received_ms={U[i]: T+price_ms if i == 0 else q+200})
            done.append(lr.release_next(plan, key, src, scans, rc, done, lambda: fact))
        if forge:
            rc[3][0]["permission_index"] += 1
        report = lr.compare(plan, key, src, scans, rc, done)
        if restore:
            saved = json.dumps([key,src.head,heads,[(s.head,s.ref[1]) for s in scans.values()],rc,done])
            key,head,heads,refs,rc,done = json.loads(saved)
            restored = lr.Evidence(root/"feed",head,heads)
            scans = {m.snapshot: radar.Scan(root/f"scan-{i}", h, (root/f"ideas-{i}", p), root/f"m1-{i}")
                     for i,(m,(h,p)) in enumerate(zip(ms,refs,strict=True))}
            again = lr.compare(plan,key,restored,scans,rc,done)
            if as_bytes(again) != as_bytes(report):
                raise AssertionError("Joint replay changed")
        return report

E_, L_ = 60700, 61700                      # B before or after the sale is due
one = lambda d2, w, g: [stop(d2, g), mark(w, 1, g)]
early = mark(Q1, 0, Q1+100)                # permission for A, proved before B is tried


class JointCash(TestCase):
    def check(self, report, expected, cost=91):
        self.assertEqual(report["spendable_basis"], "entry_round")
        self.assertEqual(report["ledger_basis"], "retrospective")
        found = set()
        for variant in report["entry_round"]["variants"]:
            self.assertEqual(set(variant["accounts"]), set(ROLES))
            decisions = set()
            for account in variant["accounts"].values():
                third = account["decisions"][-1]
                self.assertEqual(third["key"][1], C)
                free = third["free_before"]
                decisions.add(free)
                buy = free >= cost
                self.assertEqual((third["action"], third["free"]),
                                 ("reserve", free-cost) if buy else ("skip", free))
                result = account["settled"]
                self.assertEqual((result["cash"], result["fees"], result["open_keys"]),
                                 (97, 4, []) if buy else (109, 2, []))
                self.assertEqual([x["fee"] for x in account["released"]], [0])
                self.assertFalse(any(x["key"][1] == B for x in result["ledger"]))
            self.assertEqual(len(decisions), 1)
            found.update(decisions)
        self.assertEqual(found, set(expected))

    def test_common_feed_cut(self):
        t = D3
        for d, special, quote, free in (
            (L_, [early]+one(L_, L_, t), t, [19,60,68,109]),
            (E_, one(E_, Q1, t), Q1+200, [19,109]),
            (E_, one(E_, E_, t)+[mark(Q1, 1, t)], Q1+200, [19,60,109]),
            (L_, [mark(Q1, 0, t)]+one(L_, L_, t), Q1+200, [19,68,109]),
            (E_, one(E_, Q1, t), t, [19,60,109]),
            (Q1, one(Q1, Q1, t), Q1+200, [19,109]),
        ):
            with self.subTest(d=d, free=free):
                r = run(special, quote, d, want=55, restore=True)
                self.check(r, free, 56)
                if free == [19,109]:
                    self.assertEqual(r["attempts"][1]["proof_index"],
                                     r["credit_checks"][0]["permission_index"])

    def test_shift_by_one(self):
        for price in (-1,0,1):
            for back in (-1,0,1):
                with self.subTest(price=price, back=back):
                    expected = {19 + 49*p + 41*b for p in {price < 0,price <= 0}
                                for b in {back < 0,back <= 0}}
                    self.check(run([early]+one(L_, L_, D3+back), D3+price, L_), expected)

    def test_no_exit_permission_policy(self):
        self.check(run(one(E_, E_, D3), D3, wait=None, want=60), [19,60,68,109], 61)

    def test_grid_end_of_millisecond(self):
        grid = equity.Grid(T+D3-120000, T+D3+61000, 1000, 0)
        r = run([early]+one(L_, L_, D3+1), D3-1, L_, grid=grid)
        self.check(r, [68])
        v, = r["entry_round"]["variants"]
        nodes = {n["at_ms"]:n for n in v["accounts"]["local"]["valuation"]["nodes"]}
        self.assertEqual((nodes[T+D3]["free"], nodes[T+D3]["reserved"]), (68,41))
        self.assertEqual(nodes[T+D3+1000]["free"], 109)

    def test_no_partial_tree(self):
        with patch("capital.MAX_PATHS", 3):
            batch = run([early]+one(L_, L_, D3), D3, L_)["entry_round"]
            self.assertEqual(batch, dict(status="reservation_path_limit", variants=None))

    def test_changed_index(self):
        with self.assertRaisesRegex(ValueError, "Exit journal"):
            run(one(E_, Q1, D3), Q1+200, forge=True)

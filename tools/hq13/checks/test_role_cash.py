"""One disputed exit, three portfolios: which role is certain at the next attempt. Synthetic only."""
from unittest import TestCase
from dataclasses import replace as rep
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import listing_radar as lr, radar_rehearsal as radar, trial, volume_scan
from memory import as_bytes
from test_intent import decision
from test_listing_radar import SOURCE, change
from test_m1_turnover import RULE, count, trade
from test_trial import T, ROLES

U = A, B, C = "AAA#1", "BBB#1", "CCC#1"
WAIT, D1, Q1, D2 = 5000, 1500, 61500, 120600        # ms from the end of minute 1
COST, SELL = {A: 70, B: 40}, {A: 80, B: 50}
now = lambda v, t: dict(source="synthetic", value=v, event_ms=t, available_ms=t, verified_ms=t)
mark = lambda w, n, got: dict(kind="mark", source=SOURCE, through_ms=T+w, last=n, got_ms=T+got)
ev = lambda n, kind, u, at, got: change(n, kind, u, T+at, T+got)

def run(steps, wish, feed, quotes, want):
    """Whole path. Adapted from ACK #251, with receipt replay."""
    feed = sorted(feed, key=lambda r: r["got_ms"])                      # stable
    cost, sell = {**COST, C: want}, {**SELL, C: want-10}
    ms = tuple(lr.Moment(f"r{i}:snap", T-10000 if not i else T+steps[i-1][0], T+d-500, T+d, T+d+5000,
                         rep(RULE, end_ms=T+(d-500)//60000*60000)) for i, (d, _) in enumerate(steps))
    plan = lr.Plan("portfolio", SOURCE, U, ms, True, exit_wait_ms=WAIT)
    key = lr.pin(plan)
    with TemporaryDirectory() as tmp:
        root = Path(tmp); scans, heads, ids = {}, {}, []
        for i, (m, (_, offer)) in enumerate(zip(ms, steps)):
            names, prefix = lr.before(plan, key, m.snapshot, [r for r in feed if r["got_ms"] <= m.at_ms])
            end, tape = m.rule.end_ms, []
            for s in names:
                tape += [trade(1+i, end-1, 1, 100 if s in offer else 80, end, rule=m.rule, symbol=s),
                         count(1, rule=m.rule, symbol=s)]
            pick = volume_scan.select(m.rule, m.snapshot, m.at_ms, names, tape)
            assert tuple(pick["candidates"]) == offer
            common = dict(session=f"r{i}", mode="fixture", at_ms=m.at_ms)
            roster = dict(common, id=f"r{i}:roster", kind="roster", source=SOURCE, symbols=list(names))
            snap = dict(common, id=m.snapshot, kind="snapshot", roster=roster["id"], source="synthetic-radar",
                        rejected=pick["rejected"], candidates=[dict(symbol=u, reason="volume", inputs=dict(
                            price=now(cost[u], m.at_ms), oi=now(900, m.at_ms))) for u in offer])
            snap = volume_scan.attach(root/f"m1-{i}", snap, pick)
            path = root/f"scan-{i}"
            db = trial.j.Journal(":memory:", clock=lambda: m.at_ms)
            try: db.add(roster); db.add(snap); head = db.export(path)
            finally: db.close()
            heads[m.snapshot] = lr.seal_snapshot(root, key, m.snapshot, prefix, path, head)
            pin = trial.start(root/f"ideas-{i}", path, head, m.snapshot, m.decision_ms, dict.fromkeys(ROLES, "test"),
                              [dict(now(cost[u], m.at_ms), symbol=u) for u in offer], needs=["oi"])
            for role in ROLES:
                ans = {u: decision("now" if u in wish[role]+(C,) else "pass", m.decision_ms, cost[u]) for u in offer}
                trial.run(root/f"ideas-{i}", pin, role, lambda _: ans)
            scans[m.snapshot] = radar.Scan(path, head, (root/f"ideas-{i}", pin), root/f"m1-{i}")
            ids += [(m.snapshot, u, u) for u in offer]
        raw = as_bytes(feed); trial.persist(root/"feed", raw)
        src = lr.Evidence(root/"feed", trial.digest(raw), heads)
        rc, done = lr.freeze(plan, key, src, scans, ids), []
        for m, (d, offer) in zip(ms, steps):
            got = {u: quotes.get(u, d+60200) for u in offer}
            fact = dict(snapshot=m.snapshot, through_ms=T+d+60000,
                        prices={u: None if got[u] is None else sell[u] for u in offer},
                        received_ms={u: None if g is None else T+g for u, g in got.items()})
            done.append(lr.release_next(plan, key, src, scans, rc, done, lambda: fact))
        report = lr.compare(plan, key, src, scans, rc, done)
        key, head, heads, refs, rc, done = json.loads(json.dumps(
            [key, src.head, heads, [(s.head, s.ref[1]) for s in scans.values()], rc, done]))
        restored = lr.Evidence(root/"feed", head, heads)
        scans = {m.snapshot: radar.Scan(root/f"scan-{i}", h, (root/f"ideas-{i}", pin), root/f"m1-{i}")
                 for i, (m, (h, pin)) in enumerate(zip(ms, refs, strict=True))}
        replay = lr.compare(plan, key, restored, scans, rc, done)
        if as_bytes(replay) != as_bytes(report):
            raise AssertionError("Reservation facts changed on replay")
        return report["entry_round"]


def base(d, n, extra):
    """Coverage of both snapshots and of the exit of C, plus the case messages."""
    return [mark(1000, 0, 1000), mark(D1, 0, D1+100)] + extra + [mark(d, n, d+700), mark(d+60000, n, d+60100)]

HOLD, SKIP, NONE, EMPTY = (B,), (A, B), (A,), ()
BOOKS = {"/".join(n for n, _ in b): dict(zip(ROLES, (w for _, w in b))) for b in (
    (("bought", HOLD), ("skipped", SKIP), ("not asked", NONE)),
    (("skipped", SKIP), ("not asked", NONE), ("bought", HOLD)),
    (("not asked", NONE), ("bought", HOLD), ("skipped", SKIP)),
    (("bought", HOLD), ("empty", EMPTY), ("bought", HOLD)))}
STEPS = lambda d: ((D1, (A, B)), (d, (C,)))
E = Q1+50

def cases():
    snap = lambda d: [mark(d-500, 0, d-500)] if d < Q1+600 else []
    P = {A: Q1+200, B: Q1+200}
    say = dict(allowed=(0, [mark(Q1, 0, E)]),
               barred=(1, [ev(1, "stop_exit", B, Q1-100, E), mark(Q1, 1, E)]),
               unclear=(1, [ev(1, "unclear", B, Q1-100, E), mark(Q1, 1, E)]),
               no_mark=(0, []),
               delist_no_mark=(1, [ev(1, "delist", B, Q1-100, E)]))
    for name, (n, x) in say.items():
        yield name, STEPS(D2), base(D2, n, x), P
    n, x = say["unclear"]
    for s in (-1, 0, 1): yield f"unclear, price B at D{s:+}", STEPS(D2), base(D2, n, x), {A: Q1+200, B: D2+s}
    yield "unclear, price B lost", STEPS(D2), base(D2, n, x), {A: Q1+200, B: None}
    for s in (-1, 0, 1): yield f"unclear, price A at D{s:+}", STEPS(D2), base(D2, n, x), {A: D2+s, B: Q1+200}
    for d in (Q1-1, Q1, Q1+1):                       # next attempt around the sale time
        yield f"unclear, D=Q{d-Q1:+}", STEPS(d), base(d, 1, snap(d)+[ev(1, "unclear", B, Q1-100, d+100)]), {A: Q1, B: Q1}
    # Proof still travelling at D, two different endings after it.
    d = Q1+1000
    for name, (n, x) in (("allowed", (0, [mark(Q1, 0, d+100)])), ("barred", (1, [ev(1, "stop_exit", B, Q1-100, d+50), mark(Q1, 1, d+100)]))):
        yield f"pending, later {name}", STEPS(d), base(d, n, snap(d)+x), P
    # Entry of A refused, reserve returned before D.
    yield "entry A refused late, unclear", STEPS(D2), [mark(1000, 0, 1000), ev(1, "stop", A, D1-100, D1+50), mark(D1, 1, D1+100),
        ev(2, "unclear", B, Q1-100, E), mark(Q1, 2, E), mark(D2, 2, D2+700), mark(D2+60000, 2, D2+60100)], P

def chain():
    """B in the first snapshot, A in the second, C in the third. Which exits are unclear or barred."""
    d2, d3 = D2, D2+121000; q2 = d2+60000
    st = ((D1, (B,)), (d2, (A,)), (d3, (C,)))
    for b, a in product(("allowed", "barred", "unclear"), repeat=2):
        kind = dict(barred="stop_exit", unclear="unclear"); f = [mark(1000, 0, 1000), mark(D1, 0, D1+100)]; n = 0
        if b != "allowed": n += 1; f.append(ev(n, kind[b], B, Q1-100, E))
        f += [mark(Q1, n, E), mark(d2, n, d2+100)]
        if a != "allowed": n += 1; f.append(ev(n, kind[a], A, q2-100, q2+50))
        f += [mark(q2, n, q2+50), mark(d3, n, d3+700), mark(d3+60000, n, d3+60100)]
        yield f"chain B {b}, A {a}", st, f, {}


class RoleCash(TestCase):
    def partial(self, name, book=0, want=55):
        _, steps, feed, quotes = next(c for c in cases() if c[0] == name)
        e = run(steps, list(BOOKS.values())[book], feed, quotes, want)
        self.assertEqual(e["status"], "possible_sale_before_or_at_decision")
        self.assertIsNone(e["variants"])
        self.assertEqual(e["prefix_basis"], "recorded_spendable_cash")
        roles = e["reservation_prefixes"]
        self.assertTrue(all(p["settled"] is None for p in roles.values()))
        return tuple(roles[r] for r in ROLES)

    def exact(self, p, free, amount=56):
        self.assertEqual(p["status"], "complete")
        self.assertIsNone(p["blocked_before"])
        c = p["decisions"][-1]
        self.assertEqual((c["key"][1], c["action"], c["free_before"], c["amount"], c["free"]),
                         (C, "reserve" if amount else "skip", free, amount, free-amount))

    def blocked(self, p, symbol, floor):
        self.assertEqual(p["status"], "unresolved_credit")
        self.assertEqual(p["blocked_before"], dict(snapshot="r1:snap", at_ms=T+D2,
                         unresolved=[("r0:snap", symbol)], free_floor=floor))
        self.assertTrue(all(row["at_ms"] < T+D2 for row in p["decisions"]))

    def test_only_actual_reservation_blocks(self):
        for book in range(3):
            rows = self.partial("unclear", book)
            owner, skipped, other = rows[-book:] + rows[:-book]
            self.blocked(owner, B, 60)
            self.exact(skipped, 109)
            self.assertEqual(skipped["decisions"][1]["action"], "skip")
            self.exact(other, 109)
            self.assertEqual(len(other["decisions"]), 2)

    def test_same_skip_cannot_certify_cash(self):
        owner, skipped, other = self.partial("unclear", want=109)
        self.blocked(owner, B, 60)
        self.exact(skipped, 109, 0)
        self.exact(other, 109, 0)

    def test_lost_quote(self):
        owner, skipped, other = self.partial("unclear, price B lost")
        self.blocked(owner, B, 60)
        self.exact(skipped, 109)
        self.exact(other, 109)

    def test_absent_mark(self):
        owner, skipped, other = self.partial("no_mark")
        self.blocked(owner, B, 60)
        self.blocked(skipped, A, 30)
        self.blocked(other, A, 30)
        self.exact(self.partial("no_mark", 3)[1], 101)

    def test_delisting_without_mark(self):
        owner, skipped, other = self.partial("delist_no_mark")
        self.exact(owner, 60)
        self.blocked(skipped, A, 30)
        self.blocked(other, A, 30)

    def test_tied_quote_preserves_only_prior_rows(self):
        owner, skipped, other = self.partial("unclear, price A at D+0")
        self.blocked(owner, B, 60)
        for p in (skipped, other):
            self.assertEqual(p["status"], "order_dependent")
            self.assertIsNone(p["blocked_before"])
            self.assertTrue(p["decisions"])
            self.assertTrue(all(row["at_ms"] == T+D1 for row in p["decisions"]))
        for p in self.partial("unclear, price A at D+1")[1:]:
            self.exact(p, 30, 0)

    def test_late_entry_refusal_returns_reserve_after_skip(self):
        owner, skipped, other = self.partial("entry A refused late, unclear")
        self.blocked(owner, B, 60)
        self.exact(skipped, 101)
        self.assertEqual([r["action"] for r in skipped["decisions"]], ["reserve","skip","reserve"])
        self.exact(other, 101)

    def test_no_inference_through_uncertain_skip(self):
        _, steps, feed, quotes = next(c for c in chain() if c[0] == "chain B unclear, A unclear")
        roles = run(steps, dict(zip(ROLES, ((B, A), (A,), ()))), feed, quotes, 55)["reservation_prefixes"]
        self.blocked(roles["local"], B, 60)
        self.assertEqual(roles["A"]["blocked_before"]["unresolved"], [("r1:snap", A)])
        self.exact(roles["B"], 101)

    def test_pending_permission_cannot_fund_tied_price(self):
        for delta in (0, 1):
            owner, skipped, other = self.partial(f"unclear, D=Q+{delta}")
            self.assertEqual(owner["status"], "unresolved_credit")
            self.exact(skipped, 30, 0)
            self.exact(other, 30, 0)

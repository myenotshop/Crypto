"""Synthetic two-sale fixture adapted from ACK #249, including message identity."""
import sys
from unittest import TestCase
from dataclasses import replace as rep
import subprocess
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import capital
import listing_radar as lr, radar_rehearsal as radar, trial, volume_scan
from memory import as_bytes
from test_intent import decision
from test_listing_radar import SOURCE, change
from test_m1_turnover import RULE, count, trade
from test_trial import T, ROLES

U = A, B, C = "AAA#1", "BBB#1", "CCC#1"
WAIT = 65000
# layout: decision times and the units offered at each, relative to T
LAY = dict(two=((1500, (A,)), (60700, (B,)), (121000, (C,))),
           one=((1500, (A, B)), (61600, (C,))))
# portfolio: price of B, sale of B, wishes per role
BOOK = dict(mixed=(40, 45, dict(local=(A, B), A=(A,), B=(B,))),
            short=(65, 70, dict(local=(A, B), A=(B,), B=(A,))))
now = lambda v, t: dict(source="synthetic", value=v, event_ms=t, available_ms=t, verified_ms=t)
mark = lambda w, n, got: dict(kind="mark", source=SOURCE, through_ms=T+w, last=n, got_ms=T+got)
due = lambda lay: {u: d+60000 for d, us in LAY[lay] for u in us}

def run(lay, book, special, quotes, want, stops=0, ids_by_uid=None, restore=False, tamper=False):
    """Whole path: registration, scans, decisions, freeze, outcomes, comparison."""
    steps = LAY[lay]; d3 = steps[-1][0]
    feed = [mark(d-500, 0, d-500) for d, _ in steps[:-1]] + [mark(d, 0, d+100) for d, _ in steps[:-1]]
    feed += special + [mark(d3, stops, d3+700), mark(d3+60000, stops, d3+60100)]
    feed.sort(key=lambda r: r["got_ms"])                               # stable
    pb, sb, wish = BOOK[book]
    cost, sell = {A: 40, B: pb, C: want}, {A: 50, B: sb, C: want-10}
    plan = setup(lay)
    ms = plan.moments
    key = lr.pin(plan)
    with TemporaryDirectory() as tmp:
        root = Path(tmp); scans, heads, ids = {}, {}, []
        for i, (m, (_, offer)) in enumerate(zip(ms, steps)):
            names, heads[m.snapshot] = lr.before(plan, key, m.snapshot,
                                                 [r for r in feed if r["got_ms"] <= m.at_ms])
            end, tape = m.rule.end_ms, []
            for s in names:
                tape += [trade(1+(end-T)//60000, end-1, 1, 100 if s in offer else 80, end, rule=m.rule, symbol=s),
                         count(1, rule=m.rule, symbol=s)]
            pick = volume_scan.select(m.rule, m.snapshot, m.at_ms, names, tape)
            assert tuple(pick["candidates"]) == offer
            common = dict(session=f"r{i}", mode="fixture", at_ms=m.at_ms)
            roster = dict(common, id=f"r{i}:roster", kind="roster", source=SOURCE, symbols=list(names))
            snap = dict(common, id=m.snapshot, kind="snapshot", roster=roster["id"],
                        source="synthetic-radar", rejected=pick["rejected"],
                        candidates=[dict(symbol=u, reason="volume", inputs=dict(
                            price=now(cost[u], m.at_ms), oi=now(900, m.at_ms))) for u in offer])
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
                              [dict(now(cost[u], m.at_ms), symbol=u) for u in offer], needs=["oi"])
            for role in ROLES:
                ans = {u: decision("now" if u in wish[role]+(C,) else "pass", m.decision_ms, cost[u])
                       for u in offer}
                trial.run(root/f"ideas-{i}", pin, role, lambda _: ans)
            scans[m.snapshot] = radar.Scan(path, head, (root/f"ideas-{i}", pin), root/f"m1-{i}")
            ids += [(m.snapshot, u, u) for u in offer]
        raw = as_bytes(feed); trial.persist(root/"feed", raw)
        src = lr.Evidence(root/"feed", trial.digest(raw), heads)
        rc, done = lr.freeze(plan, key, src, scans, ids), []
        for m, (d, offer) in zip(ms, steps):
            q = d+60000
            fact = dict(snapshot=m.snapshot, through_ms=T+q, prices={u: sell[u] for u in offer},
                        received_ms={u: T+quotes.get(u, q+200) for u in offer})
            tags = {u: ids_by_uid[u] for u in offer if ids_by_uid and u in ids_by_uid}
            if tags:
                fact["price_message_ids"] = tags
            done.append(lr.release_next(plan, key, src, scans, rc, done, lambda: fact))
        if tamper:
            path = root/"ideas-0"/"outcome.json"
            saved = json.loads(path.read_bytes())
            saved["future"]["price_message_ids"][A] = "other"
            saved["sha256"] = trial.digest(as_bytes(saved["future"]))
            path.write_bytes(as_bytes(saved))
        r = lr.compare(plan, key, src, scans, rc, done)
        if restore:
            refs = [[s.head,s.ref[1]] for s in scans.values()]
            data = json.dumps([str(root),lay,key,heads,src.head,refs,rc,done])
            code = """import sys,json
sys.path.insert(0,'.')
from test_price_messages import resume,as_bytes
sys.stdout.buffer.write(as_bytes(resume(*json.load(sys.stdin))))"""
            other = subprocess.check_output([sys.executable,"-I","-B","-c",code],
                                            cwd=Path(__file__).parent,input=data.encode())
            if other != as_bytes(r):
                raise AssertionError("Price message replay changed")
        return r

def setup(lay):
    steps = LAY[lay]
    ms = tuple(lr.Moment(f"r{i}:snap", T-10000 if not i else T+steps[i-1][0], T+d-500, T+d,
                         T+d+5000, rep(RULE, end_ms=T+d//60000*60000)) for i, (d, _) in enumerate(steps))
    return lr.Plan("sales", SOURCE, U, ms, True, exit_wait_ms=WAIT)


def resume(folder, lay, key, heads, feed_head, refs, rc, done):
    root = Path(folder)
    plan = setup(lay)
    src = lr.Evidence(root/"feed", feed_head, heads)
    scans = {m.snapshot:radar.Scan(root/f"scan-{i}", h, (root/f"ideas-{i}", p), root/f"m1-{i}")
             for i,(m,(h,p)) in enumerate(zip(plan.moments,refs,strict=True))}
    return lr.compare(plan, key, src, scans, rc, done)


SAME = {A:"basket-1", B:"basket-1"}
NONE = (19,60,60)
ONLY_A = (68,109,60)
ONLY_B = (63,60,104)
BOTH = (112,109,104)


class PriceMessages(TestCase):
    def balances(self, lay, special, ids=SAME, **kw):
        d = LAY[lay][-1][0]
        report = run(lay,"mixed",special,{A:d,B:d},66,ids_by_uid=ids,**kw)
        self.assertEqual({r["uid"]:r["message_id"] for r in report["price_messages"]["members"]},
                         ids or {})
        out = set()
        for v in report["entry_round"]["variants"]:
            balances = []
            for role in ROLES:
                a = v["accounts"][role]
                row = a["decisions"][-1]
                self.assertEqual(row["key"][1], C)
                cash = row["free_before"]
                balances.append(cash)
                buy = cash >= 67
                self.assertEqual(row["action"], "reserve" if buy else "skip")
                base,fees = {"local":(112,4), "A":(109,2), "B":(104,2)}[role]
                s = a["settled"]
                self.assertEqual((s["cash"],s["fees"]),(base-12*buy,fees+2*buy))
            out.add(tuple(balances))
        return out

    def test_messages_not_timestamps(self):
        early = [mark(61500,0,61550)]
        self.assertEqual(self.balances("one",early,restore=True), {NONE,BOTH})
        for ids in (None,{A:"a"},{A:"a",B:"b"}):
            self.assertEqual(self.balances("one",early,ids), {NONE,ONLY_A,ONLY_B,BOTH})

    def test_joint_delivery_distinct_permissions(self):
        self.assertEqual(self.balances("two",[mark(120700,0,120750)],restore=True), {NONE,BOTH})
        self.assertEqual(self.balances("two",[mark(120700,0,121000)]), {NONE,BOTH})
        for got in (61550,121000):
            feed = [mark(61500,0,got),mark(120700,0,121000)]
            self.assertEqual(self.balances("two",feed), {NONE,ONLY_A,BOTH})

    def test_invalid_clocks(self):
        for lay in LAY:
            d = LAY[lay][-1][0]
            with self.assertRaisesRegex(ValueError, "Conflicting price message time"):
                run(lay,"mixed",[mark(d-50,0,d-50)],{A:d,B:d-1},66,ids_by_uid=SAME)

    def test_invalid_membership(self):
        from test_trial import future, SNAP, D, SYMBOLS
        plan = dict(input=dict(decision_ms=D,candidates=[dict(symbol=u) for u in SYMBOLS]),
                    source=[None,dict(id=SNAP)])
        for ids in (None,{},[],{"X":"id"},{SYMBOLS[1]:"id"},
                    *({SYMBOLS[0]:v} for v in (False,1,None,""," id","id\n"))):
            with self.assertRaisesRegex(ValueError,"price message"):
                trial._validate_outcome(dict(future(),price_message_ids=ids),plan,60000)

    def test_receipt_protects_identity(self):
        with self.assertRaisesRegex(ValueError, "External outcome receipt mismatch"):
            self.balances("two",[mark(120700,0,120750)],tamper=True)

    def test_budget_by_message(self):
        keys = [(str(i), A) for i in range(14)]
        credits = {k:capital.Exit(k,100,40,1) for k in keys}
        times = dict.fromkeys(keys,100)
        with patch.object(capital, "MAX_PATHS", 2):
            fn = lr.entry._choices
            self.assertIsNone(fn([100],{},set(),credits,{},times))
            options, = fn([100],{},set(),credits,{},times,dict.fromkeys(keys,"basket"))
            self.assertEqual([v for _,v in options], [set(),set(keys)])

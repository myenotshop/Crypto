"""Joint ledger checks using the synthetic three-asset example from ACK #303."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import equity_grid as eq
import listing_radar as lr
import radar_rehearsal as radar
import tick_horizon as tape
import trial
import volume_scan
from memory import as_bytes
from test_intent import decision
from test_m1_turnover import RULE, count, trade
from test_trial import T, fx

A, B, C = U = tuple(f"TEST-{x}#1" for x in "ABC")
SRC, ROLES = "synthetic-listing", ("local", "A", "B")
WANT = dict(local={A,B,C}, A={A,B}, B={A,C})
MS = tuple(lr.Moment(f"s{i}:snap", at-1000, at, at+500, at+1000,
                     replace(RULE, end_ms=T+i*60000, max_age_ms=40000))
           for i, at in enumerate((T+1000, T+71000)))
D1, D2 = (m.decision_ms for m in MS)
PATH = {A: [90]*7, B: [90,90,60,90,90,90,92], C: [90,90,90,40,90,90,92]}

def plan(step):
    return lr.Plan("equal-net", SRC, U, MS, exit_wait_ms=15000, grid=eq.Grid(D1, D1+140000, step, 15000))

def rows(s, start, credit):
    out = []
    for n, p in enumerate(PATH[s]):
        h = start+n*10000
        got = credit if s == A and n == 6 else h+100
        base = dict(stream="synthetic/trade/v1/"+s, received_ms=got)
        out += [dict(base, kind="trade", seq=n, event_ms=h-1, price=p),
                dict(base, kind="mark", last_seq=n, through_ms=h)]
    return out

def prepare(root, pl, want):
    key = lr.pin(pl)
    feed = sorted((dict(kind="mark", source=SRC, through_ms=t, last=0, got_ms=t+100)
                   for d in (D1, D2) for t in (d, d+60000)), key=lambda r: r["got_ms"])
    scans, ids, prefixes = {}, [], {}
    for i, m in enumerate(MS):
        at, chosen = m.at_ms, ((A,), (B, C))[i]
        names, pre = lr.before(pl, key, m.snapshot, [r for r in feed if r["got_ms"] <= at])
        roster, snap = fx.market(f"s{i}", at)
        roster.update(at_ms=at, source=SRC, symbols=list(names))
        raw = [r for u in names for r in (
            trade(1+i, m.rule.end_ms-1, 1, 100 if u in chosen else 80, m.rule.end_ms, rule=m.rule, symbol=u),
            count(1, rule=m.rule, symbol=u))]
        res = volume_scan.select(m.rule, m.snapshot, at, names, raw)
        assert set(res["candidates"]) == set(chosen)
        snap.update(rejected=res["rejected"], candidates=[dict(symbol=u, reason="volume", inputs=dict(
            price=fx.obs(90, at-400), oi=fx.obs(900-U.index(u), at-400))) for u in res["candidates"]])
        proof, path, folder = root/f"proof{i}", root/f"source{i}", root/f"ideas{i}"
        snap = volume_scan.attach(proof, snap, res)
        db = trial.j.Journal(":memory:", clock=lambda: at)
        try:
            db.add(roster)
            db.add(snap)
            head = db.export(path)
        finally:
            db.close()
        prefixes[m.snapshot] = lr.seal_snapshot(root, key, m.snapshot, pre, path, head)
        pin = trial.start(folder, path, head, m.snapshot, m.decision_ms, dict.fromkeys(ROLES, "test"),
                          [dict(fx.obs(90, at+100), symbol=u) for u in chosen], needs=["oi"],
                          outcome_source=tape.SOURCE, tape_wait_ms=15000)
        for role in ROLES:
            trial.run(folder, pin, role, lambda _: {u: decision("now" if u in want[role] else "pass",
                                                              m.decision_ms, 90) for u in chosen})
        scans[m.snapshot] = radar.Scan(path, head, (folder, pin), proof)
        ids += [(m.snapshot, u, u) for u in chosen]
    raw = as_bytes(feed)
    trial.persist(root/"listing", raw)
    src = lr.Evidence(root/"listing", trial.digest(raw), prefixes)
    return key, src, scans, lr.freeze(pl, key, src, scans, ids)

def replay(shift=0, step=10000, want=None, missing=False):
    with TemporaryDirectory() as tmp:
        root, pl = Path(tmp), plan(step)
        key, src, scans, receipt = prepare(root, pl, want or WANT)
        outcomes = []
        for m, us in zip(MS, ((A,), (B, C)), strict=True):
            messages = {u: rows(u, m.decision_ms, D2+shift) for u in us}
            if missing and C in messages:
                # Lose only the interior trade. Keep the closing price.
                del messages[C][6]
            data = dict(snapshot=m.snapshot, messages=messages)
            outcomes.append(lr.release_next(pl,key,src,scans,receipt,outcomes,lambda: data))
        return lr.compare(pl,key,src,scans,receipt,outcomes)


class EqualNet(TestCase):
    def check_links(self, report):
        summary = report["drawdown_by_net"]
        self.assertEqual(summary["basis"], "retrospective_grid")
        for mode in ("shared", "separate"):
            rows = report[mode]
            self.assertEqual(lr._by_net(reversed(rows)), summary[mode])
            indexed = {tuple(w["indices"]): w["accounts"] for w in rows}
            for group in summary[mode]:
                for item in group["variants"]:
                    for ids in item["indices"]:
                        accounts = indexed.pop(ids)
                        self.assertEqual(group["net"],tuple(a["net"] for a in accounts))
                        self.assertEqual(item["drawdown"],tuple(
                            a["valuation"]["drawdown"]["exact"] for a in accounts))
            self.assertFalse(indexed)

    def test_middle_path_survives(self):
        report = replay()
        self.check_links(report)
        summary = report["drawdown_by_net"]
        self.assertEqual(summary["varies_at_equal_net"],dict(shared=True, separate=True))
        group, = summary["shared"]
        self.assertEqual(group["net"],(-2,-2,-2))
        self.assertTrue(group["complete"])
        self.assertTrue(group["varies_by_order"])
        self.assertEqual(group["variants"],[
            dict(drawdown=(2,2,2),indices=[(0,0,0)]),
            dict(drawdown=(53,2,53),indices=[(1,0,1)]),
            dict(drawdown=(33,33,53),indices=[(2,1,1)])])
        self.assertEqual(len(summary["separate"][0]["variants"]),12)
        self.assertEqual(len(report["entry_round"]["variants"]),2)
        self.assertNotIn("drawdown_by_net",report["entry_round"])

    def test_equal_fees_and_trades(self):
        report = replay(want=dict(local=set(U),A=set(U),B={A}))
        self.check_links(report)
        same = [w for w in report["shared"]
                if [a["fees"] for a in w["accounts"]] == [4,4,2]]
        self.assertEqual(len(same),2)
        self.assertEqual({tuple(a["trades"] for a in w["accounts"]) for w in same},{(2,2,1)})
        self.assertEqual({w["accounts"][0]["valuation"]["drawdown"]["exact"]
                          for w in same}, {33,53})

    def test_credit_clock(self):
        for shift, expected in [(-1,(33,33,53)),(1,(2,2,2))]:
            report = replay(shift)
            self.check_links(report)
            group, = report["drawdown_by_net"]["shared"]
            self.assertIs(group["varies_by_order"],False)
            item, = group["variants"]
            self.assertEqual(item["drawdown"],expected)

    def test_grid_alias_keeps_all_references(self):
        report = replay(step=70000)
        self.check_links(report)
        group, = report["drawdown_by_net"]["separate"]
        self.assertEqual(len(group["variants"]),8)
        self.assertEqual(sum(len(v["indices"]) for v in group["variants"]),12)

    def test_unknown_is_not_zero(self):
        report = replay(missing=True)
        self.check_links(report)
        group, = report["drawdown_by_net"]["shared"]
        self.assertIs(group["complete"],False)
        self.assertIs(group["varies_by_order"],True)
        self.assertIn((None,2,None),[v["drawdown"] for v in group["variants"]])
        partial, = lr._by_net(report["shared"][:2])
        self.assertIsNone(partial["varies_by_order"])

    def test_incompatible_paths_cannot_merge(self):
        report = replay()
        with self.assertRaisesRegex(ValueError,"joint path"):
            lr._by_net(report["shared"]*2)
        for status in ("open_position","incomplete","unproven_exit"):
            refused = dict(status=status, shared=None, separate=None)
            lr._summarize_drawdowns(refused)
            self.assertNotIn("drawdown_by_net",refused)

    def test_separate_net_groups(self):
        with patch.dict(PATH,{B:PATH[B][:-1]+[93], C:PATH[C][:-1]+[91]}):
            report = replay()
        self.check_links(report)
        summary = report["drawdown_by_net"]
        self.assertEqual(len(summary["shared"]),3)
        self.assertEqual(len(summary["separate"]),12)
        self.assertEqual(summary["varies_at_equal_net"],dict(shared=False,separate=False))

    def test_no_pooling_conditional_exits(self):
        from test_equity_grid import PLAN, fx as exits
        with patch.object(exits,"PLAN",PLAN):
            report = exits.play([],proof=False)
        self.assertNotIn("drawdown_by_net",report)
        closed, held = report["conditional_envelope"]
        self.assertNotIn("drawdown_by_net",held)
        summary = closed["drawdown_by_net"]
        self.assertEqual(summary["varies_at_equal_net"],dict(shared=None,separate=None))
        self.assertFalse(summary["shared"][0]["complete"])

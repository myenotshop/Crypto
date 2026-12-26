"""Synthetic registered attempts based on ACK #324. No market data."""
import json
import subprocess
import sys
from copy import deepcopy
from dataclasses import replace as rep
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import equity_grid as eq, listing_radar as lr, radar_rehearsal as radar, tick_horizon as tape, trial, volume_scan
from memory import as_bytes
from test_intent import decision
from test_listing_radar import SOURCE, change
from test_m1_turnover import RULE, count, trade
from test_trial import T, ROLES

U = A, B, C = "AAA#1", "BBB#1", "CCC#1"
COST = {A: 40, B: 40, C: 50}
D1, D2, D = 60000, 65000, 120700               # от T; A продана в Q, деньги и попытка C в одну мс D
Q, H0, H1, STEP = D1+60000, 119500, 122500, 3000
FIRST, LAST = 59500, 182500
SEEN = {A: (), B: (121400, 124500), C: (121400,)}
QUIET = tuple(range(H0+37, H1, 100))            # мимо D и D-w, иначе отметка подменяет точку

def full(s, inner=()):
    raw = [(t-1, COST[s], 1) for t in range(FIRST, LAST+1, STEP) if s != A or t < Q]
    raw += [(t, COST[s], 1) for t in SEEN[s]]+list(inner)
    raw.sort(key=lambda r: r[0])
    return [dict(kind="trade", stream="synthetic/trade/v1/"+s, seq=n, event_ms=T+e, price=p, received_ms=T+e+d)
            for n, (e, p, d) in enumerate(raw)]

def rows_of(s, f, lost=()):
    m = [(t, t) for t in (*range(FIRST, LAST+1, STEP), *QUIET) if s != A or t < Q]+([(Q, D)] if s == A else [])
    return [r for r in f if r["seq"] not in lost]+[
        dict(kind="mark", stream="synthetic/trade/v1/"+s, through_ms=T+e, received_ms=T+g,
             last_seq=max(r["seq"] for r in f if r["event_ms"] < T+e)) for e, g in m]

now = lambda v, t: dict(source="synthetic", value=v, event_ms=t, available_ms=t, verified_ms=t)
fm = lambda w, n, got: dict(kind="mark", source=SOURCE, through_ms=T+w, last=n, got_ms=T+got)

def make_plan(wait):
    ds, ends = (D1, D2, D), (0, 60000, 120000)
    ms = tuple(lr.Moment(f"r{i}:snap", T+e-9000 if not i else T+d-1000, T+d-500, T+d, T+d+(5000 if i != 1 else 50000), rep(RULE, end_ms=T+e, max_age_ms=59999))
               for i, (d, e) in enumerate(zip(ds, ends)))
    plan = lr.Plan("entry", SOURCE, U, ms, True, exit_wait_ms=5000, grid=eq.Grid(T+FIRST, T+LAST, STEP, wait))
    return plan


def pipeline(rows, lag, deny, wait, restart=False):
    """Полная регистрация плана. Возвращает отчёт, сессии и заявки сборки."""
    n = int(deny)
    feed = [fm(D1-500, 0, D1-500), fm(D1, 0, D1+100), fm(D2-500, 0, D2-500), fm(D2, 0, D2+100),
            fm(Q, 0, Q+100), fm(D-500, 0, D-500)]
    feed += [change(1, "stop", C, T+D, T+D+lag)] if deny else []
    feed += [fm(D, n, D+lag), fm(D2+60000, n, D2+60100), fm(D+60000, n, D+60100)]
    feed.sort(key=lambda r: r["got_ms"])
    plan = make_plan(wait)
    ms = plan.moments
    key = lr.pin(plan)
    caught = {}; orig = eq.annotate_reserves
    def spy(grid, sessions, batch, requests):
        caught.update(sessions=sessions, batch=deepcopy(batch), requests=requests)
        return orig(grid, sessions, batch, requests)
    with TemporaryDirectory() as tmp:
        root = Path(tmp); scans, heads, ids = {}, {}, []
        for i, m in enumerate(ms):
            names, heads[m.snapshot] = lr.before(plan, key, m.snapshot, [r for r in feed if r["got_ms"] <= m.at_ms])
            tp = []
            for s in names:
                tp += [trade(1+i, m.rule.end_ms-1, 1, 100 if s == U[i] else 80, m.rule.end_ms, rule=m.rule, symbol=s), count(1, rule=m.rule, symbol=s)]
            pick = volume_scan.select(m.rule, m.snapshot, m.at_ms, names, tp)
            common = dict(session=f"r{i}", mode="fixture", at_ms=m.at_ms)
            roster = dict(common, id=f"r{i}:roster", kind="roster", source=SOURCE, symbols=list(names))
            snap = dict(common, id=m.snapshot, kind="snapshot", roster=roster["id"], source="synthetic-radar", rejected=pick["rejected"],
                        candidates=[dict(symbol=U[i], reason="volume", inputs=dict(price=now(COST[U[i]], m.at_ms), oi=now(900, m.at_ms)))])
            snap = volume_scan.attach(root/f"m1-{i}", snap, pick); path = root/f"scan-{i}"
            db = trial.j.Journal(":memory:", clock=lambda: m.at_ms)
            try: db.add(roster); db.add(snap); head = db.export(path)
            finally: db.close()
            heads[m.snapshot] = lr.seal_snapshot(root, key, m.snapshot, heads[m.snapshot], path, head)
            pin = trial.start(root/f"ideas-{i}", path, head, m.snapshot, m.decision_ms, dict.fromkeys(ROLES, "test"),
                              [dict(now(COST[U[i]], m.at_ms), symbol=U[i])], needs=["oi"], outcome_source=tape.SOURCE, tape_wait_ms=5000)
            for role in ROLES: trial.run(root/f"ideas-{i}", pin, role, lambda _: {U[i]: decision("now", m.decision_ms, COST[U[i]])})
            scans[m.snapshot] = radar.Scan(path, head, (root/f"ideas-{i}", pin), root/f"m1-{i}"); ids.append((m.snapshot, U[i], U[i]))
        raw = as_bytes(feed); trial.persist(root/"feed", raw)
        src = lr.Evidence(root/"feed", trial.digest(raw), heads)
        rc, done = lr.freeze(plan, key, src, scans, ids), []
        for i, m in enumerate(ms):
            done.append(lr.release_next(plan, key, src, scans, rc, done, lambda: dict(snapshot=m.snapshot, messages={U[i]: rows[U[i]]})))
        with patch.object(eq, "annotate_reserves", spy):
            report = lr.compare(plan, key, src, scans, rc, done)
        if restart:
            refs = [[s.head, s.ref[1]] for s in scans.values()]
            payload = json.dumps([tmp, wait, key, src.head, heads, refs, rc, done])
            child = """import sys, json
sys.path.insert(0, ".")
from test_entry_slice import *
tmp, wait, key, head, prefixes, refs, receipt, done = json.load(sys.stdin)
plan, root = make_plan(wait), Path(tmp)
src = lr.Evidence(root/"feed", head, prefixes)
scans = {m.snapshot: radar.Scan(root/f"scan-{i}", h, (root/f"ideas-{i}", pin), root/f"m1-{i}")
         for i,(m,(h,pin)) in enumerate(zip(plan.moments, refs, strict=True))}
print(json.dumps(lr.compare(plan,key,src,scans,receipt,done),sort_keys=True))"""
            other = subprocess.check_output([sys.executable, "-I", "-B", "-c", child],
                                             input=payload, text=True, cwd=Path(__file__).parent)
            if other.strip() != json.dumps(report, sort_keys=True):
                raise AssertionError("Restored reservation report differs")
            path = root/"ideas-2"/"outcome.json"
            raw = path.read_bytes()
            path.write_bytes(raw.replace(b'"last_seq":1,', b'"last_seq":2,', 1))
            try:
                lr.compare(plan, key, src, scans, rc, done)
            except ValueError:
                pass
            else:
                raise AssertionError("Modified tape was accepted")
    return report, caught


def fixture(deny=False, lag=1001, b=(), c=()):
    rows = {s: rows_of(s, full(s, events)) for s, events in zip(U, ((), b, c))}
    return pipeline(rows, lag, deny, 1000)


def interval(case, step=STEP, first=H0):
    batch = deepcopy(case["batch"])
    for variant in batch["variants"]:
        for acc in variant["accounts"].values():
            path = acc["settled"]
            ledger = [r for r in path["ledger"] if r["at_ms"] <= T+H1]
            path.update(ledger=ledger, cash=ledger[-1]["after"])
    grid = eq.Grid(T+first, T+H1, step, 1000)
    eq.annotate_reserves(grid, case["sessions"], batch, case["requests"])
    return {v["accounts"]["local"]["decisions"][-1]["action"]:
            v["accounts"]["local"]["valuation"] for v in batch["variants"]}


def shock(h, price, normal=50):
    return [(h-1, price, 0), (h, normal, 0)]


def bounds(curve):
    info = curve["intrastep"]
    return info["by_deadline"]["lower"], info["lower"]


class EntrySlice(TestCase):
    def test_certificate_at_deadline_and_one_ms_later(self):
        for lag in (999, 1000, 1001, 1002):
            report, case = fixture(lag=lag, c=shock(D,10))
            curves = interval(case)
            self.assertEqual(bounds(curves["skip"]), (3,3))
            bought = curves["reserve"]
            self.assertEqual(bounds(bought), (44 if lag <= 1000 else 4,44))
            info = bought["intrastep"]
            self.assertEqual(info["by_deadline"]["entry_late_ms"], max(0,lag-1000))
            low = info["witness"]["trough"]
            self.assertEqual((low["at_ms"], low["cash"], low["equity"]), (T+D,7,57))
            self.assertEqual(low["entry_proof_ms"], T+D+lag)
            for variant in report["entry_round"]["variants"]:
                for account in variant["accounts"].values():
                    if account["decisions"][-1]["action"] == "reserve":
                        full_path = account["valuation"]
                        self.assertEqual(full_path["drawdown"]["exact"],6)
                        self.assertEqual(bounds(full_path),(44 if lag <= 1000 else 6,44))

    def test_no_intermediate_peak_in_one_ms(self):
        for c in ((), [(D-1,45,0),(D+5,50,0)]):
            _, case = fixture(lag=1000, b=shock(D,80,40), c=c)
            self.assertEqual(bounds(interval(case)["reserve"]), (40,40))

    def test_late_peak_is_not_evidence_and_on_grid_stays_unknown(self):
        _, case = fixture(c=shock(D,90))
        self.assertEqual(bounds(interval(case)["reserve"]), (4,40))
        on_grid = interval(case, step=H1-D, first=D)["reserve"]
        self.assertIsNone(on_grid["drawdown_by_deadline"])
        self.assertEqual(bounds(on_grid),(4,40))

    def test_denied_reservation_and_capital_skip_are_different(self):
        _, case = fixture(deny=True, b=shock(D,20,40))
        curves = interval(case)
        self.assertEqual(bounds(curves["reserve"]), (3,23))
        self.assertEqual(bounds(curves["skip"]), (23,23))

    def test_dense_replay(self):
        for h in (D-1, D, D+1):
            _, case = fixture(b=shock(h,20,40))
            dense, coarse = interval(case,1), interval(case)
            for action, curve in dense.items():
                info = coarse[action]["intrastep"]
                self.assertEqual(info["lower"],curve["drawdown"]["lower"])
                timely = [n for n in curve["nodes"] if not n["entry_after_deadline"]]
                self.assertEqual(info["by_deadline"]["lower"],eq._bounds(timely)["lower"])
                self.assertEqual(info["by_deadline"]["proven_ms"],
                                 sum(n["equity_by_deadline"] is not None for n in curve["nodes"][1:-1]))

    def test_unconfirmed_price_cannot_reveal_which_path_won(self):
        # Before the answer both outcomes imply at least 138 at D, but the
        # purchase alone would give 217. Neither is an exact on-time trough.
        peaks = []
        for deny in (False, True):
            _, case = fixture(deny=deny, b=shock(D,80,40), c=shock(D,130))
            info = interval(case)["reserve"]["intrastep"]
            timely = info["by_deadline"]
            peak = timely["witness"]["peak"]
            self.assertEqual((peak["at_ms"], peak["floor"], peak["equity"]), (T+D,138,None))
            self.assertEqual(timely["lower"], 40 if deny else 41)
            peaks.append(peak)
        self.assertEqual(peaks[0],peaks[1])

    def test_restore_and_tamper(self):
        rows = {s: rows_of(s, full(s, shock(D,10) if s==C else ())) for s in U}
        report, _ = pipeline(rows, 1001, False, 1000, restart=True)
        self.assertEqual(len(report["entry_round"]["variants"]),2)

"""Reported funding vs confirmed receipts. Synthetic listing runs only."""
from copy import deepcopy
from dataclasses import replace
from unittest import TestCase
from unittest.mock import patch

import entry_eligibility as entry
import listing_radar as radar
import m1_horizon as m1
import test_role_cash as fx
import tick_horizon as tick
import trial
from memory import as_bytes
from test_role_cash import A, B, C, Q1, ROLES, T, mark

WISH = dict(zip(ROLES, ((B,), (A, B), (A,)), strict=True))
D = Q1 + 400


def scenario(kind, *, lag=20, wait=2000, want=80):
    """Use the shared portfolio fixture, replacing only the outcome source."""
    steps = fx.STEPS(D)
    feed = fx.base(D, 0, [mark(D-500, 0, D-500), mark(Q1, 0, Q1+50)])
    if kind == "supplied":
        return fx.run(steps, WISH, feed, {B: None}, want)
    source = tick.SOURCE
    if kind == "bars":
        steps = ((60000, (A, B)), (180000, (C,)))
        source, wait = m1.SOURCE, None
        feed = [mark(t, 0, t) for t in (59500, 60000, 120000, 179500, 180000, 240000)]
    start, release = trial.start, radar.release_next

    def register(*args, **kw):
        return start(*args, **kw, outcome_source=source, tape_wait_ms=wait)

    def deliver(*args):
        fact = args[-1]()
        h, sid = fact["through_ms"], fact["snapshot"]
        if source == m1.SOURCE:
            bars = [dict(symbol=u, market="synthetic", price_type="trade",
                         open_ms=h-60000, close_ms=h-1, closed=True, trades=1,
                         close=p, received_ms=h+20) for u, p in fact["prices"].items() if u != B]
            return release(*args[:-1], lambda: dict(snapshot=sid, bars=bars))
        messages = {}
        for u, price in fact["prices"].items():
            stream = "synthetic/trade/v1/" + u
            age = 2001 if u == B and kind == "stale" else 2000
            if u == B:
                price = 12 if kind == "no_boundary" else 22
            trade = dict(kind="trade", stream=stream, seq=0, event_ms=h-age,
                         received_ms=h, price=price)
            proof = dict(kind="mark", stream=stream, through_ms=h, last_seq=0,
                         received_ms=h+(lag if u == B else 20))
            messages[u] = [trade, proof]
            if u == B and kind == "no_boundary":
                messages[u] = [trade]
            if u == B and kind == "gap":
                messages[u] = [dict(proof, last_seq=1)]
        return release(*args[:-1], lambda: dict(snapshot=sid, messages=messages))

    # At a UTC boundary the fixture samples volume 500 ms before the
    # decision, using the previous fully closed minute.
    rule = replace(fx.RULE, max_age_ms=60000) if source == m1.SOURCE else fx.RULE
    with (patch.object(trial, "start", register), patch.object(radar, "release_next", deliver),
          patch.object(fx, "RULE", rule)):
        return fx.run(steps, WISH, feed, {}, want)


def funding(report):
    return report["reservation_prefixes"]["local"]["funding_check"]


class FundingEvidence(TestCase):
    def test_missing_derived_price_never_suggests_arbitrary_sale(self):
        for reason in ("stale", "gap", "no_boundary"):
            with self.subTest(reason=reason):
                report = scenario(reason)
                check = funding(report)
                self.assertIsNone(check["if_timely_sale"])
                self.assertEqual(check["shortfall"], 21)
                self.assertEqual(check["retrospective_unpriced_exits"], [
                    dict(key=("r0:snap", B), reason=reason, source=tick.SOURCE,
                         through_ms=T+Q1, cut_ms=T+Q1+2000)])
                self.assertEqual(check["recorded"], dict(basis="confirmed_credits_only",
                                 action="skip", amount=0, free_before=60, free_after=60))
                for role in ("A", "B"):
                    self.assertNotIn("funding_check", report["reservation_prefixes"][role])
                self.assertNotIn("joint_funding", report)

    def test_reserve_from_cash_alone(self):
        check = funding(scenario("gap", want=59))
        self.assertEqual(check["recorded"]["action"], "reserve")
        self.assertEqual(check["recorded"]["free_after"], 0)
        self.assertIsNone(check["if_timely_sale"])

    def test_receipt_at_boundary_and_after_cutoff(self):
        for lag, expected in ((399, {"reserve"}), (400, {"reserve", "skip"}), (401, {"skip"})):
            paths = scenario("priced", lag=lag)["variants"]
            self.assertEqual({p["accounts"]["local"]["decisions"][-1]["action"]
                              for p in paths}, expected)
        check = funding(scenario("priced", lag=51, wait=50))
        self.assertIsNone(check["if_timely_sale"])
        self.assertEqual(check["recorded"]["free_before"], 60)
        self.assertEqual(check["retrospective_unpriced_exits"][0]["reason"], "no_boundary")

    def test_candles_and_supplied_are_distinct(self):
        supplied = funding(scenario("supplied"))
        self.assertEqual(supplied["if_timely_sale"]["min_price"], 22)
        self.assertNotIn("retrospective_unpriced_exits", supplied)
        check = funding(scenario("bars"))
        self.assertIsNone(check["if_timely_sale"])
        self.assertEqual(check["retrospective_unpriced_exits"], [
            dict(key=("r0:snap", B), reason="missing_candle", source=m1.SOURCE,
                 through_ms=T+120000, cut_ms=None)])

    def test_no_consensus_if_order_changes_cash_or_eligibility(self):
        paths = scenario("priced", lag=400)["variants"]
        self.assertIsNone(entry._recorded_decision(paths, "local", ("r1:snap", C)))
        self.assertIsNone(entry._recorded_decision(paths, "local", ("r0:snap", A)))

    def test_reject_changed_explanation(self):
        compare = radar.compare

        def inspect(*args):
            report = compare(*args)
            with patch.object(radar, "compare", compare):
                radar.verify_report(*args, as_bytes(report))
                for field, value in (("if_timely_sale", dict(min_price=22)),
                                     ("retrospective_unpriced_exits", []), ("recorded", None)):
                    changed = deepcopy(report)
                    funding(changed["entry_round"])[field] = value
                    with self.assertRaisesRegex(ValueError, "Saved listing report changed"):
                        radar.verify_report(*args, as_bytes(changed))
            return report

        with patch.object(radar, "compare", inspect):
            scenario("stale")

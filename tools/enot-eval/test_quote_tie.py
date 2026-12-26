"""Equal-time quotes from an unsequenced import. Synthetic observations only."""
import json
from itertools import permutations
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock

import linked
import trial
from test_intent import decision
from test_trial import A, B, D, T, ROLES, fx


def tick(value=90, symbol=A, **updates):
    return dict(dict(symbol=symbol, value=value, source="private-feed",
                     event_ms=D-300, available_ms=D-200, verified_ms=D-100), **updates)


class QuoteTie(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def setup_source(self, symbols=(A,)):
        roster, snap = fx.market("s", T)
        roster["symbols"], snap["rejected"] = list(symbols), {}
        snap["candidates"] = [
            dict(symbol=s, reason="fixture",
                 inputs=dict(price=fx.obs(90, T-600), oi=fx.obs(900, T-600)))
            for s in symbols]
        db = trial.j.Journal(":memory:", clock=lambda: T)
        try:
            db.add(roster)
            db.add(snap)
            self.head = db.export(self.root/"source")
        finally:
            db.close()
        self.snap = snap

    def begin(self, quotes):
        folder = self.root/str(len(list(self.root.iterdir())))
        pin = trial.start(folder, self.root/"source", self.head, self.snap["id"], D,
                          dict.fromkeys(ROLES, "1"), iter(quotes), needs=("oi",))
        return folder, pin, trial._plan(folder, pin)

    def evaluate(self, folder, pin, fn):
        for role in ROLES:
            trial.run(folder, pin, role, fn)
        refs = [(folder, pin)]
        frozen = linked.freeze(refs)
        symbols = [x["symbol"] for x in self.snap["candidates"]]
        receipt = linked.release_next(refs, frozen, [], lambda: dict(
            snapshot=self.snap["id"], through_ms=D+60000,
            prices=dict.fromkeys(symbols, 97), received_ms=dict.fromkeys(symbols, D+60000)))
        report = linked.evaluate(refs, frozen, [receipt])
        self.assertEqual(report, linked.evaluate(refs, frozen, [receipt]))
        return report

    def test_order_cannot_choose_trade_or_hide_duplicate(self):
        self.setup_source()
        quotes = [tick(seq=1), tick(95, seq=2), tick(seq=3)]
        pins = set()
        for order in permutations(quotes):
            folder, pin, plan = self.begin(order)
            pins.add(pin)
            options = plan["quote_evidence"][A]["alternatives"]
            self.assertEqual({x["quote"]["value"]: x["count"] for x in options}, {90: 2, 95: 1})
            self.assertEqual(plan["input"]["candidates"][0]["confirmation_state"], trial.ORDER_GAP)
        self.assertEqual(len(pins), 1)
        self.assertNotIn(self.begin([tick(95)])[1], pins)
        fn = Mock()
        for r in self.evaluate(folder, pin, fn).values():
            self.assertEqual(r["status"], "incomplete")
            self.assertIsNone(r["diagnostic"])
            self.assertEqual(r["decisions"][0]["status"], "insufficient")
            self.assertIn("порядок", r["decisions"][0]["reason"])
        fn.assert_not_called()

    def test_mixed_snapshot_restricts_role_bytes_but_keeps_every_card(self):
        self.setup_source((A, B))
        folder, pin, plan = self.begin([tick(), tick(95), tick(symbol=B)])
        fn = Mock(return_value={s: decision("now", D, 90) for s in (A, B)})
        reports = self.evaluate(folder, pin, fn)
        self.assertEqual(fn.call_count, 3)
        for call in fn.call_args_list:
            raw, = call.args
            self.assertEqual(trial.digest(raw), plan["input_sha256"])
            self.assertNotIn(b"private-feed", raw)
            self.assertEqual([x["symbol"] for x in json.loads(raw)["candidates"]], [B])
        for r in reports.values():
            self.assertEqual(r["status"], "incomplete")
            self.assertEqual([(x["key"][1], x["status"]) for x in r["decisions"]],
                             [(A, "insufficient"), (B, "idea")])

    def test_duplicate_charged_once_and_late_updates_excluded(self):
        self.setup_source()
        q = tick(available_ms=D, verified_ms=D)
        folder, pin, plan = self.begin([q, dict(q)])
        later = tick(95, available_ms=D+1, verified_ms=D+1)
        self.assertEqual(self.begin([later, q, dict(q), tick(0)])[1], pin)
        self.assertEqual(plan["quote_evidence"][A]["alternatives"][0]["count"], 2)
        fn = Mock(return_value={A: decision("now", D, 90)})
        for r in self.evaluate(folder, pin, fn).values():
            self.assertEqual([(x["net"], x["fees"]) for x in r["diagnostic"]["runs"]], [(5, 2)])

    def test_invalid_unverified_distinct_source_and_different_encodings(self):
        self.setup_source()
        for other in (tick(None), tick(0), tick(90.0), tick(source="second"),
                      tick(verified_ms=None), tick(verified_ms=D+1), tick(10**400)):
            with self.subTest(other=other):
                _, pin, plan = self.begin([tick(), other])
                self.assertEqual(self.begin([other, tick()])[1], pin)
                self.assertEqual(plan["input"]["candidates"][0]["confirmation_state"], trial.ORDER_GAP)
        self.assertEqual(self.begin([tick(verified_ms=D+1)])[1],
                         self.begin([tick(verified_ms=None)])[1])

    def test_recheck_evidence_stays_with_its_quote(self):
        self.setup_source()
        evidence = {}
        revoked = {A: {trial.quote_key(tick()): ["gap-id"]}}
        body, audit = trial._project(self.snap, D, trial.j.LIMITS["scalp"],
                                     [tick(95), tick()], revoked, ("oi",), evidence=evidence)
        self.assertEqual(audit[A], {})
        self.assertEqual({x["quote"]["value"]: x["refs"]
                          for x in evidence[A]["alternatives"]}, {90: ["gap-id"], 95: []})
        self.assertEqual(trial._role_input(body)["candidates"], [])

    def test_reused_input_buffer_cannot_erase_the_first_quote(self):
        self.setup_source()

        def reader():
            buf = tick()
            yield buf
            buf["value"] = 95
            yield buf

        _, pin, plan = self.begin(reader())
        self.assertEqual(pin, self.begin([tick(), tick(95)])[1])
        self.assertEqual(plan["input"]["candidates"][0]["confirmation_state"], trial.ORDER_GAP)

    def test_evidence_bound_before_call(self):
        self.setup_source()
        folder, pin, plan = self.begin([tick(), tick()])
        plan["quote_evidence"][A]["alternatives"][0]["count"] = 1
        (folder/"plan.json").write_bytes(trial.as_bytes(plan))
        fn = Mock()
        with self.assertRaisesRegex(ValueError, "Changed trial"):
            trial.run(folder, pin, "local", fn)
        fn.assert_not_called()

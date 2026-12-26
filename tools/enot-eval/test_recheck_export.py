"""Cross-export confirmation identity, synthetic data, no old code execution."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

import linked
import trial
from test_intent import decision
from test_trial import A, D, T, ROLES, fx

D2 = D + 500
X = "synthetic-original-X"
Y = "synthetic-original-Y"


def quote(source):
    return dict(fx.obs(90, D-300), symbol=A, source=source)


class RoundTrip(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.clock = T
        db = self.database()
        roster, snap = fx.market("s", T)
        roster["symbols"], snap["rejected"] = [A], {}
        snap["candidates"] = [dict(symbol=A, reason="test", inputs=dict(
            price=fx.obs(90, T-600), oi=fx.obs(900, T-600)))]
        db.add(roster)
        db.add(snap)
        self.src = self.root/"source"
        self.head = db.export(self.src)
        self.n = 0

    def database(self):
        db = trial.j.Journal(":memory:", clock=lambda: self.clock)
        self.addCleanup(db.close)
        return db

    def start(self, when, tick, plans=None):
        self.n += 1
        folder = self.root/str(self.n)
        pin = trial.start(folder, self.src, self.head, "s:snap", when,
                          dict.fromkeys(ROLES, "1"), [tick], needs=["oi"], prior_plans=plans)
        return folder, pin

    def first(self, source=X):
        self.folder, self.pin = self.start(D, quote(source))
        fn = Mock(return_value={A: decision("now", D, 90)})
        for actor in ROLES:
            trial.run(self.folder, self.pin, actor, fn)
        self.assertEqual(fn.call_count, 3)
        for args in fn.call_args_list:
            q = json.loads(args.args[0])["candidates"][0]["confirmation"]
            self.assertEqual(q["source"], "replay-quote")
        self.result = trial.release(self.folder, self.pin, lambda: self.future(D))
        self.assertTrue(all(c["confirmation"]["source"] == "replay-quote"
                            for c in self.result["cards"]))
        self.original = self.image()

    def image(self):
        return {p: p.read_bytes() for p in self.folder.iterdir()}

    @staticmethod
    def future(d):
        return dict(snapshot="s:snap", through_ms=d+60000,
                    prices={A: 100}, received_ms={A: d+60000})

    def extend(self, at=D2, recorded=D2, actor="A"):
        db = self.database()
        original = self.folder/"brain.jsonl"
        for row in trial.j.load(original, self.result["head"]):
            self.clock = row["_recorded_ms"]
            db.add(trial.plain(row))
        copy = self.root/("copy"+str(self.n))
        self.assertEqual(db.export(copy), self.result["head"])
        self.assertEqual(copy.read_bytes(), original.read_bytes())
        cards = [r for r in db.rows() if r["kind"] == "card"]
        target = next(c for c in cards if c["actor"] == actor)
        self.clock = recorded
        db.add(fx.base("s","recheck","later",at,card=target["id"],input="confirmation",
                       verdict="gap",evidence_ref="synthetic"))
        self.src = self.root/("ext"+str(self.n))
        self.head = db.export(self.src)
        self.assertTrue(trial.card_view(target, db.rows())["usable_then"])
        return [r["confirmation"]["source"] for r in cards]

    def second(self, tick, blocked, plans=None):
        folder, pin = self.start(D2, tick, plans)
        plan = trial._plan(folder, pin)
        if blocked:
            self.assertEqual(plan["audit"][A]["confirmation"]["refs"], ["s:later"])
        else:
            self.assertFalse(plan["audit"][A])
        fn = Mock(return_value={A: decision("now", D2, 90)})
        for actor in ROLES:
            trial.run(folder, pin, actor, fn)
        self.assertEqual(fn.call_count, 0 if blocked else 3)
        refs = [(folder, pin)]
        frozen = linked.freeze(refs)
        receipts = [linked.release_next(refs, frozen, [], lambda: self.future(D2))]
        accounts = linked.evaluate(refs, frozen, receipts)
        self.assertEqual(accounts, linked.evaluate(refs, frozen, receipts))
        self.assertEqual(set(accounts), set(ROLES))
        for account in accounts.values():
            if blocked:
                self.assertEqual(account["status"], "incomplete")
                self.assertEqual(account["decisions"][0]["status"], "insufficient")
                self.assertIsNone(account["diagnostic"])
            else:
                self.assertEqual(account["status"], "same_in_all_runs")
                run = account["diagnostic"]["entry_first"]
                self.assertEqual((run["fees"], run["net"]), (2, 8))
        return plan

    def test_source_only_in_journal_and_exact_recheck_across_all_roles(self):
        self.first()
        self.assertEqual(self.extend(), [X]*3)
        self.second(quote(X), True)
        self.second(quote(Y), False)
        self.second(dict(quote(X), verified_ms=D2), True)
        self.second(dict(quote(X), available_ms=D-1), False)
        self.assertEqual(self.result, trial.release(self.folder, self.pin, None,
                         expected_receipt=self.result["receipt"]))
        self.assertEqual(self.original, self.image())

    def test_late_event_or_late_recording(self):
        self.first()
        for at in (D2, D2+1):
            self.extend(at, D2+1)
            self.second(quote(X), False)
            self.second(quote(Y), False)

    def test_masked_legacy_needs_bound_evidence_for_matching_tick(self):
        with patch.object(trial, "_journal_quote", lambda plan, card: card["confirmation"]):
            self.first()
        self.assertEqual(self.extend(), ["replay-quote"]*3)
        raw = (self.folder/"plan.json").read_bytes()
        for source in (X, Y, "replay-quote"):
            with self.assertRaisesRegex(ValueError, "Masked recheck"):
                self.start(D2, quote(source))
            self.assertFalse((self.root/str(self.n)).exists())
        with self.assertRaisesRegex(ValueError, "Changed prior plan"):
            self.start(D2, quote(X), {self.pin:raw+b" "})
        self.second(dict(quote(X), event_ms=D-301), False)
        for source in (X, Y):
            plan = self.second(quote(source), source == X, {self.pin:raw})
            self.assertEqual(plan["recovered_confirmations"]["s:later"]["quote"], quote(X))
        self.assertEqual(self.original, self.image())

    def test_literal_mask_name_is_resolvable(self):
        self.first("replay-quote")
        self.extend()
        plans = {self.pin: (self.folder/"plan.json").read_bytes()}
        self.second(quote("replay-quote"), True, plans)
        self.second(quote(Y), False, plans)

    def test_inconsistent_private_evidence_cannot_be_exported(self):
        self.first()
        plan = trial._plan(self.folder, self.pin)
        card = self.result["cards"][0]
        proof = plan["quote_evidence"][A]["alternatives"][0]
        proof["quote"]["value"] = 90.0
        with self.assertRaisesRegex(ValueError, "Quote evidence mismatch"):
            trial._journal_quote(plan, card)

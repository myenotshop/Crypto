"""End-to-end checks against exported synthetic BRAIN journals."""
from itertools import count, product
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock

import trial
import fixture as fx
from journal import Journal, load


T = fx.T
D = T + 500
SYMBOLS = ("TEST-A", "TEST-B", "TEST-C")
A, B, C = SYMBOLS
ROLES = ("local", "A", "B")
SNAP = "sample:snap"


def quote(symbol=A, value=100.1, age=300):
    return dict(fx.obs(value, D - age), symbol=symbol)


def future():
    return dict(snapshot=SNAP, through_ms=D + 60_000, prices={A:102.0, B:None, C:49.0},
                received_ms={A:D+60_000, B:None, C:D+60_001})


def choice(action):
    return {A:dict(action=action, reason="synthetic choice")}


def idea():
    return {A:dict(action="idea", entry="now", side="long", reason="synthetic plan", expires_ms=D + 1000,
                   trigger=dict(text="entry", level=100.5), cancel=dict(text="stop", level=99),
                   target=dict(text="goal", level=104))}


class Trial(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.serial = count()
        self.rows = fx.market("sample", T)

    def export(self, recorded=T):
        path = self.root / f"source-{next(self.serial)}.jsonl"
        db = Journal(":memory:", clock=lambda:recorded)
        try:
            for row in self.rows:
                self.assertTrue(db.add(row))
            return path, db.export(path)
        finally:
            db.close()

    def start(self, roles=("local",), quotes=None):
        path, head = self.export()
        directory = self.root / f"trial-{next(self.serial)}"
        if quotes is None:
            quotes = [quote(), quote(B, 75), quote(C, 50)]
        pin = trial.start(directory, path, head, SNAP, D, {r:r+"-v1" for r in roles}, quotes)
        return directory, pin

    def local(self, quotes=None):
        directory, pin = self.start(quotes=quotes)
        callback = Mock(return_value=choice("pass"))
        trial.run(directory, pin, "local", callback)
        result = trial.release(directory, pin, future)
        return {x["symbol"]:x for x in result["cards"]}, callback

    def test_reopen_each_stage_and_block_early_outcomes(self):
        directory, pin = self.start(ROLES)
        expected = dict(done=0, total=9, revealed=False)
        self.assertEqual(trial.progress(directory, pin), expected)
        answers = [Mock(return_value=idea()), Mock(return_value=choice("pass")),
                   Mock(side_effect=TimeoutError)]
        before = []
        def read_future():
            # The replay and all nine cards must already be sealed at the first read.
            before.append(trial.progress(directory, pin))
            return future()
        reader = Mock(side_effect=read_future)
        for i, (role, callback) in enumerate(zip(ROLES, answers), 1):
            with self.assertRaises(ValueError):
                trial.release(directory, pin, reader)
            reader.assert_not_called()
            self.assertFalse((directory/"outcome.json").exists())
            expected["done"] = 3*i
            self.assertEqual(trial.run(directory, pin, role, callback), expected)
            self.assertEqual(trial.progress(Path(str(directory)), pin), expected)
            callback.assert_called_once()
        packets = [cb.call_args.args[0] for cb in answers]
        self.assertEqual(len(set(packets)), 1)
        self.assertIsInstance(packets[0], bytes)
        result = trial.release(directory, pin, reader)
        self.assertEqual(before, [dict(done=9, total=9, revealed=True)])
        restored = trial.release(directory, pin, reader, expected_receipt=result["receipt"])
        self.assertEqual(restored, result)
        reader.assert_called_once_with()
        rows = load(directory/"brain.jsonl", result["head"])
        self.assertEqual([r["kind"] for r in rows], ["roster","snapshot"] + ["card"]*9 + ["reveal"])
        self.assertEqual({(r["actor"], r["symbol"]) for r in rows[2:-1]}, set(product(ROLES,SYMBOLS)))
        cards = {(r["actor"], r["symbol"]):r for r in result["cards"]}
        self.assertEqual([cards[r,A]["status"] for r in ROLES], ["idea","pass","timeout"])
        self.assertEqual(cards["B",A]["action"], "unknown")
        self.assertTrue(all(cards[r,s]["status"] == "insufficient" for r,s in product(ROLES,(B,C))))

    def test_all_provider_combinations_and_order(self):
        for a,b in product((False, True), repeat=2):
            roles = ["local"] + [name for name,on in (("A",a),("B",b)) if on]
            with self.subTest(roles=roles):
                directory, pin = self.start(roles)
                for name in ("A","B"):
                    with self.assertRaises(ValueError):
                        trial.run(directory, pin, name, None)
                trial.run(directory, pin, "local", lambda _:choice("unknown"))
                with self.assertRaises(ValueError):
                    trial.run(directory, pin, "local", None)
                for name in ("A","B"):
                    if name in roles:
                        trial.run(directory, pin, name, None)
                    else:
                        with self.assertRaises(ValueError):
                            trial.run(directory, pin, name, None)
                cards = trial.release(directory, pin, future)["cards"]
                self.assertEqual(len(cards), 3*len(roles))
                self.assertEqual({(r["actor"],r["symbol"]) for r in cards}, set(product(roles,SYMBOLS)))
                statuses = {r["actor"]:r["status"] for r in cards if r["symbol"] == A}
                self.assertEqual(statuses.pop("local"), "unknown")
                self.assertTrue(all(v == "unavailable" for v in statuses.values()))

    def test_failure_is_not_a_pass_or_explicit_unknown(self):
        directory, pin = self.start(ROLES)
        callbacks = [lambda _:choice("pass"), lambda _:choice("unknown"), Mock(side_effect=TimeoutError)]
        for name, cb in zip(ROLES, callbacks):
            trial.run(directory, pin, name, cb)
        cards = trial.release(directory, pin, future)["cards"]
        self.assertEqual({r["actor"]:(r["action"],r["status"]) for r in cards if r["symbol"] == A},
                         {"local":("pass","pass"), "A":("unknown","unknown"), "B":("unknown","timeout")})

    def test_invalid_idea_and_callback_error_do_not_drop_later_roles(self):
        directory, pin = self.start(ROLES, [quote(value=104)])
        trial.run(directory, pin, "local", lambda _:idea())  # target reached at D
        trial.run(directory, pin, "A", Mock(side_effect=RuntimeError))
        trial.run(directory, pin, "B", lambda _:choice("pass"))
        cards = trial.release(directory, pin, future)["cards"]
        self.assertEqual({r["actor"]:r["status"] for r in cards if r["symbol"] == A},
                         {"local":"invalid", "A":"error", "B":"pass"})
        self.assertEqual(len(cards), 9)

    def test_bad_source_head_or_late_recording(self):
        for recorded, bad_head in ((T,True), (D+1,False)):
            path, head = self.export(recorded)
            with self.subTest(recorded=recorded), self.assertRaises(ValueError):
                trial.start(self.root/"rejected", path, "wrong" if bad_head else head,
                            SNAP, D, {"local":"v1"}, [quote()])
            self.assertFalse((self.root/"rejected").exists())

    def test_changed_plan_or_answer_blocks_loader(self):
        for filename in ("plan.json", "local.json"):
            with self.subTest(filename=filename):
                directory, pin = self.start()
                trial.run(directory, pin, "local", lambda _:choice("pass"))
                path = directory / filename
                raw = path.read_bytes()
                token = b"local-v1" if filename=="plan.json" else b"synthetic choice"
                self.assertIn(token, raw)
                path.write_bytes(raw.replace(token, b"replacement"))
                reader = Mock(return_value=future())
                with self.assertRaises(ValueError):
                    trial.release(directory, pin, reader)
                reader.assert_not_called()

    def test_answer_from_different_input_is_rejected(self):
        source, pin = self.start(quotes=[quote(value=100.2)])
        trial.run(source, pin, "local", lambda _:choice("pass"))
        other, other_pin = self.start(quotes=[quote(value=100.3)])
        self.assertNotEqual(pin, other_pin)
        (other/"local.json").write_bytes((source/"local.json").read_bytes())
        with self.assertRaises(ValueError):
            trial.progress(other, other_pin)

    def test_tampered_replay_and_outcome(self):
        for filename in ("brain.jsonl", "outcome.json"):
            with self.subTest(filename=filename):
                directory, pin = self.start()
                trial.run(directory, pin, "local", lambda _:choice("pass"))
                result = trial.release(directory, pin, future)
                with self.assertRaises(ValueError):
                    trial.release(directory, pin, None, expected_head="another journal", expected_receipt=result["receipt"])
                path = directory / filename
                raw = path.read_bytes()
                self.assertIn(b"TEST-A", raw)
                path.write_bytes(raw.replace(b"TEST-A", b"TEST-X"))
                with self.assertRaises(ValueError):
                    trial.release(directory, pin, None, expected_receipt=result["receipt"])

    def test_missing_late_or_unverified_confirmation(self):
        for quotes in ([], [quote(B)], [dict(quote(), verified_ms=None)],
                       [dict(quote(), available_ms=D+1, verified_ms=D+1)],
                       [dict(quote(), verified_ms=D+1)], [quote(value=10**400)],
                       [quote(age=450), dict(quote(), verified_ms=D+1)]):
            with self.subTest(quotes=quotes):
                cards, callback = self.local(quotes)
                callback.assert_not_called()
                self.assertIsNone(cards[A]["confirmation"])
                self.assertEqual(cards[A]["status"], "insufficient")

    def test_age_boundaries_for_each_price(self):
        for kind,age in product(("snapshot","confirmation"),(2000,2001)):
            with self.subTest(kind=kind, age=age):
                self.rows = fx.market("sample", T)
                if kind == "snapshot":
                    self.rows[1]["candidates"][0]["inputs"]["price"] = fx.obs(100, D-age)
                cards, callback = self.local([quote(age=age if kind=="confirmation" else 300)])
                self.assertEqual(callback.call_count, int(age==2000))
                self.assertEqual(cards[A]["status"], "pass" if age==2000 else "insufficient")

    def test_future_fields_and_private_reasons_are_hidden(self):
        item = self.rows[1]["candidates"][0]
        item["reason"] = "hidden-reason"
        item["inputs"]["oi"] = fx.obs(7654321, T-250)  # verified after T, before D
        item["inputs"]["unused"] = fx.obs(6543210, T-500)
        late = dict(quote(value=1234567), available_ms=D+1, verified_ms=D+1)
        cards, callback = self.local([quote(), late])
        self.assertEqual(cards[A]["confirmation"]["value"], 100.1)
        raw = callback.call_args.args[0]
        self.assertIsNone(json.loads(raw)["candidates"][0]["inputs"]["oi"])
        for text in (b"hidden-reason", b"7654321", b"6543210", b"1234567", b"TEST-D"):
            self.assertNotIn(text, raw)
        item["inputs"]["price"] = fx.obs(100, T-100)
        cards, callback = self.local()
        callback.assert_not_called()
        self.assertEqual(cards[A]["status"], "insufficient")

    def recheck(self, field, at=T, confirmation=None):
        card = fx.card("sample", A, T, confirmation=confirmation)
        self.rows.extend([card, fx.base("sample", "recheck", "gap", at, card=card["id"],
                          input=field, verdict="gap", evidence_ref="synthetic")])

    def test_snapshot_revocation_only_if_known_by_decision(self):
        for at in (T,D+1):
            with self.subTest(at=at):
                self.rows = fx.market("sample", T)
                self.recheck("price", at)
                cards, callback = self.local()
                self.assertEqual(callback.call_count, int(at>D))
                self.assertEqual(cards[A]["status"], "insufficient" if at<=D else "pass")

    def test_confirmation_revocation_is_specific_to_one_quote(self):
        old = quote(value=99.8, age=800)
        self.recheck("confirmation", confirmation=old)
        cards, callback = self.local([old])
        callback.assert_not_called()
        self.assertEqual(cards[A]["status"], "insufficient")
        cards, callback = self.local([old, quote()])
        callback.assert_called_once()
        self.assertEqual(cards[A]["status"], "pass")
        self.assertEqual(cards[A]["confirmation"]["value"], 100.1)

    def test_wrong_outcome_cannot_be_saved(self):
        wrong = [None, dict(future(), snapshot="other"), dict(future(), through_ms=D),
                 dict(future(), prices={A:100,B:None}), dict(future(), prices=list(SYMBOLS))]
        for value in (False, -1, 0, float("inf"), float("nan"), 10**400):
            wrong.append(dict(future(), prices={A:value,B:None,C:49}))
        for bad in wrong:
            with self.subTest(outcome=bad):
                directory, pin = self.start()
                trial.run(directory, pin, "local", lambda _:choice("pass"))
                with self.assertRaises(ValueError):
                    trial.release(directory, pin, lambda:bad)
                self.assertFalse((directory/"outcome.json").exists())
        directory, pin = self.start()
        trial.run(directory, pin, "local", lambda _:choice("pass"))
        self.assertEqual(trial.release(directory, pin, future)["future"], future())

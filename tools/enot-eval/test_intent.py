"""Synthetic permission, coverage and restart checks for ACK 175."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock

import linked
import trial
import review
from test_trial import A, B, C, T, ROLES, fx


def decision(intent, d, price, text="same plan"):
    if intent in ("pass", "unknown"):
        return dict(action=intent, reason=text)
    def level(v):
        return dict(text=text, level=v)
    ans = dict(action="idea", side="long", reason=text, expires_ms=d+60001,
               trigger=level(price), cancel=level(price-20), target=level(price+20))
    if intent != "legacy":
        ans["entry"] = intent
    return ans


class Intent(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def prepare(self, choices, at=T, price=90, confirmation=None, text="same plan",
                *, outcome_source="supplied", tape_wait_ms=None):
        name = str(at)
        roster, snap = fx.market(name, at)
        symbols = [A, B, C][:len(choices)]
        roster["symbols"] = symbols
        snap["rejected"] = {}
        snap["candidates"] = [dict(symbol=s, reason="test",
            inputs=dict(price=fx.obs(price, at-600), oi=fx.obs(900-i, at-600)))
            for i,s in enumerate(symbols)]
        db = trial.j.Journal(":memory:", clock=lambda: at)
        try:
            db.add(roster)
            db.add(snap)
            source = self.root/(name+".src")
            head = db.export(source)
        finally:
            db.close()
        folder = self.root/name
        d = at+500
        quotes = [dict(fx.obs(price if confirmation is None else confirmation, d-300), symbol=s)
                  for s in symbols]
        pin = trial.start(folder, source, head, snap["id"], d, dict.fromkeys(ROLES, "1"),
                          quotes, needs=["oi"], outcome_source=outcome_source, tape_wait_ms=tape_wait_ms)
        for role in ROLES:
            ans = {s: decision(c, d, price, text) for s,c in zip(symbols, choices, strict=True)}
            trial.run(folder, pin, role, lambda _: ans)
        return folder, pin

    def finish(self, refs, exits):
        frozen = linked.freeze(refs)
        receipts = []
        for (folder, pin), price in zip(refs, exits, strict=True):
            x = trial._plan(folder, pin)["input"]
            def loader():
                end = x["decision_ms"]+60000
                prices = {c["symbol"]:price for c in x["candidates"]}
                return dict(snapshot=folder.name+":snap", through_ms=end, prices=prices,
                            received_ms=dict.fromkeys(prices, end if price is not None else None))
            receipts.append(linked.release_next(refs, frozen, receipts, loader))
        accounts = linked.evaluate(refs, frozen, receipts)
        for account in accounts.values():
            self.assertEqual(sum(account["counts"].values()), len(account["decisions"]))
        return accounts["local"], frozen, receipts

    def test_same_plan_different_permission(self):
        heads, pins = set(), set()
        for intent, status, result in (("now", "idea", "same_in_all_runs"),
                                       ("wait", "wait", "no_entry"),
                                       ("legacy", "unspecified", "incomplete")):
            with TemporaryDirectory() as tmp:
                self.root = Path(tmp)
                folder, pin = self.prepare([intent])
                pins.add(pin)
                saved = json.loads((folder/"local.json").read_bytes())["body"]
                self.assertEqual(saved["cards"][0]["status"], status)
                account, _, receipts = self.finish([(folder, pin)], [100])
                heads.add(receipts[0]["head"])
                log = trial.j.load(folder/"brain.jsonl", receipts[0]["head"])
                data = review.review(log)
                expected = None if intent == "legacy" else intent
                self.assertEqual([r["original"]["entry"] for r in data["cards"]], [expected]*3)
                self.assertIn({"wait":"наблюдение", "now":"допуск сейчас",
                               "legacy":"не указано"}[intent], review.show(data))
                self.assertEqual(account["status"], result)
                self.assertEqual(account["diagnostic"] is None, intent != "now")
        self.assertEqual((len(pins), len(heads)), (1, 3))

    def test_new_decision_only(self):
        refs = [self.prepare(["wait"], text="enter now"),
                self.prepare(["now"], T+60000, 95, text="wait")]
        account, frozen, receipts = self.finish(refs, [95, 100])
        run = account["diagnostic"]["entry_first"]
        self.assertEqual((run["fees"], run["net"]), (2, 3))
        self.assertEqual([r["key"] for r in run["ledger"] if r["action"] == "enter"], [(str(T+60000)+":snap", A)])
        self.assertEqual([r["status"] for r in account["decisions"]], ["wait", "idea"])
        # Restore only from files and externally held references in a new process.
        code = """
import json,sys
from pathlib import Path
sys.path.insert(0,'.')
import linked
refs, frozen, receipts = json.loads(sys.argv[1])
res = linked.evaluate([(Path(f),p) for f,p in refs],frozen,receipts)
print(json.dumps(res['local'],sort_keys=True))
"""
        data = json.dumps(([(str(f),p) for f,p in refs], frozen, receipts))
        actual = subprocess.check_output([sys.executable, "-I", "-B", "-c", code, data],
                                         cwd=Path(__file__).parent, text=True, timeout=15)
        self.assertEqual(actual.strip(), json.dumps(account, sort_keys=True))

    def test_mixed_coverage(self):
        refs = [self.prepare(["now", "wait", "legacy"]),
                self.prepare(["unknown", "pass", "now"], T+120000, confirmation=92)]
        account, _, _ = self.finish(refs, [80,100])
        self.assertEqual(account["counts"], dict(now=1, wait=1, unspecified=1,
                                                excluded=1, unknown=1, **{"pass":1}))
        self.assertEqual(account["status"], "incomplete")
        self.assertIsNone(account["diagnostic"])
        self.assertFalse(account["partial"]["bounded"])
        self.assertIsNone(account["partial"]["nets"])
        self.assertEqual(account["partial"]["sure"], [])

    def test_permission_is_not_a_fill(self):
        account, _, _ = self.finish([self.prepare(["now","now","wait"])], [100])
        run = account["diagnostic"]["entry_first"]
        self.assertEqual(account["counts"]["now"], 2)
        self.assertEqual((len([r["key"] for r in run["ledger"] if r["action"] == "enter"]), run["fees"]), (1,2))
        self.assertEqual([r["action"] for r in run["ledger"]], ["enter","skip","exit"])

    def test_invalid_and_legacy_are_distinct(self):
        account, _, _ = self.finish([self.prepare([None, True, "legacy"])], [100])
        self.assertEqual([d["status"] for d in account["decisions"]],
                         ["invalid","invalid","unspecified"])
        self.assertIsNone(account["diagnostic"])
        self.assertEqual(account["status"], "incomplete")
        for action in ("pass", "unknown"):
            with self.assertRaises(ValueError):
                trial.j.check(dict(fx.card("x", A, T), action=action, entry="now"))

    def test_rewrite_after_freeze(self):
        folder,pin = self.prepare(["wait"])
        refs = [(folder,pin)]
        frozen = linked.freeze(refs)
        p = folder/"local.json"
        body = json.loads(p.read_bytes())["body"]
        ans = json.loads(body["response_json"])
        ans[A]["entry"] = "now"
        body["response_json"] = trial.as_bytes(ans).decode()
        item = body["cards"][0]
        item.update(status="idea")
        item["row"]["entry"] = "now"
        raw = trial.as_bytes(dict(body=body, sha256=trial.digest(trial.as_bytes(body))))
        p.write_bytes(raw)
        (folder/"local.receipt").write_text(trial.digest(raw))
        loader = Mock()
        with self.assertRaisesRegex(ValueError, "Decision set changed"):
            linked.release_next(refs, frozen, [], loader)
        loader.assert_not_called()

"""Synthetic controls for ACK 171, including recovery from saved answers."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock

import linked
import trial
from test_trial import A, D, T, ROLES, fx, idea


class Admission(TestCase):
    def prep(self, field=None, at=D, recorded=D, change=None, extra=(), action="idea"):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        clock = [T]
        db = trial.j.Journal(":memory:", clock=lambda: clock[0])
        quote = dict(fx.obs(90, T-500), symbol=A)
        try:
            for name, when in (("old", T-100), ("new", T)):
                roster, snap = fx.market(name, when)
                roster["symbols"] = [A]
                snap["rejected"] = {}
                inputs = dict(price=fx.obs(90, T-600), oi=fx.obs(900, T-600))
                if name == "old" and change and field != "confirmation":
                    inputs[field].update(change)
                snap["candidates"] = [dict(symbol=A, reason="synthetic", inputs=inputs)]
                db.add(roster)
                db.add(snap)
            if field:
                card = fx.card("old", A, T, confirmation=dict(quote, **(change or {})))
                db.add(card)
                clock[0] = recorded
                db.add(fx.base("old", "recheck", "gap", at, card=card["id"],
                               input=field, verdict="gap", evidence_ref="synthetic"))
            head = db.export(root/"source")
        finally:
            db.close()
        folder = root/"trial"
        pin = trial.start(folder, root/"source", head, "new:snap", D,
                          dict.fromkeys(ROLES, "v1"), [quote, *extra], needs=["oi"])
        ans = idea()
        ans[A]["trigger"]["level"] = 90
        ans[A]["cancel"]["level"] = 70
        ans[A]["expires_ms"] = D+60001
        if action != "idea":
            ans = {A: dict(action=action, reason="test")}
        for role in ROLES:
            trial.run(folder, pin, role, lambda _: ans)
        return folder, pin

    def check_run(self, blocked, **kwargs):
        folder, pin = self.prep(**kwargs)
        refs = [(folder, pin)]
        frozen = linked.freeze(refs)
        receipt = linked.release_next(refs, frozen, [], lambda: dict(
            snapshot="new:snap", through_ms=D+60000, prices={A: 100}, received_ms={A: D+60000}))
        receipts = [receipt]
        accounts = linked.evaluate(refs, frozen, receipts)
        self.assertEqual(accounts, linked.evaluate(refs, frozen, receipts))
        log = trial.j.load(folder/"brain.jsonl", receipt["head"])
        self.assertEqual(len([r for r in log if r["kind"]=="recheck"]), 3 if blocked and kwargs.get("field") else 0)
        self.assertEqual(set(accounts), set(ROLES))
        for entry in accounts.values():
            if blocked:
                self.assertEqual(entry["status"], "incomplete")
                self.assertEqual(entry["decisions"][0]["status"], "insufficient")
                self.assertIsNone(entry["diagnostic"])
            elif kwargs.get("action") == "pass":
                self.assertEqual(entry["status"], "no_entry")
                self.assertIsNone(entry["diagnostic"])
            else:
                self.assertEqual(entry["status"], "same_in_all_runs")
                run = entry["diagnostic"]["entry_first"]
                self.assertEqual((run["fees"], run["net"]), (2, 8))

    def test_shared_data(self):
        for field in ("price", "oi", "confirmation"):
            with self.subTest(field=field):
                self.check_run(True, field=field)
                self.check_run(True, field=field, change=dict(verified_ms=T-1))
                self.check_run(False, field=field, at=D+1, recorded=D+1)
                self.check_run(False, field=field, at=T, recorded=D+1)

    def test_identity(self):
        for field in ("price", "oi", "confirmation"):
            for change in (dict(source="other"), dict(value=92),
                           dict(event_ms=T-601), dict(available_ms=T-321)):
                with self.subTest(field=field, change=change):
                    self.check_run(False, field=field, change=change)

    def test_controls(self):
        self.check_run(False)
        self.check_run(False, action="pass")

    def test_newer_missing_quote(self):
        for value in (0, None):
            for when in (T-800, T, D):
                tick = dict(fx.obs(90, when), symbol=A, value=value)
                with self.subTest(value=value, when=when):
                    self.check_run(when == T, extra=[tick])

    def test_changed_before_freeze(self):
        for edit in (lambda c: c["row"].update(action="pass"),
                     lambda c: c["row"].update(action="unknown"),
                     lambda c: c.update(status="pass"),
                     lambda c: c["row"]["trigger"].update(level=91),
                     lambda c: c.update(status="pass", row=dict(c["row"], action="pass"))):
            folder, pin = self.prep()
            path = folder/"local.json"
            body = json.loads(path.read_bytes())["body"]
            edit(body["cards"][0])
            raw = trial.as_bytes(dict(body=body, sha256=trial.digest(trial.as_bytes(body))))
            path.write_bytes(raw)
            (folder/"local.receipt").write_text(trial.digest(raw))
            with self.assertRaisesRegex(ValueError, "Answer and card"):
                linked.freeze([(folder, pin)])
            loader = Mock()
            with self.assertRaises(ValueError):
                trial.release(folder, pin, loader)
            loader.assert_not_called()
            self.assertFalse((folder/"brain.jsonl").exists())

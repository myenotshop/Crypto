"""UI01 · counterfactuals in the open case1 fixture, no release or outcome."""
from collections import namedtuple
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import gap_history as gaps

app, case = gaps.app, gaps.case
A, B = case.A, case.B


Sample = namedtuple("Sample", "packet raw cards ids root name")


class Scope(unittest.TestCase):
    def episode(self, symbol=B, field=None, value=None, first_price=75, offset=1, refusal=None):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name).resolve()
        store = app.Episodes(root)
        observe, trade, run = case.fx.obs, case.trade, case.trial.run
        packets, changes = {}, []

        def tick(v, t, *args, **kwargs):
            item = observe(v, t, *args, **kwargs)
            if field:
                target = {"price": (60, 70), "oi": (900, 700), "quote": (60, 70)}
                event = case.T + (1100 if field == "quote" else 100)
                if t == event and v == target[field][symbol == B]:
                    limit = case.D if field == "quote" else case.M.at_ms
                    item.update(value=value, verified_ms=limit + offset)
                    changes.append(value)
            return item

        def feed(seq, event, price, *args, **kwargs):
            if seq == 1 and kwargs["symbol"] == B:
                price = first_price
            return trade(seq, event, price, *args, **kwargs)

        def watch(folder, pin, role, callback):
            def record(data):
                packets.setdefault(role, []).append(data)
                return callback(data)
            return run(folder, pin, role, record)

        with patch.object(case.fx, "obs", tick), patch.object(case, "trade", feed), \
                patch.object(case.trial, "run", watch), \
                patch.object(case, "_world", side_effect=AssertionError) as future:
            if refusal or (field and offset > 0):
                error = app.QuoteUnconfirmed if field == "quote" else app.InputRefused
                with self.assertRaises(refusal or error) as exc:
                    store.new()
                name = exc.exception.name
            else:
                name = store.new()
            future.assert_not_called()
        self.assertEqual(changes, [value] if field else [])
        folder, _ = store.paths(name)
        trial = folder / "plan" / "journal" / "trial"
        pin = app.digest((trial / "plan.json").read_bytes())
        plan = case.trial._plan(trial, pin)
        self.assertEqual(plan["versions"], dict.fromkeys(case.ROLES, "case1"))
        packet = app.as_bytes(case.trial._role_input(plan["input"]))
        self.assertEqual(packets, {r: [packet] for r in case.ROLES})
        raw, cards, ids = {}, {}, {}
        for role in case.ROLES:
            body = json.loads((trial / (role + ".json")).read_bytes())["body"]
            self.assertIsNone(body["failure"])
            self.assertEqual(body["input_sha256"], app.digest(packet))
            for sym, answer in json.loads(body["response_json"]).items():
                raw[role, sym] = app.as_bytes(answer)
        for item in case.trial._read(trial, pin, plan):
            row = item["row"]
            key = row["actor"], row["symbol"]
            ids[key] = row.pop("id")
            cards[key] = app.as_bytes(item)
        self.assertEqual(set(cards), {(r, s) for r in case.ROLES for s in (A, B)})
        self.assertEqual(set(cards), set(raw))
        return Sample(packet, raw, cards, ids, root, name)

    def pair(self, left, right, raw_diff, card_diff):
        self.assertEqual(left.packet, right.packet)
        for a, b, expected in ((left.raw, right.raw, raw_diff),
                               (left.cards, right.cards, card_diff),
                               (left.ids, right.ids, set(left.ids))):
            self.assertEqual({k for k in a if a[k] != b[k]}, expected)

    def test_hidden_observations(self):
        for symbol in (A, B):
            for field in ("price", "oi", "quote"):
                with self.subTest(symbol=symbol, field=field):
                    x, y = (self.episode(symbol, field, v) for v in (49, 1249))
                    item = json.loads(x.packet)["candidates"][symbol == B]
                    self.assertIsNone(item["confirmation"] if field == "quote"
                                      else item["inputs"][field])
                    changed = {("local", symbol)} if field == "price" else set()
                    if field == "price" and symbol == B:
                        changed.add(("A", symbol))
                    self.pair(x, y, changed, set())
                    for role in case.ROLES:
                        self.assertEqual(json.loads(x.cards[role, symbol])["status"], "insufficient")

    def test_rank_outside_packet(self):
        # B changes from 287 to 222. A stays at 230. Last prices unchanged.
        for blocked in (None, A, B):
            with self.subTest(blocked=blocked):
                kw = dict(symbol=blocked, field="oi", value=701) if blocked else {}
                x, y = (self.episode(first_price=p, **kw) for p in (75, 10))
                self.pair(x, y, {("A", A), ("A", B)},
                          {("A", s) for s in (A, B) if s != blocked})
                for s, sequence in ((A, ["pass", "idea"]), (B, ["idea", "pass"])):
                    if s != blocked:
                        self.assertEqual([json.loads(z.cards["A", s])["status"]
                                          for z in (x, y)], sequence)

    def test_positive_control_visible_oi(self):
        x = self.episode(B, "oi", 49, offset=0)
        y = self.episode(B, "oi", 1249, offset=0, refusal=app.PriorityRefused)
        self.assertNotEqual(x.packet, y.packet)
        self.assertEqual(x.raw, y.raw)
        self.assertEqual(x.cards, y.cards)
        for z, v in zip((x, y), (49, 1249)):
            self.assertEqual(json.loads(z.packet)["candidates"][1]["inputs"]["oi"]["value"], v)
        with self.assertRaises(app.PriorityRefused):
            app.Episodes(y.root).read(y.name)

    def test_refused_tie_never_reaches_roles(self):
        trade = case.trade

        def tie(seq, event, price, *args, **kw):
            if seq == 1 and kw["symbol"] == B:
                price = 18
            return trade(seq, event, price, *args, **kw)

        with tempfile.TemporaryDirectory() as home, patch.object(case, "trade", tie), \
                patch.object(case, "_policy") as policy, patch.object(case.trial, "run") as run:
            store = app.Episodes(Path(home).resolve())
            with self.assertRaises(app.SelectionRefused) as exc:
                store.new()
            self.assertTrue(exc.exception.tied)
            self.assertEqual([exc.exception.turnovers[s] for s in (A, B)], [230, 230])
            policy.assert_not_called()
            run.assert_not_called()

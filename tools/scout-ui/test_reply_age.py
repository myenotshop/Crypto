"""Age at decision, distinct from availability at the snapshot."""
from copy import deepcopy
import unittest
from unittest.mock import patch

import test_reply_context as base

view = base.view


class Age(unittest.TestCase):
    def setUp(self):
        context = base.Context()
        self.addCleanup(context.doCleanups)
        context.setUp()
        self.token = context.token
        self.x, self.packet, self.cards = context.x, context.packet, context.cards

    def show(self, packet, cards):
        return view._describe(self.x.name, packet, cards)

    def set_age(self, packet, cards, i, field, excess):
        limit = packet["limits"]["price" if field == "quote" else field]
        event = packet["decision_ms"] - limit - excess
        item = packet["candidates"][i]
        if field == "quote":
            for target in (item, cards[i]["row"]):
                target["confirmation"]["event_ms"] = event
        else:
            item["inputs"][field]["times"][0] = event
            # Even the stale counterexample was fresh at the snapshot.
            self.assertLess(packet["at_ms"] - event, limit)
        return limit

    def test_equal_and_one_ms_over(self):
        for i in range(2):
            for field in ("price", "oi", "quote"):
                for excess in (0, 1):
                    with self.subTest(i=i, field=field, excess=excess):
                        p, c = deepcopy(self.packet), deepcopy(self.cards)
                        limit = self.set_age(p, c, i, field, excess)
                        if excess:
                            with self.assertRaisesRegex(ValueError, "Stale"):
                                self.show(p, c)
                        else:
                            self.assertIn(f"{limit}/{limit}", self.show(p, c))

    def test_policy_mismatch_and_invalid(self):
        for field in ("price", "oi"):
            for limit in (True, 0, -1, 2**63, 15000.0):
                p, c = deepcopy(self.packet), deepcopy(self.cards)
                p["limits"][field] = limit
                for card in c:
                    card["row"]["limits"][field] = limit
                with self.assertRaises(ValueError):
                    self.show(p, c)
            p = deepcopy(self.packet)
            p["limits"][field] += 1
            with self.assertRaises(ValueError):
                self.show(p, self.cards)
        p = deepcopy(self.packet)
        p["needs"] = []
        with self.assertRaises(ValueError):
            self.show(p, self.cards)

    def test_actual_call_and_masked_packet(self):
        text = self.show(self.packet, self.cards)
        self.assertEqual(text.count("запись цены 1400/2000 · OI 1400/15000 · котировка 400/2000"), 2)
        self.assertEqual(text.count("проверена за 100 мс"), 2)
        self.assertEqual(len(self.x.calls), 1)
        with patch.object(view.case, "_world") as world, patch.object(view.case, "_policy") as policy:
            self.assertEqual(view.describe(self.x.root, self.x.name, self.token)[1].split("\nВне пакета роли · ")[0], text)
            world.assert_not_called()
            policy.assert_not_called()

    def test_upstream_projection_is_independent(self):
        # Exercise both layers on the same six in-memory changes. A weak
        # formatter alone does not imply an invalid journal was accepted.
        journal = self.x.root / "sessions" / self.x.name / "plan/journal"
        before = view.app.inventory(self.x.root)
        files, cards = view.first._check(self.x.root, self.x.name, True)
        original = view.case.trial._plan(journal / "trial", files["trial/plan.json"])
        self.assertFalse(view.app._quote_gaps(journal, original, cards))
        for i in range(2):
            for field in ("price", "oi", "quote"):
                with self.subTest(i=i, field=field):
                    plan, answers = deepcopy(original), deepcopy(cards)
                    packet = plan["input"]
                    self.set_age(packet, answers, i, field, 1)
                    with self.assertRaisesRegex(ValueError, "Changed quote projection"):
                        view.app._quote_gaps(journal, plan, answers)
                    with self.assertRaisesRegex(ValueError, "Stale"):
                        self.show(view.case.trial._role_input(packet), answers)
        self.assertEqual(before, view.app.inventory(self.x.root))

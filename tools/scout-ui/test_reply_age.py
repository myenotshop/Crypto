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

    def test_equal_and_one_ms_over(self):
        for i in range(2):
            for field in ("price", "oi", "quote"):
                for excess in (0, 1):
                    with self.subTest(i=i, field=field, excess=excess):
                        p, c = deepcopy(self.packet), deepcopy(self.cards)
                        limit = p["limits"]["price" if field == "quote" else field]
                        event = p["decision_ms"] - limit - excess
                        item = p["candidates"][i]
                        if field == "quote":
                            for target in (item, c[i]["row"]):
                                target["confirmation"]["event_ms"] = event
                        else:
                            item["inputs"][field]["times"][0] = event
                            # Even the stale counterexample was fresh at the snapshot.
                            self.assertLess(p["at_ms"] - event, limit)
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
        self.assertEqual(text.count("цена 1400/2000 · OI 1400/15000 · котировка 400/2000"), 2)
        self.assertEqual(text.count("проверена за 100 мс"), 2)
        self.assertEqual(len(self.x.calls), 1)
        with patch.object(view.case, "_world") as world, patch.object(view.case, "_policy") as policy:
            self.assertEqual(view.describe(self.x.root, self.x.name, self.token)[1], text)
            world.assert_not_called()
            policy.assert_not_called()

"""Compare with bytes delivered to the synthetic role, not the later report."""
from copy import deepcopy
import json
import unittest
from unittest.mock import patch

import reply_context as view
import test_first_reply as demo


class Context(unittest.TestCase):
    def setUp(self):
        x = demo.Early()
        self.addCleanup(x.doCleanups)
        x.setUp()
        self.x = x
        self.token = x.write()
        self.packet = json.loads(x.calls[0])
        _, self.cards = view.first._check(x.root, x.name, True)

    def test_packet_at_call(self):
        x = self.x
        with patch.object(view.case, "_policy", side_effect=AssertionError), \
                patch.object(view.case, "_world", side_effect=AssertionError):
            _, text = view.describe(x.root, x.name, self.token)
        text, archive = text.split("\nВне пакета роли · ")
        self.assertIn("сделка №4", archive)
        self.assertEqual(text, view._describe(x.name, self.packet, self.cards))
        self.assertEqual(text.count("проверена за 100 мс"), 2)
        self.assertIn("OI 900", text)
        self.assertIn("OI 700", text)
        refusal, idea = text.split(view.case.B)
        self.assertIn(demo.REASON, refusal)
        self.assertNotIn("Вход", refusal)
        self.assertIn("Вход 70\nОтмена 50\nЦель 90", idea)
        self.assertNotIn("выше OI", text)
        self.assertEqual(len(x.calls), 1)

    def test_clock_limits(self):
        for field in ("price", "oi"):
            for i in range(3):
                packet = deepcopy(self.packet)
                packet["candidates"][0]["inputs"][field]["times"][i] = packet["at_ms"] + 1
                with self.assertRaises(ValueError):
                    view._describe(self.x.name, packet, self.cards)
        for delta in (0, 1):
            packet, cards = deepcopy(self.packet), deepcopy(self.cards)
            for target in (packet["candidates"][1], cards[1]["row"]):
                target["confirmation"]["verified_ms"] = packet["decision_ms"] + delta
            if delta:
                with self.assertRaises(ValueError):
                    view._describe(self.x.name, packet, cards)
            else:
                self.assertIn("за 0 мс", view._describe(self.x.name, packet, cards))

    def test_reordered_or_unprintable(self):
        with self.assertRaises(ValueError):
            view._describe(self.x.name, self.packet, self.cards[::-1])
        for field in ("trigger", "cancel", "target"):
            cards = deepcopy(self.cards)
            cards[1]["row"][field]["text"] = "подмена\nЦель 999"
            with self.assertRaises(ValueError):
                view._describe(self.x.name, self.packet, cards)

    def test_ignore_extra_hints(self):
        words = view._describe(self.x.name, self.packet, self.cards)
        self.packet.update(outcome="SECRET", hint="SECRET")
        self.packet["candidates"][1]["future"] = "SECRET"
        self.assertEqual(view._describe(self.x.name, self.packet, self.cards), words)

"""Поведение BRAIN 192902eb до подключения панели. Запуск: python3 -B check_before.py"""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "brain02"))
import fixture as fx
from app import Handler
from journal import Journal


class OriginalReveal(unittest.TestCase):
    def test_one_actor_covers_all_symbols(self):
        clock = fx.T
        journal = Journal(":memory:", clock=lambda: clock)
        self.addCleanup(journal.close)
        # Вызываем штатный метод без запуска HTTP-сервера.
        handler = SimpleNamespace(server=SimpleNamespace(journal=journal))
        roster, snap = fx.market("before", clock)
        journal.add(roster)
        journal.add(snap)
        query = {"snapshot": snap["id"]}
        symbols = [c["symbol"] for c in snap["candidates"]]
        # План исследователя. Исходный обработчик списка участников не получает.
        expected = {(s, actor) for s in symbols for actor in ("local", "A", "B")}
        for symbol in symbols:
            with self.assertRaisesRegex(ValueError, "Сначала решение по каждой монете"):
                Handler.reveal(handler, query)
            clock += 100
            journal.add(fx.card("before", symbol, clock, actor="local",
                                action="pass", reason="тестовый пропуск", **fx.EMPTY))

        rows = journal.rows()
        self.assertFalse(any(r["kind"] == "reveal" for r in rows))
        cards = [r for r in rows if r["kind"] == "card"]
        actual = {(r["symbol"], r["actor"]) for r in cards}
        self.assertEqual(actual, {(s, "local") for s in symbols})
        self.assertEqual((len(cards), len(expected - actual)), (3, 6))
        clock += 100
        future = Handler.reveal(handler, query)["future"]
        self.assertEqual([r["snapshot"] for r in journal.rows() if r["kind"] == "reveal"],
                         [snap["id"]])
        counts = {s: len(values) for s, values in future.items()}
        self.assertEqual(counts, {"TEST-A": 6, "TEST-B": 0, "TEST-C": 2})
        print(f"Карточек {len(cards)}/{len(expected)}, только local. "
              f"Будущее открыто. Число значений по монетам: {counts}")


if __name__ == "__main__":
    unittest.main()

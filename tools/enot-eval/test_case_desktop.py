"""Offline desktop recovery tests. No real user profile or display required."""
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch, Mock

import case_desktop as desktop


class Desktop(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name) / "enot"
        self.store = desktop.Episodes(self.home)
        self.name = self.store.new()
        self.folder, self.seals = self.store.paths(self.name)

    def rendered(self, name):
        window = self.controller()
        window.store = desktop.Episodes(self.home)
        window.tk = Mock()
        del window.draw
        window.picker.set(name)
        with patch("tkinter.font.Font") as font, patch.object(desktop.case, "_world") as future:
            font.return_value.metrics.return_value = 18
            font.return_value.measure.return_value = 35
            window.open()
            future.assert_not_called()
        self.assertEqual(window.active, name)
        window.show_button.configure.assert_called_with(state="disabled")
        return [c.args[1] for c in window.label.call_args_list]

    def test_grid_receipt_deadline_and_absent_tick_after_restart(self):
        c = desktop.case
        for got in (20000, 24999, 25000, 25001, None):
            name = self.store.new()
            world = c._world("even")
            rows = world["messages"][c.B]
            if got is None:
                rows.pop(4)
            else:
                rows[4]["received_ms"] = c.D + got
                rows.append(dict(rows[4], received_ms=c.D+26000))
            with patch.object(c, "_world", return_value=world):
                self.store.reveal(name)
            screen = self.store.paths(name)[0] / "outcome" / "screen"
            stamp = desktop.inventory(self.home)
            views = [str(self.rendered(name))]
            views.extend((screen / ("after." + ext)).read_text(encoding="utf8") for ext in ("html", "svg"))
            for view in views:
                if got is None:
                    self.assertIn("Сделки №2 нет в записи", view)
                    self.assertNotIn("Цена 30", view)
                else:
                    self.assertIn(f"Событие +19999 мс · получено +{got} мс", view)
                    self.assertIn("Цена 30", view)
                    self.assertNotIn("Сделки №2 нет в записи", view)
                if got and got <= 25000:
                    self.assertIn(f"Счёт 60 на +20000 мс · доказано +{max(got, 20500)} мс", view)
                else:
                    self.assertNotIn("Счёт 60 на +20000 мс", view)
                    if got:
                        self.assertIn("Сделка №2 пришла +25001 мс · срок +25000 мс", view)
            self.assertEqual(stamp, desktop.inventory(self.home))

    def test_reopened_cash_is_dated_and_bound_to_sale(self):
        self.store.reveal(self.name)
        stamp = desktop.inventory(self.home)
        lines = self.rendered(self.name)
        self.assertTrue(any(s.startswith("02    Итог по журналу") for s in lines))
        self.assertNotIn("Через минуту", str(lines))
        self.assertEqual(lines.count("Ждали подтверждения цены"), 2)
        self.assertEqual(lines.count("Зачислено +60500 мс"), 2)
        before, report = self.store.read(self.name)[2:]
        cards = desktop.content(before, report)[2]
        for card, price, start, end in zip(cards[:2], (68, 65), (40, 30), (107, 94)):
            self.assertIn(f"Наблюдение {price} · событие +59999 мс · получено +60000 мс", card[2])
            self.assertIn(f"Свободно до проводки {start} · после {end}", card[2])
            self.assertIn("Допуск выхода подтверждён +60100 мс", card[2])
            self.assertIn("Цена подтверждена +60500 мс", card[2])
        self.assertNotIn("проводки", str(cards[2]))
        self.assertEqual(stamp, desktop.inventory(self.home))

    def delayed_stop(self, offset):
        c = desktop.case
        encode, prepare = c.as_bytes, c.prepare

        def move(rows):
            if isinstance(rows, list) and any(isinstance(r, dict) and r.get("kind") == "stop_exit"
                                              for r in rows):
                rows = sorted((dict(r, got_ms=c.D+offset) if r["kind"] == "stop_exit" else r
                               for r in rows), key=lambda r: r["got_ms"])
            return encode(rows)

        def create(root):
            with patch.object(c, "as_bytes", move):
                return prepare(root, "held-b")
        return patch.object(c, "prepare", create)

    def test_exit_sequence_gap_visible_only_after_release(self):
        c = desktop.case
        for offset in (60100, 60500, 60999, 61000):
            with self.delayed_stop(offset):
                name = self.store.new()
            folder, _ = self.store.paths(name)
            pin = self.store.read(name)[0]
            result = self.store.reveal(name)
            stamp = desktop.inventory(folder)
            with patch.object(c, "_world", side_effect=AssertionError):
                _, _, before, report = self.store.read(name)
                lines = self.rendered(name)
            for view in [str(lines)] + [(folder/"outcome"/"screen"/("after."+ext)).read_text(encoding="utf8")
                                        for ext in ("html", "svg")]:
                self.assertIn(f"Допуск выхода подтверждён +{offset} мс", view)
                self.assertEqual("Общая лента допуска" in view, offset > 60100)
                if offset > 60100:
                    self.assertIn(f"Не хватало сообщения №1 · TEST-B#1 · получено +{offset} мс", view)
                    self.assertIn("До его получения допуск TEST-A#1 был неизвестен", view)
                if offset == 60500:
                    self.assertIn("Подтверждения в одну миллисекунду", view)
                self.assertEqual("Ждали подтверждения допуска" in view, offset > 60500)
            for ext in ("html", "svg"):
                page = (folder/"plan"/"screen"/("before."+ext)).read_text(encoding="utf8")
                self.assertNotIn("Не хватало сообщения", page)
            self.assertEqual(desktop.inventory(folder), stamp)
            self.assertEqual(self.store.read(name)[:2], (pin, result))
            check, = (x for x in report["credit_checks"] if x["uid"] == c.A)
            check["permission_index"] += 1
            with self.assertRaisesRegex(ValueError, "Disputed permission"):
                desktop._position_notes(folder/"outcome"/"journal", result, before, report)

    def test_outside_listing_refusal_window_and_evidence(self):
        w = self.controller()
        with self.delayed_stop(61001), patch.object(desktop.case, "_world", side_effect=AssertionError):
            w.new()
            name = w.picker.get()
            folder, anchors = self.store.paths(name)
            stamp = desktop.inventory(self.home)
            for step in ("new", "open"):
                if step == "open":
                    w.label.reset_mock()
                    w.open()
                labels = [call.args[1] for call in w.label.call_args_list]
                self.assertIn("Лента допуска · получено +61001 мс · срок +61000 мс", labels)
                self.assertIn("План не создан. Входа и списания нет.", labels)
                self.assertIsNone(w.active)
                self.assertEqual(desktop._episode_status(self.store, name)[0], "none")
            with self.assertRaises(desktop.LateListing):
                self.store.reveal(name)
            self.assertEqual(stamp, desktop.inventory(self.home))
            self.assertFalse((folder/"outcome").exists())
            receipt = anchors/desktop.LATE_LISTING
            journal = folder/"plan"/"journal"/"listings"
            for path in (receipt, journal):
                raw = path.read_bytes()
                path.write_bytes(raw+b" ")
                self.assertEqual(desktop._episode_status(self.store, name)[0], "failed")
                path.write_bytes(raw)
            receipt.unlink()
            with self.assertRaises(desktop.IncompleteSave):
                self.store.read(name)

    def test_interrupted_late_receipt_does_not_certify_a_refusal(self):
        with self.delayed_stop(61001), patch.object(desktop, "_publish_receipt", side_effect=OSError):
            with self.assertRaises(OSError):
                self.store.new()
        name, = set(self.store.names()) - {self.name}
        self.assertEqual(desktop._episode_status(self.store, name)[0], "failed")
        with self.assertRaises(desktop.IncompleteSave):
            self.store.read(name)

    def test_credit_depends_on_later_proof_and_rejects_inconsistent_time(self):
        c = desktop.case
        for delay, phrase in [(200, "Ждали подтверждения допуска"),
                              (500, "Подтверждения в одну миллисекунду · порядок неизвестен")]:
            with self.subTest(delay=delay):
                world = c._world("demo")
                world["messages"][c.A][-1]["received_ms"] = c.Q + delay
                serialize = c.as_bytes
                def later(value):
                    if isinstance(value, list) and value and isinstance(value[-1], dict):
                        mark = value[-1]
                        if mark.get("source") == c.SOURCE and mark.get("through_ms") == c.Q:
                            value = [*value[:-1], dict(mark, got_ms=c.Q+500)]
                    return serialize(value)
                with patch.object(c, "as_bytes", later):
                    name = self.store.new()
                with patch.object(c, "_world", return_value=world):
                    self.store.reveal(name)
                _, result, before, report = self.store.read(name)
                details = desktop.content(before, report)[2][0][2]
                self.assertIn(phrase, details)
                self.assertIn("Зачислено +60500 мс", details)
                check, = (r for r in report["credit_checks"] if r["uid"] == c.A)
                check["earliest_credit_ms"] += 1
                journal = self.store.paths(name)[0] / "outcome" / "journal"
                with self.assertRaisesRegex(ValueError, "Inconsistent exit credit"):
                    desktop._position_notes(journal, result, before, report)

    def test_boundary_inclusive_and_missing_trade_are_different(self):
        c = desktop.case
        for delay in (5000, 5001):
            world = c._world("gap-b")
            world["messages"][c.A][-1]["received_ms"] = c.Q + delay
            name = self.store.new()
            with patch.object(c, "_world", return_value=world):
                self.store.reveal(name)
            cards = desktop.content(*self.store.read(name)[2:])[2]
            self.assertIn("Наблюдение 68", str(cards[0][2]))
            self.assertIn("В окне выхода нет свежей цены", cards[1][2])
            self.assertNotIn("Зачислено", str(cards[1:]))
            if delay == 5000:
                self.assertIn("Зачислено +65000 мс", cards[0][2])
                self.assertEqual(cards[0][-1], 6)
            else:
                self.assertIsNone(cards[0][-1])
                self.assertIn("До +65000 мс включительно цена не подтверждена", cards[0][2])
                self.assertNotIn("Зачислено", str(cards))
                self.assertNotIn("Нет цены выхода", str(cards))

    def listing_prefix(self, additions):
        c = desktop.case
        encode, prepare = c.as_bytes, c.prepare

        def append(rows):
            if (isinstance(rows, list) and len(rows) == 1 and isinstance(rows[0], dict)
                    and rows[0].get("source") == c.SOURCE and rows[0].get("through_ms") == c.D):
                rows = [*rows, *additions]
            return encode(rows)

        def create(root):
            with patch.object(c, "as_bytes", append):
                return prepare(root, "unconfirmed")
        return patch.object(c, "prepare", create)

    def mixed_plan(self, symbol):
        c = desktop.case
        notice = dict(kind="unclear", source=c.SOURCE, seq=1, uid=symbol,
                      effective_ms=c.D+30000, got_ms=c.D+30100)
        mark = dict(kind="mark", source=c.SOURCE, through_ms=c.Q, last=1, got_ms=c.Q+100)
        with self.listing_prefix([notice, mark]):
            return self.store.new()

    def mixed_record(self, symbol, world):
        c = desktop.case
        name = self.mixed_plan(symbol)
        with patch.object(c, "_world", return_value=world):
            self.store.reveal(name)
        return name

    def test_settlement_keeps_its_clock_and_net_when_peer_permission_is_unknown(self):
        c = desktop.case
        for unclear, role, known, price, cash, net, delta, fees in (
                (c.B, "local", c.A, 68, 107, 6, 77, 1), (c.A, "A", c.B, 65, 94, -7, -54, -1)):
            name = self.mixed_record(unclear, c._world("demo"))
            stamp = desktop.inventory(self.home)
            labels = self.rendered(name)
            _, result, _, report = self.store.read(name)
            stage = self.store.paths(name)[0]/"outcome"
            views = ["\\n".join(labels)]
            for ext in ("html", "svg"):
                screen = stage/"screen"
                before = (screen/("before."+ext)).read_text("utf8")
                for line in report["mixed_exit"]:
                    self.assertNotIn(line, before)
                views.append((screen/("after."+ext)).read_text("utf8"))
            for view in views:
                self.assertIn(f"{known} · Позиция закрыта. Защита не подтверждена.", view)
                self.assertNotIn(f"{known} · Исход зависит", view)
                self.assertIn(f"{known} · выход {price} · зачислено {price-1} в +60500 мс", view)
                self.assertIn(f"свободно {cash} · комиссии 2 · чистыми {net:+d}", view)
                self.assertIn(f"Разница чистого итога с полным отказом {net:+d}", view)
                self.assertIn(f"{unclear} · чистый итог неизвестен", view)
                self.assertIn(f"Если выход {unclear} запрещён · разница свободных средств {delta:+d} · комиссий {fees}", view)
                self.assertIn(f"Если выход {unclear} разрешён · разница чистых итогов +13", view)
                self.assertIn("Разница чистых итогов неизвестна", view)
            self.assertEqual(desktop.inventory(self.home), stamp)
            check, = [x for x in report["credit_checks"] if x["uid"] == known]
            check["earliest_credit_ms"] += 1
            with self.assertRaisesRegex(ValueError, "Inconsistent settled balance"):
                desktop._verified_settlement(stage/"journal", result, report, role)
            check["earliest_credit_ms"] -= 1
            witness = report["conditional_envelope"][-1]["shared"][0]
            witness["accounts"][c.ROLES.index(role)]["ledger"][-1]["after"] += 1
            with self.assertRaisesRegex(ValueError, "Disputed settled ledger"):
                desktop._verified_settlement(stage/"journal", result, report, role)

    def test_missing_peer_price_does_not_hide_a_settled_loss_or_imply_sale(self):
        c = desktop.case
        world = c._world("gap-b")
        world["messages"][c.A][-2]["price"] = 61
        world["messages"][c.A][-1]["received_ms"] = c.D+62000
        name = self.mixed_record(c.B, world)
        text = " ".join(self.rendered(name))
        self.assertIn("TEST-A#1 · выход 61 · зачислено 60 в +62000 мс", text)
        self.assertIn("свободно 100 · комиссии 2 · чистыми -1", text)
        self.assertIn("TEST-B#1 · чистый итог неизвестен", text)
        self.assertNotIn("Если выход TEST-B#1 разрешён · разница", text)
        self.assertIn("Разница чистых итогов неизвестна", text)
        name = self.mixed_record(c.A, c._world("gap-b"))
        text = " ".join(self.rendered(name))
        self.assertIn("TEST-B#1 · Состояние позиции неизвестно", text)
        self.assertNotIn("Позиция закрыта", text)
        self.assertNotIn(" · зачислено ", text)

    def test_unresolved_exit_reasons_bound_to_proof_in_all_views(self):
        c = desktop.case
        mark = dict(kind="mark", source=c.SOURCE, through_ms=c.Q, last=1, got_ms=c.Q+100)
        scope = dict(kind="unclear", source=c.SOURCE, seq=1, effective_ms=c.D+30000,
                     got_ms=c.D+30100, uid=c.B)
        for additions, expected in (([], "нет отметки на момент выхода"),
                                    ([mark], "нет сообщения №1"),
                                    ([scope, mark], "неясен охват · TEST-B#1")):
            with self.listing_prefix(additions):
                name = self.store.new()
            folder = self.store.paths(name)[0]
            self.assertEqual(desktop._episode_status(self.store, name)[0], "plan")
            self.assertNotIn("exit_reason", self.store.read(name)[2])
            result = self.store.reveal(name)
            stamp = desktop.inventory(folder)
            with patch.object(c, "_world", side_effect=AssertionError):
                report = desktop.Episodes(self.home).read(name)[3]
                notes = report["exit_reason"]
                self.assertEqual(notes["summary"], expected)
                self.assertIn(expected, desktop._episode_status(self.store, name)[1])
                labels = self.rendered(name)
            self.assertEqual(stamp, desktop.inventory(folder))
            for line in notes["lines"]:
                self.assertIn(line, labels)
                for ext in ("html", "svg"):
                    self.assertIn(line, (folder/"outcome"/"screen"/("after."+ext)).read_text(encoding="utf8"))
                    self.assertNotIn(line, (folder/"plan"/"screen"/("before."+ext)).read_text(encoding="utf8"))
            if scope in additions:
                self.assertNotIn(c.A, str(notes))
                self.assertEqual(report["snapshot_exit_evidence"]["roles"]["local"]["net"], 6)
            journal = folder/"outcome"/"journal"
            report["planned_exits"][-1]["reason"] = "stopped"
            with self.assertRaisesRegex(ValueError, "Disputed exit reasons"):
                desktop._exit_reason(journal, result, report)
            path = journal/"listings"
            raw = path.read_bytes()
            path.write_bytes(raw+b" ")
            with self.assertRaisesRegex(ValueError, "Changed exit evidence"):
                desktop._exit_reason(journal, result, report)
            self.assertEqual(desktop._episode_status(self.store, name)[0], "failed")
            path.write_bytes(raw)

    def test_gap_counts_distinct_events_and_uses_covering_mark(self):
        c = desktop.case
        notice = dict(kind="unclear", source=c.SOURCE, seq=2, uid=c.B,
                      effective_ms=c.D+30000, got_ms=c.D+30100)
        mark = dict(kind="mark", source=c.SOURCE, through_ms=c.Q, last=3, got_ms=c.Q+100)
        for seq, first in ((2, 1), (1, 2)):
            event = dict(notice, seq=seq)
            rows = [event, dict(event, got_ms=c.D+45000),
                    dict(mark, through_ms=c.Q-1, got_ms=c.Q), mark]
            with self.listing_prefix(rows):
                name = self.store.new()
            self.store.reveal(name)
            lines = self.rendered(name)
            self.assertIn("Отметка полноты получена +60100 мс · до №3 включительно", lines)
            self.assertIn(f"Нет сообщения №{first} · всего пропущено 2", lines)
            self.assertNotIn("неясен охват", str(lines))
            self.assertIn("К какому инструменту относится пропуск, неизвестно.", lines)

    def test_unconfirmed_exit_reopens_as_alternatives_without_second_reveal(self):
        prepare = desktop.case.prepare
        with patch.object(desktop.case, "prepare", lambda root: prepare(root, "unconfirmed")):
            name = self.store.new()
        self.store.reveal(name)
        stamp = desktop.inventory(self.home)
        lines = self.rendered(name)
        self.assertIn("Допуск выхода не подтверждён", str(lines))
        self.assertEqual(sum(s.startswith("Возможны два исхода") for s in lines), 2)
        self.assertIn("Полный отказ · свободно 101", str(lines))
        self.assertNotIn("Нажмите «Раскрыть»", str(lines))
        self.assertNotIn("Зачислено", str(lines))
        self.assertEqual(stamp, desktop.inventory(self.home))
        with self.assertRaises(ValueError):
            self.store.reveal(name)

    def _late_leader(self):
        c = desktop.case
        prepare = c.prepare
        with self.minute_total(c.A, 288, 230), patch.object(c, "_world", side_effect=AssertionError), \
                patch.object(c, "prepare", lambda root: prepare(root, "late-entry")):
            return self.store.new()

    def test_late_leader_denial_is_neither_a_pass_nor_a_flat_trade(self):
        c = desktop.case
        for mode, net in (("demo", -7), ("even", 0), ("reverse", 10), ("gap-b", None)):
            with self.subTest(mode=mode):
                name = self._late_leader()
                folder, anchors = self.store.paths(name)
                plan = desktop.inventory(folder / "plan")
                with patch.object(c, "_world", return_value=c._world(mode)):
                    result = self.store.reveal(name)
                self.assertEqual(desktop.inventory(folder / "plan"), plan)
                self.assertTrue((anchors / "outcome").is_file())
                stamp = desktop.inventory(self.home)
                with patch.object(c, "_world", side_effect=AssertionError):
                    fresh = desktop.Episodes(self.home)
                    _, code, _, report = fresh.read(name)
                    status, message = desktop._episode_status(fresh, name)
                    with self.assertRaises(ValueError):
                        fresh.reveal(name)
                self.assertEqual(code, result)
                self.assertEqual(status, "closed" if net is not None else "unknown")
                self.assertIn("Лидер оборота · вход запрещён", message)
                self.assertIn("Енот с резервом без покупки", message)
                if net is None:
                    self.assertIn("Енот задним числом / " + c.B, message)
                values = report["single_case"]["values"]
                self.assertEqual(values["local"]["net"], net)
                self.assertEqual(values["A"]["denied"], [(c.SID, c.A)])
                self.assertEqual(values["B"]["state"], "pass")
                self.assertIn("вход запрещён", desktop._copy_value(values["A"]))
                for role in ("A", "B"):
                    self.assertEqual((values[role]["net"], values[role]["fees"]), (0, 0))
                reserve = report["entry_round"]["variants"][0]["accounts"]
                for role in ("local", "A"):
                    self.assertEqual(reserve[role]["settled"]["ledger"], [])
                    self.assertEqual(reserve[role]["settled"]["cash"], 101)
                self.assertEqual([r["action"] for r in reserve["local"]["decisions"]],
                                 ["reserve", "skip"])
                pages = ["\n".join(self.rendered(name))]
                screen = folder / "outcome" / "screen"
                for ext in ("html", "svg"):
                    pages.append((screen / ("after."+ext)).read_text("utf8"))
                    blind = (screen / ("before."+ext)).read_text("utf8")
                    self.assertNotIn("0 · вход запрещён", blind)
                    self.assertNotIn("резерв снят", blind)
                for page in pages:
                    for line in ("0 · вход запрещён", "0 · без входа", "Енот задним числом",
                                 "Лидер оборота · резерв на TEST-A#1 · отложено 61, свободно 40",
                                 "Через 100 мс запрет подтверждён · резерв снят · свободно 101",
                                 "Остаток 101 · комиссии 0 · Просадка 0"):
                        self.assertIn(line, page)
                    self.assertEqual("0 · сделка" in page, net == 0)
                self.assertEqual(stamp, desktop.inventory(self.home))
                reserve["A"]["released"][0]["at_ms"] += 1
                with self.assertRaisesRegex(ValueError, "Disputed leader release"):
                    desktop._leader_reserve(report)

    def _entry_clock_plan(self, leader_a, stop, mark, *, mark_first=False):
        c = desktop.case
        encode, prepare = c.as_bytes, c.prepare
        from contextlib import nullcontext
        edits = []
        def move(rows):
            if isinstance(rows, list) and rows and isinstance(rows[0], dict) and rows[0].get("kind") == "stop":
                first, coverage, last = rows
                self.assertEqual((first["effective_ms"], coverage["through_ms"]), (c.D, c.D))
                altered = [dict(first, got_ms=c.D+stop), dict(coverage, got_ms=c.D+mark)]
                if mark_first:
                    altered.reverse()
                rows = sorted(altered + [last], key=lambda r: r["got_ms"])
                edits.append(1)
            return encode(rows)
        with (self.minute_total(c.A, 288, 230) if leader_a else nullcontext()), \
             patch.object(c, "_world", side_effect=AssertionError), \
             patch.object(c, "prepare", lambda root: prepare(root, "late-entry")), \
             patch.object(c, "as_bytes", move):
            name = self.store.new()
        self.assertEqual(edits, [1])
        return name

    def test_same_ms_reserves_keep_both_paths_and_retro_separate(self):
        c = desktop.case
        for leader in (True, False):
            for stop, mark, mark_first in ((0,0,False), (0,0,True), (0,1,False), (1,0,True), (1,1,False), (100,100,False)):
                with self.subTest(leader=leader, stop=stop, mark=mark, mark_first=mark_first):
                    name = self._entry_clock_plan(leader, stop, mark, mark_first=mark_first)
                    folder, _ = self.store.paths(name)
                    plan = desktop.inventory(folder / "plan")
                    code = self.store.reveal(name)
                    stamp = desktop.inventory(self.home)
                    with patch.object(c, "_world", side_effect=AssertionError):
                        fresh = desktop.Episodes(self.home)
                        pin, actual, _, report = fresh.read(name)
                        status, label = desktop._episode_status(fresh, name)
                        with self.assertRaises(ValueError):
                            fresh.reveal(name)
                    self.assertEqual(code, actual)
                    self.assertEqual(plan, desktop.inventory(folder / "plan"))
                    variants = report["entry_round"]["variants"]
                    tied = stop == mark == 0
                    self.assertEqual([(v["accounts"]["local"]["settled"]["cash"],
                                       v["accounts"]["local"]["settled"]["fees"]) for v in variants],
                                     [(101,0),(94,2)] if tied else [(101,0)])
                    screens = folder / "outcome" / "screen"
                    views = ["\n".join(self.rendered(name))]
                    views.extend((screens / ("after."+e)).read_text("utf8") for e in ("html","svg"))
                    for ext in ("html","svg"):
                        before = (screens / ("before."+ext)).read_text("utf8")
                        self.assertNotIn(desktop._TIED_ENTRY, before)
                    for page in views:
                        self.assertIn("Енот задним числом", page)
                        if tied:
                            for line in (desktop._TIED_ENTRY,
                                         "Порядок 1 · Енот с резервом · остаток 101 · комиссии 0 · покупок нет",
                                         "Порядок 2 · Енот с резервом · остаток 94 · комиссии 2",
                                         "Порядок 1 · Енот с резервом − Лидер оборота = " + ("+0" if leader else "+7"),
                                         "Порядок 2 · Енот с резервом − Лидер оборота = " + ("-7" if leader else "+0")):
                                self.assertIn(line, page)
                            self.assertNotIn(desktop._SHARED_TRADE, page)
                        else:
                            self.assertNotIn(desktop._TIED_ENTRY, page)
                            self.assertIn("Енот с резервом · один раунд", page)
                    self.assertEqual(status, "unknown" if tied else "closed")
                    self.assertIn("Порядок входа неизвестен" if tied else "в пересчёте", label)
                    self.assertEqual(stamp, desktop.inventory(self.home))

    def test_same_ms_missing_price_does_not_turn_unknown_into_zero(self):
        c = desktop.case
        for leader in (True, False):
            name = self._entry_clock_plan(leader, 0, 0)
            with patch.object(c, "_world", return_value=c._world("gap-b")):
                self.store.reveal(name)
            folder, _ = self.store.paths(name)
            stamp = desktop.inventory(self.home)
            views = ["\n".join(self.rendered(name))]
            views.extend((folder/"outcome"/"screen"/("after."+e)).read_text("utf8") for e in ("html","svg"))
            for view in views:
                self.assertIn("Порядок 1 · Енот с резервом · остаток 101 · комиссии 0 · покупок нет", view)
                self.assertIn("Порядок 2 · Енот с резервом · окончательный остаток и чистый итог не подтверждены", view)
                self.assertNotIn("Порядок 2 · Енот с резервом · чистый итог 0", view)
            self.assertEqual(stamp, desktop.inventory(self.home))

    def test_entry_copy_compares_every_verified_order_without_reveal(self):
        c = desktop.case
        from itertools import permutations
        for leader in (True, False):
            for lag in (0, 1):
                with self.subTest(leader=leader, lag=lag):
                    self.home = self.home.parent / f"plan-{leader}-{lag}"
                    self.store = desktop.Episodes(self.home)
                    name = self._entry_clock_plan(leader, lag, lag)
                    root = self.home.parent / f"copies-{leader}-{lag}"
                    profiles = {}
                    for profile, mode in (("demo","demo"), ("same","demo"), ("even","even"),
                                          ("reverse","reverse"), ("gap-b","gap-b"), ("gap","gap")):
                        profiles[profile] = desktop.Episodes(shutil.copytree(self.home, root/profile))
                        with patch.object(c, "_world", return_value=c._world(mode)):
                            profiles[profile].reveal(name)
                    stamp = desktop.inventory(root)
                    with patch.object(c, "_world", side_effect=AssertionError) as future:
                        records = {p: store.read(name) for p, store in profiles.items()}
                        self.assertEqual(len({r[0] for r in records.values()}), 1)
                        self.assertEqual(len({r[1] for r in records.values()}), 5)
                        for p, q in permutations(profiles, 2):
                            status, msg = desktop._compare_episode(profiles[p], profiles[q], name)
                            self.assertEqual(status, "match" if records[p][1]==records[q][1] else "conflict")
                            self.assertEqual(desktop._TIED_ENTRY in msg, lag == 0)
                            if status == "match":
                                continue
                            self.assertIn(records[p][1], msg)
                            self.assertIn(records[q][1], msg)
                            paired = msg.split("Варианты исполнения с резервом")[1]
                            if lag == 0:
                                self.assertIn("Порядок 1 · решение до подтверждения запрета", paired)
                                parts = paired.split("Порядок 2 · до решения известен запрет TEST-A#1")
                                self.assertEqual(len(parts), 2)
                                first, second = parts
                            else:
                                self.assertIn("Единственный вариант", paired)
                                first, second = paired, None
                            for side, key in (("Текущая",p), ("Вторая",q)):
                                self.assertIn(f"{side} · Енот с резервом · остаток 101 · комиссии 0 · чистый итог 0 · покупок нет", first)
                                if second is None:
                                    continue
                                mode = {"same":"demo","gap":"demo"}.get(key,key)
                                want = {"demo":(94,-7), "even":(101,0), "reverse":(111,10)}.get(mode)
                                if want is None:
                                    self.assertIn(f"{side} · Енот с резервом · окончательный остаток, комиссии и чистый итог не подтверждены", second)
                                    self.assertIn(f"{side} · Енот с резервом − Лидер оборота: чистый итог неизвестен", second)
                                else:
                                    cash, net = want
                                    value = f"{net:+d}" if net else "0"
                                    self.assertIn(f"{side} · Енот с резервом · остаток {cash} · комиссии 2 · чистый итог {value} · покупка и продажа", second)
                                    diff = net if leader else 0
                                    self.assertIn(f"{side} · Енот с резервом − Лидер оборота: {diff:+d}", second)
                                    self.assertIn(f"{side} · Енот с резервом − Полный отказ: {net:+d}", second)
                                if leader:
                                    self.assertIn(f"{side} · Лидер оборота · остаток 101 · комиссии 0 · чистый итог 0 · покупок нет", first)
                                elif want is not None:
                                    self.assertIn(f"{side} · Енот с резервом − Лидер оборота: {-want[1]:+d}", first)
                            if (p,q) in (("demo","reverse"), ("reverse","demo"), ("demo","gap-b"), ("gap-b","demo")):
                                self.assertIn(desktop._RETRO, msg)
                                self.store = profiles[p]
                                w = self.controller()
                                w.picker.set(name)
                                w.open()
                                pin, result = w.draw.call_args.args[:2]
                                with patch("tkinter.filedialog.askdirectory", return_value=str(profiles[q].home.resolve())):
                                    w.compare_copy(name, pin, result)
                                self.assertEqual(w.label.call_args_list[-2].args[1], msg)
                                self.assertIsNone(w.active)
                                w.open()
                                self.assertEqual(w.draw.call_args.args[:2], (pin,result))
                        future.assert_not_called()
                    self.assertEqual(stamp, desktop.inventory(root))

    def test_entry_copy_pending_corruption_and_equal_plan_read_only(self):
        c = desktop.case
        name = self._entry_clock_plan(True, 0, 0)
        other = desktop.Episodes(shutil.copytree(self.home,self.home.parent/"other"))
        self.store.reveal(name)
        stamp = desktop.inventory(self.home.parent)
        with patch.object(c, "_world", side_effect=AssertionError):
            for a,b in ((self.store,other),(other,self.store)):
                status,msg = desktop._compare_episode(a,b,name)
                self.assertEqual(status,"pending")
                self.assertNotIn("остаток 101",msg)
        self.assertEqual(stamp,desktop.inventory(self.home.parent))
        other.reveal(name)
        for i, leaf in enumerate(("journal/released","screen/after.html")):
            damaged = desktop.Episodes(shutil.copytree(other.home,self.home.parent/f"bad-{i}"))
            folder,_ = damaged.paths(name)
            file=folder/"outcome"/leaf
            raw=file.read_bytes()
            file.write_bytes(raw+b"x")
            stamp=desktop.inventory(self.home.parent)
            with patch.object(c,"_world",side_effect=AssertionError):
                for a,b in ((self.store,damaged),(damaged,self.store)):
                    status,msg=desktop._compare_episode(a,b,name)
                    self.assertEqual(status,"unchecked")
                    self.assertNotIn("остаток",msg)
            self.assertEqual(stamp,desktop.inventory(self.home.parent))

    def test_late_leader_copy_conflict_preserves_the_reserve(self):
        c = desktop.case
        name = self._late_leader()
        other = desktop.Episodes(shutil.copytree(self.home, self.home.parent / "other"))
        for store, mode in ((self.store, "demo"), (other, "reverse")):
            with patch.object(c, "_world", return_value=c._world(mode)):
                store.reveal(name)
        stamp = desktop.inventory(self.home.parent)
        for a, b in ((self.store, other), (other, self.store)):
            with patch.object(c, "_world", side_effect=AssertionError):
                status, detail = desktop._compare_episode(a, b, name)
            self.assertEqual(status, "conflict")
            for note in ("Енот задним числом", "чистыми -7", "чистыми +10"):
                self.assertIn(note, detail)
        self.assertEqual(stamp, desktop.inventory(self.home.parent))

    def test_interrupted_denied_export_cannot_reveal_again(self):
        name = self._late_leader()
        export = desktop._desktop_export

        def interrupt(journal, pin, result, **kwargs):
            if result is not None:
                raise KeyError("denied")
            return export(journal, pin, result, **kwargs)

        with patch.object(desktop, "_desktop_export", interrupt), self.assertRaises(KeyError):
            self.store.reveal(name)
        stamp = desktop.inventory(self.home)
        fresh = desktop.Episodes(self.home)
        with patch.object(desktop.case, "_world", side_effect=AssertionError):
            self.assertEqual(desktop._episode_status(fresh, name)[0], "failed")
            for operation in (fresh.read, fresh.reveal):
                with self.assertRaises(desktop.IncompleteSave):
                    operation(name)
        self.assertEqual(stamp, desktop.inventory(self.home))

    def test_reconstructed_dip_and_zero_pairs_are_named_without_relabeling_plan(self):
        c = desktop.case
        prepare = c.prepare
        for path in ("even", "gap-b"):
            with patch.object(c, "prepare", lambda r: prepare(r, "late-entry")):
                name = self.store.new()
            folder = self.store.paths(name)[0]
            stamp = desktop.inventory(folder/"plan")
            with patch.object(c, "_world", return_value=c._world(path)):
                self.store.reveal(name)
            self.assertEqual(desktop.inventory(folder/"plan"), stamp)
            original = desktop.inventory(self.home)
            labels = self.rendered(name)
            self.assertIn("Енот задним числом", labels)
            self.assertIn(desktop._PAIRS, labels)
            self.assertIn("Енот с резервом · один раунд", labels)
            self.assertIn("Остаток 101 · комиссии 0 · Просадка 0", labels)
            equal = "Ноль после комиссий — Енот задним числом, Лидер оборота. Без покупки — Полный отказ."
            self.assertEqual(equal in labels, path == "even")
            for ext in ("html", "svg"):
                screen = folder/"outcome"/"screen"
                after = (screen/("after."+ext)).read_text("utf8")
                blind = (screen/("before."+ext)).read_text("utf8")
                self.assertEqual(blind, (folder/"plan"/"screen"/("before."+ext)).read_text("utf8"))
                for line in ("Енот с резервом · один раунд · покупок не было",
                             "Енот задним числом − Лидер оборота = +0",
                             "Остаток 101 · комиссии 0 · Просадка 0"):
                    self.assertEqual(after.count(line), 1)
                    self.assertNotIn(line, blind)
                self.assertIn("без варианта с резервом", after)
                self.assertNotIn("Енот · выше OI", after)
                self.assertEqual(equal in after, path == "even")
                if path == "even":
                    self.assertIn("Енот задним числом · Цена 30", after)
                    self.assertIn("Лидер оборота · Цена 30", after)
                    self.assertEqual(after.count("Просадка 41"), 2)
                    self.assertEqual(after.count("0 · сделка"), 2)
                    self.assertEqual(after.count("0 · без входа"), 1)
                else:
                    self.assertIn("при общей цене исполнения", after)
                    self.assertNotIn("Енот задним числом − Полный отказ", after)
            self.assertEqual(original, desktop.inventory(self.home))

    def test_late_refusal_preserves_one_round_reserve_beside_reconstruction(self):
        prepare = desktop.case.prepare
        with patch.object(desktop.case, "prepare", lambda root: prepare(root, "late-entry")):
            name = self.store.new()
        self.store.reveal(name)
        stamp = desktop.inventory(self.home)
        lines = self.rendered(name)
        self.assertEqual(lines.count("-7 чистыми"), 2)
        self.assertIn("Енот задним числом − Полный отказ = -7", lines)
        start = lines.index("Енот с резервом · один раунд")
        self.assertEqual(lines[start+1], "На A отложено 61, свободно 40. B пропущена. "
                         "Запрет A получен через 100 мс.")
        self.assertEqual(lines[start+2], "Остаток 101 · комиссии 0 · Просадка 0")
        self.assertIn("покупок не было", lines[start+3])
        self.assertNotIn("Зачислено", str(lines[start:]))
        self.assertEqual(desktop.inventory(self.home), stamp)

    def test_missing_price_keeps_only_verified_pairs(self):
        c = desktop.case
        with patch.object(c, "_world", return_value=c._world("gap")):
            self.store.reveal(self.name)
        lines = self.rendered(self.name)
        self.assertEqual([s for s in lines if " − " in s], ["Лидер оборота − Полный отказ = -7"])
        self.assertNotIn("Енот с резервом", str(lines))
        prepare = c.prepare
        with patch.object(c, "prepare", lambda root: prepare(root, "late-entry")):
            name = self.store.new()
        with patch.object(c, "_world", return_value=c._world("gap-b")):
            self.store.reveal(name)
        lines = self.rendered(name)
        self.assertEqual([s for s in lines if " − " in s],
                         ["Енот задним числом − Лидер оборота = +0 только при общей цене исполнения"])
        self.assertEqual(lines.count("Итог неизвестен"), 2)
        self.assertIn("Остаток 101 · комиссии 0 · Просадка 0", lines)

    def test_unpriced_fee_does_not_change_forbidden_exit_or_before_view(self):
        import json
        c = desktop.case
        prepare = c.prepare
        for permission, unknown, certain in (("held", 30, 40), ("held-b", 40, 30)):
            with patch.object(c, "prepare", lambda root: prepare(root, permission)):
                name = self.store.new()
            with patch.object(c, "_world", return_value=c._world("gap-both")):
                self.store.reveal(name)
            lines = self.rendered(name)
            self.assertEqual(lines.count("Комиссия за выход неизвестна"), 1)
            self.assertIn(f"Свободно {certain} · комиссии 1", lines)
            folder = self.store.paths(name)[0]
            screen = folder / "outcome" / "screen"
            self.assertEqual(json.loads((screen / "receipts.json").read_bytes())["version"], 39)
            for ext in ("html", "svg"):
                raw = (screen / ("after." + ext)).read_text(encoding="utf-8")
                self.assertEqual(raw.count("Комиссия за вход 1, за выход — ?"), 1)
                self.assertIn(f"По журналу свободно {unknown}", raw)
                self.assertNotIn(f"Свободно {unknown} · комиссии 1", raw)
                self.assertIn(f"Свободно {certain} · комиссии 1", raw)
                self.assertEqual(raw.count("Выход запрещён"), 1)
                before = "before." + ext
                self.assertEqual((screen / before).read_bytes(),
                                 (folder / "plan" / "screen" / before).read_bytes())

    def test_two_missing_accounts_keep_conditional_comparison_and_reject_changed_fee(self):
        c = desktop.case
        prepare = c.prepare
        with patch.object(c, "prepare", lambda root: prepare(root, "late-entry")):
            name = self.store.new()
        with patch.object(c, "_world", return_value=c._world("gap-b")):
            self.store.reveal(name)
        folder = self.store.paths(name)[0] / "outcome"
        screen = folder / "screen"
        pin, result = self.store.read(name)[:2]
        for ext in ("html", "svg"):
            path = screen / ("after." + ext)
            raw = path.read_text(encoding="utf-8")
            self.assertEqual(raw.count("Комиссия за вход 1, за выход — ?"), 2)
            self.assertIn("при общей цене исполнения", raw)
            path.write_text(raw.replace("за выход — ?", "за выход 0", 1), encoding="utf-8")
            try:
                with self.assertRaises(ValueError):
                    desktop._desktop_export(folder / "journal", pin, result, check=screen)
            finally:
                path.write_bytes(raw.encode("utf-8"))
        self.assertEqual(self.store.read(name)[:2], (pin, result))

    def test_complete_static_pairs_match_window_once_even_with_reserve(self):
        from xml.etree import ElementTree as ET
        c = desktop.case
        prepare = c.prepare
        for mode, world in (("normal", "demo"), ("normal", "reverse"), ("late-entry", "even")):
            with patch.object(c, "prepare", lambda root: prepare(root, mode)):
                name = self.store.new()
            with patch.object(c, "_world", return_value=c._world(world)):
                self.store.reveal(name)
            rendered = self.rendered(name)
            lines = [s for s in rendered if " − " in s]
            self.assertEqual(len(lines), 3)
            folder = self.store.paths(name)[0] / "outcome" / "screen"
            for ext in ("html", "svg"):
                before = (folder / ("before." + ext)).read_text(encoding="utf-8")
                after = (folder / ("after." + ext)).read_text(encoding="utf-8")
                for line in lines:
                    self.assertNotIn(line, before)
                    self.assertEqual(after.count(line), 1)
                self.assertEqual(after.count("Без общего рейтинга"), 1)
                self.assertEqual("Енот с резервом" in after, mode == "late-entry")
                if mode == "late-entry":
                    for line in ("Енот задним числом и Лидер оборота · TEST-B#1 · вход 70 · выход 72",
                                 "Одно наблюдение в пересчёте. В варианте с резервом Енот не входил.",
                                 "Разница 0 из-за совпадения сделок. Комиссии учтены на каждом счёте."):
                        self.assertIn(line, rendered)
                        self.assertEqual(after.count(line), 1)
                        self.assertNotIn(line, before)
                    self.assertNotIn(desktop._SHARED_TRADE, after)
            svg = ET.fromstring(after)
            height = 1763 + 3*22 if mode == "late-entry" else 1645
            self.assertEqual(svg.get("viewBox"), f"0 0 1080 {height}")
            self.assertEqual(svg[0].get("height"), str(height))
            self.assertEqual(svg.get("height"), str(height))

    def test_trade_zero_and_pass_zero_remain_distinct_after_reopening(self):
        c = desktop.case
        for world in ("even", "gap-b"):
            name = self.store.new()
            with patch.object(c, "_world", return_value=c._world(world)):
                self.store.reveal(name)
            stage = self.store.paths(name)[0] / "outcome"
            pin, result, _, report = self.store.read(name)
            expected = "0 · сделка" if world == "even" else "Итог неизвестен"
            context = ("Ноль после комиссий — Лидер оборота" if world == "even"
                       else "Лидер оборота · без цены выхода нет сравнения")
            cost = "До затрат +2 · комиссии 2 · чистыми 0"
            for view in [str(self.rendered(name))] + [
                    (stage / "screen" / ("after." + ext)).read_text(encoding="utf8")
                    for ext in ("html", "svg")]:
                self.assertIn(expected, view)
                self.assertIn(context, view)
                self.assertIn("0 · без входа", view)
                self.assertNotIn("0 чистыми", view)
                self.assertEqual(cost in view, world == "even")
            for ext in ("html", "svg"):
                screen = stage / "screen"
                before = (screen / ("before." + ext)).read_text(encoding="utf8")
                self.assertNotIn(context, before)
                self.assertNotIn(cost, before)
                path = screen / ("after." + ext)
                raw = path.read_bytes()
                try:
                    path.write_bytes(raw.replace(expected.encode(), b"0"))
                    with self.assertRaises(ValueError):
                        desktop._desktop_export(stage / "journal", pin, result, check=screen)
                finally:
                    path.write_bytes(raw)
            if world == "even":
                account = report["single_case"]["values"]["A"]
                with self.assertRaises(ValueError):
                    desktop._net_line(dict(account, fees=0))

    def test_m1_quantity_is_visible_even_for_excluded_instrument(self):
        c = desktop.case
        trade = c.trade
        def larger(*args, **kwargs):
            row = trade(*args, **kwargs)
            if row["symbol"] == c.C and row["seq"] == 2:
                row["qty"] = 2
            return row
        with patch.object(c, "trade", larger), patch.object(c, "_world", side_effect=AssertionError):
            name = self.store.new()
            before = self.store.read(name)[2]
        formula = "24 × 1 + 25 × 2 + 25 × 1 + 24 × 1 = 123"
        self.assertIn(c.C, before["row"]["rejected"])
        self.assertIn(formula, desktop.content(before, None)[0][2][3])
        self.store.reveal(name)
        self.assertEqual(self.rendered(name).count(formula), 1)
        root = self.store.paths(name)[0]
        for stage, view in (("plan","before"), ("outcome","before"), ("outcome","after")):
            html = (root / stage / "screen" / (view + ".html")).read_text(encoding="utf8")
            self.assertEqual(html.count(formula), 1)
            self.assertIn("TEST-C#1 · оборот 123", html)
            self.assertEqual(html.count("Сделок M1 · 4 из 4"), 3)

    def test_m1_breakdown_requires_matching_count_and_sum(self):
        c = desktop.case
        for key in ("count", "value"):
            before = self.store.read(self.name)[2]
            before["row"]["selection"]["selected"][c.A][key] += 1
            with self.assertRaisesRegex(ValueError, "Inconsistent M1 breakdown"):
                desktop.content(before, None)
        screen = self.folder / "plan" / "screen"
        page = screen / "before.html"
        pin = self.store.read(self.name)[0]
        raw = page.read_bytes()
        self.assertIn("55 × 1 +".encode(), raw)
        page.write_bytes(raw.replace("55 × 1 +".encode(), "55 × 2 +".encode()))
        with self.assertRaises(ValueError):
            desktop._desktop_export(self.folder / "plan" / "journal", pin, None, check=screen)

    def test_unknown_account_entry_starts_its_own_line(self):
        c = desktop.case
        prepare = c.prepare
        with patch.object(c, "prepare", lambda path: prepare(path, "late-entry")):
            name = self.store.new()
        with patch.object(c, "_world", return_value=c._world("gap-b")):
            self.store.reveal(name)
        screen = self.store.paths(name)[0] / "outcome" / "screen"
        after = (screen / "after.html").read_text(encoding="utf-8")
        self.assertEqual(after.count("<br><small>Вход 70, осталось 30</small>"), 2)
        self.assertIn("при общей цене исполнения", after)
        self.assertNotIn("<br><br><small>Вход ", after)

    def test_desktop_layout_only_changes_html_and_is_verified(self):
        self.store.reveal(self.name)
        pin, result = self.store.read(self.name)[:2]
        stage = self.folder / "outcome"
        for view in ("before", "after"):
            html = stage / "screen" / (view + ".html")
            data = html.read_text(encoding="utf-8")
            self.assertEqual(data.count(desktop._M1_STYLE), 1)
            self.assertEqual(data.count('<svg viewBox="0 0 304 '), 3)
            self.assertNotIn("</div><br><small>Вход ", data)
            self.assertNotIn("@container", html.with_suffix(".svg").read_text(encoding="utf-8"))
            raw = html.read_bytes()
            try:
                html.write_bytes(raw.replace(b"1062px", b"700px"))
                with self.assertRaises(ValueError):
                    desktop._desktop_export(stage / "journal", pin, result, check=stage / "screen")
            finally:
                html.write_bytes(raw)

    def test_protection_is_not_inferred_from_permission_or_outcome(self):
        c = desktop.case
        prepare = c.prepare
        for mode, world, expected, symbol in (
                ("normal", "demo", "Позиция закрыта", c.A),
                ("held", "demo", "Позиция открыта, выход запрещён", c.A),
                ("normal", "gap", "Состояние позиции неизвестно", c.A),
                ("unconfirmed", "demo", "Исход зависит от допуска выхода", c.A),
                ("late-entry", "demo", "Позиция закрыта", c.B)):
            with patch.object(c, "prepare", lambda path: prepare(path, mode)):
                name = self.store.new()
            with patch.object(c, "_world", return_value=c._world(world)):
                self.store.reveal(name)
            screen = self.store.paths(name)[0]/"outcome"/"screen"
            wanted = f"{symbol} · {expected}. Защита не подтверждена."
            lines = self.rendered(name)
            self.assertIn(wanted, str(lines))
            self.assertIn("Входа не было. Защита не требуется.", str(lines))
            for ext in ("html", "svg"):
                before = (screen/("before."+ext)).read_text(encoding="utf8")
                after = (screen/("after."+ext)).read_text(encoding="utf8")
                self.assertIn(desktop._PROTECTION_NOTE, before)
                self.assertNotIn("Защита не подтверждена", before)
                self.assertNotIn("Защита не требуется", before)
                self.assertIn(wanted, after)
                self.assertEqual(after.count("Защита не подтверждена"), 2)
                self.assertEqual(after.count("Защита не требуется"), 1)

    def test_single_attempt_warning_survives_reopen_only_for_the_affected_account(self):
        c = desktop.case
        prepare = c.prepare
        for mode, role, symbol, cash in (("held", "local", c.A, 40), ("held-b", "A", c.B, 30)):
            with patch.object(c, "prepare", lambda path: prepare(path, mode)):
                name = self.store.new()
            folder = self.store.paths(name)[0]
            self.store.reveal(name)
            stamp = desktop.inventory(self.home)
            stage = folder / "outcome"
            pin, result, before, report = desktop.Episodes(self.home).read(name)
            wanted = (f"Открыта 1 ед. {symbol}. Свободно {cash}. "
                      "Комиссия за вход 1. Итог неизвестен.")
            label = f"{c.NAMES[role]} · {wanted}"
            lines = self.rendered(name)
            self.assertIn(label, lines[1])
            self.assertIn(desktop._NO_RETRY, lines[1])
            cards = desktop.content(before, report)[2]
            for actor, card in zip(c.ROLES, cards, strict=True):
                self.assertEqual(desktop._NO_RETRY in card[2], actor == role)
                self.assertEqual(wanted in card[2], actor == role)
            self.assertEqual(stamp, desktop.inventory(self.home))
            for ext in ("html", "svg"):
                pre = "before." + ext
                blind = (folder / "plan" / "screen" / pre).read_bytes()
                self.assertEqual(blind, (stage / "screen" / pre).read_bytes())
                self.assertIn(desktop._EXIT_LIMIT.encode(), blind)
                self.assertNotIn(wanted.encode(), blind)
                self.assertNotIn(desktop._NO_RETRY.encode(), blind)
                path = stage / "screen" / ("after." + ext)
                raw = path.read_bytes()
                self.assertIn(label.encode(), raw)
                self.assertEqual(raw.count(desktop._NO_RETRY.encode()), 1)
                try:
                    path.write_bytes(raw.replace(desktop._NO_RETRY.encode(), b"OK"))
                    with self.assertRaises(ValueError):
                        desktop._desktop_export(stage / "journal", pin, result, check=stage / "screen")
                finally:
                    path.write_bytes(raw)
            report["single_case"]["values"][role]["ledger"].append({"action": "exit"})
            with self.assertRaises(ValueError):
                desktop._open_balances(report)

    def test_unknown_or_settled_exit_does_not_trigger_a_confirmed_balance(self):
        c = desktop.case
        prepare = c.prepare
        for mode, world in (("normal", "gap"), ("unconfirmed", "demo"), ("normal", "demo")):
            with patch.object(c, "prepare", lambda path: prepare(path, mode)):
                name = self.store.new()
            with patch.object(c, "_world", return_value=c._world(world)):
                self.store.reveal(name)
            self.assertNotIn(desktop._NO_RETRY, str(self.rendered(name)))
            for ext in ("html", "svg"):
                screen = self.store.paths(name)[0] / "outcome" / "screen"
                self.assertNotIn(desktop._NO_RETRY.encode(), (screen / ("after." + ext)).read_bytes())

    def test_modified_protection_claim_invalidates_saved_copy(self):
        self.store.reveal(self.name)
        pin, result = self.store.read(self.name)[:2]
        stage = self.folder / "outcome"
        for ext in ("html", "svg"):
            path = stage / "screen" / ("after." + ext)
            raw = path.read_bytes()
            try:
                path.write_bytes(raw.replace("Защита не подтверждена".encode(),
                                             "Защита подтверждена".encode()))
                with self.assertRaises(ValueError):
                    desktop._desktop_export(stage / "journal", pin, result, check=stage / "screen")
            finally:
                path.write_bytes(raw)

    def test_static_comparison_change_invalidates_saved_render(self):
        self.store.reveal(self.name)
        pin, result = self.store.read(self.name)[:2]
        folder = self.folder / "outcome"
        for ext in ("html", "svg"):
            path = folder / "screen" / ("after." + ext)
            raw = path.read_bytes()
            self.assertIn(b"= +13", raw)
            path.write_bytes(raw.replace(b"= +13", b"= -13", 1))
            try:
                with self.assertRaises(ValueError):
                    desktop._desktop_export(folder / "journal", pin, result, check=folder / "screen")
            finally:
                path.write_bytes(raw)

    def test_known_pairs_and_no_comparable_outcomes(self):
        c = desktop.case
        self.store.reveal(self.name)
        lines = self.rendered(self.name)
        self.assertEqual([s for s in lines if " − " in s], [
            "Енот · выше OI − Лидер оборота = +13", "Енот · выше OI − Полный отказ = +6",
            "Лидер оборота − Полный отказ = -7"])
        self.assertNotIn("Енот с резервом", str(lines))
        name = self.store.new()
        with patch.object(c, "_world", return_value=c._world("gap-both")):
            self.store.reveal(name)
        lines = self.rendered(name)
        self.assertIn(desktop._NO_NET_PAIRS, lines)
        self.assertFalse(any(" − " in s for s in lines))

    def test_threshold_uses_snapshot_and_both_fees_only_on_eligible_symbols(self):
        from copy import deepcopy
        c = desktop.case
        with patch.object(c, "_world", side_effect=AssertionError) as future:
            before = self.store.read(self.name)[2]
            cards, notes, results = desktop.content(before, None)
            future.assert_not_called()
        self.assertFalse(results)
        self.assertIn(desktop._THRESHOLD_NOTE, notes)
        costs = desktop._plan_costs(before)
        self.assertEqual(costs, {
            c.A: "На вход с комиссией 61 · Выход в ноль 62 (+2)",
            c.B: "На вход с комиссией 71 · Выход в ноль 72 (+2)"})
        for symbol, _, _, details in cards:
            if symbol == c.C:
                self.assertNotIn("Выход в ноль", str(details))
            else:
                self.assertIn(costs[symbol], details)
        copy = deepcopy(before)
        a, = [r for r in copy["snapshot"]["candidates"] if r["symbol"] == c.A]
        a["inputs"]["price"]["value"] = 87
        with patch.object(c.linked, "FEE", 3):
            self.assertEqual(desktop._plan_costs(copy)[c.A],
                             "На вход с комиссией 90 · Выход в ноль 93 (+6)")
        copy["row"]["rejected"][c.A] = "test"
        self.assertNotIn(c.A, desktop._plan_costs(copy))

    def test_threshold_blind_across_permissions_and_checked_on_disk(self):
        c = desktop.case
        prepare = c.prepare
        saved = {}
        for mode in ("normal", "held", "held-b", "unconfirmed", "late-entry"):
            with patch.object(c, "prepare", lambda path: prepare(path, mode)):
                name = self.store.new()
            stage = self.store.paths(name)[0] / "plan"
            pin = self.store.read(name)[0]
            for ext in ("html", "svg"):
                path = stage / "screen" / ("before." + ext)
                raw = path.read_bytes()
                self.assertEqual(saved.setdefault(ext, raw), raw)
                for label in ("TEST-A#1 · На вход с комиссией 61 · Выход в ноль 62 (+2)",
                              "TEST-B#1 · На вход с комиссией 71 · Выход в ноль 72 (+2)"):
                    self.assertEqual(raw.count(label.encode()), 1)
                if mode == "normal":
                    try:
                        path.write_bytes(raw.replace("ноль 62".encode(), "ноль 61".encode()))
                        with self.assertRaises(ValueError):
                            desktop._desktop_export(stage / "journal", pin, None, check=stage / "screen")
                    finally:
                        path.write_bytes(raw)
        self.store.reveal(name)
        stage = self.store.paths(name)[0] / "outcome"
        for ext, raw in saved.items():
            self.assertEqual(raw, (stage / "screen" / ("before." + ext)).read_bytes())

    def test_last_m1_receipt_bound_to_each_symbol_before_reveal(self):
        c = desktop.case
        trade = c.trade
        for symbol in (c.A, c.B):
            for lag in (219, 220, 221, 1000):
                def deliver(*args, **kw):
                    tick = trade(*args, **kw)
                    if tick["symbol"] == symbol and tick["seq"] == 4:
                        tick["got_ms"] = c.T + lag
                    return tick

                w = self.controller()
                with patch.object(c, "_world", side_effect=AssertionError) as future:
                    with patch.object(c, "trade", deliver):
                        w.new()
                    name = w.picker.get()
                    folder, anchors = self.store.paths(name)
                    stamp = desktop.inventory(self.home)
                    if lag <= 220:
                        before = self.store.read(name)[2]
                        self.assertIsNone(before["origin_problem"])
                        line = next(t for t in before["origin_lines"] if t.startswith(symbol))
                        self.assertIn(f"получена {1500-lag} мс", line)
                        for ext in ("svg", "html"):
                            self.assertIn(line, (folder/"plan"/"screen"/("before."+ext)).read_text("utf8"))
                    else:
                        self.assertIsNone(w.active)
                        w.label.reset_mock()
                        w.store = desktop.Episodes(self.home)
                        w.open()
                        labels = str(w.label.call_args_list)
                        self.assertIn(f"{symbol} · сделка M1 №4", labels)
                        self.assertIn(f"опережает получение сделки на {lag-220} мс", labels)
                        with self.assertRaises(desktop.PriceOriginRefused):
                            w.store.reveal(name)
                        self.assertEqual(desktop.inventory(self.home), stamp)
                        receipt = anchors / desktop.ORIGIN
                        raw = receipt.read_bytes()
                        receipt.write_bytes(raw.replace(b'"price-origin"', b'"other"'))
                        with self.assertRaisesRegex(ValueError, "Wrong refusal"):
                            w.store.read(name)
                        receipt.write_bytes(raw)
                    future.assert_not_called()
                    self.assertEqual(stamp, desktop.inventory(self.home))

    def input_change(self, changes):
        c = desktop.case
        observe = c.fx.obs

        def change(value, event, *args, **kw):
            item = observe(value, event, *args, **kw)
            if event == c.T+100 and value in changes:
                age = changes[value]
                if age is None:
                    item.update(value=None, event_ms=None, available_ms=None, verified_ms=None)
                elif age == "unverified":
                    item["verified_ms"] = None
                else:
                    item["event_ms"] = c.D-age
            return item
        return patch.object(c.fx, "obs", change)

    def fail_calls(self, modes, calls):
        trial = desktop.case.trial
        run = trial.run

        def simulate(folder, pin, role, callback):
            mode = modes.get(role)

            def reply(payload):
                calls.append(role)
                if mode == "timeout":
                    raise TimeoutError
                if mode == "error":
                    raise RuntimeError("private detail")
                return callback(payload)

            if mode == "interrupted":
                # The process stopped after writing its intent, before callback.
                trial.persist(folder/(role+".started"), desktop.as_bytes(
                    dict(pin=pin, role=role, began_ns=1)))
            missing = mode in ("unavailable", "interrupted")
            return run(folder, pin, role, None if missing else reply)
        return patch.object(trial, "run", simulate)

    def test_role_failure_reopens_once_per_role_without_repeating_call(self):
        c = desktop.case
        cases = [
            ({"A": "unavailable"}, ["вызова не было"]),
            ({"A": "timeout"}, ["время ответа истекло"]),
            ({"A": "interrupted"}, ["неизвестно, состоялся ли вызов"]),
            ({"local": "error", "B": "timeout"}, ["завершился ошибкой", "время ответа истекло"]),
        ]
        with patch.object(c, "_world", side_effect=AssertionError) as future:
            for modes, reasons in cases:
                calls = []
                w = self.controller()
                with self.fail_calls(modes, calls):
                    w.new()
                name = w.picker.get()
                self.assertEqual(calls, [r for r in c.ROLES if modes.get(r) not in
                                         ("unavailable", "interrupted")])
                stamp = desktop.inventory(self.home)
                with patch.object(c.trial, "run", side_effect=AssertionError) as repeat:
                    for restart in (False, True):
                        if restart:
                            w = self.controller()
                            w.store = desktop.Episodes(self.home)
                            w.picker.set(name)
                            w.open()
                        status, label = desktop._episode_status(w.store, name)
                        self.assertEqual(status, "none")
                        labels = str([x.args[1] for x in w.label.call_args_list])
                        for text in (label, labels):
                            for role in modes:
                                self.assertEqual(text.count(c.NAMES[role]), 1)
                            for reason in reasons:
                                self.assertIn(reason, text)
                            self.assertNotIn("отказ до движения", text)
                            self.assertNotIn("private detail", text)
                        self.assertIsNone(w.active)
                        w.draw.assert_not_called()
                        w.show_button.configure.assert_called_with(state="disabled")
                    with self.assertRaises(desktop.RoleFailure) as error:
                        w.store.reveal(name)
                    self.assertEqual(len(error.exception.differences["roles"]), len(modes))
                    repeat.assert_not_called()
                self.assertEqual(stamp, desktop.inventory(self.home))
            future.assert_not_called()

    def test_role_failure_and_quote_mismatch_verify_both_receipt_versions(self):
        import json
        with self.fail_calls({"A": "timeout"}, []), self.mismatched_quotes():
            with self.assertRaises(desktop.RoleFailure) as error:
                self.store.new()
        name = error.exception.name
        folder, anchors = self.store.paths(name)
        record = anchors/desktop.ROLE_FAILURE
        kind, key, stamp, detail = json.loads(record.read_bytes())
        self.assertEqual(detail["roles"], [["A", "timeout", False]])
        self.assertEqual(detail["prices"], [[desktop.case.A, 60, 61], [desktop.case.B, 70, 69]])
        detail["roles"][0][1] = "error"
        record.write_bytes(desktop.as_bytes([kind, key, stamp, detail]))
        self.assertEqual(desktop._episode_status(self.store, name)[0], "failed")
        record.unlink()
        old = anchors/desktop.REFUSAL
        old.write_bytes(desktop.as_bytes([desktop.REFUSAL, key, stamp, detail["prices"]]))
        before = desktop.inventory(self.home)
        status, label = desktop._episode_status(self.store, name)
        self.assertEqual(status, "none")
        for part in ("время ответа истекло", "котировка 61", "котировка 69"):
            self.assertIn(part, label)
        self.assertEqual(before, desktop.inventory(self.home))
        old.write_bytes(desktop.as_bytes([desktop.REFUSAL, key, stamp, detail["prices"][:1]]))
        self.assertEqual(desktop._episode_status(self.store, name)[0], "failed")

    def test_role_failure_requires_matching_start_and_published_receipt(self):
        import json
        with self.fail_calls({"A": "error"}, []), self.assertRaises(desktop.RoleFailure) as error:
            self.store.new()
        name = error.exception.name
        folder, anchors = self.store.paths(name)
        record = anchors/desktop.ROLE_FAILURE
        fields = json.loads(record.read_bytes())
        stage = folder/"plan"
        marker = stage/"journal"/"trial"/"A.started"
        data = json.loads(marker.read_bytes())
        data["began_ns"] += 1
        marker.write_bytes(desktop.as_bytes(data))
        fields[2] = desktop.inventory(stage)
        record.write_bytes(desktop.as_bytes(fields))
        with self.assertRaisesRegex(ValueError, "Changed call marker"):
            self.store.read(name)
        old = set(self.store.names())
        with self.fail_calls({"A": "timeout"}, []), patch.object(desktop, "_publish_receipt", side_effect=OSError):
            with self.assertRaises(OSError):
                self.store.new()
        name, = set(self.store.names()) - old
        with self.assertRaises(desktop.IncompleteSave):
            self.store.read(name)

    def test_unserializable_reply_is_one_role_failure_not_missing_decisions(self):
        with self.omit_decisions({("B", desktop.case.B): "invalid"}):
            with self.assertRaises(desktop.RoleFailure) as error:
                self.store.new()
        status, label = desktop._episode_status(self.store, error.exception.name)
        self.assertEqual(status, "none")
        self.assertEqual(label.count("ответ не удалось записать"), 1)
        self.assertNotIn("нет ключа", label)

    def omit_decisions(self, changes):
        c = desktop.case
        policy = c._policy

        def change(role, *args):
            answers = policy(role, *args)
            for (actor, symbol), mode in changes.items():
                if role == actor:
                    if mode == "absent":
                        del answers[symbol]
                    elif mode == "null":
                        answers[symbol] = None
                    elif mode == "malformed":
                        del answers[symbol]["reason"]
                    elif mode == "expired":
                        answers[symbol]["expires_ms"] = c.D
                    elif mode == "invalid":
                        answers[symbol] = object()
                    else:
                        raise AssertionError(mode)
            return answers
        return patch.object(c, "_policy", change)

    def test_decision_gap_names_role_and_symbol_without_implying_pass(self):
        c = desktop.case
        with patch.object(c, "_world", side_effect=AssertionError) as future:
            for changes in ({("B", c.B): "absent"}, {("B", c.B): "null"},
                            {("local", c.A): "null", ("A", c.B): "absent"},
                            {("B", c.A): "null", ("B", c.B): "absent"}):
                w = self.controller()
                with self.omit_decisions(changes):
                    w.new()
                name = w.picker.get()
                stamp = desktop.inventory(self.home)
                for restart in (False, True):
                    if restart:
                        w = self.controller()
                        w.store = desktop.Episodes(self.home)
                        w.picker.set(name)
                        w.open()
                    status, label = desktop._episode_status(w.store, name)
                    self.assertEqual(status, "none")
                    labels = [call.args[1] for call in w.label.call_args_list]
                    for (role, symbol), kind in changes.items():
                        detail = "нет ключа" if kind == "absent" else "значение пустое"
                        line = f"Роль «{c.NAMES[role]}» · нет решения по {symbol} · {detail}"
                        self.assertIn(line, labels)
                        self.assertIn(line, label)
                    self.assertNotIn("отказ до движения", str(labels))
                    self.assertIn("План не создан. Входа и списания нет.", labels)
                    self.assertIsNone(w.active)
                    w.draw.assert_not_called()
                    w.show_button.configure.assert_called_with(state="disabled")
                with self.assertRaises(desktop.DecisionMissing) as error:
                    w.store.reveal(name)
                self.assertCountEqual(error.exception.differences,
                                      [(s, r, k) for (r, s), k in changes.items()])
                self.assertEqual(stamp, desktop.inventory(self.home))
            future.assert_not_called()

    def test_decision_gap_excludes_malformed_failure_mixed_and_interrupted(self):
        c = desktop.case
        for changes in ({("B", c.B): "malformed"},
                        {("B", c.B): "absent", ("local", c.A): "expired"},
                        {("B", c.B): "null", ("A", c.A): "malformed"}):
            old = set(self.store.names())
            with self.omit_decisions(changes), self.assertRaisesRegex(ValueError, "incomplete_decisions"):
                self.store.new()
            name, = set(self.store.names()) - old
            with self.assertRaises(desktop.IncompleteSave):
                self.store.read(name)
        old = set(self.store.names())
        with self.omit_decisions({("B", c.B): "null"}):
            with patch.object(desktop, "_publish_receipt", side_effect=OSError), self.assertRaises(OSError):
                self.store.new()
        name, = set(self.store.names()) - old
        with self.assertRaises(desktop.IncompleteSave):
            self.store.read(name)

    def test_decision_gap_rechecks_raw_response_and_external_reason(self):
        import json
        c = desktop.case
        with self.omit_decisions({("B", c.B): "absent"}), self.assertRaises(desktop.DecisionMissing) as err:
            self.store.new()
        name = err.exception.name
        folder, anchors = self.store.paths(name)
        receipt = anchors/desktop.DECISION_GAP
        raw = receipt.read_bytes()
        forged = json.loads(raw)
        forged[3][0][2] = "null"
        receipt.write_bytes(desktop.as_bytes(forged))
        self.assertEqual(desktop._episode_status(self.store, name)[0], "failed")
        stage = folder/"plan"
        trial = stage/"journal"/"trial"
        record = trial/"B.json"
        bundle = json.loads(record.read_bytes())
        body = bundle["body"]
        answer = json.loads(body["response_json"])
        answer[c.B] = None
        body["response_json"] = desktop.as_bytes(answer).decode()
        bundle["sha256"] = desktop.digest(desktop.as_bytes(body))
        record.write_bytes(desktop.as_bytes(bundle))
        (trial/"B.receipt").write_bytes(desktop.digest(record.read_bytes()).encode())
        fields = json.loads(raw)
        fields[2] = desktop.inventory(stage)
        receipt.write_bytes(desktop.as_bytes(fields))
        with self.assertRaisesRegex(ValueError, "Changed refusal"):
            self.store.read(name)

    def test_intent_lines_reject_unknown_and_deferred_choices(self):
        inputs = {"price": {"value": 60}, "oi": {"value": 900}}
        answers = {role: dict(status="pass", reason="test") for role in desktop.case.ROLES}
        self.assertEqual(str(desktop._intent_lines(answers, inputs)).count("отказ до движения"), 3)
        for status in ("invalid", "unknown", "wait", "unspecified", "error", "insufficient"):
            answers["B"]["status"] = status
            with self.assertRaisesRegex(ValueError, "Unconfirmed intent"):
                desktop._intent_lines(answers, inputs)

    def quote_clock(self, offsets):
        c = desktop.case
        original = c.fx.obs

        def observe(value, event, *args, **kwargs):
            tick = original(value, event, *args, **kwargs)
            if event == c.T+1100 and value in offsets:
                delta = offsets[value]
                if delta == "missing":
                    tick["available_ms"] = c.D+1
                else:
                    tick["verified_ms"] = c.D+delta if delta is not None else None
            return tick
        return patch.object(c.fx, "obs", observe)

    def test_quote_clock_at_decision_and_reopened_gaps(self):
        c = desktop.case
        with patch.object(c, "_world", side_effect=AssertionError) as future:
            with self.quote_clock({70: 0}):
                accepted = self.store.new()
            self.assertEqual(desktop._episode_status(self.store, accepted)[0], "plan")
            received = "котировка получена за 280 мс до решения, но к решению не подтверждена"
            missing = "к решению нет пригодной котировки"
            for offsets, expected in (({70: 1}, [(c.B, received)]),
                                      ({70: None}, [(c.B, received)]),
                                      ({70: -281}, [(c.B, received)]),
                                      ({70: "missing"}, [(c.B, missing)]),
                                      ({60: None, 70: "missing"}, [(c.A, received), (c.B, missing)])):
                w = self.controller()
                with self.quote_clock(offsets):
                    w.new()
                name = w.picker.get()
                stamp = desktop.inventory(self.home)
                for restart in (False, True):
                    if restart:
                        w = self.controller()
                        w.store = desktop.Episodes(self.home)
                        w.picker.set(name)
                        w.open()
                    status, label = desktop._episode_status(w.store, name)
                    self.assertEqual(status, "none")
                    lines = [f"{symbol} · {message}" for symbol, message in expected]
                    self.assertEqual(label, " | ".join(lines) + " · план не создан · без входа")
                    labels = [call.args[1] for call in w.label.call_args_list]
                    for line in lines:
                        self.assertIn(line, labels)
                    self.assertIn("План не создан. Входа и списания нет.", labels)
                    self.assertIsNone(w.active)
                    w.draw.assert_not_called()
                    w.show_button.configure.assert_called_with(state="disabled")
                with self.assertRaises(desktop.QuoteUnconfirmed):
                    w.store.reveal(name)
                self.assertEqual(stamp, desktop.inventory(self.home))
            future.assert_not_called()

    def test_quote_gap_needs_receipt_and_replayed_evidence(self):
        import json
        c = desktop.case
        with self.quote_clock({70: 1}), patch.object(desktop, "_publish_receipt", side_effect=OSError):
            with self.assertRaises(OSError):
                self.store.new()
        name, = set(self.store.names()) - {self.name}
        with self.assertRaises(desktop.IncompleteSave):
            self.store.read(name)
        with self.quote_clock({70: None}), self.assertRaises(desktop.QuoteUnconfirmed) as error:
            self.store.new()
        name = error.exception.name
        folder, anchors = self.store.paths(name)
        receipt = anchors/desktop.QUOTE_GAP
        raw = receipt.read_bytes()
        forged = json.loads(raw)
        forged[3][0][4] += 1
        receipt.write_bytes(desktop.as_bytes(forged))
        self.assertEqual(desktop._episode_status(self.store, name)[0], "failed")
        receipt.write_bytes(raw)
        journal = folder/"plan"/"journal"
        trial = journal/"trial"
        pin = desktop.digest((trial/"plan.json").read_bytes())
        plan = c.trial._plan(trial, pin)
        cards = c.trial._read(trial, pin, plan)
        proof = plan["quote_evidence"][c.B]
        proof["alternatives"][0]["quote"]["verified_ms"] = c.D
        with self.assertRaisesRegex(ValueError, "Changed quote projection"):
            desktop._quote_gaps(journal, plan, cards)
        (trial/"plan.json").write_bytes(desktop.as_bytes(plan))
        fields = json.loads(raw)
        fields[2] = desktop.inventory(folder/"plan")
        receipt.write_bytes(desktop.as_bytes(fields))
        self.assertEqual(desktop._episode_status(self.store, name)[0], "failed")

    def test_input_refusal_reopens_without_ranking_or_reveal(self):
        c = desktop.case
        for changes, lines in (
                ({900: 15001}, [f"{c.A} · OI · возраст к решению 15001 мс превышает предел 15000 мс"]),
                ({700: None}, [f"{c.B} · OI · нет наблюдения"]),
                ({900: "unverified"}, [f"{c.A} · OI · нет пригодных данных на срезе"]),
                ({900: 15001, 700: 15002, 60: 2001}, [f"{c.A} · Цена среза · возраст к решению 2001",
                                                      f"{c.A} · OI · возраст к решению 15001",
                                                      f"{c.B} · OI · возраст к решению 15002"])):
            with patch.object(c, "_world", side_effect=AssertionError) as future:
                w = self.controller()
                with self.input_change(changes):
                    w.new()
                name = w.picker.get()
                stamp = desktop.inventory(self.home)
                for restart in (False, True):
                    if restart:
                        w = self.controller()
                        w.store = desktop.Episodes(self.home)
                        w.picker.set(name)
                        w.open()
                    labels = str([call.args[1] for call in w.label.call_args_list])
                    status, message = desktop._episode_status(w.store, name)
                    self.assertEqual(status, "none")
                    for line in lines:
                        self.assertIn(line, labels)
                        self.assertIn(line, message)
                    self.assertNotIn("выше B", labels)
                    self.assertIn("Входа и списания нет", labels)
                    self.assertIsNone(w.active)
                    w.draw.assert_not_called()
                    w.show_button.configure.assert_called_with(state="disabled")
                with self.assertRaises(desktop.InputRefused):
                    w.store.reveal(name)
                self.assertEqual(desktop.inventory(self.home), stamp)
                future.assert_not_called()

    def test_input_receipt_not_inferred_from_interruption_or_replaced_source(self):
        import json
        with self.input_change({900: 15001}), patch.object(desktop, "_publish_receipt", side_effect=OSError):
            with self.assertRaises(OSError):
                self.store.new()
        name, = set(self.store.names()) - {self.name}
        with self.assertRaises(desktop.IncompleteSave):
            self.store.read(name)
        with self.input_change({900: 15001}), self.assertRaises(desktop.InputRefused) as error:
            self.store.new()
        name = error.exception.name
        folder, anchors = self.store.paths(name)
        stage = folder/"plan"
        receipt = anchors/desktop.INPUT_REFUSAL
        fields = json.loads(receipt.read_bytes())
        forged = json.loads(receipt.read_bytes())
        forged[3][0][3] = 15002
        receipt.write_bytes(desktop.as_bytes(forged))
        self.assertEqual(desktop._episode_status(self.store, name)[0], "failed")
        source = stage/"journal"/"source"
        shutil.copyfile(self.folder/"plan"/"journal"/"source", source)
        fields[2] = desktop.inventory(stage)
        receipt.write_bytes(desktop.as_bytes(fields))
        self.assertEqual(desktop._episode_status(self.store, name)[0], "failed")

    def test_revocation_is_not_stale_or_missing(self):
        c = desktop.case
        limits = c.trial.j.LIMITS["scalp"]
        self.assertEqual(desktop._field_reason("oi", c.fx.obs(900, c.D-20000), c.M.at_ms,
                                              c.D, limits, {"oi": ["withdrawn"]}), ("revoked", None))

    def test_plan_evidence_is_available_before_outcome_and_stable_afterwards(self):
        with patch.object(desktop.case, "_world") as future:
            pin, result, before, report = self.store.read(self.name)
            cards, _, results = desktop.content(before, report)
            self.assertIsNone(result)
            self.assertEqual(results, [])
            future.assert_not_called()
        for card, price in zip(cards[:2], (60, 70), strict=True):
            self.assertIn(f"Последняя точка {price} · событие 16500 · получено 16470 мс", card[3])
            self.assertIn("Цена среза · возраст 1400 из 2000 мс · получено 1280 · проверено 1100 мс", card[3])
            self.assertIn("OI · возраст 1400 из 15000 мс · получено 1280 · проверено 1100 мс", card[3])
            self.assertIn(f"Котировка входа {price} · возраст 400 мс · получено 280 · проверено 100 мс", card[3])
        self.assertNotIn("Котировка", str(cards[2]))
        self.assertNotIn("OI", str(cards[2]))
        self.store.reveal(self.name, expected_pin=pin)
        saved = desktop.Episodes(self.home).read(self.name)
        self.assertEqual(saved[2], before)
        self.assertEqual(desktop.content(*saved[2:])[0], cards)
        self.assertIn("Конец M1 за 1500 мс", str(self.rendered(self.name)))

    def test_same_values_different_events_do_not_share_age_or_swap_symbols(self):
        c = desktop.case
        observe = c.fx.obs
        def older(value, event, *args, **kw):
            item = observe(value, event, *args, **kw)
            if event == c.T+100 and value in (60, 900):
                item["event_ms"] = c.D-(2000 if value==60 else 15000)
            return item
        with patch.object(c.fx, "obs", older):
            name = self.store.new()
        a, b, skipped = desktop.content(*self.store.read(name)[2:])[0]
        self.assertIn("возраст 2000 из 2000", str(a))
        self.assertIn("возраст 15000 из 15000", str(a))
        self.assertIn("получено 1280 · проверено 1100", str(a))
        self.assertIn("Котировка входа 60 · возраст 400", str(a))
        original = desktop.content(*self.store.read(self.name)[2:])[0]
        self.assertEqual(original[0][:3], a[:3])
        self.assertEqual(original[1:], [b, skipped])

    def test_input_notes_require_registered_plan_minute_and_quote(self):
        before = self.store.read(self.name)[2]
        journal = self.folder/"plan"/"journal"
        c = desktop.case
        plan = c.trial._plan(journal/"trial", before["row"]["plan_pin"])
        quote = plan["input"]["candidates"][0]["confirmation"]
        with patch.object(c.trial, "_plan", return_value=plan):
            for key, value in (("symbol", c.B), ("verified_ms", c.D+1)):
                with patch.dict(quote, {key:value}), self.assertRaisesRegex(ValueError, "Invalid plan quote"):
                    desktop._input_notes(journal, before)
        for path, why in ((journal/"trial"/"plan.json", "Changed trial"), (journal/"minute", "Changed minute")):
            old = path.read_bytes()
            path.write_bytes(old+b" ")
            with self.assertRaisesRegex(ValueError, why):
                desktop._input_notes(journal, before)
            path.write_bytes(old)

    def test_opposite_observations_same_drawdown_and_ledger(self):
        c = desktop.case
        records = []
        for first, third, when, order in (
                (85, 55, 10000, "сначала выше цели, затем ниже отмены"),
                (55, 85, 30000, "сначала ниже отмены, затем выше цели")):
            world = c._world("demo")
            rows = [r for r in world["messages"][c.A] if r["kind"] == "trade"]
            for trade, price in zip(rows[1:5], (first, 35, third, 35), strict=True):
                trade["price"] = price
            name = self.store.new()
            with patch.object(c, "_world", return_value=world):
                self.store.reveal(name)
            with patch.object(c, "_world") as future:
                before, report = desktop.Episodes(self.home).read(name)[2:]
                cards = desktop.content(before, report)[2]
                future.assert_not_called()
            details = cards[0][2]
            i = details.index("Первая цена выше цели · 85")
            self.assertEqual(details[i+1], f"Событие +{when-1} мс · получено +{when} мс")
            self.assertIn("Порядок наблюдений · " + order, details)
            self.assertIn("Просадка 50 · шаг 10 с", details)
            self.assertIn("Событие +19999 мс · получено +20000 мс", details)
            self.assertNotIn("Порядок наблюдений", str(cards[1:]))
            self.assertEqual([x[-1] for x in cards], [6, -7, 0])
            records.append((report["single_case"]["values"]["local"]["ledger"], cards[1:]))
        self.assertEqual(records[0], records[1])

    def test_touches_do_not_mask_strict_events_and_entry_tick_is_excluded(self):
        c = desktop.case
        tape = c._world("demo")["messages"][c.B]
        prices = [r for r in tape if r["kind"] == "trade"]
        def notes():
            return desktop._observed_prices(c.B, tape, c.D, 50, 90)
        for t, p in zip(prices, [100, 50, 90, 91, 49, 99, 65], strict=True):
            t["price"] = p
        lines = notes()
        self.assertIn("Цена равна цели · правило равенства не задано", lines)
        self.assertIn("Первая цена строго ниже отмены · 49", lines)
        self.assertIn("Первая цена выше цели · 91", lines)
        self.assertIn("Порядок наблюдений · сначала выше цели, затем ниже отмены", lines)
        for t in prices[3:]:
            t["price"] = 60
        self.assertIn("Среди наблюдений нет цены выше цели", notes())
        self.assertIn("Среди наблюдений нет цены ниже уровня отмены", notes())
        self.assertNotIn("Порядок наблюдений", str(notes()))
        prices[3]["received_ms"] = prices[2]["received_ms"]
        self.assertIn("недостаточно", str(notes()))
        self.assertNotIn("нет цены выше", str(notes()))

    def test_target_needs_complete_tape_and_stays_on_entered_account(self):
        c = desktop.case
        for delay in (5000, 5001):
            world = c._world("demo")
            ticks = [r for r in world["messages"][c.B] if r["kind"] == "trade"]
            ticks[2]["price"] = 91
            world["messages"][c.B][-1]["received_ms"] = c.Q+delay
            name = self.store.new()
            with patch.object(c, "_world", return_value=world):
                self.store.reveal(name)
            before, report = self.store.read(name)[2:]
            cards = desktop.content(before, report)[2]
            self.assertNotIn("выше цели · 91", str(cards[0]))
            self.assertNotIn("цель", str(cards[2]).lower())
            if delay == 5000:
                self.assertIn("Первая цена выше цели · 91", cards[1][2])
                self.assertEqual(cards[1][-1], -7)
            else:
                self.assertIn("недостаточно", str(cards[1]))
                self.assertNotIn("выше цели", str(cards[1]))
                self.assertIsNone(cards[1][-1])

    def test_withheld_message_and_verdict_only_on_the_held_instrument(self):
        c = desktop.case
        prepare = c.prepare
        for mode, i, symbol, cash in (("held", 0, c.A, 40), ("held-b", 1, c.B, 30)):
            with patch.object(c, "prepare", lambda p: prepare(p, mode)):
                name = self.store.new()
            self.store.reveal(name)
            stamp = desktop.inventory(self.home)
            with patch.object(c, "_world") as future:
                _, result, before, report = desktop.Episodes(self.home).read(name)
                cards = desktop.content(before, report)[2]
                future.assert_not_called()
            self.assertEqual(desktop.inventory(self.home), stamp)
            lines = cards[i][2]
            self.assertIn(f"{symbol} · Запрет выхода с +30000 мс", lines)
            self.assertIn("Сообщение получено +30100 мс · за 29900 мс до планового выхода", lines)
            self.assertIn("Итог запрета подтверждён +60100 мс", lines)
            self.assertIn(f"Свободно {cash} · комиссии 1", lines)
            self.assertNotIn("Зачислено", str(lines))
            self.assertIsNone(cards[i][-1])
            self.assertIn("Зачислено", str(cards[1-i]))
            self.assertNotIn("Итог запрета", str([cards[1-i], cards[2]]))
            journal = self.store.paths(name)[0]/"outcome"/"journal"
            path = journal/"listings"
            path.write_bytes(path.read_bytes()+b" ")
            with self.assertRaisesRegex(ValueError, "Changed exit evidence"):
                desktop._position_notes(journal, result, before, report)

    def test_exit_stop_after_restart_uses_complete_prefix_and_first_delivery(self):
        c = desktop.case
        sale = dict(snapshot=c.SID, uid=c.A, roles=["local"], status="denied",
                    reason="stopped", at_ms=c.Q, deadline_ms=c.Q+c.PLAN.exit_wait_ms)
        entry = dict(key=(c.SID,c.A), at_ms=c.D)
        def event(seq, kind, at, got):
            return dict(kind=kind, seq=seq, uid=c.A, effective_ms=c.D+at,
                        got_ms=c.D+got, source=c.SOURCE)
        mark = dict(kind="mark", through_ms=c.Q, got_ms=c.Q+100, last=3, source=c.SOURCE)
        folder = self.home/"probe"
        folder.mkdir()
        def lines(rows):
            raw = c.as_bytes(rows)
            (folder/"listings").write_bytes(raw)
            return desktop._withheld_lines(folder, desktop.digest(raw), [sale], "local", entry)
        stop = event(1, "stop_exit", 10000, 10100)
        go = event(2, "go_exit", 20000, 20100)
        again = event(3, "stop_exit", 30000, 60050)
        actual = lines([stop, go, again, dict(again, got_ms=c.Q+80), mark])
        self.assertIn("TEST-A#1 · Запрет выхода с +30000 мс", actual)
        self.assertIn("Сообщение получено +60050 мс · через 50 мс после планового выхода", actual)
        self.assertIn("Итог запрета подтверждён +60100 мс", actual)
        delayed = lines([stop, go, mark, dict(again, got_ms=c.Q+900)])
        self.assertIn("Итог запрета подтверждён +60900 мс", delayed)
        tied = lines([stop, go, dict(again, got_ms=c.Q), mark])
        self.assertIn("порядок неизвестен", str(tied))
        with self.assertRaisesRegex(ValueError, "Disputed exit evidence"):
            lines([stop, go, mark, dict(again, got_ms=sale["deadline_ms"]+1)])
        with self.assertRaisesRegex(ValueError, "Disputed exit evidence"):
            lines([stop, go, dict(mark, last=2)])
        sale["reason"] = "delisted"
        terminal = lines([event(1, "delist", 30000, 30200)])
        self.assertIn("TEST-A#1 · Снятие с торгов с +30000 мс", terminal)
        self.assertIn("Итог запрета подтверждён +30200 мс", terminal)

    def test_six_decisions_and_three_attempts_not_double_counted(self):
        before = self.store.read(self.name)
        cards, notes, results = desktop.content(*before[2:])
        self.assertFalse(results)
        self.assertNotIn("не хватило средств", str(cards))
        self.assertNotIn("виртуальный вход", str(cards))
        self.assertNotIn("причина «", str(cards[2]))
        decisions = [s for card in cards for s in card[3] if "причина «" in s]
        self.assertEqual(len(decisions), 6)
        self.assertEqual(sum("план входа" in s for s in decisions), 3)
        self.assertEqual(sum("отказ до движения" in s for s in decisions), 3)
        self.assertIn("Лидер оборота · отказ до движения · причина «Вне первого места»", cards[0][3])
        self.store.reveal(self.name)
        after = desktop.content(*desktop.Episodes(self.home).read(self.name)[2:])
        self.assertEqual((cards, notes), after[:2])
        rows = after[2]
        self.assertIn("TEST-B#1 · не хватило средств · нужно 71 с комиссией, доступно 40", rows[0][2])
        self.assertIn("TEST-A#1 · виртуальный вход · свободно 101 → 40", rows[0][2])
        self.assertIn("TEST-B#1 · виртуальный вход · свободно 101 → 30", rows[1][2])
        self.assertNotIn("виртуальный вход", str(rows[2]))
        self.assertEqual(str(rows).count("не хватило средств"), 1)

    def test_recorded_reason_is_not_an_accounting_event(self):
        c = desktop.case
        policy = c._policy
        def altered(role, candidates, values):
            answers = policy(role, candidates, values)
            if role == "local":
                answers[c.B] = dict(action="pass", reason="Только первый инструмент")
            elif role == "A":
                answers[c.A]["reason"] = "Не хватает средств"
            return answers
        with patch.object(c, "_policy", altered):
            name = self.store.new()
        before = desktop.content(*self.store.read(name)[2:])
        self.assertIn("Енот · отказ до движения · причина «Только первый инструмент»", before[0][1][3])
        self.assertIn("Лидер оборота · отказ до движения · причина «Не хватает средств»", before[0][0][3])
        self.assertNotIn("None", str(before))
        self.assertFalse(any(s.startswith(("Вход ", "Цель ", "Отмена ")) for s in before[0][1][3]))
        self.store.reveal(name)
        with patch.object(c, "_world") as future:
            after = desktop.content(*desktop.Episodes(self.home).read(name)[2:])
            future.assert_not_called()
        self.assertEqual(before[:2], after[:2])
        self.assertNotIn("не хватило средств", str(after[2]).lower())
        self.assertEqual([x[-1] for x in after[2]], [6, -7, 0])

    def test_restart_and_reveal_once(self):
        first = self.store.read(self.name)
        self.assertIsNone(first[1])
        self.assertEqual(desktop.content(*first[2:])[2], [])
        stamp = desktop.inventory(self.folder / "plan")
        self.store.reveal(self.name)
        fresh = desktop.Episodes(self.home)
        self.assertEqual(fresh.names(), [self.name])
        pin, result, snapshot, report = fresh.read(self.name)
        self.assertTrue(result)
        self.assertEqual((pin, snapshot), (first[0], first[2]))
        self.assertEqual(stamp, desktop.inventory(self.folder / "plan"))
        cards, notes, rows = desktop.content(snapshot, report)
        self.assertEqual([c[1] for c in cards], [230,287,98])
        self.assertIn("отсев", cards[-1][-1][0].lower())
        self.assertIn("останется 40", notes[1])
        self.assertEqual([r[-1] for r in rows], [6,-7,0])
        with self.assertRaises(ValueError):
            fresh.reveal(self.name)
        self.assertEqual(fresh.read(self.name)[1], result)

    def test_conditional_zero_credit_has_exact_cash_without_asserting_a_sale(self):
        c = desktop.case
        prepare = c.prepare
        for price, receipt in ((1, 60500), (2, 60500), (1, 65000), (1, 65001)):
            with patch.object(c, "prepare", lambda root: prepare(root, "unconfirmed")):
                name = self.store.new()
            world = c._world("demo")
            rows = world["messages"][c.B]
            rows[-2]["price"] = price
            rows[-1]["received_ms"] = c.D+receipt
            with patch.object(c, "_world", return_value=world):
                self.store.reveal(name)
            stamp = desktop.inventory(self.home)
            labels = self.rendered(name)
            _, result, _, report = desktop.Episodes(self.home).read(name)
            stage = self.store.paths(name)[0]/"outcome"
            screen = stage/"screen"
            visible = receipt <= 65000
            exact = visible and price == 1
            self.assertIsNone(report["single_case"])
            self.assertEqual("A" in report["conditional_prices"], visible)
            views = ["\n".join(labels)]
            for ext in ("html", "svg"):
                blind = (screen/("before."+ext)).read_text("utf8")
                self.assertNotIn("Остаток точно", blind)
                self.assertNotIn("цена 1 подтверждена", blind)
                views.append((screen/("after."+ext)).read_text("utf8"))
            for view in views:
                self.assertIn("TEST-A#1 · цена 68 подтверждена +60500 мс", view)
                self.assertEqual(f"Лидер оборота · TEST-B#1 · цена {price} подтверждена +{receipt} мс" in view, visible)
                self.assertEqual("TEST-B#1 · Исход зависит от допуска и цены" in view, not visible)
                self.assertEqual("Лидер оборота · Остаток точно 30" in view, exact)
                self.assertEqual("Разница с полным отказом по свободным средствам −71" in view, exact)
                self.assertEqual("Цена равна комиссии за выход" in view, exact)
                self.assertNotIn("Позиция закрыта", view)
                self.assertNotIn("Зачислено +", view)
                if visible:
                    self.assertIn(f"или закрыта, свободно {29+price}, комиссии 2", view)
            self.assertEqual(stamp, desktop.inventory(self.home))
            if exact:
                report["snapshot_exit_evidence"]["roles"]["A"]["cash"] = None
                with self.assertRaisesRegex(ValueError, "Disputed zero-credit"):
                    desktop._conditional_prices(stage/"journal", result, report)

    def test_two_conditional_quotes_at_fee_are_attributed_to_separate_roles(self):
        c = desktop.case
        prepare = c.prepare
        with patch.object(c, "prepare", lambda root: prepare(root, "unconfirmed")):
            name = self.store.new()
        world = c._world("demo")
        for symbol in (c.A, c.B):
            world["messages"][symbol][-2]["price"] = 1
        with patch.object(c, "_world", return_value=world):
            self.store.reveal(name)
        labels = self.rendered(name)
        for role, cash, debit in (("Енот · выше OI", 40, 61), ("Лидер оборота", 30, 71)):
            self.assertIn(f"{role} · Остаток точно {cash} в обоих случаях. Была ли продажа, неизвестно.", labels)
            self.assertIn(f"{role} · Разница с полным отказом по свободным средствам −{debit}. "
                          "Чистый итог неизвестен.", labels)
        self.assertNotIn("Полный отказ · Остаток точно", str(labels))

    def test_joint_permission_binds_cash_fees_and_quote_to_one_observation(self):
        c = desktop.case
        prepare, policy = c.prepare, c._policy

        def single(role, candidates, values):
            a = policy(role, candidates, values)
            if role == "local":
                a[c.A] = c.decision("pass", c.D, 60, "Пропуск A")
            return a

        for price in (65, 1, None):
            with patch.object(c, "_policy", single), patch.object(
                    c, "prepare", lambda root: prepare(root, "unconfirmed")):
                name = self.store.new()
            world = c._world("demo" if price else "gap-b")
            if price:
                world["messages"][c.B][-2]["price"] = price
            with patch.object(c, "_world", return_value=world):
                self.store.reveal(name)
            stamp = desktop.inventory(self.home)
            report = self.store.read(name)[3]
            labels = self.rendered(name)
            screen = self.store.paths(name)[0]/"outcome"/"screen"
            for ext in ("html", "svg"):
                page = (screen/("after."+ext)).read_text("utf8")
                blind = (screen/("before."+ext)).read_text("utf8")
                for note in report["joint_exit"]:
                    self.assertEqual(labels.count(note), 1)
                    self.assertEqual(page.count(note), 1)
                    self.assertNotIn(note, blind)
            self.assertEqual(desktop.inventory(self.home), stamp)
            self.assertIn("Енот и Лидер оборота · Общая покупка TEST-B#1 · одно наблюдение", labels)
            self.assertIn("Чистый итог каждого счёта неизвестен.", labels)
            self.assertNotIn("Зачислено +", str(labels))
            if price:
                self.assertIn(f"Если продажа разрешена · у обоих по {29+price} · комиссии каждого 2", labels)
                self.assertIn("В обоих вариантах разница свободных средств 0, разница комиссий 0.", labels)
                self.assertIn(f"TEST-B#1 · цена {price} подтверждена +60500 мс", labels)
            else:
                self.assertIn("При допуске обе разницы равны нулю только при одинаковом исполнении.", labels)
                self.assertNotIn("В обоих вариантах разница", str(labels))
            branches = report["exit_facts"]["branches"]
            branches[frozenset()]["A"]["fees"] = 99
            with self.assertRaisesRegex(ValueError, "Inconsistent shared branch"):
                desktop._joint_exit_lines(report)

    def test_unused_permission_recovers_only_identical_complete_accounts(self):
        c = desktop.case
        prepare = c.prepare
        baseline = None
        for mode in ("normal", "held-b", "unclear"):
            with self.minute_total(c.A, 288, 230), patch.object(c, "_world", side_effect=AssertionError):
                if mode == "unclear":
                    name = self.mixed_plan(c.B)
                else:
                    with patch.object(c, "prepare", lambda root: prepare(root, mode)):
                        name = self.store.new()
            self.store.reveal(name)
            stamp = desktop.inventory(self.home)
            with patch.object(c, "_world", side_effect=AssertionError):
                pin, result, _, report = desktop.Episodes(self.home).read(name)
                status, message = desktop._episode_status(self.store, name)
            self.assertEqual(status, "closed")
            summary = report["single_case"]
            if baseline is None:
                baseline = summary
            self.assertEqual(summary, baseline)
            for role in ("local", "A"):
                account = summary["values"][role]
                self.assertEqual((account["net"], account["fees"], account["ledger"][-1]["after"]),
                                 (6, 2, 107))
            self.assertEqual(summary["values"]["B"]["net"], 0)
            self.assertEqual(sorted(p["delta"] for p in summary["pairs"]), [0, 6, 6])
            outcome = self.store.paths(name)[0] / "outcome"
            screen = outcome / "screen"
            views = ["\n".join(self.rendered(name))]
            for ext in ("html", "svg"):
                self.assertNotIn("на итог не влияет", (screen / ("before."+ext)).read_text("utf8"))
                views.append((screen / ("after."+ext)).read_text("utf8"))
            for page in views:
                self.assertEqual(page.count("чистыми +6"), 2)
                self.assertEqual(page.count("одно наблюдение"), 1)
                self.assertIn("Просадка 9", page)
                self.assertEqual(f"{c.B} · без покупки · допуск продажи неизвестен" in page,
                                 mode == "unclear")
                self.assertEqual(f"{c.B} · без покупки · продажа запрещена" in page,
                                 mode == "held-b")
            if mode == "unclear":
                self.assertIn(c.B, message)
                self.assertEqual(report["status"], "unproven_exit")
                journal = outcome / "journal"
                raw = c.view(journal, pin, result)[1]
                self.assertIsNone(raw["single_case"])
                # A different valuation alone must invalidate the common screen.
                from copy import deepcopy
                changed = deepcopy(raw)
                branch = changed["conditional_envelope"][1]
                branch["shared"][0]["accounts"][0]["valuation"] = {}
                with self.assertRaisesRegex(ValueError, "Disputed unused exit accounts"):
                    desktop._desktop_settlements(journal, result, changed)
                raw["conditional_envelope"].pop()
                with self.assertRaisesRegex(ValueError, "Incomplete unused exit evidence"):
                    desktop._desktop_settlements(journal, result, raw)
            self.assertEqual(desktop.inventory(self.home), stamp)

    def test_unused_permission_with_price_loss_or_negative_result(self):
        c = desktop.case
        for mode, net in (("gap-b", 6), ("reverse", -9), ("gap", None)):
            with self.minute_total(c.A, 288, 230):
                name = self.mixed_plan(c.B)
            with patch.object(c, "_world", return_value=c._world(mode)):
                self.store.reveal(name)
            status, message = desktop._episode_status(self.store, name)
            report = self.store.read(name)[3]
            self.assertIn(c.B, message)
            if net is None:
                self.assertEqual(status, "unknown")
                self.assertIn("Нет цены выхода · " + c.A, message)
                self.assertIsNone(report["single_case"])
            else:
                self.assertEqual(status, "closed")
                for role in ("local", "A"):
                    self.assertEqual(report["single_case"]["values"][role]["net"], net)
                if mode == "gap-b":
                    self.assertIn("цена не подтверждена", report["unused_quotes"][c.SID, c.B])

    def test_permission_on_a_bought_symbol_stays_unresolved(self):
        c = desktop.case
        for total, uid in ((230, c.B), (288, c.A)):
            with self.minute_total(c.A, total, 230):
                name = self.mixed_plan(uid)
            self.store.reveal(name)
            report = self.store.read(name)[3]
            self.assertIsNone(report["single_case"])
            self.assertNotIn("unused_permission", report)
            self.assertEqual(desktop._episode_status(self.store, name)[0], "unknown")
            self.assertNotIn("на итог не влияет", "\n".join(self.rendered(name)))

    def test_unused_m1_quotes_do_not_change_the_accounts(self):
        c = desktop.case
        with self.minute_total(c.A, 288, 230):
            name = self.store.new()
        source = self.home
        baseline = None
        for mode, detail in (("demo", "цена 65 подтверждена +60500 мс"),
                             ("gap-b", "цена не подтверждена · нет отметки полноты"),
                             ("no6", "цена не подтверждена · пропуск в ленте"),
                             ("changed", "цена 82 подтверждена +60500 мс")):
            self.home = shutil.copytree(source, source.parent / mode)
            self.store = desktop.Episodes(self.home)
            world = c._world("gap-b" if mode == "gap-b" else "demo")
            if mode == "no6":
                world["messages"][c.B].pop(-2)
            if mode == "changed":
                world["messages"][c.B][-2]["price"] = 82
            with patch.object(c, "_world", return_value=world):
                self.store.reveal(name)
            stamp = desktop.inventory(self.home)
            with patch.object(c, "_world", side_effect=AssertionError):
                report = desktop.Episodes(self.home).read(name)[3]
            note = f"{c.B} · без покупки · {detail}"
            self.assertEqual(report["unused_quotes"], {(c.SID, c.B): note})
            screen = self.store.paths(name)[0] / "outcome" / "screen"
            self.assertIn(note, self.rendered(name))
            for ext in ("html", "svg"):
                self.assertNotIn("без покупки · цена", (screen / ("before."+ext)).read_text("utf8"))
                self.assertIn(note, (screen / ("after."+ext)).read_text("utf8"))
            self.assertEqual(desktop.inventory(self.home), stamp)
            if baseline is None:
                baseline = report
                continue
            self.assertEqual(report["single_case"], baseline["single_case"])
            for first, second in ((baseline, report), (report, baseline)):
                text = desktop._copy_differences(first, second)
                self.assertIn("итоги и границы просадки карточек совпадают", text)
                self.assertIn(note, text)
                self.assertIn("цена 65 подтверждена", text)

    def test_common_missing_exit_explains_absent_pass_comparison(self):
        c = desktop.case
        with self.minute_total(c.A, 288, 230):
            name = self.store.new()
        note = "Без цены выхода сравнение с полным отказом невозможно."
        for episode, mode in ((name, "gap"), (self.name, "gap-b")):
            with patch.object(c, "_world", return_value=c._world(mode)):
                self.store.reveal(episode)
            report = self.store.read(episode)[3]
            screen = self.store.paths(episode)[0] / "outcome" / "screen"
            views = ["\n".join(self.rendered(episode))]
            views.extend((screen / ("after."+ext)).read_text("utf8") for ext in ("html", "svg"))
            for view in views:
                self.assertEqual(note in view, episode == name)
                self.assertNotIn(f"{c.A} · без покупки", view)
            if episode == name:
                for role in ("local", "A"):
                    self.assertIsNone(report["single_case"]["values"][role]["net"])
            else:
                self.assertEqual(report["unused_quotes"], {})
                self.assertIn("без цены выхода нет сравнения чистых итогов", views[0])

    def test_common_permission_follows_the_bought_key_not_equal_proceeds(self):
        c = desktop.case
        prepare = c.prepare
        for total in (230, 288):
            with self.minute_total(c.A, total, 230), patch.object(
                    c, "prepare", lambda root: prepare(root, "unconfirmed")):
                name = self.store.new()
            world = c._world("demo")
            world["messages"][c.B][-2]["price"] = 78
            with patch.object(c, "_world", return_value=world):
                self.store.reveal(name)
            report = self.store.read(name)[3]
            facts = report["exit_facts"]
            self.assertEqual(facts["branches"][frozenset()]["A"]["cash"], 107)
            self.assertEqual(facts["branches"][frozenset()]["local"]["cash"], 107)
            if total == 230:
                self.assertEqual(report["joint_exit"], [])
                self.assertNotIn("Общая покупка", str(self.rendered(name)))
            else:
                self.assertIn("Общая покупка TEST-A#1", str(self.rendered(name)))
                self.assertIn("Если продажа разрешена · у обоих по 107 · комиссии каждого 2",
                              report["joint_exit"])
                report["snapshot_exit_evidence"]["pair_deltas"][0]["if_same_execution"]["fees"] = 1
                with self.assertRaisesRegex(ValueError, "Disputed common execution"):
                    desktop._joint_exit_lines(report)

    def test_shared_exit_distinguishes_permission_price_and_pair_after_restart(self):
        c = desktop.case
        prepare, policy = c.prepare, c._policy

        def single(role, candidates, values):
            answers = policy(role, candidates, values)
            if role == "local":
                answers[c.A] = c.decision("pass", c.D, 60, "Только B")
            return answers

        for mode, path in (("normal", "gap-b"), ("held-b", "demo"), ("held-b", "gap-b")):
            held = mode == "held-b"
            with patch.object(c, "_policy", single), patch.object(c, "prepare", lambda r: prepare(r, mode)):
                name = self.store.new()
            with patch.object(c, "_world", return_value=c._world(path)):
                self.store.reveal(name)
            stamp = desktop.inventory(self.home)
            labels = self.rendered(name)
            _, _, before, report = desktop.Episodes(self.home).read(name)
            cards = desktop.content(before, report)[2]
            self.assertEqual([x[-1] for x in cards], [None, None, 0])
            context = desktop._HELD_EQUAL if held else desktop._SAME_PRICE
            quote = ("Цена 65 подтверждена +60500 мс · продажи нет" if path == "demo"
                     else "При запрете цена выхода также не доказана к +65000 мс" if held
                     else "Допуск выхода подтверждён +60100 мс")
            self.assertIn(quote, cards[0][2])
            self.assertIn(quote, cards[1][2])
            self.assertNotIn(quote, cards[2][2])
            screen = self.store.paths(name)[0]/"outcome"/"screen"
            views = ["\n".join(labels)]
            for ext in ("html", "svg"):
                blind = (screen/("before."+ext)).read_text("utf8")
                self.assertNotIn(quote, blind)
                self.assertNotIn(context, blind)
                views.append((screen/("after."+ext)).read_text("utf8"))
            for view in views:
                self.assertEqual(view.count(quote), 2)
                self.assertEqual(view.count(context), 1)
                self.assertEqual(desktop._NO_NET_PAIRS in view, held)
                self.assertEqual("Разница свободных средств 0 · разница комиссий 0" in view, held)
                self.assertNotIn(desktop._SHARED_TRADE, view)
                self.assertNotIn("Зачислено +", view)
            self.assertEqual(stamp, desktop.inventory(self.home))
            if held:
                evidence = report["snapshot_exit_evidence"]
                pair = evidence["pair_deltas"][0]
                pair["fees"] = None
                self.assertEqual(desktop._unfinished_pair(report), [])
                pair["fees"] = 0
                evidence["snapshot"] = "other"
                self.assertEqual(desktop._unfinished_pair(report), [])

    def test_forbidden_exit_quote_uses_inclusive_cutoff_only(self):
        c = desktop.case
        prepare = c.prepare
        for delay in (64999, 65000, 65001):
            with patch.object(c, "prepare", lambda root: prepare(root, "held-b")):
                name = self.store.new()
            world = c._world("demo")
            world["messages"][c.B][-1]["received_ms"] = c.D+delay
            with patch.object(c, "_world", return_value=world):
                self.store.reveal(name)
            _, _, before, report = self.store.read(name)
            rows = desktop.content(before, report)[2]
            note = (f"Цена 65 подтверждена +{delay} мс · продажи нет" if delay <= 65000
                    else "При запрете цена выхода также не доказана к +65000 мс")
            self.assertIn(note, rows[1][2])
            self.assertNotIn(note, str(rows[0]))
            self.assertNotIn(desktop._HELD_EQUAL, self.rendered(name))
            self.assertEqual([r[-1] for r in rows], [6, None, 0])
            self.assertIn("Свободно 30 · комиссии 1", rows[1][2])

    def test_shared_purchase_is_one_observation_with_two_accounts(self):
        c = desktop.case
        policy = c._policy

        def single(role, candidates, values):
            answers = policy(role, candidates, values)
            if role == "local":
                answers[c.A] = c.decision("pass", c.D, 60, "Пропуск <A> & проверка")
            return answers

        for path, price, net in (("demo", 65, -7), ("even", 72, 0)):
            with patch.object(c, "_policy", single):
                name = self.store.new()
            before = self.store.read(name)[2]
            with patch.object(c, "_world", return_value=c._world(path)):
                self.store.reveal(name)
            stamp = desktop.inventory(self.home)
            opened, report = desktop.Episodes(self.home).read(name)[2:]
            self.assertEqual(opened, before)
            cards, notes, results = desktop.content(opened, report)
            self.assertEqual(desktop.content(before, None)[:2], (cards, notes))
            self.assertEqual([x[-1] for x in results], [net, net, 0])
            self.assertIn("Обе заявки по убыванию OI", str(cards))
            self.assertIn("В плане только один вход · TEST-B#1", notes)
            labels = self.rendered(name)
            screen = self.store.paths(name)[0]/"outcome"/"screen"
            for ext in ("html", "svg"):
                blind = (screen/("before."+ext)).read_text("utf8")
                after = (screen/("after."+ext)).read_text("utf8")
                self.assertNotIn("Енот · выше OI", after)
                self.assertIn("Енот · выбор по плану", after)
                for text in (blind, after):
                    self.assertIn("Пропуск &lt;A&gt; &amp; проверка", text)
                    self.assertIn("В плане только один вход · TEST-B#1", text)
                    self.assertIn("расходятся с планом", text)
                for line in (desktop._SHARED_TRADE,
                             f"Енот и Лидер оборота · TEST-B#1 · вход 70 · выход {price}"):
                    self.assertEqual(labels.count(line), 1)
                    self.assertEqual(after.count(line), 1)
                    self.assertNotIn(line, blind)
                self.assertEqual("Без покупки — Полный отказ" in after, net == 0)
            self.assertEqual(stamp, desktop.inventory(self.home))

    def test_equal_net_is_not_proof_of_shared_fills(self):
        c = desktop.case
        world = c._world("demo")
        world["messages"][c.B][-2]["price"] = 78
        with patch.object(c, "_world", return_value=world):
            self.store.reveal(self.name)
        report = self.store.read(self.name)[3]
        summary = report["single_case"]
        self.assertEqual([summary["values"][r]["net"] for r in c.ROLES], [6, 6, 0])
        self.assertEqual(summary["pairs"][0]["delta"], 0)
        self.assertNotIn(desktop._SHARED_TRADE, self.rendered(self.name))
        for ext in ("html", "svg"):
            after = self.folder/"outcome"/"screen"/("after."+ext)
            self.assertNotIn(desktop._SHARED_TRADE, after.read_text("utf8"))

    def test_grid_delivery_reopens_without_backdating(self):
        c = desktop.case
        for got, note in ((19999, None),
                          (20000, "№1 и №2 получены в одну миллисекунду · порядок поступления неизвестен"),
                          (20001, "№2 получена раньше №1")):
            name = self.store.new()
            world = c._world("demo")
            rows = world["messages"][c.A]
            rows[2].update(price=39, received_ms=c.D+got)
            rows[4]["price"] = 81
            with patch.object(c, "_world", return_value=world):
                self.store.reveal(name)
            stamp = desktop.inventory(self.home)
            screen = self.store.paths(name)[0]/"outcome"/"screen"
            with patch.object(c, "_world", side_effect=AssertionError) as future:
                labels = self.rendered(name)
                opened, report = desktop.Episodes(self.home).read(name)[2:]
                future.assert_not_called()
            cards = desktop.content(opened, report)[2]
            self.assertEqual([x[-1] for x in cards], [6, -7, 0])
            value = report["single_case"]["values"]["local"]["valuation"]
            self.assertEqual([x["equity"] for x in value["nodes"][1:3]], [None, 121])
            self.assertEqual(value["drawdown"], dict(lower=25, upper=None, exact=None))
            for line in ("Порядок наблюдений · сначала ниже отмены, затем выше цели",
                         "Точка +10000 мс · цена 39 не вошла в оценку",
                         f"Событие +9999 мс · получено +{got} мс",
                         "Первая цена выше цели · 81",
                         note or "Сделка №1 пришла +19999 мс · срок +15000 мс"):
                self.assertIn(line, labels)
                self.assertIn(line, cards[0][2])
                self.assertNotIn(line, str(cards[1:]))
                for ext in ("html", "svg"):
                    self.assertNotIn(line, (screen/("before."+ext)).read_text("utf8"))
                    self.assertIn(line, (screen/("after."+ext)).read_text("utf8"))
            self.assertEqual(desktop.inventory(self.home), stamp)

    def test_inverted_grid_needs_both_trades_and_marks(self):
        c = desktop.case
        rows = c._world("demo")["messages"][c.A]
        rows[2].update(price=39, received_ms=c.D+20001)
        rows[4]["price"] = 81

        def notes(tape, **kw):
            return desktop._observed_prices(c.A, tape, c.D, 40, 80, **kw)

        self.assertIn("№2 получена раньше №1", notes(rows))
        self.assertEqual(notes(rows), notes(rows[::-1]))
        self.assertIn("недостаточно", notes(rows, delivery=False)[1])
        for index in (2, 3, 4, 5):
            self.assertIn("недостаточно", notes(rows[:index]+rows[index+1:])[1])
        for bad in (dict(rows[2], price=41), dict(rows[5], last_seq=1)):
            self.assertIn("недостаточно", notes(rows+[bad])[1])
        early = dict(rows[2], received_ms=c.D+10000)
        self.assertNotIn("№2 получена раньше №1", notes(rows+[early]))
        self.assertIn("Цена 39", notes(rows+[early]))

    def overlapping_prices(self, prices, first_ms=15000):
        c = desktop.case
        world = c._world("demo")
        rows = world["messages"][c.A]
        for row in rows[4:]:
            row["seq" if row["kind"] == "trade" else "last_seq"] += len(prices)
        rows[4:4] = [
            dict(rows[0], seq=2+i, event_ms=c.D+(15000 if i else first_ms),
                 received_ms=c.D+15001+i, price=value)
            for i, value in enumerate(prices)
        ] + [dict(rows[1], last_seq=1+len(prices), through_ms=c.D+15001,
                  received_ms=c.D+15001+len(prices))]
        return world

    def test_same_ms_observations_and_single_slice_reopen(self):
        c = desktop.case
        for prices, lower, order in (((81, 39), 22, "сначала выше цели, затем ниже отмены"),
                                     ((39, 81), 29, "сначала ниже отмены, затем выше цели")):
            name = self.store.new()
            with patch.object(c, "_world", return_value=self.overlapping_prices(prices)):
                self.store.reveal(name)
            stamp = desktop.inventory(self.home)
            screen = self.store.paths(name)[0]/"outcome"/"screen"
            with patch.object(c, "_world", side_effect=AssertionError) as future:
                labels = self.rendered(name)
                opened, report = desktop.Episodes(self.home).read(name)[2:]
                future.assert_not_called()
            cards = desktop.content(opened, report)[2]
            self.assertEqual([x[-1] for x in cards], [6, -7, 0])
            for line in ("Порядок по номеру · №2 перед №3 при одном времени события",
                         f"№2 · цена {prices[0]} · событие +15000 мс · получено +15001 мс",
                         f"№3 · цена {prices[1]} · событие +15000 мс · получено +15002 мс",
                         f"Цена среза +15001 мс · №3 · {prices[1]} · доказано +15003 мс",
                         "В оценку вошла только последняя цена этой миллисекунды",
                         "Обе цены наблюдались без продажи по уровням",
                         f"Просадка с учётом движения между шагами ≥ {lower}",
                         f"Порядок наблюдений · {order}"):
                self.assertIn(line, labels)
                self.assertIn(line, cards[0][2])
                self.assertNotIn(line, str(cards[1:]))
                for ext in ("html", "svg"):
                    self.assertNotIn(line, (screen/("before."+ext)).read_text("utf8"))
                    self.assertEqual((screen/("after."+ext)).read_text("utf8").count(line), 1)
            self.assertEqual(desktop.inventory(self.home), stamp)

    def test_overlap_requires_complete_sequence_and_valid_mark(self):
        c = desktop.case
        rows = self.overlapping_prices((81, 39))["messages"][c.A]

        def notes(tape, **kw):
            return desktop._observed_prices(c.A, tape, c.D, 40, 80, **kw)

        self.assertEqual(notes(rows), notes(list(reversed(rows))))
        self.assertIn("недостаточно", notes(rows, sequence=False)[1])
        for index in (3, 4, 5, 6):
            self.assertIn("недостаточно", notes(rows[:index]+rows[index+1:])[1])
        for bad in (dict(rows[4], price=80), dict(rows[6], last_seq=2),
                    dict(rows[5], event_ms=c.D+14999)):
            self.assertIn("недостаточно", notes(rows+[bad])[1])
        changed = self.overlapping_prices((81, 39), 14999)["messages"][c.A]
        self.assertIn("Цена среза +15001 мс · №3 · 39 · доказано +15003 мс", notes(changed))
        self.assertNotIn("при одном времени события", str(notes(changed)))
        triple = self.overlapping_prices((39, 81, 55))["messages"][c.A]
        self.assertIn("Цена среза +15001 мс · №4 · 55 · доказано +15004 мс", notes(triple))
        self.assertIn("№3 перед №4", str(notes(triple)))

    def test_target_and_cancel_clock_survive_reopen_without_early_exit(self):
        c = desktop.case
        for price, level in ((81, "выше цели"), (39, "ниже отмены")):
            for got, order in ((99, "получена до подтверждения входа"),
                               (100, "и допуск получены в одну миллисекунду · порядок неизвестен"),
                               (101, "получена после подтверждения входа")):
                name = self.store.new()
                world = c._world("demo")
                rows = world["messages"][c.A]
                for row in rows[2:]:
                    row["seq" if row["kind"] == "trade" else "last_seq"] += 1
                rows[2:2] = [dict(rows[0], seq=1, event_ms=c.D+98, received_ms=c.D+got, price=price),
                             dict(rows[1], through_ms=c.D+got, last_seq=1, received_ms=c.D+102)]
                with patch.object(c, "_world", return_value=world):
                    self.store.reveal(name)
                stamp = desktop.inventory(self.home)
                with patch.object(c, "_world", side_effect=AssertionError) as future:
                    labels = self.rendered(name)
                    _, _, opened, report = desktop.Episodes(self.home).read(name)
                    future.assert_not_called()
                cards = desktop.content(opened, report)[2]
                self.assertEqual([x[-1] for x in cards], [6, -7, 0])
                screen = self.store.paths(name)[0]/"outcome"/"screen"
                notes = [f"Сделка {level} произошла до подтверждения входа",
                         f"Цена {level} {order}",
                         "Допуск входа +100 мс · продажа по уровню не задана"]
                if price == 81:
                    notes.extend(["Вершина 121 на +99 мс · оценка без продажи",
                                  f"{c.A} · цена 81 · свободно 40",
                                  "Оценка известна с +102 мс · допуск входа +100 мс"])
                for note in notes:
                    self.assertIn(note, labels)
                    self.assertIn(note, cards[0][2])
                    for other in cards[1:]:
                        self.assertNotIn(note, other[2])
                    for ext in ("html", "svg"):
                        self.assertNotIn(note, (screen/("before."+ext)).read_text("utf8"))
                        self.assertEqual((screen/("after."+ext)).read_text("utf8").count(note), 1)
                self.assertEqual(stamp, desktop.inventory(self.home))

    def test_event_at_permission_is_not_known_to_precede_it(self):
        proof = desktop.case.D+100
        row = dict(event_ms=proof, received_ms=proof+1)
        lines = desktop._level_clock(row, "выше цели", desktop.case.D, proof)
        self.assertIn("порядок неизвестен", lines[0])
        self.assertIn("после подтверждения", lines[1])
        self.assertEqual(desktop._level_clock(row, "выше цели", desktop.case.D, None), [])
        self.assertEqual(desktop._level_clock(row, "выше цели", desktop.case.D, proof-1), [])

    def test_opening_equity_waits_for_permission_and_quotes_in_both_streams(self):
        c = desktop.case
        for symbol, role, opening, dip in ((c.A, "local", 100, 79), (c.B, "A", 100, 69)):
            for t in (99, 100, 101):
                name = self.store.new()
                world = c._world("demo")
                rows = world["messages"][symbol]
                for r in rows[2:]:
                    r["seq" if r["kind"] == "trade" else "last_seq"] += 1
                rows[2:2] = [dict(rows[0], seq=1, event_ms=c.D+98, received_ms=c.D+99, price=39),
                             dict(rows[1], last_seq=1, through_ms=c.D+99, received_ms=c.D+t)]
                with patch.object(c, "_world", return_value=world):
                    self.store.reveal(name)
                stamp = desktop.inventory(self.home)
                labels = self.rendered(name)
                _, _, opened, report = desktop.Episodes(self.home).read(name)
                cards = desktop.content(opened, report)[2]
                lines = cards[c.ROLES.index(role)][2]
                self.assertEqual(report["entry_proofs"], {"local": c.D+100, "A": c.D+100})
                self.assertEqual(("Цена и допуск в одну миллисекунду · порядок неизвестен" in lines), t == 100)
                for other, card in zip(c.ROLES, cards):
                    if other != role:
                        self.assertNotIn("Цена ниже отмены получена до подтверждения входа", card[2])
                screen = self.store.paths(name)[0]/"outcome"/"screen"
                for ext in ("html", "svg"):
                    blind = (screen/("before."+ext)).read_text("utf8")
                    after = (screen/("after."+ext)).read_text("utf8")
                    for line in ("Цена для оценки доказана +99 мс · допуск входа +100 мс",
                                 f"Оценка счёта {opening} · подтверждена +100 мс · срок +5000 мс",
                                 f"Счёт {dip} известен с +{max(t,100)} мс · допуск входа +100 мс",
                                 "Цена ниже отмены получена до подтверждения входа"):
                        self.assertIn(line, labels)
                        self.assertIn(line, lines)
                        self.assertNotIn(line, blind)
                        self.assertEqual(after.count(line), 1)
                    self.assertNotIn("Оценка счёта 100 · подтверждена +99 мс", after)
                self.assertEqual(stamp, desktop.inventory(self.home))

    def test_match_permission_by_position_not_first_attempt_or_latest_clock(self):
        c = desktop.case
        prepare = c.prepare
        with patch.object(c, "prepare", lambda r: prepare(r, "late-entry")):
            name = self.store.new()
        self.store.reveal(name)
        report = self.store.read(name)[3]
        by_symbol = {r["uid"]: r for r in report["attempts"]}
        by_symbol[c.A]["proof_ms"] = c.D+250
        by_symbol[c.B]["proof_ms"] = c.D+150
        self.assertEqual(desktop._entry_proofs(report), {"local": c.D+150, "A": c.D+150})
        by_symbol[c.B]["status"] = "denied"
        with self.assertRaises(ValueError):
            desktop._entry_proofs(report)
        by_symbol[c.B]["status"] = "allowed"
        by_symbol[c.B]["roles"] = ["A"]
        with self.assertRaises(ValueError):
            desktop._entry_proofs(report)

    def test_minute_boundary_distinguishes_last_price_and_successor(self):
        c = desktop.case
        for symbol in (c.A, c.B):
            for at in (59999, 60000, 60001):
                name = self.store.new()
                world = c._world("demo")
                rows = world["messages"][symbol]
                earlier = at < 60000
                rows[-1]["last_seq"] = 7 if earlier else 6
                rows.insert(-1, dict(rows[-2], seq=7, price=39, event_ms=c.D+at, received_ms=c.D+60200))
                with patch.object(c, "_world", return_value=world):
                    self.store.reveal(name)
                stamp = desktop.inventory(self.home)
                lines = self.rendered(name)
                screen = self.store.paths(name)[0]/"outcome"/"screen"
                expected = (["Первая цена ниже уровня", "Цена 39", "Событие +59999 мс · получено +60200 мс",
                             "Порядок по номеру · №6 перед №7 при одном времени события",
                             "Граница подтверждена отметкой +60500 мс"] if earlier else
                            ["Граница подтверждена сделкой №7 +60200 мс",
                             "Сделка №7 вне минуты · её цена не учитывается"])
                for ext in ("html", "svg"):
                    before = (screen/("before."+ext)).read_text("utf8")
                    after = (screen/("after."+ext)).read_text("utf8")
                    for line in expected:
                        self.assertIn(line, lines)
                        self.assertNotIn(line, before)
                        self.assertEqual(after.count(line), 1)
                    self.assertEqual(after.count("Все 6 цен выше уровня"), 1 if earlier else 2)
                    self.assertEqual("Цена 39" in after, earlier)
                self.assertEqual(desktop.inventory(self.home), stamp)

    def test_boundary_requires_proof_and_complete_prefix(self):
        c = desktop.case
        rows = c._world("demo")["messages"][c.A]
        successor = dict(rows[-2], seq=7, price=39, event_ms=c.Q, received_ms=c.Q+200)

        def notes(tape):
            return desktop._observed_prices(c.A, tape, c.D, 40, 80)

        self.assertIn("Все 6 цен выше уровня", notes(rows[:-1]+[successor]))
        for tape in (rows[:-1]+[dict(successor, seq=8)], rows[:4]+rows[5:]+[successor],
                     rows+[dict(successor, event_ms=c.Q-1)]):
            self.assertIn("недостаточно", notes(tape)[1])
        tied = dict(successor, received_ms=c.Q+500)
        self.assertIn("Граница подтверждена отметкой и сделкой №7 +60500 мс", notes(rows+[tied]))
        late = dict(successor, received_ms=c.Q+501)
        self.assertIn("Граница подтверждена отметкой +60500 мс", notes(rows+[late]))
        self.assertIn("Уникальных сделок 7 · повторных доставок 0 · после решения 6",
                      notes(rows+[late, successor]))
        rows[-1]["last_seq"] = 7
        delayed = dict(late, event_ms=c.Q-1)
        self.assertIn("Последняя цена до границы · №7 · 39 · доказано +60501 мс",
                      notes(rows+[delayed]))
        self.assertIn("недостаточно", notes(rows[:-1]+[delayed])[1])

    def test_between_steps_evidence_survives_restart_in_window_and_copies(self):
        c = desktop.case
        for marked, proof in ((True, 25500), (False, 30000)):
            name = self.store.new()
            world = c._world("demo")
            rows = world["messages"][c.A]
            for row in rows[6:]:
                row["seq" if row["kind"] == "trade" else "last_seq"] += 1
            rows.insert(6, dict(rows[0], seq=3, event_ms=c.D+24999, received_ms=c.D+25000, price=39))
            if marked:
                rows.insert(7, dict(rows[1], last_seq=3, through_ms=c.D+25000, received_ms=c.D+25500))
            with patch.object(c, "_world", return_value=world):
                self.store.reveal(name)
            stamp = desktop.inventory(self.home)
            labels = self.rendered(name)
            folder = self.store.paths(name)[0]
            for ext in ("html", "svg"):
                screen = folder / "outcome" / "screen"
                old = (screen / ("before."+ext)).read_text("utf8")
                new = (screen / ("after."+ext)).read_text("utf8")
                self.assertEqual(old, (folder / "plan" / "screen" / ("before."+ext)).read_text("utf8"))
                for line in ("Просадка с учётом движения между шагами ≥ 22",
                             "Просадка 9 · шаг 10 с", "Цена 39",
                             "Событие +24999 мс · получено +25000 мс",
                             "Счёт 79 на +25000 мс · оценка задним числом",
                             f"{c.A} · цена 39 · доказано +{proof} мс"):
                    self.assertIn(line, labels)
                    self.assertEqual(new.count(line), 1)
                    self.assertNotIn(line, old)
            self.assertEqual(stamp, desktop.inventory(self.home))

    def test_extra_price_does_not_prove_the_next_grid_valuation(self):
        c = desktop.case
        rows = c._world("demo")["messages"][c.A]
        for row in rows[6:]:
            row["seq" if row["kind"] == "trade" else "last_seq"] += 1
        rows.insert(6, dict(rows[0], seq=3, event_ms=c.D+24999, received_ms=c.D+25000, price=39))
        self.assertIn("Цена 39", desktop._observed_prices(c.A, rows, c.D, 40))
        rows.pop(8)  # Scheduled mark missing, separate from proof of the extra trade.
        self.assertIn("недостаточно", desktop._observed_prices(c.A, rows, c.D, 40)[1])

    def test_interior_dip_is_visible_beside_grid_without_changing_execution(self):
        case = desktop.case
        world = case._world("demo")
        rows = world["messages"][case.A]
        for row in rows[4:]:
            row["seq" if row["kind"] == "trade" else "last_seq"] += 1
        rows[4:4] = [dict(rows[0], seq=2, price=30, event_ms=case.D+14999, received_ms=case.D+15000),
                     dict(rows[1], last_seq=2, through_ms=case.D+15000, received_ms=case.D+15500)]
        with patch.object(case, "_world", return_value=world):
            self.store.reveal(self.name)
        old = desktop.inventory(self.home)
        with patch.object(case, "_world") as future:
            before, report = desktop.Episodes(self.home).read(self.name)[2:]
            cards = desktop.content(before, report)[2]
            self.assertEqual(cards, desktop.content(before, report)[2])
            future.assert_not_called()
        self.assertEqual(desktop.inventory(self.home), old)
        self.assertEqual([r[-1] for r in cards], [6, -7, 0])
        self.assertIn("Просадка с учётом движения между шагами ≥ 31", cards[0][2])
        self.assertIn("Просадка 9 · шаг 10 с", cards[0][2])
        self.assertIn("Цена 30", cards[0][2])
        self.assertIn("TEST-A#1 · выход 68", cards[0][2])
        self.assertNotIn("≥ 31", str(cards[1:]))
        self.assertIn("Просадка 0 · шаг 10 с", cards[2][2])
        rows.pop(5)
        self.assertIn("Цена 30", desktop._observed_prices(case.A, rows, case.D, 40))
        self.assertIn("недостаточно", desktop._observed_prices(
            case.A, rows, case.D, 40, successor=False)[1])
        rows.pop(5)
        self.assertIn("недостаточно", desktop._observed_prices(case.A, rows, case.D, 40)[1])

    def test_missing_valuations_are_timed_and_scoped(self):
        case = desktop.case
        for kind, role, bound, times, why in (
                ("mid-gap", 0, 7, [20], "пропуск в ленте"),
                ("mid-gap-b", 1, 8, [20], "пропуск в ленте"),
                ("gap", 0, 9, [60, 70], "цена выхода не подтверждена")):
            with self.subTest(kind=kind):
                n = self.store.new()
                with patch.object(case, "_world", return_value=case._world(kind)):
                    self.store.reveal(n)
                cards = desktop.content(*self.store.read(n)[2:])[2]
                symbol = [case.A,case.B][role]
                details = cards[role][2]
                self.assertIn(f"Просадка от {bound} · верх неизвестен · шаг 10 с", details)
                self.assertEqual([s for s in details if s.startswith("Нет оценки")],
                                 [f"Нет оценки {symbol} в +{t} с · {why}" for t in times])
                for index in (1-role, 2):
                    self.assertNotIn("Нет оценки", str(cards[index]))
                self.assertEqual(cards[0][-1], None if kind=="gap" else 6)

    def test_price_notes_only_after_reveal_and_only_for_entered_symbol(self):
        before = self.store.read(self.name)
        self.assertFalse(desktop.content(*before[2:])[2])
        self.store.reveal(self.name)
        with patch.object(desktop.case, "_world") as future:
            after = desktop.Episodes(self.home).read(self.name)
            future.assert_not_called()
        self.assertEqual(before[2], after[2])
        report = after[3]
        self.assertEqual(set(report["position_notes"]), {"local", "A"})
        cards = desktop.content(*after[2:])[2]
        self.assertEqual(cards, desktop.content(*after[2:])[2])
        self.assertIn("TEST-A#1 · уровень отмены 40", cards[0][2])
        self.assertNotIn("TEST-B#1 · уровень отмены 50", cards[0][2])
        self.assertIn("TEST-B#1 · уровень отмены 50", cards[1][2])
        self.assertIn("Минимум наблюдений 52", cards[0][2])
        self.assertIn("Минимум наблюдений 63", cards[1][2])
        self.assertIn("Событие +19999 мс · получено +20000 мс", cards[0][2])
        self.assertIn("Событие +49999 мс · получено +50000 мс", cards[1][2])
        self.assertNotIn("уровень отмены", str(cards[2]))
        self.assertEqual([row[-1] for row in cards], [6,-7,0])

    def test_trade_below_level_does_not_execute_stop(self):
        data = desktop.case._world("even")
        with patch.object(desktop.case, "_world", return_value=data):
            self.store.reveal(self.name)
        cards = desktop.content(*self.store.read(self.name)[2:])[2]
        self.assertIn("Первая цена ниже уровня", cards[1][2])
        self.assertIn("Цена 30", cards[1][2])
        self.assertIn("TEST-B#1 · выход 72", cards[1][2])
        self.assertEqual(cards[1][-1], 0)
        self.assertNotIn("Цена 30", cards[0][2])

    def test_equality_is_not_a_rule_and_gap_is_unknown(self):
        c = desktop.case
        tape = c._world("even")["messages"][c.B]
        trades = [t for t in tape if t["kind"] == "trade"]
        trades[0]["price"] = 1
        trades[2]["price"] = 50
        lines = desktop._observed_prices(c.B, tape, c.D, 50)
        self.assertIn("Первое касание · правило равенства не задано", lines)
        self.assertIn("Цена 50", lines)
        trades[3]["price"] = 30
        self.assertIn("Минимум наблюдений 30", desktop._observed_prices(c.B, tape, c.D, 50))
        trades[2]["received_ms"] += 1
        self.assertIn("Событие +19999 мс · получено +20001 мс",
                      desktop._observed_prices(c.B, tape, c.D, 50))
        self.assertIn("недостаточно", desktop._observed_prices(c.B, tape, c.D, 50, receipts=False)[1])
        tape.remove(tape[5])
        self.assertIn("недостаточно", desktop._observed_prices(c.B, tape, c.D, 50)[1])
        with patch.object(c, "_world", return_value=c._world("mid-gap")):
            self.store.reveal(self.name)
        rows = desktop.content(*self.store.read(self.name)[2:])[2]
        self.assertIn("недостаточно", str(rows[0][2]))
        self.assertNotIn("Все 6 цен", str(rows[0][2]))
        self.assertIn("Все 6 цен выше уровня", rows[1][2])
        self.assertEqual(rows[0][-1], 6)

    def test_observation_path_must_match_external_receipt(self):
        self.store.reveal(self.name)
        _, result, before, report = self.store.read(self.name)
        journal = self.folder / "outcome" / "journal"
        path = journal / "trial" / "outcome.json"
        path.write_bytes(path.read_bytes()+b" ")
        with self.assertRaisesRegex(ValueError,"Changed observation path"):
            desktop._position_notes(journal, result, before, report)

    def test_future_replaced_on_copy(self):
        copy = desktop.Episodes(self.home.parent / "copy")
        shutil.copytree(self.home, copy.home)
        other = copy.read(self.name)
        original = self.store.read(self.name)
        self.store.reveal(self.name)
        real = desktop.case.reveal
        with patch.object(desktop.case, "reveal", lambda r, p, _: real(r, p, "reverse")):
            copy.reveal(self.name)
        self.assertEqual(original, other)
        a,b = (s.read(self.name) for s in (self.store,copy))
        self.assertEqual(a[2], b[2])
        self.assertNotEqual(a[1], b[1])
        self.assertNotEqual(desktop.content(*a[2:])[2],desktop.content(*b[2:])[2])
        self.assertEqual(desktop.inventory(self.folder/"plan"),
                         desktop.inventory(copy.paths(self.name)[0]/"plan"))

    def test_corruption_in_either_stage(self):
        self.store.reveal(self.name)
        for stage in ("plan","outcome"):
            for path in [self.seals/stage, *(self.folder/stage).rglob("*")]:
                if not path.is_file():
                    continue
                with self.subTest(file=path):
                    data = path.read_bytes()
                    path.write_bytes(data+b"x")
                    try:
                        with self.assertRaises(ValueError):
                            self.store.read(self.name)
                    finally:
                        path.write_bytes(data)
        self.assertTrue(self.store.read(self.name)[1])

    def test_interrupted_reveal_no_fallback(self):
        with patch.object(self.store,"_commit",side_effect=OSError):
            with self.assertRaises(OSError):
                self.store.reveal(self.name)
        with self.assertRaises(ValueError):
            desktop.Episodes(self.home).read(self.name)
        with self.assertRaises(ValueError):
            self.store.reveal(self.name)

    def test_stale_result_removed_before_error(self):
        window = desktop.Window.__new__(desktop.Window)
        window.store, window.active = self.store, None
        window.body, window.picker, window.canvas = Mock(), Mock(), Mock()
        window.show_button, window.draw, window.label = Mock(), Mock(), Mock()
        window.picker.get.return_value = self.name
        window.body.winfo_children.return_value = []
        window.open()
        self.assertEqual(window.active,self.name)
        window.reveal()
        self.assertEqual(window.draw.call_count,2)
        prior = Mock()
        window.body.winfo_children.return_value = [prior]
        (self.folder/"outcome"/"screen"/"after.html").unlink()
        window.open()
        prior.destroy.assert_called()
        self.assertEqual(window.draw.call_count,2)
        self.assertIsNone(window.active)
        window.show_button.configure.assert_called_with(state="disabled")
        self.assertIn("Результат скрыт",window.label.call_args_list[-2].args[1])

    def test_no_replacement_or_path_escape(self):
        second = self.store.new()
        self.assertNotEqual(second,self.name)
        self.store.reveal(second)
        self.assertIsNone(self.store.read(self.name)[1])
        with self.assertRaises(ValueError):
            self.store.read("../" + second)
        shutil.rmtree(self.folder)
        with self.assertRaises(ValueError):
            self.store.read(self.name)

    def controller(self):
        window = desktop.Window.__new__(desktop.Window)
        window.store, window.active = self.store, None
        window.body, window.picker, window.canvas = Mock(), Mock(), Mock()
        window.show_button, window.draw, window.label = Mock(), Mock(), Mock()
        window.body.winfo_children.return_value = []
        window.picker.get.return_value = ""
        def select(name):
            window.picker.get.return_value = name
        window.picker.set.side_effect = select
        return window

    def test_price_conflict_window_immediate_and_reopened(self):
        c = desktop.case
        for symbol, price in ((c.A, 68), (c.B, 65)):
            name = self.store.new()
            world = c._world("demo")
            rows = world["messages"][symbol]
            rows.append(dict(rows[-2], price=price+1, received_ms=c.Q+5000))
            w = self.controller()
            w.picker.set(name)
            w.open()
            w.draw.reset_mock()
            with patch.object(c, "_world", return_value=world) as provider:
                w.reveal()
                provider.assert_called_once()
            stamp = desktop.inventory(self.home)
            restart = self.controller()
            restart.store = desktop.Episodes(self.home)
            restart.picker.set(name)
            with patch.object(c, "_world", side_effect=AssertionError) as future:
                restart.open()
                with self.assertRaises(desktop.TapeConflict):
                    restart.store.reveal(name)
                future.assert_not_called()
            for window in (w, restart):
                window.draw.assert_not_called()
                self.assertIsNone(window.active)
                window.show_button.configure.assert_called_with(state="disabled")
                lines = [m.args[1] for m in window.label.call_args_list]
                self.assertIn(f"{symbol} · сделка №6 · событие +59999 мс", lines)
                self.assertIn(f"Цена {price} · получено +60000 мс", lines)
                self.assertIn(f"Цена {price+1} · получено +65000 мс", lines)
                self.assertIn("Результаты всех вариантов скрыты", str(lines))
            self.assertEqual(desktop.inventory(self.home), stamp)

    def test_price_conflict_needs_matching_seal_journal_and_replayed_prices(self):
        c = desktop.case
        world = c._world("demo")
        rows = world["messages"][c.A]
        rows.append(dict(rows[-2], price=69, received_ms=c.Q+4999))
        with patch.object(c, "_world", return_value=world), self.assertRaises(desktop.TapeConflict):
            self.store.reveal(self.name)
        anchor = self.seals / desktop.CONFLICT
        seal = self.store.disclosures / self.name / "refused"
        outcome = self.folder / "outcome" / "journal" / "trial" / "outcome.json"

        def hidden():
            with self.assertRaises((ValueError, OSError)) as caught:
                self.store.read(self.name)
            self.assertNotIsInstance(caught.exception, desktop.TapeConflict)
            kind, label = desktop._episode_status(self.store, self.name)
            self.assertEqual(kind, "failed")
            self.assertNotIn("конфликт цен", label)

        for p in (anchor, seal, outcome, self.seals/"plan", self.seals/desktop.START):
            original = p.read_bytes()
            p.unlink()
            hidden()
            p.write_bytes(original + b" ")
            hidden()
            p.write_bytes(original)
        raw = anchor.read_bytes()
        fake = raw.replace(b",69]", b",79]")
        self.assertNotEqual(raw, fake)
        anchor.write_bytes(fake)
        seal.write_bytes(desktop.confirmation(fake, desktop.START))
        hidden()

    def test_mark_conflict_and_interrupted_commit_are_not_price_refusals(self):
        c = desktop.case
        world = c._world("demo")
        rows = world["messages"][c.A]
        rows.append(dict(rows[-1], last_seq=5))
        with patch.object(c, "_world", return_value=world), self.assertRaises(ValueError):
            self.store.reveal(self.name)
        other = self.store.new()
        with patch.object(self.store, "_commit", side_effect=OSError), self.assertRaises(OSError):
            self.store.reveal(other)
        for n in (self.name, other):
            self.assertFalse((self.store.paths(n)[1]/desktop.CONFLICT).exists())
            with self.assertRaises(desktop.IncompleteSave):
                self.store.read(n)

    def test_partial_conflict_publication_never_unlocks_the_plan(self):
        c = desktop.case
        world = c._world("demo")
        rows = world["messages"][c.A]
        rows.append(dict(rows[-2], price=69, received_ms=c.Q+1))
        publish = desktop._publish_receipt

        def fail(path, raw):
            if path.name == "refused":
                raise OSError()
            publish(path, raw)

        with patch.object(c, "_world", return_value=world) as provider, \
                patch.object(desktop, "_publish_receipt", fail):
            with self.assertRaises(OSError):
                self.store.reveal(self.name)
            self.assertTrue((self.seals/desktop.CONFLICT).is_file())
            with self.assertRaisesRegex(ValueError, "Unfinished conflict"):
                desktop.Episodes(self.home).reveal(self.name)
            provider.assert_called_once()

    def test_held_level_order_survives_reopen_without_filling_the_gap(self):
        c = desktop.case
        prepare = c.prepare
        with patch.object(c, "prepare", lambda p: prepare(p, "held-b")):
            name = self.store.new()
        up = "Порядок наблюдений · сначала выше цели, затем ниже отмены"
        down = "Порядок наблюдений · сначала ниже отмены, затем выше цели"
        cases = [([91, 49, 65, 67, 63], up, 20000),
                 ([49, 91, 65, 67, 63], down, 20000),
                 ([71, 49, 92, 50, 63], down, 30000),
                 ([49, 78, 50, 67, 63], None, None),
                 ([91, None, 49, 67, 63], None, None),
                 ([71, None, 91, 49, 63], None, None)]
        for i, (prices, order, proof) in enumerate(cases):
            with self.subTest(prices=prices):
                store = desktop.Episodes(shutil.copytree(self.home, self.home.parent/f"path-{i}"))
                world = c._world("gap-b")
                rows = world["messages"][c.B]
                for row in rows:
                    if row.get("seq", 0):
                        row["price"] = prices[row["seq"]-1]
                rows[:] = [r for r in rows if r.get("price", 0) is not None]
                with patch.object(c, "_world", return_value=world):
                    store.reveal(name)
                stamp = desktop.inventory(store.home)
                with patch.object(c, "_world", side_effect=AssertionError):
                    _, _, before, report = desktop.Episodes(store.home).read(name)
                    account = report["single_case"]["values"]["A"]
                    self.assertIsNone(account["net"])
                    self.assertEqual([r["action"] for r in account["ledger"]], ["enter"])
                    card = desktop.content(before, report)[2][1][2]
                    screen = store.paths(name)[0]/"outcome"/"screen"
                    views = ["\n".join(card)]
                    for ext in ("html", "svg"):
                        self.assertNotIn("Порядок доказан", (screen/f"before.{ext}").read_text("utf8"))
                        views.append((screen/f"after.{ext}").read_text("utf8"))
                    for view in views:
                        self.assertIn("Уровни на проверенном участке · отмена 50 · цель 90", view)
                        self.assertIn("Это наблюдения. Продажи по уровням нет.", view)
                        if order:
                            self.assertIn(order, view)
                            self.assertIn(f"Порядок доказан +{proof} мс", view)
                            self.assertIn("Участок подтверждён +50500 мс", view)
                        else:
                            self.assertNotIn("Порядок доказан", view)
                            self.assertIn("После разрыва порядок неизвестен.", view)
                        if None in prices:
                            self.assertIn("Сделки №2 нет в записи", view)
                            self.assertNotIn("Первая цена ниже отмены · 49", view)
                        if i in (3, 5):
                            self.assertNotIn("Первая цена выше цели · 91", view)
                self.assertEqual(stamp, desktop.inventory(store.home))

    def test_held_level_order_waits_for_intervening_receipt_and_ignores_repeats(self):
        c = desktop.case
        tape = c._world("gap-b")["messages"][c.B]
        def show():
            return desktop._observed_prices(c.B, tape, c.D, 50, 90, partial=True, permission=c.D+100)
        rows = [r for r in tape if r["kind"] == "trade"]
        rows[1].update(price=90, received_ms=c.D+42000)
        rows[2].update(price=50)
        rows[3].update(price=49, received_ms=c.D+41000)
        rows[4].update(price=91)
        tape.append(dict(rows[1], received_ms=c.D+48000))
        tape.reverse()
        lines = show()
        self.assertIn("Порядок наблюдений · сначала ниже отмены, затем выше цели", lines)
        self.assertIn("Порядок доказан +42000 мс", lines)
        self.assertIn(desktop._DELIVERY_RULE, lines)
        self.assertEqual(sum(s.startswith("Касание") for s in lines), 2)
        rows[3]["price"] = 50
        self.assertNotIn("Порядок доказан", str(show()))

    def test_held_level_order_uses_sequence_for_tied_events(self):
        c = desktop.case
        tape = c._world("gap-b")["messages"][c.B]
        tape[2]["price"] = 91
        tape[2]["received_ms"] = c.D+10100
        tape[4].update(event_ms=c.D+9999, price=49, received_ms=c.D+10000)
        tape[3]["last_seq"] = 2
        lines = desktop._observed_prices(c.B, tape, c.D, 50, 90, partial=True, permission=c.D+10000)
        self.assertIn("События в одну миллисекунду · порядок по номерам сделок", lines)
        self.assertIn("Порядок наблюдений · сначала выше цели, затем ниже отмены", lines)
        self.assertIn("Порядок доказан +10100 мс", lines)
        self.assertIn("Сделка выше цели произошла до подтверждения входа", lines)

    def test_held_verified_prefix_survives_reopen_and_export(self):
        c = desktop.case
        prepare = c.prepare
        with patch.object(c, "prepare", lambda p: prepare(p, "held-b")):
            name = self.store.new()
        variants = ("demo", "gap-b", "missing", "mid-gap-b")
        stores = [self.store] + [desktop.Episodes(shutil.copytree(self.home, self.home.parent/k))
                                 for k in variants[1:]]
        for store, mode in zip(stores, variants, strict=True):
            world = c._world("demo" if mode == "missing" else mode)
            if mode == "missing":
                self.assertEqual(world["messages"][c.B].pop(-2)["seq"], 6)
            with patch.object(c, "_world", return_value=world):
                store.reveal(name)
        stamp = desktop.inventory(self.home.parent)
        with patch.object(c, "_world", side_effect=AssertionError):
            for store, mode in zip(stores, variants, strict=True):
                _, _, before, report = desktop.Episodes(store.home).read(name)
                cards = desktop.content(before, report)[2]
                self.assertNotIn("Минимум проверенного участка", str(cards[0]))
                self.assertIsNone(cards[1][-1])
                screen = store.paths(name)[0]/"outcome"/"screen"
                views = ["\n".join(cards[1][2])]
                for ext in ("html", "svg"):
                    self.assertNotIn("Минимум проверенного участка",
                                     (screen/f"before.{ext}").read_text("utf8"))
                    views.append((screen/f"after.{ext}").read_text("utf8"))
                for view in views:
                    self.assertIn("Счёт 93 на +50000 мс", view)
                    if mode == "demo":
                        self.assertIn("Минимум наблюдений 63", view)
                        self.assertNotIn("Минимум проверенного участка", view)
                        continue
                    point, low, n = (10000, 71, 1) if mode == "mid-gap-b" else (50000, 63, 5)
                    self.assertIn(f"Проверено до +{point} мс · сделок после решения {n}", view)
                    self.assertIn(f"Минимум проверенного участка {low} · сделка №{n}", view)
                    self.assertIn(f"Событие +{point-1} мс · получено +{point} мс", view)
                    self.assertIn(f"Участок подтверждён +{point+500} мс", view)
                    self.assertIn(f"Минимум всей минуты неизвестен, не выше {low}", view)
                    self.assertNotIn("Минимум наблюдений 63", view)
                    reason = ("Нет отметки полноты на +60000 мс" if mode == "gap-b"
                              else f"Сделки №{n+1} нет в записи")
                    self.assertIn(reason, view)
        self.assertEqual(stamp, desktop.inventory(self.home.parent))

    def test_retrospective_prefix_waits_for_every_receipt(self):
        c = desktop.case
        def show(rows):
            return desktop._observed_prices(c.B, rows, c.D, 50, 90, partial=True)
        tape = c._world("gap-b")["messages"][c.B]
        trade = next(r for r in tape if r.get("seq") == 2)
        trade.update(price=41, received_ms=c.D+52000)
        tape.extend([dict(trade, received_ms=c.D+54000), dict(tape[-1], received_ms=c.D+55500)])
        lines = show(tape[::-1])
        self.assertIn("Минимум проверенного участка 41 · сделка №2", lines)
        self.assertIn("Событие +19999 мс · получено +52000 мс", lines)
        self.assertIn("Участок подтверждён +52000 мс", lines)
        self.assertNotIn("Минимум проверенного участка", str(show(tape+[dict(trade, price=43)])))
        self.assertNotIn("Минимум проверенного участка", str(show([r for r in tape if r.get("seq") != 1])))
        self.assertNotIn("Минимум проверенного участка", str(desktop._observed_prices(c.B, tape, c.D, 50)))

    def _held_profiles(self, mode, symbol, variants):
        c = desktop.case
        prepare = c.prepare
        with patch.object(c, "prepare", lambda p: prepare(p, mode)):
            name = self.store.new()
        profiles = [self.store] + [desktop.Episodes(shutil.copytree(
            self.home, self.home.parent / f"variant-{i}")) for i in range(1, len(variants))]
        for store, (kind, edits) in zip(profiles, variants, strict=True):
            world = c._world(kind)
            if edits:
                trade = world["messages"][symbol][-2]
                self.assertEqual(trade["kind"], "trade")
                trade.update(edits)
            with patch.object(c, "_world", return_value=world):
                store.reveal(name)
        return name, profiles

    def test_held_quote_conflict_both_directions_and_gap(self):
        c = desktop.case
        name, (a, b, gap, same) = self._held_profiles("held-b", c.B, [
            ("demo", {}), ("demo", {"price": 80}), ("gap-b", {}), ("demo", {})])
        stamp = desktop.inventory(self.home.parent)
        with patch.object(c, "_world", side_effect=AssertionError):
            self.assertEqual(desktop._compare_episode(a, same, name)[0], "match")
            for s, price in ((a, 65), (b, 80), (gap, None)):
                _, _, _, report = s.read(name)
                account = report["single_case"]["values"]["A"]
                self.assertIsNone(account["net"])
                grid = account["valuation"]
                self.assertEqual(grid["drawdown"]["lower"], 9)
                node = [n for n in grid["nodes"] if n["equity"] is not None][-1]
                self.assertEqual((node["at_ms"]-c.D, node["equity"]), (50000, 93))
                self.assertEqual(node["marks"][0]["value"], 63)
                self.assertEqual(report["held_quotes"]["A"][1:], (59999+c.D if price else None, 30, 1))
            for first, second, x, y in ((a, b, 65, 80), (b, a, 80, 65),
                                        (a, gap, 65, None), (gap, a, None, 65)):
                w = self.controller()
                w.store = first
                w.picker.set(name)
                with patch("tkinter.filedialog.askdirectory", return_value=str(second.home.resolve())):
                    w.open()
                    key = w.draw.call_args.args[:2]
                    w.compare_copy(name, *key)
                    msg = w.label.call_args_list[-2].args[1]
                    self.assertIn("Один план, разные исходы", msg)
                    self.assertIn("Лидер оборота · TEST-B#1", msg)
                    self.assertIn("Чистый итог неизвестен", msg)
                    self.assertNotIn(c.A, msg)
                    self.assertEqual(msg.count("Свободно 30 · комиссия за вход 1"), 2)
                    for label, value in (("Текущая", x), ("Вторая", y)):
                        expected = (f"Цена {value} подтверждена +60500 мс · продажи нет · событие +59999 мс"
                                    if value else "При запрете цена выхода также не доказана к +65000 мс")
                        self.assertIn(f"{label} · {expected}", msg)
                    self.assertEqual(msg.count("событие +59999 мс"), int(bool(x))+int(bool(y)))
                    w.open()
                    self.assertEqual(w.draw.call_args.args[:2], key)
        self.assertEqual(stamp, desktop.inventory(self.home.parent))

    def test_held_local_same_price_different_event_or_proof(self):
        c = desktop.case
        name, (a, earlier, later) = self._held_profiles("held", c.A, [
            ("demo", {}), ("demo", {"event_ms": c.Q-2}), ("demo", {"received_ms": c.Q+750})])
        for other, token in ((earlier, "событие +59998 мс"), (later, "подтверждена +60750 мс")):
            status, msg = desktop._compare_episode(a, other, name)
            self.assertEqual(status, "conflict")
            self.assertIn(c.A, msg)
            self.assertNotIn(c.B, msg)
            self.assertIn(token, msg)
            self.assertEqual(msg.count("Цена 68"), 2)
            self.assertEqual(msg.count("Свободно 40"), 2)
            self.assertIn("событие +59999 мс", msg)

    def test_transfer_verified_versions_in_dialog_and_return(self):
        # Start with a real format-1 plan, then publish two copies of one outcome.
        with patch.object(desktop, "_desktop_export", desktop.case.export):
            name = self.store.new()
            modern = desktop.Episodes(shutil.copytree(self.home, self.home.parent/"modern"))
            old = self.store.reveal(name)
        self.assertEqual(modern.reveal(name), old)
        stamp = desktop.inventory(self.home.parent)
        for first, second, a, b in ((self.store, modern, 1, 39), (modern, self.store, 39, 1)):
            w = self.controller()
            w.store = first
            w.picker.set(name)
            with patch.object(desktop.case, "_world", side_effect=AssertionError), patch(
                    "tkinter.filedialog.askdirectory", return_value=str(second.home.resolve())):
                w.open()
                pin, result = w.draw.call_args.args[:2]
                w.compare_copy(name, pin, result)
                text = w.label.call_args_list[-2].args[1]
                self.assertIn("Коды плана и исхода совпадают", text)
                self.assertIn(f"Текущая · выпуск {a} ", text)
                self.assertIn(f"Вторая · выпуск {b}", text)
                self.assertIn("HTML и SVG исхода различаются", text)
                self.assertNotIn("времени запрета", text)
                self.assertIsNone(w.active)
                w.open()
                self.assertEqual(w.draw.call_args.args[:2], (pin, result))
        self.assertEqual(stamp, desktop.inventory(self.home.parent))

    def test_transfer_compare_page_content_independently(self):
        def report(version, html, svg):
            return dict(saved_outcome=dict(version=version, files={"after.html": html, "after.svg": svg}))
        a = report(32, "a", "b")
        for html, svg, expected in (("a", "b", "HTML и SVG исхода совпадают"),
                                    ("x", "b", "HTML исхода различается, SVG совпадает"),
                                    ("a", "y", "SVG исхода различается, HTML совпадает"),
                                    ("x", "y", "HTML и SVG исхода различаются")):
            b = report(33, html, svg)
            self.assertIn(expected, desktop._matching_outcomes(a, b))
        a["verified_holds"] = b["verified_holds"] = {"A": True}
        self.assertIn("В текущей папке", desktop._matching_outcomes(a, b))
        self.assertIn("Во второй папке", desktop._matching_outcomes(b, a))

    def test_transfer_changed_receipt_during_check_is_unverified(self):
        self.store.reveal(self.name)
        other = desktop.Episodes(shutil.copytree(self.home, self.home.parent/"copy"))
        page = other.paths(self.name)[0]/"outcome"/"screen"
        original = desktop._desktop_export

        def changed(*args, check=None):
            answer = original(*args, check=check)
            if check == page:
                receipt = page/"receipts.json"
                receipt.write_bytes(receipt.read_bytes() + b" ")
            return answer

        with patch.object(desktop, "_desktop_export", changed):
            kind, message = desktop._compare_episode(self.store, other, self.name)
        self.assertEqual(kind, "unchecked")
        self.assertNotIn("совпадают", message)

    def test_copy_check_rejects_partial_data_and_preserves_hidden_plan(self):
        compare = desktop._compare_episode
        other = desktop.Episodes(self.home.parent / "copy")
        other.home.mkdir()
        self.assertEqual(compare(self.store, other, self.name)[0], "absent")
        self.assertEqual(compare(self.store, self.store, self.name)[0], "unchecked")
        shutil.copytree(self.home, other.home, dirs_exist_ok=True)
        self.store.reveal(self.name)
        stamp = desktop.inventory(other.home)
        with patch.object(desktop.case, "_world", side_effect=AssertionError) as future:
            self.assertEqual(compare(self.store, other, self.name)[0], "pending")
            self.assertEqual(compare(other, self.store, self.name)[0], "pending")
            future.assert_not_called()
        self.assertEqual(desktop.inventory(other.home), stamp)
        other.reveal(self.name)
        self.assertEqual(compare(self.store, other, self.name)[0], "match")
        other.paths(self.name)[1].joinpath("outcome").unlink()
        self.assertEqual(compare(self.store, other, self.name)[0], "unchecked")

    def test_compare_full_values_even_when_short_labels_match(self):
        other = desktop.Episodes(self.home.parent / "copy")
        shutil.copytree(self.home, other.home)
        first, second = "1"*63+"a", "1"*63+"b"
        with patch.object(self.store, "read", return_value=(first, first)), \
                patch.object(other, "read") as read:
            for pair in ((second, first), (first, second)):
                read.return_value = pair
                status, message = desktop._compare_episode(self.store, other, self.name)
                self.assertEqual(status, "conflict")
                if pair[0] == first:
                    self.assertIn(first, message)
                    self.assertIn(second, message)
            read.reset_mock()
            status, _ = desktop._compare_episode(self.store, other, self.name, displayed=(first, second))
            self.assertEqual(status, "unchecked")
            read.assert_not_called()

    def mixed_copies(self, symbol, worlds):
        name = self.mixed_plan(symbol)
        stores = []
        for i, world in enumerate(worlds):
            home = shutil.copytree(self.home, self.home.parent/f"variant{i}")
            store = desktop.Episodes(home)
            with patch.object(desktop.case, "_world", return_value=world):
                store.reveal(name)
            stores.append(store)
        return name, stores

    def test_mixed_copies_window_reverses_both_sides_and_reopens_current(self):
        c = desktop.case
        changed = c._world("demo")
        changed["messages"][c.A][-2]["price"] = 61
        changed["messages"][c.B][-2]["price"] = 1
        name, stores = self.mixed_copies(c.B, [c._world("demo"), changed])
        settled = ("67 · свободно 107 · комиссии 2 · чистыми +6",
                   "60 · свободно 100 · комиссии 2 · чистыми -1")
        conditional = ("30 или 94 · цена выхода 65", "точно 30 · цена выхода 1")
        stamp = desktop.inventory(self.home.parent)
        codes = [store.read(name)[1] for store in stores]
        for i, j in ((0, 1), (1, 0)):
            w = self.controller()
            w.store = stores[i]
            w.picker.set(name)
            with patch.object(c, "_world", side_effect=AssertionError) as future, patch(
                    "tkinter.filedialog.askdirectory", return_value=str(stores[j].home.resolve())):
                w.open()
                pin, result = w.draw.call_args.args[:2]
                w.compare_copy(name, pin, result)
                msg = w.label.call_args_list[-2].args[1]
                self.assertIn("Енот · TEST-A#1 · продажа подтверждена", msg)
                self.assertIn("Лидер оборота · TEST-B#1 · продажа не доказана · чистый итог неизвестен", msg)
                for side, k in (("Текущая", i), ("Вторая", j)):
                    self.assertIn(f"{side} · зачислено {settled[k]}", msg)
                    self.assertIn(f"{side} · свободно {conditional[k]} подтверждена +60500 мс · комиссии 1 или 2", msg)
                self.assertIn("Текущий исход · " + codes[i], msg)
                self.assertIn("Во второй папке · " + codes[j], msg)
                self.assertIsNone(w.active)
                w.open()
                self.assertEqual(w.draw.call_args.args[:2], (pin, result))
                future.assert_not_called()
        left, right = [store.read(name)[3] for store in stores]
        right["snapshot_exit_evidence"]["roles"]["local"]["net"] = 999
        msg = desktop._copy_differences(left, right)
        self.assertIn("Енот · Недостаточно данных", msg)
        self.assertNotIn("999", msg)
        self.assertIn("Вторая · свободно точно 30", msg)
        self.assertEqual(stamp, desktop.inventory(self.home.parent))

    def test_mixed_copies_mirror_missing_price_and_break_even(self):
        c = desktop.case
        even = c._world("demo")
        even["messages"][c.B][-2]["price"] = 72
        name, stores = self.mixed_copies(c.A, [c._world("demo"), c._world("gap-b"), even])
        paid = "продажа подтверждена · зачислено 64 · свободно 94 · комиссии 2 · чистыми -7"
        missing = ("продажа не доказана · свободно не ниже 30, верх неизвестен · "
                   "цена выхода не подтверждена · допуск подтверждён +60100 мс · "
                   "комиссии 1 или 2 · чистый итог неизвестен")
        for i, j, a, b in ((0, 1, paid, missing), (1, 0, missing, paid)):
            status, msg = desktop._compare_episode(stores[i], stores[j], name)
            self.assertEqual(status, "conflict")
            self.assertIn("Лидер оборота · TEST-B#1", msg)
            self.assertNotIn("TEST-A#1", msg)
            self.assertIn("Текущая · " + a, msg)
            self.assertIn("Вторая · " + b, msg)
        status, msg = desktop._compare_episode(stores[0], stores[2], name)
        self.assertEqual(status, "conflict")
        self.assertIn("Вторая · зачислено 71 · свободно 101 · комиссии 2 · чистыми 0", msg)
        self.assertIn("цена выхода 72 подтверждена +60500 мс · зачисление +60500 мс", msg)
        self.assertNotIn("TEST-A#1", msg)

    def test_unconfirmed_copy_dialog_names_both_sides_and_reopens_current(self):
        c = desktop.case
        prepare = c.prepare
        with patch.object(c, "prepare", lambda p: prepare(p, "unconfirmed")):
            name = self.store.new()
        stores = [self.store] + [desktop.Episodes(shutil.copytree(self.home, self.home.parent/t))
                                 for t in ("two", "gap")]
        codes = []
        for store, price in zip(stores, (1, 2, None), strict=True):
            world = c._world("demo" if price else "gap-b")
            if price:
                world["messages"][c.B][-2]["price"] = price
            with patch.object(c, "_world", return_value=world):
                codes.append(store.reveal(name))
        descriptions = ["точно 30 · цена выхода 1 подтверждена +60500 мс",
                        "30 или 31 · цена выхода 2 подтверждена +60500 мс",
                        "не ниже 30, верх неизвестен · цена выхода не подтверждена"]
        stamp = desktop.inventory(self.home.parent)
        for i, j in ((0, 1), (1, 0), (0, 2), (2, 0)):
            w = self.controller()
            w.store = stores[i]
            w.picker.set(name)
            with patch.object(c, "_world", side_effect=AssertionError) as future, patch(
                    "tkinter.filedialog.askdirectory", return_value=str(stores[j].home.resolve())):
                w.open()
                pin, result = w.draw.call_args.args[:2]
                w.compare_copy(name, pin, result)
                message = w.label.call_args_list[-2].args[1]
                self.assertIn("Лидер оборота · TEST-B#1", message)
                self.assertNotIn("TEST-A#1", message)
                self.assertIn("Факт продажи и чистый итог неизвестны", message)
                self.assertIn("Текущая · свободно " + descriptions[i], message)
                self.assertIn("Вторая · свободно " + descriptions[j], message)
                self.assertIn("Текущий исход · " + codes[i], message)
                self.assertIn("Во второй папке · " + codes[j], message)
                self.assertIsNone(w.active)
                w.open()
                self.assertEqual(w.draw.call_args.args[:2], (pin, result))
                future.assert_not_called()
        self.assertEqual(stamp, desktop.inventory(self.home.parent))

    def test_conditional_cash_is_discrete_and_identical_facts_do_not_resolve_conflict(self):
        c = desktop.case
        prepare = c.prepare
        with patch.object(c, "prepare", lambda p: prepare(p, "unconfirmed")):
            name = self.store.new()
        copies = [desktop.Episodes(shutil.copytree(self.home, self.home.parent/f"other{i}"))
                  for i in range(3)]
        self.store.reveal(name)
        for i, other in enumerate(copies):
            world = c._world("demo")
            tape = world["messages"][c.A]
            if i == 0:
                tape[-2]["price"] = 1
            elif i == 1:
                tape[-1]["received_ms"] += 1
            else:
                tape[2]["price"] += 1
            with patch.object(c, "_world", return_value=world):
                other.reveal(name)
            status, msg = desktop._compare_episode(self.store, other, name)
            self.assertEqual(status, "conflict")
            self.assertIn("Сохраните обе копии", msg)
            self.assertNotIn("Лидер оборота", msg)
            if i == 2:
                self.assertIn("Записи исхода различаются", msg)
                self.assertNotIn("Текущая ·", msg)
                continue
            self.assertIn("Енот · TEST-A#1", msg)
            self.assertIn("Текущая · свободно 40 или 107 · цена выхода 68 подтверждена +60500 мс", msg)
            if i == 0:
                self.assertIn("Вторая · свободно точно 40", msg)
            else:
                self.assertIn("Вторая · свободно 40 или 107 · цена выхода 68 подтверждена +60501 мс", msg)
        report = self.store.read(name)[3]
        other = copies[0].read(name)[3]
        other["snapshot_exit_evidence"]["roles"]["local"]["cash"] = None
        self.assertIn("Недостаточно", desktop._copy_differences(report, other))

    def test_closed_credit_copy_reopens_and_distinguishes_availability(self):
        c = desktop.case
        a = self.store
        b, same = [desktop.Episodes(shutil.copytree(self.home, self.home.parent / label))
                   for label in ("delayed", "repeat")]
        for store, offset in ((a, 60500), (b, 62000), (same, 60500)):
            world = c._world("demo")
            world["messages"][c.B][-1]["received_ms"] = c.D + offset
            with patch.object(c, "_world", return_value=world):
                store.reveal(self.name)
        stamp = desktop.inventory(self.home.parent)
        with patch.object(c, "_world", side_effect=AssertionError):
            for x, y in ((a, same), (same, a)):
                status, text = desktop._compare_episode(x, y, self.name)
                self.assertEqual(status, "match")
                self.assertNotIn("Зачисление", text)
            for x, y, tx, ty in ((a, b, 60500, 62000), (b, a, 62000, 60500)):
                w = self.controller()
                w.store = x
                w.picker.set(self.name)
                with patch("tkinter.filedialog.askdirectory", return_value=str(y.home.resolve())):
                    w.open()
                    key = w.draw.call_args.args[:2]
                    w.compare_copy(self.name, *key)
                    msg = w.label.call_args_list[-2].args[1]
                    self.assertIn("Лидер оборота · TEST-B#1 · продажа подтверждена", msg)
                    self.assertNotIn(c.A, msg)
                    self.assertNotIn("Полный отказ", msg)
                    self.assertNotIn("итоги и границы", msg)
                    earlier = "В текущей" if tx < ty else "Во второй"
                    self.assertIn(f"{earlier} копии сумма 64 доступна на 1500 мс раньше.", msg)
                    for store, side, offset in ((x, "Текущая", tx), (y, "Вторая", ty)):
                        _, code, _, report = store.read(self.name)
                        self.assertIn(code, msg)
                        acct = report["single_case"]["values"]["A"]
                        sale, = [r for r in acct["ledger"] if r["action"] == "exit"]
                        self.assertEqual((sale["at_ms"]-c.D, sale["before"], sale["after"]), (offset, 30, 94))
                        self.assertEqual((acct["net"], acct["valuation"]["drawdown"]["exact"]), (-7, 9))
                        self.assertIn(f"{side} · цена 65 подтверждена +{offset} мс · допуск +60100 мс\n"
                                      f"Зачисление +{offset} мс · свободно 30 → 94 · комиссия выхода 1", msg)
                    w.open()
                    self.assertEqual(w.draw.call_args.args[:2], key)
        self.assertEqual(stamp, desktop.inventory(self.home.parent))

    def test_credit_copy_permission_gates_earlier_price_and_tied_proof(self):
        c = desktop.case
        with self.delayed_stop(60999):
            name = self.store.new()
        other = desktop.Episodes(shutil.copytree(self.home, self.home.parent / "tie"))
        for store, delay in ((self.store, 500), (other, 999)):
            world = c._world("demo")
            world["messages"][c.A][-1]["received_ms"] = c.Q + delay
            with patch.object(c, "_world", return_value=world):
                store.reveal(name)
        status, msg = desktop._compare_episode(self.store, other, name)
        self.assertEqual(status, "conflict")
        self.assertIn("Текущая · цена 68 подтверждена +60500 мс · допуск +60999 мс", msg)
        self.assertIn("Вторая · цена 68 подтверждена +60999 мс · допуск +60999 мс", msg)
        self.assertEqual(msg.count("Зачисление +60999 мс · свободно 40 → 107"), 2)
        self.assertNotIn("раньше", msg)
        self.assertNotIn(c.B, msg)
        _, _, _, report = other.read(name)
        check, = [r for r in report["credit_checks"] if r["uid"] == c.A]
        check["earliest_credit_ms"] += 1
        msg = desktop._copy_differences(self.store.read(name)[3], report)
        self.assertIn("недостаточно данных для сверки зачисления", msg)
        self.assertNotIn("Зачисление", msg)

    def test_closed_credit_copy_zero_proceeds_and_different_net(self):
        c = desktop.case
        other = desktop.Episodes(shutil.copytree(self.home, self.home.parent / "zero"))
        self.store.reveal(self.name)
        world = c._world("demo")
        world["messages"][c.A][-2]["price"] = 1
        world["messages"][c.A][-1]["received_ms"] = c.Q + 5000
        with patch.object(c, "_world", return_value=world):
            other.reveal(self.name)
        status, msg = desktop._compare_episode(self.store, other, self.name)
        self.assertEqual(status, "conflict")
        self.assertIn("Вторая · цена 1 подтверждена +65000 мс", msg)
        self.assertIn("Зачисление +65000 мс · свободно 40 → 40", msg)
        self.assertNotIn("раньше", msg)
        self.assertIn("Вторая · чистыми -61", msg)
        self.assertNotIn(c.B, msg)

    def test_equal_net_copy_dialog_explains_drawdown_and_reopens_current(self):
        c = desktop.case
        other = desktop.Episodes(shutil.copytree(self.home, self.home.parent / "flat"))
        for store, value in ((self.store, 30), (other, 70)):
            world = c._world("even")
            world["messages"][c.B][4]["price"] = value
            with patch.object(c, "_world", return_value=world):
                store.reveal(self.name)
        stamp = desktop.inventory(self.home.parent)
        for first, second, x, y in ((self.store, other, 41, 1), (other, self.store, 1, 41)):
            w = self.controller()
            w.store = first
            w.picker.set(self.name)
            with patch.object(c, "_world", side_effect=AssertionError) as future, patch(
                    "tkinter.filedialog.askdirectory", return_value=str(second.home.resolve())):
                w.open()
                pin, result = w.draw.call_args.args[:2]
                w.compare_copy(self.name, pin, result)
                message = w.label.call_args_list[-2].args[1]
                self.assertIn("Лидер оборота", message)
                self.assertIn(f"Текущая · чистыми 0 · Просадка {x} ·", message)
                self.assertIn(f"Вторая · чистыми 0 · Просадка {y} ·", message)
                self.assertNotIn("Полный отказ", message)
                self.assertIn("Сверка не определяет", w.label.call_args.args[1])
                self.assertIsNone(w.active)
                w.open()
                self.assertEqual(w.draw.call_args.args[:2], (pin, result))
                future.assert_not_called()
        self.assertEqual(desktop.inventory(self.home.parent), stamp)

    def test_copy_labels_explain_intrastep_and_unknown_results(self):
        value = dict(state="closed", net=0, valuation=dict(
            drawdown=dict(exact=9, lower=9, upper=9), intrastep=dict(lower=22)))
        self.assertIn("между шагами ≥ 22", desktop._copy_value(value))
        value.update(state="missing_exit", net=None, valuation=dict(
            drawdown=dict(exact=None, lower=1, upper=None)))
        self.assertEqual(desktop._copy_value(value),
                         "итог неизвестен · Просадка от 1 · верх неизвестен · нет цены выхода")
        self.assertIn("Недостаточно", desktop._copy_differences({"single_case": None}, None))

    def test_copy_dialog_distinguishes_outcomes_without_writes(self):
        other = desktop.Episodes(self.home.parent / "copy")
        shutil.copytree(self.home, other.home)
        self.store.reveal(self.name)
        c = desktop.case
        with patch.object(c, "_world", return_value=c._world("gap")):
            different = other.reveal(self.name)
        w = self.controller()
        w.picker.set(self.name)
        w.open()
        pin, result = w.draw.call_args.args[:2]
        stamp = desktop.inventory(self.home.parent)
        with patch("tkinter.filedialog.askdirectory") as choose, \
                patch.object(c, "_world", side_effect=AssertionError) as future:
            choose.return_value = ""
            w.compare_copy(self.name, pin, result)
            self.assertEqual(w.active, self.name)
            choose.return_value = str(other.home.resolve())
            w.compare_copy(self.name, pin, result)
            self.assertIsNone(w.active)
            self.assertIsNone(w.shown_pin)
            w.show_button.configure.assert_called_with(state="disabled")
            lines = str(w.label.call_args_list)
            for text in ("разные исходы", result, different):
                self.assertIn(text, lines)
            w.compare_copy(self.name, pin, result)
            self.assertEqual(choose.call_count, 2)
            future.assert_not_called()
        self.assertEqual(stamp, desktop.inventory(self.home.parent))

    def held_plan(self, unclear, held):
        c = desktop.case
        rows = [dict(kind="unclear", source=c.SOURCE, seq=1, uid=unclear,
                     effective_ms=c.D+30000, got_ms=c.D+30100),
                dict(kind="stop_exit", source=c.SOURCE, seq=2, uid=held,
                     effective_ms=c.D+40000, got_ms=c.D+40100),
                dict(kind="mark", source=c.SOURCE, through_ms=c.Q, last=2, got_ms=c.Q+100)]
        with self.listing_prefix(rows):
            return self.store.new()

    def test_held_restart_counts_once_and_preserves_unclear_peer(self):
        c = desktop.case
        expected = {}
        for unclear, held, role, amount in ((c.A, c.B, "A", 30), (c.B, c.A, "local", 40)):
            name = self.held_plan(unclear, held)
            expected[name] = (unclear, held, role)
            self.assertEqual(desktop._episode_status(self.store, name)[0], "plan")
            self.store.reveal(name)
            alert = f"Открыта 1 ед. {held}. Свободно {amount}. Комиссия за вход 1. Чистый итог неизвестен."
            screen = self.store.paths(name)[0]/"outcome"/"screen"
            views = ["\n".join(self.rendered(name))]
            for ext in ("html", "svg"):
                before = (screen/("before."+ext)).read_text("utf8")
                self.assertNotIn(alert, before)
                self.assertNotIn("Запрет выхода с +40000 мс", before)
                views.append((screen/("after."+ext)).read_text("utf8"))
            for view in views:
                self.assertIn(alert, view)
                self.assertNotIn(f"Открыта 1 ед. {unclear}", view)
                self.assertIn(f"{held} · Запрет выхода с +40000 мс", view)
                self.assertIn("Сообщение получено +40100 мс", view)
                self.assertIn("Итог запрета подтверждён +60100 мс", view)
                self.assertIn("Продажи и зачисления нет", view)
                self.assertIn("Разница чистых итогов неизвестна", view)
                self.assertNotIn("разрешён · разница чистых итогов", view)
        control = self.mixed_record(c.A, c._world("demo"))
        stamp = desktop.inventory(self.home)
        w = self.controller()
        w.store = desktop.Episodes(self.home)
        w.tk = Mock()
        with patch.object(c, "_world", side_effect=AssertionError):
            w.overview()
            for _ in range(4):
                w.body.after.call_args.args[1]()
            summary = w.label.return_value.configure.call_args.kwargs["text"]
            self.assertIn("открыто 2 · неизвестно 1", summary)
            self.assertIn("План 1", summary)
            buttons = {b.kwargs["text"].split()[0]: b.kwargs for b in w.tk.Button.call_args_list}
            self.assertEqual(buttons[control]["fg"], desktop.NAVY)
            for name, (unclear, held, role) in expected.items():
                row = buttons[name]
                self.assertEqual(row["fg"], "#a63521")
                self.assertIn(f"Открыто · {c.NAMES[role]} / {held}", row["text"])
                self.assertIn("неясен охват · " + unclear, row["text"])
        self.assertEqual(stamp, desktop.inventory(self.home))

    def test_held_restart_missing_quote_and_disputed_proof(self):
        c = desktop.case
        name = self.held_plan(c.B, c.A)
        with patch.object(c, "_world", return_value=c._world("gap-b")):
            result = self.store.reveal(name)
        self.assertEqual(desktop._episode_status(self.store, name)[0], "open")
        stage = self.store.paths(name)[0]/"outcome"
        report = self.store.read(name)[3]
        self.assertEqual(set(report["verified_holds"]), {"local"})
        self.assertNotIn("Если выход TEST-B#1 разрешён", str(report["mixed_exit"]))
        self.assertIn("Если выход TEST-B#1 запрещён", str(report["mixed_exit"]))
        branch = next(iter(report["exit_facts"]["branches"].values()))
        branch["local"]["fees"] += 1
        with self.assertRaises(ValueError):
            desktop._verified_holds(stage/"journal", result, report)
        for ext in ("html", "svg"):
            page = stage/"screen"/("after."+ext)
            raw = page.read_bytes()
            page.write_bytes(raw.replace(b"+40100", b"+40101", 1))
            self.assertEqual(desktop._episode_status(self.store, name)[0], "failed")
            page.write_bytes(raw)
        self.assertEqual(desktop._episode_status(self.store, name)[0], "open")

    def test_held_restart_copy_only_peer_differs(self):
        c = desktop.case
        name = self.held_plan(c.A, c.B)
        other = desktop.Episodes(shutil.copytree(self.home, self.home.parent/"other"))
        self.store.reveal(name)
        world = c._world("demo")
        world["messages"][c.A][-2]["price"] = 1
        with patch.object(c, "_world", return_value=world):
            other.reveal(name)
        for left, right in ((self.store, other), (other, self.store)):
            status, msg = desktop._compare_episode(left, right, name)
            self.assertEqual(status, "conflict")
            self.assertNotIn("Недостаточно данных", msg)
            self.assertNotIn(c.B, msg)
            self.assertIn("свободно точно 40", msg)
            self.assertIn("свободно 40 или 107", msg)
            self.assertIn("продажа не доказана", msg)

    def test_held_restart_last_permitted_millisecond(self):
        c = desktop.case
        for delay in (60999, 61000, 61001):
            rows = [dict(kind="unclear", source=c.SOURCE, seq=1, uid=c.A,
                         effective_ms=c.D+30000, got_ms=c.D+30100),
                    dict(kind="mark", source=c.SOURCE, through_ms=c.Q, last=2, got_ms=c.Q+100),
                    dict(kind="stop_exit", source=c.SOURCE, seq=2, uid=c.B,
                         effective_ms=c.D+40000, got_ms=c.D+delay)]
            with self.listing_prefix(rows):
                if delay > 61000:
                    with patch.object(c, "_world", side_effect=AssertionError), self.assertRaises(desktop.LateListing):
                        self.store.new()
                    continue
                name = self.store.new()
            self.store.reveal(name)
            with patch.object(c, "_world", side_effect=AssertionError):
                restart = desktop.Episodes(self.home)
                self.assertEqual(desktop._episode_status(restart, name)[0], "open")
                notes = restart.read(name)[3]["verified_holds"]["A"][1]
                self.assertIn(f"Итог запрета подтверждён +{delay} мс", notes)
                self.assertIn(f"Сообщение получено +{delay} мс", notes[1])

    def test_overview_does_not_reveal_or_guess_outcome(self):
        stamp = desktop.inventory(self.home)
        with patch.object(desktop.case, "_world", side_effect=AssertionError) as future:
            self.assertEqual(desktop._episode_status(self.store, self.name)[0], "plan")
            future.assert_not_called()
        self.assertEqual(stamp, desktop.inventory(self.home))
        c = desktop.case
        prepare = c.prepare
        for mode, world, kind, labels in (
                ("held", "demo", "open", ("Енот", c.A)),
                ("held-b", "demo", "open", ("Лидер оборота", c.B)),
                ("held", "gap-b", "open", (c.A, "Неизвестно", c.B)),
                ("normal", "gap", "unknown", (c.A,)),
                ("unconfirmed", "demo", "unknown", ("не подтверждён",)),
                ("normal", "demo", "closed", ("Закрыто",))):
            with self.subTest(mode=mode, world=world):
                with patch.object(c, "prepare", lambda p: prepare(p, mode)):
                    name = self.store.new()
                with patch.object(c, "_world", return_value=c._world(world)):
                    self.store.reveal(name)
                with patch.object(c, "_world", side_effect=AssertionError) as future:
                    status, text = desktop._episode_status(self.store, name)
                    future.assert_not_called()
                self.assertEqual(status, kind)
                for label in labels:
                    self.assertIn(label, text)

    def test_overview_isolates_error_and_hides_unverified_content(self):
        for err, status in ((desktop.QuoteMismatch(self.name, []), "none"),
                            (desktop.ExpiredIdea(self.name, []), "none"),
                            (desktop.IncompleteSave(), "failed"),
                            (desktop.RegistrationMismatch(), "failed"),
                            (PermissionError("private"), "failed"),
                            (ValueError("private"), "failed")):
            with patch.object(self.store, "read", side_effect=err):
                kind, text = desktop._episode_status(self.store, self.name)
                self.assertEqual(kind, status)
                self.assertNotIn("private", text)
                if kind == "failed":
                    self.assertIn("остаток возможен", text)

    def test_overview_stale_row_rechecks_damage_and_cancels_queued_work(self):
        w = self.controller()
        w.tk = Mock()
        first, second = sorted([self.name, self.store.new()], reverse=True)
        w.overview()
        with patch.object(self.store, "read", wraps=self.store.read) as read:
            read.assert_not_called()
            w.body.after.call_args.args[1]()
            read.assert_called_once_with(first)
            callback = w.body.after.call_args.args[1]
            row = w.tk.Button.call_args.kwargs
            self.assertIn(first, row["text"])
            self.assertIn("исход скрыт", row["text"])
            self.store.paths(first)[1].joinpath("plan").unlink()
            row["command"]()
            self.assertEqual(read.call_count, 2)
            self.assertIsNone(w.active)
            self.assertIsNone(w.shown_pin)
            w.show_button.configure.assert_called_with(state="disabled")
            w.picker.set(second)
            callback()
            row["command"]()
            self.assertEqual(w.picker.get(), second)
            self.assertEqual(read.call_count, 2)
            w.draw.assert_not_called()

    def test_overview_progress_and_explicit_open_keep_name_and_pin_together(self):
        w = self.controller()
        w.tk = Mock()
        other = self.store.new()
        w.overview()
        first_run = w.body.after.call_args.args[1]
        w.overview()
        first_run()
        w.tk.Button.assert_not_called()
        for left in (2, 1, 0):
            message = w.label.return_value.configure.call_args.kwargs["text"]
            self.assertIn(f"В очереди {left}", message)
            if left:
                w.body.after.call_args.args[1]()
        self.assertIn("План 2", message)
        self.assertEqual(w.picker.get(), "")
        self.assertIsNone(w.shown_pin)
        rows = w.tk.Button.call_args_list
        self.assertEqual(len(rows), 2)
        target = next(r for r in rows if other in r.kwargs["text"])
        target.kwargs["command"]()
        self.assertEqual(w.active, other)
        self.assertEqual(w.shown_pin, self.store.read(other)[0])
        self.assertEqual(w.picker.get(), other)
        w.show_button.configure.assert_called_with(state="normal")

    def test_incompatible_registration_is_not_a_corruption_verdict(self):
        pin = self.store.read(self.name)[0]
        before = desktop.inventory(self.home)
        w = self.controller()
        w.picker.set(self.name)
        w.open()
        self.assertEqual(w.shown_pin, pin)
        for obj, member in ((desktop.case.lr, "pin"), (desktop.case, "_engine")):
            with patch.object(obj, member, return_value="f"*64), \
                    patch.object(desktop.case, "_world") as future:
                w.open()
                self.assertIn("Версия плана не совпадает", w.label.call_args_list[-2].args[1])
                self.assertIsNone(w.active)
                self.assertIsNone(w.shown_pin)
                w.show_button.configure.assert_called_with(state="disabled")
                w.reveal()
                with self.assertRaises(desktop.RegistrationMismatch):
                    self.store.reveal(self.name, expected_pin=pin)
                future.assert_not_called()
            self.assertEqual(before, desktop.inventory(self.home))
            w.open()
            self.assertEqual(w.shown_pin, pin)
        self.assertIsNone(self.store.read(self.name)[1])

    def test_damage_precedes_version_hint(self):
        self.store.reveal(self.name)
        w = self.controller()
        w.picker.set(self.name)
        w.open()
        with patch.object(desktop.case.lr, "pin", return_value="f"*64):
            with self.assertRaises(desktop.RegistrationMismatch):
                self.store.read(self.name)
            for path in (self.folder/"plan"/"journal"/"frozen",
                         self.folder/"outcome"/"journal"/"frozen",
                         self.seals/"outcome", self.store.disclosures/self.name/"complete"):
                raw = path.read_bytes()
                try:
                    path.write_bytes(raw+b"x")
                    with self.assertRaises(ValueError) as error:
                        self.store.read(self.name)
                    self.assertNotIsInstance(error.exception, desktop.RegistrationMismatch)
                    w.open()
                    self.assertIn("Проверка не пройдена", w.label.call_args_list[-2].args[1])
                    self.assertIsNone(w.active)
                    self.assertIsNone(w.shown_pin)
                    w.show_button.configure.assert_called_with(state="disabled")
                finally:
                    path.write_bytes(raw)
        self.assertTrue(self.store.read(self.name)[1])

    def test_same_registration_still_requires_exact_screen(self):
        with patch.object(desktop.case_export, "check", side_effect=ValueError("Registration changed")):
            with self.assertRaises(ValueError) as error:
                self.store.read(self.name)
            self.assertNotIsInstance(error.exception, desktop.RegistrationMismatch)

    def test_plan_hidden_on_screen_but_bound_through_reveal(self):
        import json
        w = self.controller()
        w.tk = Mock()
        del w.draw
        pin = self.store.read(self.name)[0]
        with patch("tkinter.font.Font") as font:
            font.return_value.metrics.return_value = 18
            font.return_value.measure.return_value = 35
            with patch.object(desktop.case, "_world") as future:
                w.open()
                self.assertEqual(w.shown_pin, pin)
                labels = [call.args[1] for call in w.label.call_args_list]
                self.assertNotIn(pin[:12], str(labels))
                self.assertIn("Повторы не измеряют навык", str(labels))
                future.assert_not_called()
            w.label.reset_mock()
            w.reveal()
            labels = [call.args[1] for call in w.label.call_args_list]
            self.assertIn(pin[:12], str(labels))
        result = self.store.read(self.name)[1]
        self.assertTrue(result)
        self.assertIn(result[:12], str(labels))
        for step in ("plan", "outcome"):
            screen = self.folder / step / "screen"
            receipt = json.loads((screen / "receipts.json").read_bytes())
            self.assertEqual(receipt["version"], 39)
            self.assertEqual(receipt["decision"], pin)
            self.assertEqual(receipt["outcome"], result if step == "outcome" else None)
            for ext in ("html", "svg"):
                before = (screen / ("before." + ext)).read_text(encoding="utf-8")
                self.assertNotIn(pin[:12], before)
                self.assertNotIn(result[:12], before)
                self.assertIn("Открыть прежний", before)
                self.assertNotIn("read --check", before)
                if step == "outcome":
                    self.assertEqual(before, (self.folder / "plan" / "screen" /
                                              ("before." + ext)).read_text(encoding="utf-8"))
                    after = (screen / ("after." + ext)).read_text(encoding="utf-8")
                    self.assertIn(pin, after)
                    self.assertIn(result, after)

    def test_unmodified_old_screen_and_mixed_reopen(self):
        with patch.object(desktop, "_desktop_export", desktop.case.export):
            name = self.store.new()
            done = self.store.new()
            old_result = self.store.reveal(done)
        stamp = desktop.inventory(self.home)
        fresh = desktop.Episodes(self.home)
        self.assertEqual(fresh.read(done)[1], old_result)
        pin = fresh.read(name)[0]
        self.assertEqual(desktop.inventory(self.home), stamp)
        folder = fresh.paths(name)[0]
        original = desktop.inventory(folder / "plan")
        result = fresh.reveal(name, expected_pin=pin)
        self.assertEqual(desktop.inventory(folder / "plan"), original)
        self.assertEqual(desktop.Episodes(self.home).read(name)[:2], (pin, result))
        self.assertNotIn(pin[:12].encode(), (folder / "outcome" / "screen" / "before.svg").read_bytes())

    def test_desktop_verifier_rejects_wrong_version_and_wrong_page(self):
        import json
        screen = self.folder / "plan" / "screen"
        journal = self.folder / "plan" / "journal"
        pin = self.store.read(self.name)[0]
        manifest = screen / "receipts.json"
        raw = manifest.read_bytes()
        for version in (*range(1, 38), 40):
            manifest.write_text(json.dumps(dict(json.loads(raw), version=version)), encoding="utf-8")
            with self.assertRaises(ValueError):
                desktop._desktop_export(journal, pin, None, check=screen)
        manifest.write_bytes(raw)
        (screen / "before.html").write_text(desktop.case.render(journal, pin), encoding="utf-8")
        with self.assertRaises(ValueError):
            desktop._desktop_export(journal, pin, None, check=screen)

    def test_any_episode_trace_reserves_name_before_first_write(self):
        from datetime import datetime
        self.store.reveal(self.name)
        sibling = self.store.new()
        for mask in range(1, 8):
            with self.subTest(mask=mask):
                copy = desktop.Episodes(self.home.parent / str(mask))
                shutil.copytree(self.home, copy.home)
                for bit, index in enumerate((copy.sessions, copy.receipts, copy.disclosures)):
                    if not mask & (1 << bit):
                        shutil.rmtree(index / self.name)
                before = desktop.inventory(copy.home)
                with patch.object(desktop, "datetime") as clock, patch.object(desktop, "uuid") as ids:
                    clock.now.return_value = datetime.strptime(self.name[:15], "%Y%m%d-%H%M%S")
                    ids.uuid4.return_value.hex = self.name[-10:] + "0"*22
                    with patch.object(Path, "mkdir") as mkdir, patch.object(desktop.case, "prepare") as prepare:
                        with self.assertRaises(FileExistsError):
                            copy.new()
                        mkdir.assert_not_called()
                        prepare.assert_not_called()
                self.assertEqual(desktop.inventory(copy.home), before)
                self.assertIsNone(copy.read(sibling)[1])

    def test_empty_disclosure_reserves_name_and_window_recovers(self):
        from datetime import datetime
        name = "20261227-010101-aaaaaaaaaa"
        (self.store.disclosures / name).mkdir(parents=True)
        before = desktop.inventory(self.home)
        w = self.controller()
        w.picker.set(self.name)
        w.open()
        with patch.object(desktop, "datetime") as clock, patch.object(desktop, "uuid") as ids:
            clock.now.return_value = datetime(2026, 12, 27, 1, 1, 1)
            ids.uuid4.return_value.hex = "a"*32
            with patch.object(desktop.case, "_world") as future:
                w.new()
                self.assertIsNone(w.active)
                self.assertIsNone(w.shown_pin)
                self.assertEqual(w.picker.get(), "")
                w.show_button.configure.assert_called_with(state="disabled")
                self.assertIn("Создание не подтверждено", w.label.call_args_list[-2].args[1])
                self.assertEqual(desktop.inventory(self.home), before)
                ids.uuid4.return_value.hex = "b"*32
                w.new()
                self.assertEqual(w.active, "20261227-010101-bbbbbbbbbb")
                future.assert_not_called()

    def test_name_probe_access_denied_is_not_absence(self):
        original = Path.lstat
        def probe(path):
            if path.parent == self.store.disclosures:
                raise PermissionError("Cannot check disclosure")
            return original(path)
        with patch.object(Path, "lstat", probe), patch.object(Path, "mkdir") as mkdir:
            with self.assertRaises(PermissionError):
                self.store.new()
            mkdir.assert_not_called()

    def test_multiple_names_require_a_choice_even_after_refresh(self):
        self.store.reveal(self.name)
        newer = self.store.new()
        w = self.controller()
        with patch.object(self.store, "read") as read, patch.object(self.store, "reveal") as save:
            for _ in range(3):
                self.assertTrue(w.refresh())
                self.assertEqual(w.picker.get(), "")
            w.open()
            self.assertIn("Выберите эпизод", w.label.call_args_list[-2].args[1])
            self.assertIn("по имени", w.label.call_args.args[1])
            self.assertIsNone(w.active)
            self.assertIsNone(w.shown_pin)
            w.show_button.configure.assert_called_with(state="disabled")
            w.reveal()
            read.assert_not_called()
            save.assert_not_called()
            w.draw.assert_not_called()
        for name in (self.name, newer):
            w.picker.set(name)
            w.selected(None)
            self.assertIsNone(w.active)
            self.assertIsNone(w.shown_pin)
            w.show_button.configure.assert_called_with(state="disabled")
            w.open()
            self.assertTrue(w.refresh())
            self.assertEqual(w.active, name)
            self.assertEqual(w.draw.call_args.kwargs["name"], name)
            self.assertEqual(bool(w.draw.call_args.args[1]), name == self.name)

    def test_equal_times_and_backwards_clock_do_not_pick_first(self):
        w = self.controller()
        from datetime import datetime
        for hour, suffix in [(10, "f"), (10, "1"), (9, "a")]:
            with patch.object(desktop, "datetime") as clock, patch.object(desktop, "uuid") as ids:
                clock.now.return_value = datetime(2026, 12, 27, hour)
                ids.uuid4.return_value.hex = suffix * 32
                w.new()
            self.assertEqual(w.active, f"20261227-{hour:02d}0000-" + suffix * 10)
            self.assertEqual(w.picker.get(), w.active)
            self.assertTrue(w.shown_pin)
            restart = self.controller()
            restart.open()
            self.assertEqual(restart.picker.get(), "")
            restart.draw.assert_not_called()
        self.assertNotEqual(w.active, self.store.names()[0])
        w.reveal()
        self.assertTrue(self.store.read(w.active)[1])
        for other in set(self.store.names()) - {w.active}:
            self.assertIsNone(self.store.read(other)[1])

    def test_picker_failure_does_not_reselect_first_when_index_recovers(self):
        second = self.store.new()
        w = self.controller()
        w.picker.set(second)
        w.open()
        self.assertEqual(w.active, second)
        with patch.object(self.store, "names", side_effect=PermissionError):
            self.assertFalse(w.refresh())
        w.open()
        self.assertIsNone(w.active)
        self.assertEqual(w.picker.get(), "")
        self.assertIn("Выберите эпизод", w.label.call_args_list[-2].args[1])

    def test_link_before_cleanup_and_lost_response(self):
        w = self.controller()
        w.open()
        link = desktop.os.link
        pending = []
        def lose_response(src, dst):
            link(src, dst)
            if Path(dst).name == "plan" and Path(dst).parent.parent == self.store.receipts:
                self.assertEqual(Path(src).parent.parent, self.store.receipts)
                self.assertEqual(set(Path(dst).parent.iterdir()), {Path(dst)})
                name = Path(dst).parent.name
                self.assertIn(name, self.store.names())
                self.assertIsNone(desktop.Episodes(self.home).read(name)[1])
                pending.append(Path(src).parent)
                raise OSError("lost response")
        with patch.object(desktop.os, "link", lose_response), patch.object(desktop.case, "_world") as future:
            w.new()
            self.assertIn("Создание не подтверждено", w.label.call_args_list[-2].args[1])
            self.assertEqual(len(pending), 1)
            self.assertEqual(w.picker.get(), "")
            w.open()
            self.assertIn("Выберите эпизод", w.label.call_args_list[-2].args[1])
            self.assertIsNone(w.active)
            self.assertIsNone(w.shown_pin)
            name, = set(self.store.names()) - {self.name}
            w.picker.set(name)
            w.open()
            self.assertEqual(w.active, name)
            future.assert_not_called()

    def idea_end(self, delta):
        c = desktop.case
        make = c._policy
        def changed(role, *args):
            answers = make(role, *args)
            if role == "local":
                answers[c.A]["expires_ms"] = c.D + delta
            return answers
        return patch.object(c, "_policy", changed)

    def test_registered_deadlines_follow_actor_and_symbol(self):
        c = desktop.case
        with self.idea_end(1), patch.object(c, "_world", side_effect=AssertionError):
            name = self.store.new()
            pin, _, before, _ = self.store.read(name)
        lines = before["deadlines"]
        self.assertEqual(lines[c.C], [])
        self.assertEqual(len(lines[c.A]), 1)
        self.assertEqual(len(lines[c.B]), 2)
        self.assertIn("Енот · срок идеи до +1 мс", lines[c.A][0])
        self.assertIn("Лидер оборота · срок идеи до +60001 мс", str(lines[c.B]))
        folder = self.store.paths(name)[0]
        screen = folder / "plan" / "screen"
        page = screen / "before.html"
        raw = page.read_bytes()
        self.assertIn(lines[c.A][0].encode(), raw)
        page.write_bytes(raw.replace(b"+1 ", b"+2 "))
        with self.assertRaises(ValueError):
            desktop._desktop_export(folder / "plan" / "journal", pin, None, check=screen)
        page.write_bytes(raw)
        self.store.reveal(name)
        self.assertIn(lines[c.A][0], self.rendered(name))
        self.assertEqual(self.store.read(name)[2], before)

    def test_expiry_rejection_survives_restart_without_price_diagnosis(self):
        with patch.object(desktop.case, "_world") as future:
            for shift in (0, -1):
                w = self.controller()
                with self.idea_end(shift):
                    w.new()
                name = w.picker.get()
                self.assertIn("срок идеи истёк", str(w.label.call_args_list))
                self.assertNotIn("Котировка не совпала", str(w.label.call_args_list))
                other = desktop.Episodes(self.home)
                stamp = desktop.inventory(self.home)
                for op in (other.read, other.reveal):
                    with self.assertRaises(desktop.ExpiredIdea) as err:
                        op(name)
                    self.assertEqual(err.exception.differences, [(desktop.case.A, "local", shift)])
                self.assertEqual(stamp, desktop.inventory(self.home))
                receipt = other.paths(name)[1] / desktop.EXPIRED
                receipt.rename(receipt.with_name(desktop.REFUSAL))
                with self.assertRaisesRegex(ValueError, "Wrong refusal receipt"):
                    other.read(name)
            future.assert_not_called()

    def test_absent_deadline_is_not_a_proven_expiry(self):
        with self.idea_end(100) as make:
            c = desktop.case
            def missing(role, *args):
                answers = make(role, *args)
                if role == "local":
                    answers[c.A]["expires_ms"] = None
                return answers
            with patch.object(c, "_policy", missing), self.assertRaisesRegex(ValueError, "incomplete_decisions"):
                self.store.new()
        name, = set(self.store.names()) - {self.name}
        with self.assertRaises(desktop.IncompleteSave):
            self.store.read(name)

    def mismatched_quotes(self):
        c = desktop.case
        obs = c.fx.obs
        def move(value, at, *args, **kwargs):
            if at == c.T + 1100:
                value += 1 if value == 60 else -1
            return obs(value, at, *args, **kwargs)
        return patch.object(c.fx, "obs", move)

    def test_redelivery_keeps_one_observation_in_window_and_copies(self):
        c = desktop.case
        for delay in (0, 250):
            name = self.store.new()
            world = c._world("even")
            tape = world["messages"][c.B]
            tick = tape[4]
            tape.insert(5, dict(tick, received_ms=tick["received_ms"] + delay))
            with patch.object(c, "_world", return_value=world):
                self.store.reveal(name)
            stamp = desktop.inventory(self.home)
            labels = self.rendered(name)
            # A's minimum occurs at the same time. Scope the count to B.
            labels = labels[labels.index(f"{c.B} · уровень отмены 50"):]
            screen = self.store.paths(name)[0] / "outcome" / "screen"
            for line in ("Уникальных сделок 7 · повторных доставок 1 · после решения 6",
                         "Первая цена ниже уровня", "Цена 30",
                         "Событие +19999 мс · получено +20000 мс"):
                self.assertEqual(labels.count(line), 1)
                for ext in ("html", "svg"):
                    self.assertNotIn(line, (screen / ("before."+ext)).read_text("utf8"))
                    after = (screen / ("after."+ext)).read_text("utf8")
                    self.assertEqual(after.count(f"{c.NAMES['A']} · {line}"), 1)
            self.assertEqual(stamp, desktop.inventory(self.home))

    def test_repeats_choose_earliest_without_hiding_conflict_or_gap(self):
        c = desktop.case
        rows = c._world("even")["messages"][c.B]
        original = rows[4]
        later = dict(original, received_ms=original["received_ms"] + 250)
        def notes(tape):
            return desktop._observed_prices(c.B, tape, c.D, 50, 90)
        source = [later, *rows, later, dict(original)]
        self.assertEqual(notes(source), notes([*rows, later, later, dict(original)]))
        self.assertIn("Уникальных сделок 7 · повторных доставок 3 · после решения 6", notes(source))
        self.assertIn("Событие +19999 мс · получено +20000 мс", notes(source))
        for change in (dict(price=31), dict(event_ms=original["event_ms"]-1),
                       dict(stream="other"), dict(extra=0), dict(received_ms=c.D)):
            lines = notes([*rows, dict(original, **change)])
            self.assertIn("недостаточно", lines[1])
            self.assertNotIn("Цена 30", lines)
        self.assertIn("недостаточно", notes([*rows[:6], *rows[7:], later])[1])

    def test_exit_trade_age_and_missing_sequence_have_distinct_reasons(self):
        c = desktop.case
        for age in (1999, 2000, 2001, None):
            name = self.store.new()
            world = c._world("demo")
            tape = world["messages"][c.A]
            if age is None:
                tape.pop(-2)
            else:
                tape[-2]["event_ms"] = c.Q - age
            with patch.object(c, "_world", return_value=world):
                self.store.reveal(name)
            stamp = desktop.inventory(self.home)
            report = desktop.Episodes(self.home).read(name)[3]
            local = report["single_case"]["values"]["local"]
            screen = self.store.paths(name)[0] / "outcome" / "screen"
            lines = self.rendered(name)
            notes = report["exit_notes"]["local"]
            for line in notes:
                self.assertIn(line, lines)
                for ext in ("html", "svg"):
                    self.assertNotIn(line, (screen / ("before."+ext)).read_text("utf8"))
                    self.assertIn(line, (screen / ("after."+ext)).read_text("utf8"))
            self.assertEqual(report["exit_notes"]["B"], [])
            if age in (1999, 2000):
                self.assertIn(f"Возраст сделки {age} мс", str(notes))
                self.assertIn("Все 6 цен выше уровня", lines)
                self.assertEqual((local["net"], local["fees"]), (6, 2))
            else:
                self.assertEqual((local["net"], local["fees"]), (None, 1))
                self.assertNotIn("exit", [r["action"] for r in local["ledger"]])
                if age is None:
                    self.assertIn("Нет сообщения о последней сделке №6 · проверено +65000 мс", notes)
                else:
                    self.assertIn("Сделка устарела · цена 68 · событие +57999 мс", notes)
                    self.assertIn("Возраст 2001 мс при пределе 2000 мс · известно +60500 мс", notes)
                    self.assertNotIn("До +65000 мс включительно цена не подтверждена", lines)
            self.assertEqual(stamp, desktop.inventory(self.home))

    def test_variable_delivery_requires_confirmed_nonoverlapping_events(self):
        c = desktop.case
        tape = c._world("demo")["messages"][c.A]
        trade = tape[-2]
        trade["price"] = 81
        trade["event_ms"] = c.Q - 2000
        def notes():
            return desktop._observed_prices(c.A, tape, c.D, 40, 80)
        self.assertIn("Первая цена выше цели · 81", notes())
        self.assertIn("Событие +58000 мс · получено +60000 мс", notes())
        for event in (c.Q - 10001, c.Q, c.Q + 1):
            trade["event_ms"] = event
            self.assertIn("недостаточно", str(notes()))
            self.assertNotIn("выше цели", str(notes()))
        trade["event_ms"] = c.Q - 2000
        tape.pop()
        self.assertIn("недостаточно", str(notes()))

    def test_mark_deadline_and_loss_survive_restart_without_backfill(self):
        c = desktop.case
        for delay in (4999, 5000, 5001, None):
            name = self.store.new()
            world = c._world("demo")
            rows = world["messages"][c.A]
            if delay is None:
                rows.pop(1)
            else:
                rows[1]["received_ms"] = c.D + delay
            with patch.object(c, "_world", return_value=world):
                self.store.reveal(name)
            stamp = desktop.inventory(self.home)
            report = desktop.Episodes(self.home).read(name)[3]
            account = report["single_case"]["values"]["local"]
            grid = account["valuation"]
            first = grid["nodes"][0]
            valid = delay is not None and delay <= 5000
            self.assertEqual((account["net"], first["cash"]), (6, 40))
            self.assertEqual(first["equity"], 100 if valid else None)
            self.assertEqual(grid["drawdown"]["upper"], 9 if valid else None)
            if valid:
                expected = f"Оценка счёта 100 · подтверждена +{delay} мс"
            elif delay:
                expected = "Отметка пришла +5001 мс"
            else:
                expected = "Нет отметки на этот момент в записи"
            line, minimum = report["mark_notes"]["local"]
            self.assertEqual(minimum, "Счёт 92 на +20000 мс · доказано +20500 мс")
            self.assertIn(expected + " · срок +5000 мс", line)
            self.assertIn(line, self.rendered(name))
            self.assertEqual(report["mark_notes"]["B"], [])
            screen = self.store.paths(name)[0] / "outcome" / "screen"
            for ext in ("html", "svg"):
                self.assertNotIn(line, (screen / ("before."+ext)).read_text("utf8"))
                after = (screen / ("after."+ext)).read_text("utf8")
                self.assertEqual(after.count(line), 1)
                self.assertEqual("Нет оценки TEST-A#1 в +0 с" in after, not valid)
            self.assertEqual(stamp, desktop.inventory(self.home))

    def test_delayed_mark_is_scoped_to_symbol_and_first_delivery(self):
        c = desktop.case
        world = c._world("demo")
        rows = world["messages"][c.B]
        rows[1]["received_ms"] = c.D + 7200
        rows.insert(2, dict(rows[1], received_ms=c.D+5100))
        with patch.object(c, "_world", return_value=world):
            self.store.reveal(self.name)
        report = self.store.read(self.name)[3]
        notes = report["mark_notes"]
        self.assertIn("Отметка пришла +5100 мс", str(notes["A"]))
        self.assertNotIn("7200", str(notes["A"]))
        self.assertNotIn("Отметка пришла", str(notes["local"]))
        self.assertEqual(report["single_case"]["values"]["A"]["net"], -7)

    def last_price(self, value):
        c = desktop.case
        trade = c.trade

        def adjust(seq, at, price, *args, **kw):
            if seq == 4 and kw["symbol"] == c.A:
                price = value
            return trade(seq, at, price, *args, **kw)

        return patch.object(c, "trade", adjust)

    def test_budget_boundaries_and_reopened_reason(self):
        with patch.object(desktop.case, "_world", side_effect=AssertionError) as future:
            for value in (28, 29, 101):
                w = self.controller()
                with self.last_price(value), patch.object(desktop, "_desktop_export") as export:
                    w.new()
                    export.assert_not_called()
                name = w.picker.get()
                stamp = desktop.inventory(self.home)
                for restart in (False, True):
                    if restart:
                        w = self.controller()
                        w.store = desktop.Episodes(self.home)
                        w.picker.set(name)
                        w.open()
                    labels = str([call.args[1] for call in w.label.call_args_list])
                    self.assertIn(f"A {value+1} + B 71 = {value+72}. На счёте 101.", labels)
                    self.assertIn("Входа и списания нет", labels)
                    self.assertIn("на обе покупки." if value < 30 else "На первую покупку", labels)
                    w.show_button.configure.assert_called_with(state="disabled")
                    w.draw.assert_not_called()
                self.assertEqual(desktop._episode_status(w.store, name)[0], "none")
                with self.assertRaises(desktop.BudgetRefused):
                    w.store.reveal(name)
                self.assertEqual(stamp, desktop.inventory(self.home))
            with self.last_price(100):
                fits = self.store.new()
            self.assertIsNone(self.store.read(fits)[1])
            future.assert_not_called()

    def test_budget_rejects_false_receipts_and_partial_save(self):
        import json
        with self.last_price(29), self.assertRaises(desktop.BudgetRefused) as err:
            self.store.new()
        name = err.exception.name
        folder, anchors = self.store.paths(name)
        record = anchors / desktop.BUDGET
        fields = json.loads(record.read_bytes())
        record.unlink()
        with self.assertRaises(desktop.IncompleteSave):
            self.store.read(name)
        for bad in ([101, 1, 31, 71], [101, 0, 30, 71], [102, 1, 30, 71]):
            record.write_bytes(desktop.as_bytes(fields[:4] + [bad]))
            self.assertEqual(desktop._episode_status(self.store, name)[0], "failed")
        record.rename(anchors / desktop.PRIORITY)
        fields[0] = desktop.PRIORITY
        (anchors / desktop.PRIORITY).write_bytes(desktop.as_bytes(fields))
        with self.assertRaisesRegex(ValueError, "Unverified priority"):
            self.store.reveal(name)

    def test_opening_gap_only_after_disclosure_and_only_at_entry(self):
        for value in (30, 61):
            with self.last_price(value):
                name = self.store.new()
            plan = self.store.read(name)[2]
            self.assertNotIn("Разрыв ", str(desktop.content(plan, None)))
            self.store.reveal(name)
            report = self.store.read(name)[3]
            local = report["single_case"]["values"]["local"]
            gap = 60 - value
            line = f"Чистыми {66-value:+d} · разрыв {gap:+d}, движение +8, комиссии 2."
            self.assertIn(line, str(self.rendered(name)))
            screen = self.store.paths(name)[0] / "outcome" / "screen"
            for ext in ("html", "svg"):
                self.assertNotIn("Разрыв ", (screen / ("before."+ext)).read_text("utf8"))
                self.assertIn(line, (screen / ("after."+ext)).read_text("utf8"))
            local["valuation"]["nodes"][0]["marks"].clear()
            self.assertEqual(desktop._opening_gap(local), [])
            local["valuation"]["nodes"].pop(0)
            self.assertEqual(desktop._opening_gap(local), [])

    def oi_score(self, score):
        c = desktop.case
        obs = c.fx.obs

        def change(value, at, *args, **kw):
            return obs(score if value == 900 and at == c.T + 100 else value, at, *args, **kw)

        return patch.object(c.fx, "obs", change)

    def test_priority_before_reveal_uses_saved_inputs(self):
        with self.oi_score(701):
            name = self.store.new()
        folder = self.store.paths(name)[0]
        before = self.store.read(name)[2]
        note = desktop.content(before, None)[1][1]
        self.assertIn("Сначала A по OI (701 против 700)", note)
        self.assertIn("останется 40. На B нужно 71, не хватит 31.", note)
        self.store.reveal(name)
        self.assertIn(note, self.rendered(name))
        for ext in ("html", "svg"):
            path = "screen/before." + ext
            raw = (folder / "plan" / path).read_bytes()
            self.assertEqual(raw.decode().count(note), 1)
            self.assertEqual(raw, (folder / "outcome" / path).read_bytes())

    def test_priority_refusal_is_visible_and_cannot_be_revealed(self):
        with patch.object(desktop.case, "_world", side_effect=AssertionError) as future:
            for score in (700, 699):
                w = self.controller()
                with self.oi_score(score), patch.object(desktop, "_desktop_export") as export:
                    w.new()
                    export.assert_not_called()
                name = w.picker.get()
                stamp = desktop.inventory(self.home)
                for restart in (False, True):
                    if restart:
                        w = self.controller()
                        w.store = desktop.Episodes(self.home)
                        w.picker.set(name)
                        w.open()
                    labels = [c.args[1] for c in w.label.call_args_list]
                    self.assertIn(f"OI · A {score}, B 700. Входа и списания нет.", labels)
                    self.assertIn("должен быть выше B", str(labels))
                    w.show_button.configure.assert_called_with(state="disabled")
                    self.assertIsNone(w.active)
                    w.draw.assert_not_called()
                self.assertEqual(desktop._episode_status(w.store, name)[0], "none")
                with self.assertRaises(desktop.PriorityRefused):
                    w.store.reveal(name)
                self.assertEqual(desktop.inventory(self.home), stamp)
            future.assert_not_called()

    def test_priority_diagnosis_requires_matching_journal_and_receipt(self):
        import json
        with self.oi_score(699), self.assertRaises(desktop.PriorityRefused) as err:
            self.store.new()
        name = err.exception.name
        folder, anchors = self.store.paths(name)
        stage = folder / "plan"
        receipt = anchors / desktop.PRIORITY
        fields = json.loads(receipt.read_bytes())
        receipt.unlink()
        with self.assertRaises(desktop.IncompleteSave):
            self.store.read(name)
        for i, bad in ((1, self.name), (3, "0"*64), (4, [700, 700])):
            changed = fields.copy()
            changed[i] = bad
            receipt.write_bytes(desktop.as_bytes(changed))
            self.assertEqual(desktop._episode_status(self.store, name)[0], "failed")
        # A normal plan cannot be relabelled as refused even with a new inventory.
        shutil.rmtree(stage / "journal")
        shutil.copytree(self.folder / "plan" / "journal", stage / "journal")
        fields[2] = desktop.inventory(stage)
        fields[3] = self.store.read(self.name)[0]
        fields[4] = [900, 700]
        receipt.write_bytes(desktop.as_bytes(fields))
        with self.assertRaisesRegex(ValueError, "Unverified priority"):
            self.store.reveal(name)

    def third_candidate(self, total=150):
        return self.minute_total(desktop.case.C, total, 98)

    def minute_total(self, symbol, total, original):
        c = desktop.case
        trade = c.trade

        def adjusted(*args, **kwargs):
            row = trade(*args, **kwargs)
            if row["symbol"] == symbol and row["seq"] == 1:
                row["price"] += total - original
            return row

        return patch.object(c, "trade", adjusted)

    def test_turnover_label_follows_verified_plan_and_execution(self):
        c = desktop.case
        for total, leader, label, net in [(286, c.B, "B", -7), (288, c.A, "A", 6)]:
            with self.minute_total(c.A, total, 230):
                name = self.store.new()
            pin, _, before, _ = self.store.read(name)
            self.assertEqual(c.case_pairs.validate_choices(before["row"]), leader)
            line = desktop.content(before, None)[1][0]
            self.assertIn("оборот выше у " + label, line)
            self.store.reveal(name, expected_pin=pin)
            self.assertIn(line, self.rendered(name))
            result = self.store.read(name)[3]["single_case"]["values"]["A"]
            self.assertEqual((result["key"], result["net"]), ((c.SID, leader), net))

    def test_turnover_tie_stops_before_policy_and_reopens_without_debit(self):
        c = desktop.case
        w = self.controller()
        with patch.object(c, "_world", side_effect=AssertionError) as future:
            with self.minute_total(c.A, 287, 230), patch.object(c, "prepare") as prepare:
                w.new()
                prepare.assert_not_called()
            name = w.picker.get()
            stage = self.store.paths(name)[0] / "plan"
            self.assertEqual(set(stage.rglob("*")), {stage / "journal", stage / "journal" / "minute"})
            stamp = desktop.inventory(self.home)
            for restart in (False, True):
                if restart:
                    w = self.controller()
                    w.store = desktop.Episodes(self.home)
                    w.picker.set(name)
                    w.open()
                labels = [call.args[1] for call in w.label.call_args_list]
                for symbol in (c.A, c.B):
                    self.assertIn(f"{symbol} · оборот 287", labels)
                self.assertIn("Единственного лидера нет.", str(labels))
                self.assertIn("План не создан. Списания нет.", str(labels))
                self.assertIsNone(w.active)
                w.show_button.configure.assert_called_with(state="disabled")
                w.draw.assert_not_called()
            with self.assertRaises(desktop.SelectionRefused) as err:
                w.store.reveal(name)
            self.assertTrue(err.exception.tied)
            future.assert_not_called()
            self.assertEqual(desktop.inventory(self.home), stamp)

    def test_turnover_tie_needs_both_receipt_and_equal_measurements(self):
        import json
        c = desktop.case
        with self.minute_total(c.B, 230, 287), self.assertRaises(desktop.SelectionRefused) as err:
            self.store.new()
        name = err.exception.name
        folder, anchors = self.store.paths(name)
        receipt = anchors / desktop.SELECTION
        fields = json.loads(receipt.read_bytes())
        self.assertIn("230", desktop._episode_status(self.store, name)[1])
        receipt.unlink()
        with self.assertRaises(desktop.IncompleteSave):
            self.store.read(name)
        stage = folder / "plan"
        (stage / "journal" / "minute").write_bytes(
            (self.folder / "plan" / "journal" / "minute").read_bytes())
        fields[2] = desktop.inventory(stage)
        receipt.write_bytes(desktop.as_bytes(fields))
        self.assertEqual(desktop._episode_status(self.store, name)[0], "failed")
        with self.assertRaisesRegex(ValueError, "Unverified selection"):
            self.store.reveal(name)

    def test_selection_boundary_and_readonly_reopen(self):
        c = desktop.case
        with self.third_candidate(149):
            below = self.store.new()
        self.assertIn(c.C, self.store.read(below)[2]["row"]["rejected"])
        with patch.object(c, "_world", side_effect=AssertionError) as future:
            for total in (150, 151):
                w = self.controller()
                with self.third_candidate(total), patch.object(c, "prepare") as prepare:
                    w.new()
                    prepare.assert_not_called()
                name = w.picker.get()
                stamp = desktop.inventory(self.home)
                for restart in (False, True):
                    if restart:
                        w = self.controller()
                        w.store = desktop.Episodes(self.home)
                        w.picker.set(name)
                        w.open()
                    labels = [call.args[1] for call in w.label.call_args_list]
                    self.assertIn(f"{c.C} · оборот {total}", labels)
                    self.assertIn("Прошли отбор: TEST-A#1, TEST-B#1, TEST-C#1", str(labels))
                    self.assertIn("План не создан. Списания нет.", str(labels))
                    self.assertIsNone(w.active)
                    self.assertIsNone(w.shown_pin)
                    w.show_button.configure.assert_called_with(state="disabled")
                    w.draw.assert_not_called()
                self.assertEqual(desktop._episode_status(w.store, name)[0], "none")
                with self.assertRaises(desktop.SelectionRefused):
                    w.store.reveal(name)
                self.assertEqual(stamp, desktop.inventory(self.home))
            future.assert_not_called()

    def missing_minute(self, *symbols):
        c = desktop.case
        trade = c.trade

        def delayed(*args, **kw):
            tick = trade(*args, **kw)
            if tick["symbol"] in symbols and tick["seq"] == 4:
                tick["got_ms"] = c.M.at_ms + 1
            return tick

        return patch.object(c, "trade", delayed)

    def test_incomplete_m1_reopened_by_symbol_without_reveal(self):
        c = desktop.case
        for symbols in ((c.C,), (c.A,), (c.B,), (c.A, c.B, c.C)):
            w = self.controller()
            with patch.object(c, "_world", side_effect=AssertionError) as future:
                with self.missing_minute(*symbols), patch.object(c, "prepare") as prepare:
                    w.new()
                    prepare.assert_not_called()
                name = w.picker.get()
                stamp = desktop.inventory(self.home)
                for restart in (False, True):
                    if restart:
                        w = self.controller()
                        w.store = desktop.Episodes(self.home)
                        w.picker.set(name)
                        w.open()
                    labels = [call.args[1] for call in w.label.call_args_list]
                    status, description = desktop._episode_status(w.store, name)
                    self.assertEqual(status, "none")
                    self.assertIn("План не создан. Входа и списания нет.", str(labels))
                    self.assertNotIn("оборот", str(labels))
                    for symbol in c.PLAN.initial:
                        line = f"{symbol} · Не хватает сделок M1 к отбору"
                        self.assertEqual(line in labels, symbol in symbols)
                        self.assertEqual(line in description, symbol in symbols)
                    self.assertIsNone(w.active)
                    w.show_button.configure.assert_called_with(state="disabled")
                    w.draw.assert_not_called()
                with self.assertRaises(desktop.MinuteUnresolved):
                    w.store.reveal(name)
                self.assertEqual(stamp, desktop.inventory(self.home))
                future.assert_not_called()

    def test_m1_count_and_conflicting_trade_are_not_missing_trades(self):
        import json
        c = desktop.case
        rows = json.loads(desktop._fixture_minute()["proof"])["messages"]
        rows = [r for r in rows if not (r["symbol"] == c.A and r["kind"] == "count")]
        tick = next(r for r in rows if r["symbol"] == c.B and r.get("seq") == 1)
        rows.insert(rows.index(tick), dict(tick, price=tick["price"]+1))
        data = desktop._select_minute(rows)
        with patch.object(desktop, "_fixture_minute", return_value=data), self.assertRaises(
                desktop.MinuteUnresolved) as refused:
            self.store.new()
        name = refused.exception.name
        status, message = desktop._episode_status(self.store, name)
        self.assertEqual(status, "none")
        self.assertIn(f"{c.A} · Нет итогового числа сделок M1", message)
        self.assertIn(f"{c.B} · Противоречивые данные сделки M1", message)
        self.assertNotIn("Не хватает сделок", message)

    def test_incomplete_m1_requires_receipt_and_correct_kind(self):
        import json
        c = desktop.case
        with self.missing_minute(c.C), patch.object(desktop, "_publish_receipt", side_effect=OSError):
            with self.assertRaises(OSError):
                self.store.new()
        name, = set(self.store.names()) - {self.name}
        folder, anchors = self.store.paths(name)
        self.assertTrue((folder/"plan"/"journal"/"minute").is_file())
        with self.assertRaises(desktop.IncompleteSave):
            self.store.read(name)
        self.assertEqual(desktop._episode_status(self.store, name)[0], "failed")
        with self.missing_minute(c.C), self.assertRaises(desktop.MinuteUnresolved) as err:
            self.store.new()
        name = err.exception.name
        folder, anchors = self.store.paths(name)
        receipt = anchors / desktop.UNRESOLVED
        fields = json.loads(receipt.read_bytes())
        for replacement in ({}, {c.C: dict(status="no_data", reason="missing_count")}):
            receipt.write_bytes(desktop.as_bytes([*fields[:3], replacement]))
            self.assertEqual(desktop._episode_status(self.store, name)[0], "failed")
        receipt.rename(anchors / desktop.SELECTION)
        (anchors / desktop.SELECTION).write_bytes(desktop.as_bytes(
            [desktop.SELECTION, name, fields[2], [c.A, c.B]]))
        with self.assertRaisesRegex(ValueError, "Unverified selection"):
            self.store.read(name)

    def test_selection_receipt_requires_recomputed_candidates_and_minute(self):
        import json
        with self.third_candidate(), self.assertRaises(desktop.SelectionRefused) as err:
            self.store.new()
        name = err.exception.name
        folder, anchors = self.store.paths(name)
        stage = folder / "plan"
        receipt = anchors / desktop.SELECTION
        minute = stage / "journal" / "minute"
        fields = json.loads(receipt.read_bytes())
        raw = minute.read_bytes()
        for bad in ([fields[0], self.name, *fields[2:]], [*fields[:3], [desktop.case.A]]):
            receipt.write_bytes(desktop.as_bytes(bad))
            self.assertEqual(desktop._episode_status(self.store, name)[0], "failed")
        receipt.write_bytes(desktop.as_bytes(fields))
        minute.write_bytes(raw + b" ")
        self.assertEqual(desktop._episode_status(self.store, name)[0], "failed")
        # Even a matching inventory cannot turn the normal minute into a refusal.
        minute.write_bytes((self.folder / "plan" / "journal" / "minute").read_bytes())
        fields[2] = desktop.inventory(stage)
        receipt.write_bytes(desktop.as_bytes(fields))
        with self.assertRaisesRegex(ValueError, "Unverified selection"):
            self.store.read(name)
        (anchors / "plan").write_bytes(b"unexpected")
        with self.assertRaisesRegex(ValueError, "Conflicting refusal"):
            self.store.read(name)

    def test_selection_interrupt_and_empty_legacy_record_stay_incomplete(self):
        with self.third_candidate(), patch.object(desktop, "_publish_receipt", side_effect=OSError):
            with self.assertRaises(OSError):
                self.store.new()
        name, = set(self.store.names()) - {self.name}
        proof = self.store.paths(name)[0] / "plan" / "journal" / "minute"
        for empty in (False, True):
            if empty:
                proof.unlink()
            with self.assertRaises(desktop.IncompleteSave):
                self.store.read(name)
            self.assertEqual(desktop._episode_status(self.store, name)[0], "failed")

    def test_desktop_minute_must_agree_with_fixture_before_publication(self):
        with self.third_candidate(149):
            other = desktop._fixture_minute()
        with patch.object(desktop, "_fixture_minute", return_value=other):
            with self.assertRaisesRegex(ValueError, "minutes disagree"):
                self.store.new()
        name, = set(self.store.names()) - {self.name}
        with self.assertRaises(desktop.IncompleteSave):
            self.store.read(name)

    def test_quote_refusal_explains_both_prices_without_unlocking(self):
        w = self.controller()
        with patch.object(desktop.case, "_world") as future:
            with self.mismatched_quotes():
                w.new()
            name = w.picker.get()
            self.assertIn(name, self.store.names())
            self.assertNotEqual(name, self.name)
            stamp = desktop.inventory(self.home)
            for attempt in range(2):
                if attempt:
                    w = self.controller()
                    w.store = desktop.Episodes(self.home)
                    w.picker.set(name)
                    w.open()
                labels = [call.args[1] for call in w.label.call_args_list]
                self.assertIn("TEST-A#1 · план 60, котировка 61", labels)
                self.assertIn("TEST-B#1 · план 70, котировка 69", labels)
                self.assertIsNone(w.active)
                self.assertIsNone(w.shown_pin)
                w.show_button.configure.assert_called_with(state="disabled")
                w.draw.assert_not_called()
            with self.assertRaises(desktop.QuoteMismatch):
                self.store.reveal(name)
            future.assert_not_called()
            self.assertEqual(stamp, desktop.inventory(self.home))

    def test_quote_receipt_is_bound_to_attempt_and_evidence(self):
        names = []
        with self.mismatched_quotes():
            for _ in range(2):
                with self.assertRaises(desktop.QuoteMismatch) as cm:
                    self.store.new()
                names.append(cm.exception.name)
        folder, anchors = self.store.paths(names[0])
        receipt = anchors / desktop.REFUSAL
        raw = receipt.read_bytes()
        other = self.store.paths(names[1])[1] / desktop.REFUSAL
        for wrong in (other.read_bytes(), raw.replace(b"61", b"62")):
            receipt.write_bytes(wrong)
            with self.assertRaisesRegex(ValueError, "Wrong refusal|Changed refusal"):
                self.store.read(names[0])
        receipt.write_bytes(raw)
        (anchors / "plan").write_bytes(b"unexpected")
        with self.assertRaisesRegex(ValueError, "Conflicting refusal"):
            self.store.read(names[0])
        (anchors / "plan").unlink()
        (folder / "plan" / "journal" / "minute").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "Wrong refusal receipt"):
            self.store.read(names[0])

    def test_interrupted_refusal_does_not_diagnose_from_partial_files(self):
        with self.mismatched_quotes(), patch.object(desktop, "_publish_receipt", side_effect=OSError):
            with self.assertRaises(OSError):
                self.store.new()
        name, = set(self.store.names()) - {self.name}
        with self.assertRaises(desktop.IncompleteSave):
            self.store.read(name)
        with patch.object(desktop.case, "_world") as future:
            with self.assertRaises(desktop.IncompleteSave):
                self.store.reveal(name)
            future.assert_not_called()

    def test_incomplete_plan_stays_blocked_and_visible(self):
        w = self.controller()
        w.open()
        with patch.object(desktop, "_publish_receipt", side_effect=OSError("disk full")):
            w.new()
        name, = set(self.store.names()) - {self.name}
        before = desktop.inventory(self.home)
        w.picker.set(name)
        with patch.object(desktop.case, "_world") as future:
            w.open()
            self.assertIn("Неполная запись", w.label.call_args_list[-2].args[1])
            self.assertIsNone(w.active)
            self.assertIsNone(w.shown_pin)
            w.show_button.configure.assert_called_with(state="disabled")
            with self.assertRaises(desktop.IncompleteSave):
                self.store.reveal(name)
            self.assertEqual(before, desktop.inventory(self.home))
            w.picker.set(self.name)
            w.open()
            self.assertEqual(w.active, self.name)
            w.new()
            self.assertNotIn(w.active, (None, name, self.name))
            future.assert_not_called()

    def test_short_staging_write_and_no_overwrite(self):
        raw = (self.seals/"plan").read_bytes()
        with self.assertRaises(FileExistsError):
            desktop._publish_receipt(self.seals / "plan", b"replacement")
        self.assertEqual((self.seals/"plan").read_bytes(), raw)
        def short(path, data):
            path.write_bytes(data[:40])
        with patch.object(desktop,"persist",short):
            with self.assertRaisesRegex(ValueError,"Incomplete receipt"):
                desktop._publish_receipt(self.seals / "plan",raw)
        self.assertEqual((self.seals/"plan").read_bytes(),raw)

    def test_old_extra_folder_not_silently_removed(self):
        extra = self.seals/"tmp-interrupted"
        extra.mkdir()
        with self.assertRaises(desktop.IncompleteSave):
            self.store.read(self.name)
        self.assertTrue(extra.is_dir())
        self.assertEqual(self.store.names(), [self.name])

    def test_index_noise_does_not_mask_valid_sessions(self):
        for index in (self.store.sessions, self.store.receipts):
            (index / "desktop.ini").write_bytes(b"test")
            (index / ".cache").mkdir()
        w = self.controller()
        w.open()
        self.assertEqual(w.active,self.name)
        w.new()
        self.assertTrue(w.active)
        self.assertNotEqual(w.active,self.name)
        self.assertEqual(set(self.store.names()),{self.name,w.active})
        w.reveal()
        self.assertTrue(self.store.read(w.active)[1])
        w.picker.set(self.name)
        w.open()
        self.assertEqual(w.active,self.name)
        self.assertIsNone(w.draw.call_args.args[1])
        self.assertFalse(w.label.called)

    def test_index_failure_not_empty_and_no_new_write(self):
        w = self.controller()
        w.open()
        with patch.object(Path,"iterdir",side_effect=PermissionError):
            for action in (w.refresh, w.open, w.new):
                action()
                self.assertIsNone(w.active)
                self.assertEqual(w.picker.get(),"")
                self.assertIn("прочитать список", w.label.call_args_list[-2].args[1])
            with self.assertRaises(PermissionError):
                self.store.new()
        self.assertEqual(self.store.names(),[self.name])
        w.open()
        self.assertEqual(w.active,self.name)
        self.assertFalse(any("пока нет" in c.args[1] for c in w.label.call_args_list))

    def test_missing_index_preserves_other_index_and_marks_damage(self):
        shutil.rmtree(self.store.receipts)
        self.assertEqual(self.store.names(),[self.name])
        w = self.controller()
        w.open()
        self.assertIsNone(w.active)
        self.assertIn("Результат скрыт",w.label.call_args_list[-2].args[1])
        w.new()
        self.assertTrue(w.active)
        self.assertEqual(len(self.store.names()),2)

    def test_only_index_level_ignores_foreign_files(self):
        other = self.store.new()
        (self.folder/"plan"/"journal"/"desktop.ini").write_bytes(b"x")
        w = self.controller()
        w.picker.set(self.name)
        w.open()
        self.assertIsNone(w.active)
        w.picker.set(other)
        w.open()
        self.assertEqual(w.active, other)

    def test_empty_profile_and_missing_selection_are_different(self):
        w = self.controller()
        w.store = desktop.Episodes(self.home.parent/"empty")
        w.open()
        self.assertIn("пока нет",w.label.call_args.args[1])
        w.store = self.store
        w.open()
        other = self.store.new()
        shutil.rmtree(self.folder)
        shutil.rmtree(self.seals)
        w.open()
        self.assertIsNone(w.active)
        self.assertIn("Результат скрыт",w.label.call_args_list[-2].args[1])
        w.picker.set(other)
        w.open()
        self.assertEqual(w.active,other)

    def test_each_level_has_its_own_label(self):
        cards = desktop.content(*self.store.read(self.name)[2:])[0]
        for card,price in zip(cards[:2],(60,70),strict=True):
            self.assertIn("Енот · план входа", card[3][1])
            self.assertEqual(card[3][2:5],[f"Вход {price}",f"Отмена {price-20}",f"Цель {price+20}"])


    def test_restored_profile_needs_explicit_open_before_reveal(self):
        w = self.controller()
        w.picker.set(self.name)
        w.open()
        shown = self.store.read(self.name)[0]
        self.assertEqual(w.shown_pin, shown)
        backup = desktop.Episodes(self.home.parent/"restored")
        with patch.object(desktop,"datetime") as clock, patch.object(desktop,"uuid") as ids:
            clock.now.return_value.strftime.return_value = self.name[:-10]
            ids.uuid4.return_value.hex = self.name[-10:] + "0"*22
            self.assertEqual(backup.new(), self.name)
        restored = backup.read(self.name)[0]
        self.assertNotEqual(shown,restored)
        self.home.rename(self.home.parent/"old")
        backup.home.rename(self.home)
        before = desktop.inventory(self.home)
        w.draw.reset_mock()
        with patch.object(desktop.case,"reveal") as future:
            w.reveal()
            self.assertIn("План изменился",w.label.call_args_list[-2].args[1])
            self.assertIsNone(w.shown_pin)
            self.assertIsNone(w.active)
            w.show_button.configure.assert_called_with(state="disabled")
            w.reveal()
            future.assert_not_called()
            w.draw.assert_not_called()
        self.assertEqual(before,desktop.inventory(self.home))
        self.assertFalse(self.store.disclosures.exists())
        w.open()
        self.assertEqual(w.shown_pin,restored)
        w.reveal()
        self.assertIsNone(w.shown_pin)
        self.assertEqual(w.draw.call_args.args[:2],self.store.read(self.name)[:2])
        self.assertTrue(w.draw.call_args.args[1])

    def test_display_prefix_is_not_enough(self):
        pin = self.store.read(self.name)[0]
        before = desktop.inventory(self.home)
        with patch.object(desktop.case,"reveal") as future:
            for wrong in (pin[:12],pin[:-1]+("1" if pin[-1]=="0" else "0"),""):
                with self.assertRaises(desktop.PlanChanged):
                    self.store.reveal(self.name,expected_pin=wrong)
            future.assert_not_called()
        self.assertEqual(before,desktop.inventory(self.home))

    def test_display_cleared_on_selection_or_index_error(self):
        w = self.controller()
        w.picker.set(self.name)
        for action in ("clear","index","switch"):
            w.open()
            self.assertTrue(w.shown_pin)
            with patch.object(self.store,"reveal") as save:
                if action=="clear":
                    w.clear()
                elif action=="index":
                    with patch.object(self.store,"names",side_effect=OSError):
                        self.assertFalse(w.refresh())
                else:
                    w.picker.set(self.store.new())
                w.reveal()
                save.assert_not_called()
            self.assertIsNone(w.shown_pin)
            self.assertIsNone(w.active)
            w.picker.set(self.name)

    def test_mismatched_readback_is_not_displayed(self):
        w = self.controller()
        w.picker.set(self.name)
        w.open()
        w.draw.reset_mock()
        with patch.object(self.store,"reveal",return_value="not-saved"):
            w.reveal()
        w.draw.assert_not_called()
        self.assertIsNone(w.shown_pin)
        self.assertIsNone(w.active)

    def test_double_loss_does_not_reopen_future(self):
        other = self.store.new()
        self.store.reveal(self.name)
        shutil.rmtree(self.folder / "outcome")
        (self.seals / "outcome").unlink()
        fresh = desktop.Episodes(self.home)
        self.assertIn(self.name, fresh.names())
        with patch.object(desktop.case,"reveal") as future:
            for op in (fresh.read, fresh.reveal):
                with self.assertRaises(ValueError):
                    op(self.name)
            future.assert_not_called()
        self.assertIsNone(fresh.read(other)[1])
        fresh.reveal(other)
        self.assertTrue(fresh.read(other)[1])
        shutil.rmtree(self.folder)
        shutil.rmtree(self.seals)
        self.assertIn(self.name, fresh.names())

    def test_claim_before_any_outcome_file(self):
        original = Path.mkdir
        def interrupt(path,*args,**kwargs):
            if path == self.folder / "outcome":
                raise OSError("stop before copy")
            return original(path,*args,**kwargs)
        with patch.object(Path,"mkdir",interrupt), patch.object(desktop.case,"reveal") as future:
            with self.assertRaises(OSError):
                self.store.reveal(self.name)
            future.assert_not_called()
        self.assertFalse((self.folder / "outcome").exists())
        for action in (self.store.read, self.store.reveal):
            with self.assertRaises(ValueError):
                action(self.name)

    def test_profile_probe_covers_real_temporary_export_paths(self):
        import os
        original_mkdir, original_open = os.mkdir, Path.open
        maxima = {}

        def record(path, kind):
            if not Path(path).is_relative_to(self.home):
                return
            relative = Path(path).relative_to(self.home)
            if relative.parts:
                group = "probe" if relative.parts[0].startswith(".probe-") else "episode"
                size = len(str(relative).encode("utf-16-le")) // 2
                maxima[group, kind] = max(size, maxima.get((group, kind), 0))

        def mkdir(path, *args, **kwargs):
            record(path, "dir")
            return original_mkdir(path, *args, **kwargs)

        def opening(path, *args, **kwargs):
            record(path, "file")
            return original_open(path, *args, **kwargs)

        with patch.object(os, "mkdir", mkdir), patch.object(Path, "open", opening):
            name = self.store.new()
            self.store.reveal(name)
        for kind, limit in (("dir", 118), ("file", 127)):
            self.assertEqual(maxima["episode", kind], limit)
            self.assertEqual(maxima["probe", kind], limit)

    def test_probe_preserves_plan_under_separate_folder_and_file_limits(self):
        import errno
        import os
        mkdir, opening = os.mkdir, Path.open
        root = self.home.parent / "профиль-🦝"
        shutil.copytree(self.home, root)
        store = desktop.Episodes(root)
        plan = store.read(self.name)
        stamp = desktop.inventory(root)

        def units(path):
            return len(str(path).encode("utf-16-le")) // 2

        def limited_mkdir(path, *args, **kwargs):
            if Path(path).is_relative_to(root) and units(path) > units(root) + 1 + dirs:
                raise OSError(errno.ENOENT, "directory limit")
            return mkdir(path, *args, **kwargs)

        def limited_open(path, *args, **kwargs):
            if path.is_relative_to(root) and units(path) > units(root) + 1 + files:
                raise OSError(errno.ENAMETOOLONG, "file limit")
            return opening(path, *args, **kwargs)

        for dirs, files in ((117, 129), (118, 126), (118, 127)):
            with self.subTest(dirs=dirs, files=files), patch.object(os, "mkdir", limited_mkdir), \
                    patch.object(Path, "open", limited_open):
                if (dirs, files) == (118, 127):
                    result = store.reveal(self.name, expected_pin=plan[0])
                    self.assertEqual(store.read(self.name)[1], result)
                    continue
                with patch.object(desktop.case, "_world") as future, patch.object(desktop.case, "prepare") as prepare:
                    with self.assertRaises(desktop.StorageProbeFailed):
                        store.new()
                    with self.assertRaises(desktop.StorageProbeFailed):
                        store.reveal(self.name, expected_pin=plan[0])
                    self.assertEqual(store.read(self.name), plan)
                    self.assertEqual(desktop.inventory(root), stamp)
                    prepare.assert_not_called()
                    future.assert_not_called()

    def test_window_probe_failure_before_new_or_reveal(self):
        w = self.controller()
        w.open()
        stamp = desktop.inventory(self.home)
        with patch.object(desktop, "_probe_paths", side_effect=desktop.StorageProbeFailed):
            for action, message in ((w.reveal, "План сохранён"), (w.new, "Новый пример не создан")):
                action()
                self.assertIsNone(w.active)
                self.assertIsNone(w.shown_pin)
                w.show_button.configure.assert_called_with(state="disabled")
                self.assertIn(message, w.label.call_args_list[-2].args[1])
                self.assertIn("длину пути", w.label.call_args.args[1])
                w.open()
                self.assertEqual(w.active, self.name)
        self.assertEqual(desktop.inventory(self.home), stamp)
        w.reveal()
        self.assertTrue(self.store.read(self.name)[1])

    def test_complete_visible_before_cleanup_and_lost_response(self):
        w = self.controller()
        w.picker.set(self.name)
        w.open()
        link = desktop.os.link
        claim = self.store.disclosures / self.name
        seen = []
        def publish(source, target):
            link(source, target)
            if target == claim / "complete":
                self.assertEqual(Path(source).parent.parent, self.store.disclosures)
                self.assertEqual(set(claim.iterdir()), {target})
                self.assertEqual(target.read_bytes(), b"started\n" + (self.seals / "outcome").read_bytes())
                result = desktop.Episodes(self.home).read(self.name)[1]
                self.assertTrue(result)
                seen.append(result)
                raise OSError("lost response")
        with patch.object(desktop.os, "link", publish):
            w.reveal()
        self.assertEqual(len(seen), 1)
        self.assertIsNone(w.active)
        w.show_button.configure.assert_called_with(state="disabled")
        with patch.object(desktop.case, "_world") as future:
            w.open()
            self.assertEqual(w.active, self.name)
            self.assertEqual(w.draw.call_args.args[1], seen[0])
            w.show_button.configure.assert_called_with(state="disabled")
            with self.assertRaises(ValueError):
                self.store.reveal(self.name)
            future.assert_not_called()

    def test_existing_seals_are_not_replaced_or_repaired(self):
        self.store.reveal(self.name)
        claim = self.store.disclosures / self.name
        for path in (self.seals / "started", self.seals / "outcome", claim / "complete"):
            original = path.read_bytes()
            with self.assertRaises(FileExistsError):
                desktop._publish_receipt(path, b"wrong")
            self.assertEqual(original, path.read_bytes())
            extra = path.parent / "tmp-old"
            extra.mkdir()
            with self.assertRaises(ValueError):
                self.store.read(self.name)
            self.assertTrue(extra.is_dir())
            extra.rmdir()
        self.assertTrue(self.store.read(self.name)[1])

    def test_short_outcome_or_final_seal_blocks_replay(self):
        for step in ("outcome", "complete"):
            name = self.store.new()
            target = (self.store.receipts if step == "outcome" else self.store.disclosures) / name / step
            original = desktop.persist
            def short(path, data):
                if (path.name == "receipt" and path.parent.parent == target.parent.parent
                        and (self.store.receipts / name / "started").exists()):
                    data = data[:40]
                original(path, data)
            with patch.object(desktop, "persist", short):
                with self.assertRaisesRegex(ValueError, "Incomplete receipt"):
                    self.store.reveal(name)
            self.assertFalse(target.exists())
            with patch.object(desktop.case, "_world") as future:
                for op in (self.store.read, self.store.reveal):
                    with self.assertRaises(ValueError):
                        op(name)
                future.assert_not_called()

    def test_incomplete_or_damaged_confirmation(self):
        publish = desktop._publish_receipt
        def interrupt(path,raw):
            if path.name == "complete":
                raise OSError("stop before confirmation")
            publish(path,raw)
        with patch.object(desktop,"_publish_receipt",interrupt):
            with self.assertRaises(OSError):
                self.store.reveal(self.name)
        claim = self.store.disclosures / self.name
        raw = (self.seals / "outcome").read_bytes()
        for value in (None,b"",raw,b"started\n"+raw+b"x",(self.seals / "plan").read_bytes()):
            if value is not None:
                (claim/"complete").write_bytes(value)
            with self.assertRaises(ValueError):
                self.store.read(self.name)
            with self.assertRaises(ValueError):
                self.store.reveal(self.name)
        (claim/"complete").write_bytes(b"started\n"+raw)
        self.assertTrue(self.store.read(self.name)[1])
        shutil.rmtree(claim)
        with self.assertRaises(ValueError):
            self.store.read(self.name)

    def test_other_name_cannot_inherit_an_intact_copy(self):
        self.store.reveal(self.name)
        new = self.name[:-1]+("0" if self.name[-1]!="0" else "1")
        for parent in (self.store.sessions,self.store.receipts,self.store.disclosures):
            shutil.copytree(parent/self.name,parent/new)
        with self.assertRaises(ValueError):
            self.store.read(new)
        self.assertTrue(self.store.read(self.name)[1])

    def test_original_receipts_read_only_and_upgrade_on_reveal(self):
        import json
        def original(path):
            fields = json.loads(path.read_bytes())
            path.write_bytes(desktop.as_bytes(fields[:3]))
        original(self.seals/"plan")
        first = (self.seals/"plan").read_bytes()
        self.assertIsNone(self.store.read(self.name)[1])
        self.store.reveal(self.name)
        verified = self.store.read(self.name)
        self.assertEqual(first,(self.seals/"plan").read_bytes())
        original(self.seals/"outcome")
        with self.assertRaises(ValueError):
            self.store.read(self.name)
        shutil.rmtree(self.store.disclosures)
        # Reconstruct the original format, which predates both protections.
        (self.seals/desktop.LEGACY_GUARD).unlink()
        before = desktop.inventory(self.home)
        self.assertEqual(verified,desktop.Episodes(self.home).read(self.name))
        self.assertEqual(before,desktop.inventory(self.home))
        with self.assertRaises(ValueError):
            self.store.reveal(self.name)


    def legacy_plan(self):
        import json
        path = self.seals/"plan"
        raw = desktop.as_bytes(json.loads(path.read_bytes())[:3])
        path.write_bytes(raw)
        return raw

    def test_legacy_guard_before_claim_and_no_future_on_failure(self):
        original = self.legacy_plan()
        mkdir = Path.mkdir
        def stop(path,*args,**kwargs):
            if path == self.store.disclosures:
                raise OSError("interrupted after guard")
            return mkdir(path,*args,**kwargs)
        with patch.object(desktop.case,"reveal") as future:
            with patch.object(Path,"mkdir",stop), self.assertRaises(OSError):
                self.store.reveal(self.name)
            self.assertEqual(original,(self.seals/"plan").read_bytes())
            self.assertFalse(self.store.disclosures.exists())
            self.assertEqual({p.name for p in self.seals.iterdir()},{"plan","legacy-started"})
            for op in (self.store.read,self.store.reveal):
                with self.assertRaises(ValueError):
                    op(self.name)
            future.assert_not_called()

    def test_legacy_guard_is_bound_and_survives_double_loss(self):
        original = self.legacy_plan()
        pin = self.store.read(self.name)[0]
        stamp = desktop.inventory(self.home)
        with self.assertRaises(desktop.PlanChanged):
            self.store.reveal(self.name,expected_pin=pin+"0")
        self.assertEqual(stamp,desktop.inventory(self.home))
        self.store.reveal(self.name,expected_pin=pin)
        self.assertEqual(original,(self.seals/"plan").read_bytes())
        guard = self.seals/"legacy-started"
        saved = guard.read_bytes()
        self.assertTrue(self.store.read(self.name)[1])
        guard.unlink()
        with self.assertRaises(ValueError):
            self.store.read(self.name)
        guard.write_bytes(desktop.as_bytes(["other",pin]))
        with self.assertRaises(ValueError):
            self.store.read(self.name)
        guard.write_bytes(saved)
        self.assertTrue(self.store.read(self.name)[1])
        shutil.rmtree(self.folder/"outcome")
        (self.seals/"outcome").unlink()
        self.assertNotEqual({p.name for p in self.folder.iterdir()},
                            {p.name for p in self.seals.iterdir()})
        with self.assertRaises(ValueError):
            self.store.reveal(self.name)

    def test_earlier_unguarded_upgrade_still_readable(self):
        self.legacy_plan()
        self.store.reveal(self.name)
        expected = self.store.read(self.name)
        (self.seals/"legacy-started").unlink()
        seal = self.store.disclosures/self.name/"complete"
        seal.write_bytes((self.seals/"outcome").read_bytes())
        before = desktop.inventory(self.home)
        self.assertEqual(desktop.Episodes(self.home).read(self.name),expected)
        self.assertEqual(before,desktop.inventory(self.home))

    def test_short_start_does_not_claim_or_call_provider(self):
        original = desktop.persist
        def short(path, data):
            original(path, data[:8])
        with patch.object(desktop, "persist", short), patch.object(desktop.case, "reveal") as future:
            with self.assertRaisesRegex(ValueError, "Incomplete receipt"):
                self.store.reveal(self.name)
            future.assert_not_called()
        self.assertFalse((self.seals / "started").exists())
        self.assertFalse(self.store.disclosures.exists())
        self.assertIsNone(self.store.read(self.name)[1])

    def test_start_survives_lost_response_before_directory(self):
        link = desktop.os.link
        marker = self.seals / "started"
        def interrupt(source, target):
            link(source, target)
            if target == marker:
                raise InterruptedError
        with patch.object(desktop.case, "reveal") as future:
            with patch.object(desktop.os, "link", interrupt), self.assertRaises(InterruptedError):
                self.store.reveal(self.name)
            self.assertTrue(marker.is_file())
            self.assertFalse(self.store.disclosures.exists())
            fresh = desktop.Episodes(self.home)
            for action in (fresh.read, fresh.reveal):
                with self.assertRaises(desktop.IncompleteSave):
                    action(self.name)
            future.assert_not_called()

    def test_current_start_bound_and_older_four_field_record_read_only(self):
        self.store.reveal(self.name)
        expected = self.store.read(self.name)
        marker = self.seals / "started"
        self.assertEqual(marker.read_bytes(), desktop.as_bytes([self.name, expected[0]]))
        for raw in (b"", desktop.as_bytes(["other", expected[0]]),
                    desktop.as_bytes([self.name, "0"*64]), None):
            if raw is None:
                marker.unlink()
            else:
                marker.write_bytes(raw)
            with self.assertRaises(ValueError):
                self.store.read(self.name)
        seal = self.store.disclosures / self.name / "complete"
        seal.write_bytes((self.seals / "outcome").read_bytes())
        stamp = desktop.inventory(self.home)
        fresh = desktop.Episodes(self.home)
        self.assertEqual(fresh.read(self.name), expected)
        with self.assertRaises(ValueError):
            fresh.reveal(self.name)
        self.assertEqual(desktop.inventory(self.home), stamp)

    def test_current_plan_needs_no_legacy_guard(self):
        self.store.reveal(self.name)
        self.assertEqual({p.name for p in self.seals.iterdir()},{"plan","outcome","started"})
        guard = self.seals/"legacy-started"
        guard.write_bytes(desktop.as_bytes([self.name,self.store.read(self.name)[0]]))
        with self.assertRaises(ValueError):
            self.store.read(self.name)


class Navigation(TestCase):
    def test_page_arrows_and_edges_do_not_consume_picker_events(self):
        root, canvas, picker = Mock(), Mock(), Mock()
        root.tk.call.return_value = "x11"
        desktop.bind_navigation(root,canvas,picker)
        keys = {call.args[0]:call.args[1] for call in root.bind.call_args_list}
        self.assertEqual(set(keys),{"<Home>","<End>","<Up>","<Down>","<Prior>","<Next>",
                                    "<MouseWheel>","<Button-4>","<Button-5>"})
        for handler in keys.values():
            self.assertIsNone(handler(Mock(widget=picker,delta=-120)))
        self.assertFalse(canvas.mock_calls)
        event = Mock(widget=Mock(), delta=-120)
        for key,n,step in (("Next",1,"pages"),("Prior",-1,"pages"),("Down",1,"units"),
                           ("Up",-1,"units"),("Button-4",-1,"units"),("Button-5",1,"units"),
                           ("MouseWheel",1,"units")):
            self.assertEqual(keys["<"+key+">"](event),"break")
            canvas.yview_scroll.assert_called_once_with(n,step)
            canvas.reset_mock()
        for key,x in (("Home",0),("End",1)):
            self.assertEqual(keys["<"+key+">"](event),"break")
            canvas.yview_moveto.assert_called_once_with(x)
            canvas.reset_mock()

    def test_windows_no_x11_button_binding(self):
        root = Mock()
        root.tk.call.return_value = "win32"
        desktop.bind_navigation(root,Mock(),Mock())
        self.assertFalse(any("Button-" in call.args[0] for call in root.bind.call_args_list))

    def test_glyph_box_fits_at_both_edges(self):
        for width in (180,204,205,320):
            for line in range(12,39):
                for text in (14,24,32,40):
                    xs,center,h = desktop.chart_geometry(width,line,text,4)
                    self.assertGreaterEqual(xs[0]-text/2,4)
                    self.assertLessEqual(xs[-1]+text/2,width-4)
                    self.assertGreaterEqual(center-line/2,35)
                    self.assertLessEqual(center+line/2,h-3)
                    self.assertGreater(min(b-a for a,b in zip(xs,xs[1:])),text)

    def test_keyboard_hooks_installed_during_initial_layout(self):
        import tkinter as tk
        from tkinter import ttk
        from unittest.mock import MagicMock
        with TemporaryDirectory() as folder, patch.multiple(tk,**{
                k:MagicMock() for k in ("Canvas","Button","Label","Frame")}), patch.multiple(
                ttk,Combobox=MagicMock(),Scrollbar=MagicMock()):
            root = MagicMock()
            w = desktop.Window(root, desktop.Episodes(Path(folder)/"empty"))
            keys = {call.args[0]:call.args[1] for call in root.bind.call_args_list}
            self.assertEqual(keys["<End>"](Mock(widget=w.new_button)), "break")
            w.canvas.yview_moveto.assert_called_once_with(1)
            events = {c.args[0] for c in w.picker.bind.call_args_list}
            self.assertTrue({"<FocusIn>","<FocusOut>","<<ComboboxSelected>>"} <= events)
            self.assertIn("<Return>", {c.args[0] for c in w.open_button.bind.call_args_list})

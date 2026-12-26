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
            self.assertEqual(card[3][1:4],[f"Вход {price}",f"Отмена {price-20}",f"Цель {price+20}"])

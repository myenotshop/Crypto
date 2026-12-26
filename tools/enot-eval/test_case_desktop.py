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

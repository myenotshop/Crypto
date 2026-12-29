"""Enumerate structural damage without ever supplying a real outcome.

Order of bits: started, claim, outcome directory, outcome receipt, conflict
receipt. Independent allow-list for *history only*. 00000 belongs exclusively
to the original checkpoint. Marker contents are deliberately nonsense.
"""
import itertools
import shutil

import disclosure_compare as diff
import test_disclosure_history as base

app = base.app
ALLOWED = {"10000", "01000", "11000", "11100", "11110", "11101"}


class Damage(base.Copies):
    def test_every_layout(self):
        control = self.x.x.top / "control"
        shutil.copytree(self.store.home, control)
        (app.Episodes(control).paths(self.name)[1] / app.START).write_bytes(b"SECRET")
        for row in itertools.product("01", repeat=5):
            mask = "".join(row)
            with self.subTest(mask=mask):
                root = self.x.x.top / mask
                shutil.copytree(self.store.home, root)
                store = app.Episodes(root)
                folder, anchors = store.paths(self.name)
                claim = store.disclosures / self.name
                outcome = folder / "outcome"
                for flag, target in zip(row, (anchors / app.START, claim, outcome,
                                              anchors / "outcome", anchors / app.CONFLICT),
                                        strict=True):
                    if flag == "1":
                        if target in (claim, outcome):
                            target.mkdir(parents=True)
                            (target / "untrusted").write_bytes(b"SECRET")
                        else:
                            target.write_bytes(b"SECRET")
                before = app.inventory(root)
                args = root, *self.args[1:]
                code, text = base.history.inspect(*args)
                self.assertEqual(code, 0 if mask in ALLOWED else 2)
                self.assertEqual(base.demo.REASON in text, mask in ALLOWED)
                self.assertNotIn("SECRET", text)
                self.assertEqual(base.fixture.check.inspect(*args)[0],
                                 0 if mask == "00000" else 2)
                rc, message = diff.compare(control, *args)
                expected = 0 if mask == "10000" else 3 if mask in ALLOWED | {"00000"} else 2
                self.assertEqual(rc, expected, message)
                self.assertNotIn(base.demo.REASON, message)
                self.assertNotIn("SECRET", message)
                self.assertEqual(before, app.inventory(root))
                shutil.rmtree(root)

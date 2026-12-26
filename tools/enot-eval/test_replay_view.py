from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

import replay_view as ui
import linked
import trial
from test_linked import demo


class Inspector(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        refs, frozen, heads = demo(self.root)
        self.run0 = linked.evaluate(refs,frozen,heads)["local"]["diagnostic"]["runs"][1]
        self.cards, self.prices = {}, {}
        for (folder,pin), head in zip(refs, heads):
            result = trial.release(folder,pin,None,expected_head=head)
            for c in result["cards"]:
                if c["actor"]=="local":
                    key=c["snapshot"],c["symbol"]
                    self.cards[key]=c
                    self.prices[key]=result["future"]["prices"][c["symbol"]]

    def test_complete(self):
        seq=ui.audit(self.run0,self.cards,self.prices)
        self.assertEqual(seq[1:4], (("skip",ui.B),("exit",ui.A),("enter",ui.C)))

    def test_wrong_amounts(self):
        for f in ("after","before","fee","locked"):
            r = deepcopy(self.run0)
            r["ledger"][2][f] += 1
            with self.assertRaises(ValueError):
                ui.audit(r,self.cards,self.prices)

    def test_action_and_status_disagree(self):
        self.cards[("two:snap",ui.C)]["action"]="pass"
        with self.assertRaises(ValueError):
            ui.audit(self.run0,self.cards,self.prices)

    def test_omitted_candidate(self):
        del self.run0["ledger"][1]
        with self.assertRaises(ValueError):
            ui.audit(self.run0,self.cards,self.prices)

    def test_self_contained(self):
        with TemporaryDirectory() as t:
            page=ui.render(Path(t))
        self.assertEqual(page.count('type="radio"'),3)
        self.assertEqual(page.count('class="scene '),3)
        self.assertNotIn("<script",page)
        self.assertNotIn(" src=",page)
        self.assertIn("−4",page)
        self.assertIn("+9",page)

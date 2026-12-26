"""A shared tape is a constraint on the group, never a source of extra fills."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import linked
import test_intent as fixture
import tick_horizon as tape
import trial
from test_tick_horizon import trade, mark, batch, H, S
from test_trial import A, B, T


def rows(first, second):
    return [trade(price=first), trade(9,H+500,H+540,second), trade(10,H+1000,H+1040,45)]


class Shared(TestCase):
    def prepare(self, pieces, actions=("now","now")):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        driver = fixture.Intent()
        driver.root = Path(tmp.name)
        refs = [driver.prepare([choice], T+i*1000, 40, outcome_source=tape.SOURCE,
                               tape_wait_ms=35000) for i,choice in enumerate(actions)]
        frozen = linked.freeze(refs)
        receipts = []
        for ref, piece in zip(refs,pieces,strict=True):
            receipts.append(linked.release_next(refs,frozen,receipts,lambda:batch(ref,piece)))
        return refs,frozen,receipts

    def test_compatible_controls(self):
        for a,b in [(50,30),(30,50)]:
            x = rows(a,b)
            group = self.prepare([x,x[::-1]])
            plan = trial._plan(*group[0][0])
            self.assertEqual(plan["tape"]["from_ms"], H-2000)
            for result in linked.evaluate(*group).values():
                self.assertEqual(result["diagnostic"]["entry_first"]["net"],-4)

    def test_mixed_prices_before_any_account_even_on_restart(self):
        group = self.prepare([rows(50,30),rows(30,50)])
        with patch.object(linked, "_account") as account:
            with self.assertRaisesRegex(ValueError, "Incompatible tape content"):
                linked.evaluate(*group)
            account.assert_not_called()
        refs,frozen,receipts = group
        arg = json.dumps(([(str(f),p) for f,p in refs],frozen,receipts))
        script = """import json,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import linked
refs,f,r=json.loads(sys.argv[2])
try:
    linked.evaluate([(Path(x),p) for x,p in refs],f,r)
except ValueError as e:
    print(e)
"""
        message = subprocess.check_output([sys.executable,"-I","-B","-c",script,
                                           str(Path(__file__).resolve().parent),arg],text=True)
        self.assertIn("Incompatible tape content",message)

    def test_non_entry_still_constrains_receipts(self):
        for choice in ("wait","pass","unknown"):
            group = self.prepare([[trade(),mark(got=H+100)], [trade(),mark(got=H+34000)]],
                                 ("now",choice))
            with self.assertRaisesRegex(ValueError,"Incompatible tape receipts"):
                linked.evaluate(*group)

    def test_no_backfill_or_mutation(self):
        later = trade(9,H,H+35001,50)
        group = self.prepare([[trade(),dict(later,price=None)],
                              [trade(),later,trade(10,H+1000,H+35003,45)]])
        paths = [folder/"outcome.json" for folder,_ in group[0]]
        saved = [p.read_bytes() for p in paths]
        result = linked.evaluate(*group)["local"]
        self.assertEqual(result["status"],"incomplete")
        self.assertEqual([d["exit_reason"] for d in result["decisions"]],["no_boundary",None])
        self.assertEqual(saved,[p.read_bytes() for p in paths])

    def test_receipt_multiplicity_and_edges(self):
        x = trade()
        for at in (H+40,H+100):
            row = dict(x,received_ms=at)
            a = (S,H+40,H+100,[row,row])
            b = (S,H+40,H+100,[row])
            tape.verify_group([a,a])
            with self.assertRaisesRegex(ValueError,"receipts"):
                tape.verify_group([a,b])
        tape.verify_group([(S,H,H+40,[x]), (S,H+41,H+100,[])])
        tape.verify_group([(S,H,H+39,[]), (S,H+40,H+100,[x])])

    def test_non_adjacent_even_without_overlap(self):
        p = (S,H,H+100,[trade()])
        q = (S,H+101,H+200,[])
        r = (S,H+201,H+300,[trade(price=90,got=H+250)])
        tape.verify_group([p,q])
        tape.verify_group([q,r])
        with self.assertRaisesRegex(ValueError,"content"):
            tape.verify_group([p,q,r])
        with self.assertRaisesRegex(ValueError,"content"):
            tape.verify_group([p,(S,H+201,H+300,[mark(7)])])

    def test_different_streams_and_invalid_portion(self):
        other = S.removesuffix(A)+B
        p = (S,H,H+100,[trade()])
        tape.verify_group([p,(other,H,H+100,[dict(trade(price=75),stream=other)])])
        with self.assertRaisesRegex(ValueError,"Broken tape portion"):
            tape.verify_group([p,(S,H,H+100,[trade(),trade(price=1)])])
        with self.assertRaisesRegex(ValueError,"Broken tape portion"):
            tape.verify_group([(S,H,H+100,[mark(edge=1,got=H)])])

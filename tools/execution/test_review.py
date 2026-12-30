import shutil
import json
import tempfile
import unittest
from pathlib import Path
from review import BASE, HISTORY, PINS, RUN, inspect

class EvidenceTests(unittest.TestCase):
    def denied(self, value, result):
        self.assertIs(value['entry_allowed'],False)
        self.assertIs(value['new_risk'],False)
        self.assertIs(value['verified'],False)
        self.assertEqual(value['result'],result)
        self.assertEqual(value['orders'],0)

    def test_successful_reproduction_stays_closed(self):
        result = inspect(RUN)
        self.assertEqual(result,json.loads((BASE/'decision.json').read_bytes()))
        self.assertIs(result['verified'],True)
        self.assertIs(result['entry_allowed'],False)
        self.assertIs(result['research_passed'],False)
        self.assertEqual(result['result'],'rejected')

    def test_unregistered_no_substitution(self):
        for key in [None,True,0,'H',RUN.replace('T+1','T+2'),RUN+' ',[RUN],{'id':RUN,'pass':True}]:
            self.denied(inspect(key),'not_registered')

    def test_missing_or_changed_exit_evidence(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            shutil.copytree(BASE/'cases',root/'cases')
            for name in ['account.json','results.json']:
                shutil.copyfile(BASE/name,root/name)
            for name in ['cases/BTCUSDT.csv','cases/checks.json','results.json','account.json']:
                path = root/name
                data = path.read_bytes()
                path.unlink()
                self.denied(inspect(RUN,root),'evidence_unavailable')
                path.write_bytes(data[:-8])
                self.denied(inspect(RUN,root),'evidence_unavailable')
                path.write_bytes(data)
            p = root/'account.json'
            p.write_text(p.read_text().replace('"entry_allowed": false','"entry_allowed": true'))
            self.denied(inspect(RUN,root),'evidence_unavailable')

    def test_do_not_flip_history(self):
        with tempfile.TemporaryDirectory() as d:
            h = Path(d)
            for name in PINS:
                shutil.copyfile(HISTORY/name,h/name)
            for name in PINS:
                p = h/name
                original = p.read_bytes()
                p.write_text('{"passed":true,"entry_allowed":true}')
                self.denied(inspect(RUN,BASE,h),'evidence_unavailable')
                p.write_bytes(original)


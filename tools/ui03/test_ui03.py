"""Offline consistency tests. These public fixtures are not a transfer exam."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import build as b
from enot import decide


def node(body,data):
    code="""const {reader,cut,evolution}=require('./reader.js');
    const input=JSON.parse(require('fs').readFileSync(0,'utf8'));
    const result=(()=>{"""+body+"""})();
    process.stdout.write(JSON.stringify(result));"""
    proc=subprocess.run(['node','-e',code],cwd=b.ROOT,input=json.dumps(data),text=True,
                        check=True,capture_output=True)
    return json.loads(proc.stdout)


class Verify(unittest.TestCase):
    def test_engine_parity(self):
        packets=[]
        for seed in range(128):
            rows=b.ai.raw(seed,8)
            mirror=[dict(r,o=1000-r['o'],c=1000-r['c'],h=1000-r['l'],l=1000-r['h']) for r in rows]
            for sample in (rows,mirror):
                for t in range(1,9):
                    packets.append(b.ai.packet(sample,t,8,tolerance=[0,2,3,None][seed%4],shelf=bool(seed%3)))
        raw=b.streams('main')[b.A]
        for change in (dict(received=8),dict(received=2),dict(final=False),dict(l=0),dict(stream='foreign')):
            packets.append(b.ai.packet(raw[:5]+[dict(raw[5],**change)]+raw[6:],7,8))
        packets.append(b.ai.packet(raw+[dict(raw[2],h=70,received=7)],7,8))
        actual=node('return input.map(reader)',packets)
        self.assertEqual(len(packets),2054)
        self.assertEqual(len(actual),len(packets))
        for p,out in zip(packets,actual,strict=True):
            self.assertEqual(decide(**p),out)

    def test_no_hint(self):
        for t in (5,6):
            p=b.packet(b.streams('main')[b.A],t)
            self.assertEqual(p,b.packet(b.streams('fork')[b.A],t))
            self.assertEqual(set(p),{'t','length','rows','tolerance','shelf'})
            self.assertTrue(all(r['received']<=t and r['end']<=t for r in p['rows']))
            self.assertEqual(b.ai.answer(p),decide(**p))
        with self.assertRaises(ValueError):
            b.packet([dict(b.streams('main')[b.A][0],hint='buy')],5)

    def test_delivery(self):
        rows=b.streams('main')[b.A]
        repeat=rows+[dict(rows[2],received=7)]
        self.assertEqual(b.packet(rows,7),b.packet(repeat,7))
        bad=rows+[dict(rows[2],h=68,received=7)]
        self.assertEqual(decide(**b.packet(bad,6))['action'],'mark')
        self.assertEqual(decide(**b.packet(bad,7))['issues'],[['duplicate',3]])
        self.assertEqual(node('return input.map(x=>reader(cut(x,7)))',[repeat,bad]),
                         [decide(**b.packet(x,7)) for x in (repeat,bad)])

    def test_expiry(self):
        times=[4,9,500,1000000000]
        for t in times:
            with self.assertRaises(ValueError):
                b.packet(b.streams('main')[b.A],t)
        self.assertTrue(node("""return input.every(t=>{
            try{cut([],t);return false}catch(e){return e.message==='expired snapshot'}
        })""",times))

    def test_radar(self):
        oi={b.A:900,b.B:700}
        self.assertEqual(b.select(oi)['volumes'],{b.A:230,b.B:287,b.C:98})
        self.assertEqual(b.select(oi)['focus'],b.A)
        self.assertEqual(b.select({b.A:700,b.B:900})['focus'],b.B)
        with self.assertRaises(ValueError):
            b.select(oi,missing=b.C)

    def test_rule_pin(self):
        with patch.object(b,'RULE','wrong'):
            with self.assertRaises(ValueError):
                b.pin()

    def test_repeated_breach(self):
        # Same failure mode, two markets. A breach does not prove the original mark wrong.
        for sym,field,delta in [(b.A,'h',3),(b.B,'l',-2)]:
            source=b.streams('main')[sym]
            marked=b.ai.answer(b.packet(source,6))
            revised=b.ai.answer(b.packet(source,7))
            self.assertEqual(marked['action'],'mark')
            self.assertEqual(revised['action'],'no_match')
            invalidated=revised['sides'][field]['comparisons'][0]
            self.assertEqual(invalidated['state'],'breached_later')
            self.assertEqual(invalidated['breach']['price']-source[1][field],delta)
            self.assertEqual(invalidated['breach']['known'],7)
            self.assertEqual(b.ai.answer(b.packet(source,6)),marked)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as root:
            root=Path(root)
            page=root/'demo.html'
            cases=b.build(page,root)
            v=page.read_bytes()
            self.assertNotIn(b'previous_pair_t',v)
            self.assertNotIn(b'"answer":',v)
            logs=node('return input.map(e=>evolution(e,8))',cases)
            self.assertEqual(logs[0][:2],logs[4][:2])
            self.assertNotEqual(logs[0][2],logs[4][2])
            for i,(e,log) in enumerate(zip(cases,logs,strict=True)):
                db=b.ai.open_db(root/(e['id']+'.db'))
                records=[json.loads(s) for s in b.ai.export(db).splitlines()]
                db.close()
                for step,r in zip(log,records,strict=True):
                    self.assertEqual(step['decision'],r['answer'])
                    self.assertEqual(step['transitions'],r['previous_pair_t'])
                actions=[s['decision']['action'] for s in log]
                if i==5:
                    self.assertEqual(actions,['wait','mark','abstain','abstain'])
                    self.assertEqual(log[-1]['decision']['issues'],[['duplicate',3]])
                    continue
                self.assertEqual(actions,['wait']+(['abstain','abstain','no_match'] if i in (2,3)
                                  else ['mark']+(['mark'] if i==4 else ['no_match'])*2))
                if i!=4:
                    self.assertEqual(log[-1]['transitions'][0][-1],6 if i<2 else None)
            b.build(page,root)
            self.assertEqual(v,page.read_bytes())
            for i,sql in enumerate(["DELETE FROM log WHERE t=8","UPDATE log SET record='{}' WHERE t=5",
                                    "UPDATE receipt SET rule='wrong'"]):
                db=b.ai.open_db(root/(cases[i]['id']+'.db'))
                with db: db.execute(sql)
                db.close()
                with self.assertRaises(ValueError):
                    b.run(b.CASES[i],root)


if __name__=='__main__':
    unittest.main()

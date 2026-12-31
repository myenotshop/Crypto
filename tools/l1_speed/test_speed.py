from pathlib import Path
import json,os,tempfile,unittest
from packets import bundle
from review import review, classify, CASES, PEOPLE

class Speed(unittest.TestCase):
    def test_frame_classes(self):
        self.assertEqual([classify(set(x),set(y)) for x,y in
            (('',''),('','1'),('1',''),('1','1'),('12','23'),('1','2'))],
            ['neither','claude_only','codex_only','same','partial','disjoint'])

    def test_saved_candidate(self):
        root=Path(os.environ.get('L1_ROOT',Path(__file__).resolve().parents[2]))
        with tempfile.TemporaryDirectory() as t:
            dest=Path(t)
            r=review(root,dest)
            self.assertEqual(sum(r['cues'].values()),2324)
            self.assertEqual(r['common_pairs'],2361)
            self.assertIn(309,r['parts'])
            self.assertFalse(r['ready_for_training'])
            for name in ('links.csv','results.json'):
                self.assertEqual((dest/name).read_bytes(),(Path(__file__).parent/'verified'/name).read_bytes())
            i=bundle(root,dest/'a')
            self.assertEqual(i,bundle(root,dest/'b'))
            self.assertFalse(i['accepted'] or i['training_enabled'] or i['calls'])
            self.assertEqual(len(i['cases']),2*len(CASES))
            for row in i['cases']:
                path=dest/'a'/row['side'].replace(' ','_')/(row['section']+'.json')
                packet=json.loads(path.read_bytes())
                self.assertEqual(packet['line'],row['side'])
                self.assertEqual([x['cue'] for x in packet['cues']],list(range(row['first'],row['last']+1)))
                self.assertTrue(packet['requires_original_media'])
                for part in packet['parts'].values():
                    self.assertNotIn(PEOPLE[0],part)
                    self.assertNotIn(PEOPLE[1],part)
            with self.assertRaises(FileExistsError):bundle(root,dest/'a')

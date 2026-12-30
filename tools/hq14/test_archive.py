import unittest,json,os
from pathlib import Path
from episode_plan import build,HERE
from archive_audit import pool,measure

class Episodes(unittest.TestCase):
    def test_complete(self):
        p,d=build(HERE.parents[1])
        self.assertEqual(d,json.loads((HERE/'episodes.json').read_bytes()))
        self.assertEqual((len(p),d['pictures'],d['cues']), (137,16673,2324))
        self.assertFalse(d['unresolved_time'])
        self.assertEqual(d['with_frame_in_same_episode'],38)
        self.assertTrue(all(set(r)=={'core','interval','srt','indexed_frames','prior_context','next_context'} for r in p))
        self.assertEqual(len(d['gaps_ge5s']),36)
        self.assertFalse(d['training'] or d['accepted'])
    def test_simulation(self):
        self.assertEqual(pool([5,2,1],2),5)
        self.assertEqual(pool([5,2,1],1),8)
    @unittest.skipUnless(os.environ.get('L1_ARCHIVE'),'requires original private archive')
    def test_full_zip(self):
        result=measure(Path(os.environ['L1_ARCHIVE']))
        self.assertEqual(result['saved_by_run'],[766,75,300,97,357])
        self.assertEqual(result['unmatched_counter'],[4,2,5,3,4])
        self.assertEqual(result['readers']['Codex']['saved'],798)
        self.assertEqual(result['readers']['Claude Code']['saved'],797)
        self.assertEqual(json.loads(json.dumps(result)),json.loads((HERE/'cache_result.json').read_bytes()))

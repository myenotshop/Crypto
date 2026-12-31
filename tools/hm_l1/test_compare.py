import copy
from pathlib import Path
import os
import tempfile
import unittest

from compare import bridge, main, map_parts, read, source

class Timing(unittest.TestCase):
    def test_exact_boundary(self):
        matches,rows=bridge({1:(100,200),2:(200,300)}, {1:1,2:2},
                            [(100,3,1),(200,4,2),(300,5,2)])
        self.assertEqual(matches,{1:(1,1),2:(1,1)})
        self.assertEqual(rows,[])

    def test_no_evidence(self):
        matches,rows=bridge({5:(101,150)},{5:1},[(100,4,1),(150,5,2)])
        self.assertEqual(matches[5],(0,0))
        self.assertEqual(rows,[])

    def test_neighbour_not_double_counted(self):
        matches,rows=bridge({5:(100,170),6:(150,210)}, {5:1,6:2},
                            [(150,9,2),(160,10,2)])
        self.assertEqual(matches,{5:(0,2),6:(2,2)})
        self.assertEqual(rows,[[5,100,170,1,2,9,150,2]])

    def test_bad_digest(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            (root/'corrupt').write_bytes(b'bad data')
            with self.assertRaisesRegex(ValueError,'source mismatch'):
                read(root,'corrupt','0'*64)

@unittest.skipUnless(os.environ.get('ENOT_ROOT'),'set ENOT_ROOT to the pinned repository')
class Lesson(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root=Path(os.environ['ENOT_ROOT'])
        cls.meta,cls.parts,cls.cues,_,_=source(cls.root)

    def test_reproduce(self):
        with tempfile.TemporaryDirectory() as temp:
            dest=Path(temp)/'result'
            actual=main(self.root,dest)
            expected=Path(__file__).parent/'verified'
            self.assertFalse(actual['lesson_accepted'])
            self.assertEqual(len(list(dest.iterdir())),3)
            for p in dest.iterdir():
                self.assertEqual(p.read_bytes(),(expected/p.name).read_bytes())

    def test_missing_part_rejected(self):
        with self.assertRaisesRegex(ValueError,'frame gap'):
            map_parts(self.parts[:308]+self.parts[309:],self.meta,self.cues)

    def test_duplicate_cue_rejected(self):
        rows=copy.deepcopy(self.parts[:1])
        for value in rows[0].values():
            value['lines'].append(1)
        with self.assertRaisesRegex(ValueError,'repeated cue'):
            map_parts(rows,self.meta,self.cues)

    def test_different_source_selection(self):
        rows=copy.deepcopy(self.parts[:1])
        rows[0]['Codex']['shown'].pop()
        with self.assertRaisesRegex(ValueError,'input disagreement'):
            map_parts(rows,self.meta,self.cues)

    def test_absent_claim(self):
        rows=copy.deepcopy(self.parts[:1])
        rows[0]['Claude Code']['rules']=' '
        with self.assertRaisesRegex(ValueError,'no response'):
            map_parts(rows,self.meta,self.cues)


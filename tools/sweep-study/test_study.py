import unittest
from collections import Counter
from study import signals, play, events, evaluate


class Study(unittest.TestCase):
    def setUp(self):
        self.b = [(100,103,99,101),(101,104,100,102),(102,105,101,104)] + [(104,106,103,105)]*6

    def test_close_then_entry(self):
        self.assertEqual(signals(self.b,100), (0,0,1,2))
        self.assertEqual(play(self.b,1,98,0),(.75,'time'))
        self.assertAlmostEqual(play(self.b,0,98,.0014)[0],(4-.1414)/(3+.1414))

    def test_gap_and_stopped_before_entry(self):
        self.b[1]=(101,101,98,100)
        self.assertEqual(play(self.b,0,98,.0014),(-1,'stop'))
        self.assertEqual(play(self.b,1,98,.0014),(0,'cancel'))
        self.b[2]=(97,99,95,96)
        self.b[1]=(101,102,100,101)
        self.assertEqual(play(self.b,0,98,0),(-4/3,'stop'))
        self.assertEqual(play(self.b,1,98,0),(0,'cancel'))

    def test_signal_prefix_equal_is_not_return(self):
        self.b[0]=(100,102,99,100)
        self.b[1]=(100,101,99,100)
        self.assertEqual(signals(self.b,100),(0,2,None,None))
        self.b[2]=(100,101,99,100)
        self.assertEqual(signals(self.b,100),(0,None,None,None))
        self.assertEqual(play(self.b,None,98,0),(0,'absent'))

    def test_mirror_cooldown_and_both(self):
        bars = [[i,100,101,99,100,1] for i in range(34)]
        bars[16][3]=98
        bars[17][3]=97
        bars[25][2:4]=[103,96]
        opposite=[[i,200-o,200-l,200-h,200-c,v] for i,o,h,l,c,v in bars]
        c=Counter()
        e=list(events(dict(A=bars,B=opposite),c))
        self.assertEqual((len(e),c['both']),(2,2))
        self.assertEqual([r[1] for r in e],['long','short'])
        a,b=evaluate(e)
        self.assertEqual(a['early'],b['early'])
        self.assertEqual(a['lag_return'],(0,'absent'))

    def test_future_never_changes_signal_or_prior_stop(self):
        before=signals(self.b,100)
        self.b[3]=(104,104,97,97)
        self.b[8]=(999,1001,999,1000)
        self.assertEqual(signals(self.b,100),before)
        self.assertEqual(play(self.b,2,98,0),(-1,'stop'))


if __name__=='__main__':
    unittest.main()

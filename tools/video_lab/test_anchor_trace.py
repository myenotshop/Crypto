import unittest
from anchor_trace import trace


class TraceTests(unittest.TestCase):
    def run_trace(self, values, gap=None, busy=(), short=None):
        bounds = [(i+(gap is not None and i>=gap), i+1+(gap is not None and i>=gap))
                  for i in range(len(values))]
        source = dict(state="local_only", breaks=[] if gap is None else [dict(frame=gap)],
                      checked_transitions=len(values)-1-int(gap is not None),
                      busy=[dict(first=a,last=b) for a,b in busy])
        def read(i):
            return bytes([values[i]])*(5 if i==short else 6)
        def locate(a,b,size):
            if b[0]==255:
                return None
            return dict(isolated=[b[0]-a[0]] if a!=b else [])
        return trace(bounds,source,read,(2,2),locate)["rows"]

    def test_single_and_tail(self):
        rows = self.run_trace([1,2,1,3])
        self.assertEqual([r["state"] for r in rows], ["reference","visible","changed","visible"])
        self.assertEqual(rows[-1]["end_s"],4)

    def test_reversal_and_overload(self):
        rows = self.run_trace([1,2,2,255,255,255,1],gap=2)
        self.assertEqual([r["state"] for r in rows[2:6]],["gap"]+["overload"]*3)
        self.assertEqual(rows[-1]["anchor"],2)
        self.assertEqual(rows[-1]["segments"]["isolated"],[-1])

    def test_busy_includes_first_and_last(self):
        rows = self.run_trace(list(range(10)),gap=2,busy=[(2,7)])
        self.assertTrue(rows[2]["after_gap"])
        self.assertEqual([r["state"] for r in rows[2:8]],["busy"]*6)
        self.assertEqual(rows[8]["anchor"],7)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            self.run_trace([1]*8,gap=4,busy=[(1,6)])
        with self.assertRaises(ValueError):
            self.run_trace([1,2,3],short=2)


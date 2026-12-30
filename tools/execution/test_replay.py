import unittest
from dataclasses import replace
from replay import M, START, conflicts, replay, stats, report

class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.rows = {START + i*M:(10000,10000,10000,10000) for i in range(1,8)}

    def run_case(self):
        return replay(self.rows, 'BTCUSDT', START)

    def test_no_touch(self):
        x = self.run_case()
        self.assertEqual((x.first,x.stop,x.u), (0, False, START+6*M))
        self.assertEqual(stats([x],'late')['mean_net_bp'], -14)

    def test_threshold_equal_and_gap(self):
        self.rows[START+M] = (10000,10100,9900,9970)
        self.rows[START+2*M] = (9800,9970,9800,9970)
        self.rows[START+3*M] = (10100,10100,10000,10000)
        x = self.run_case()
        self.assertEqual((x.first, x.stop, x.u), (START+2*M, True, START+2*M))
        self.assertEqual((x.open, x.late, x.touch), (9800,10100,9800))
        self.assertEqual(stats([x],'open')['max_worse_bp'],170)
        self.assertEqual(stats([x],'late')['better'],1)
        self.assertEqual(stats([x],'late')['max_worse_bp'],0)

    def test_recovery(self):
        self.rows[START+M] = (10000,10020,9970,9990)
        self.rows[START+2*M] = (9991,10000,9900,9990)
        x = self.run_case()
        self.assertEqual((x.stop,x.touch,x.open), (False,9991,10000))
        self.assertEqual(x.due('touch'), START+2*M)
        self.assertEqual(x.due('late'), START+7*M)

    def test_touch_before_stop(self):
        self.rows[START+M] = (10000,10020,9969,9971)
        self.rows[START+2*M] = (9991,10000,9900,9920)
        x = self.run_case()
        self.assertTrue(x.stop)
        self.assertLess(x.first, x.u)
        self.assertEqual(x.touch,9991)
        self.assertEqual(stats([x],'touch')['mean_net_bp'],-23)

    def test_late_price_does_not_change_trigger(self):
        base = self.run_case()
        self.rows[START+7*M] = (9500,12000,5000,5050)
        self.assertEqual(replace(base,late=9500), self.run_case())

    def test_incomplete_or_invalid(self):
        for value in (None,(True,10000,1,10000),(0,10000,0,9999),(10100,10000,9970,9970)):
            self.rows[START+7*M] = value
            with self.assertRaises(ValueError):
                self.run_case()

    def test_same_boundary_still_reserved(self):
        x = self.run_case()
        y = replace(x, t=START+5*M, u=x.u+5*M)
        self.assertEqual(conflicts([x,y],'open'), dict(same_boundary=1,still_open=0))
        self.assertEqual(conflicts([x,y],'late'), dict(same_boundary=0,still_open=1))
        self.assertEqual(conflicts([x,replace(y,symbol='ETHUSDT')],'late')['still_open'],0)

    def test_no_phantom_extension(self):
        x = self.run_case()
        xs = [replace(x, t=x.t+i*5*M, u=x.u+i*5*M) for i in range(3)]
        self.assertEqual(conflicts(xs,'late')['still_open'], 1)

    def test_duplicate_and_missing(self):
        x = self.run_case()
        for xs in ([x,x], [x], []):
            with self.assertRaises(ValueError):
                report(xs)


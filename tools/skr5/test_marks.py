"""Reproduce the two unequal last values submitted for one coverage time."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from audit import inspect, lr, require
from check import FIRST, LAST, TWO, D, fixture, mark


def probe():
    key = lr.pin(TWO)
    def case(first, second, got, through=None):
        a = mark(FIRST,first)
        b = dict(mark(FIRST,second),got_ms=got)
        if through is not None:
            b['through_ms']=through
        with TemporaryDirectory() as tmp:
            src=fixture(TWO,key,[a,b,mark(LAST,0)],Path(tmp))
            original=lr.resolve(TWO,key,src)[0]
            report=inspect(TWO,key,src,{})
            require(original['status']=='verified' and original['actual']==[D], 'baseline changed')
            require(report['entry_allowed'] is False,'admission')
            return report

    a, d = FIRST.at_ms,FIRST.deadline_ms
    results = {}
    for label,first,second,got in [('simultaneous',0,2,a+10),('reverse',2,0,a+10),
                                  ('on_deadline',0,2,d)]:
        r=case(first,second,got)
        v=r['views'][0]
        require(v['status']=='conflict' and v['seen']==[D] and v['checked'] is None and
                v['membership']=={D:'not_established'}, 'ambiguous last accepted')
        require(r['global_status']=='invalid' and r['checks'] is None and
                r['cause']=='ambiguous mark at same horizon', 'aggregate not blocked')
        results[label]=v['status']
    repeat=case(0,0,a+10)
    require(repeat['views'][0]['status']=='verified','duplicate blocked')
    results['exact_repeat']='verified'
    later=case(0,2,d+1)
    require(later['views'][0]==repeat['views'][0] and later['global_status']=='invalid'
            and later['views'][1]['status']=='conflict', 'future rewrote previous view')
    results['after_deadline']=[r['status'] for r in later['views']]
    # Different covered instants are not the same mark identity.
    other=case(0,2,d,through=a+1)
    require(other['views'][0]['status']=='verified','different horizons merged')
    results['different_horizons']='verified'
    return dict(before='verified',original_uid=D,events_received=0,after=results)


class Marks(TestCase):
    def test_equal_horizon(self):
        probe()

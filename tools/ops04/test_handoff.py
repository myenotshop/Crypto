from dataclasses import replace
import json
from pathlib import Path
from unittest import TestCase
from handoff import Plan, reuse, worksheet, overlap
from prepare import Index, git_blob
from test_ops import PATH, EXAMPLE, PIN


class Reuse(TestCase):
    def setUp(self):
        self.p=Plan('HM-V1-1',1,'HM-V1-2',PIN,PATH,git_blob(EXAMPLE),3,((2,2),(3,3)))
        self.f=dict(paused=False,existing=False,another_owner=False,prior_disclosed=False,
                    source_checked=True,current_final_read_back=True,timing_permitted=True,fresh_refs=True)

    def test_clean(self):
        index=Index.build(EXAMPLE,self.p.blob)
        self.assertIn('#L6-L8',worksheet(index,self.p))
        self.assertEqual(reuse(self.p,self.p,self.f),'REUSE_ARITHMETIC_ONLY')

    def test_all_missing_or_bad_flags(self):
        for k in self.f:
            for bad in (None,not self.f[k],int(self.f[k]),'yes'):
                f=self.f.copy()
                if bad is None:
                    del f[k]
                else:
                    f[k]=bad
                self.assertNotEqual(reuse(self.p,self.p,f),'REUSE_ARITHMETIC_ONLY',k)

    def test_source_and_boundaries(self):
        for change in [dict(source='b'*40),dict(blob='2'*40),dict(path=PATH+'x'),
                       dict(parts=((2,3),)),dict(end=4,parts=((2,4),))]:
            self.assertEqual(reuse(self.p,replace(self.p,**change),self.f),'DISCARD')
        for parts in ((),((2,2),),((2,2),(2,3)),((3,3),)):
            with self.assertRaises(ValueError):
                replace(self.p,parts=parts)
        with self.assertRaises(ValueError):
            replace(self.p,next_id='HM-V1-3')
        with self.assertRaises(ValueError):
            worksheet(Index.build(EXAMPLE,self.p.blob),replace(self.p,blob='1'*40))

    def test_past_is_not_savings(self):
        data=json.loads(Path(__file__).with_name('events.json').read_text())
        s=overlap(data)
        self.assertEqual((s['count'],s['observed_s'],s['hypothetical_upper_s']),(83,34561,7217))
        self.assertLessEqual(s['fixed_30s_s'],83*30)

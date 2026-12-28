import copy
import json
from pathlib import Path
from unittest import TestCase
from prepare import Index, git_blob, render
from timeline import summary

EXAMPLE = ('1\n00:00:00,100 --> 00:00:00,900\nне\nровно 20%\n\n'
           '2\n00:00:01,200 --> 00:00:02,000\nB\n\n'
           '3\n00:00:02,100 --> 00:00:03,000\nC\n').encode()
PIN = 'a'*40
PATH = 'курс-транскрипции/Тест №1.srt'


class Cases(TestCase):
    def test_boundaries_and_links(self):
        for raw in (EXAMPLE,b'\xef\xbb\xbf'+EXAMPLE.replace(b'\n',b'\r\n')):
            idx=Index.build(raw,git_blob(raw))
            r=idx.rows(PIN,PATH,1,3,[(1,1),(2,3)])
            self.assertEqual(r[0][:6],(1,1,100,900,800,0))
            self.assertEqual(r[1][:6],(2,3,1200,3000,1700,100))
            self.assertTrue(r[0][-1].endswith('#L1-L4'))
            self.assertTrue(r[1][-1].endswith('#L6-L12'))
            self.assertIn('400 мс',render(idx,PIN,PATH,1,3,[(1,1),(2,3)]))
            self.assertEqual(r[0],idx.rows(PIN,PATH,1,1,[(1,1)])[0])

    def test_wrong_version_even_if_timing_matches(self):
        for old,new in [('20%', '21%'),('не','да'),('ровно','почти')]:
            with self.assertRaises(ValueError):
                Index.build(EXAMPLE.replace(old.encode(),new.encode()),git_blob(EXAMPLE))

    def test_no_gaps_or_hidden_duplicates(self):
        idx=Index.build(EXAMPLE,git_blob(EXAMPLE))
        for parts in ([],[(1,2)],[(2,3)],[(1,2),(2,3)],[(1,1),(3,3)],[(2,2),(1,1),(3,3)],[(1,4)]):
            with self.assertRaises(ValueError):
                idx.rows(PIN,PATH,1,3,parts)

    def test_malformed(self):
        for before,after in [(b'\n2\n',b'\n1\n'),(b'\n\n2',b'\n2'),(b'01,200',b'00,400'),
                             (b'01,200',b'60,000'),(b'01,200',b'03,200'),(b'\nB\n',b'\n\n')]:
            data=EXAMPLE.replace(before,after)
            with self.assertRaises(ValueError):
                Index.build(data,git_blob(data))

    def test_path(self):
        idx=Index.build(EXAMPLE,git_blob(EXAMPLE))
        for commit,path in [('main',PATH),(PIN,PATH.replace('Тест','../Тест'))]:
            with self.assertRaises(ValueError):
                idx.rows(commit,path,1,3,[(1,3)])

    def setUp(self):
        self.d=json.loads(Path(__file__).with_name('events.json').read_text())

    def test_reference(self):
        s=summary(self.d)['all']
        self.assertEqual([s[k] for k in ('n','cycles','cycle','post','review','prepare','publish')],
                         [2159,88,49779,39238,19737,17396,2105])
        self.assertEqual((s['launch_sample'],s['launch_sum_ms']),(24,420382))

    def test_event_errors(self):
        for k,v in [('id','duplicate'),('first',[0,'0'*40]),('next_pr',3),
                    ('ack',0),('started',0),('n',-1)]:
            d=copy.deepcopy(self.d)
            d[1][k]=v
            with self.assertRaises((ValueError,KeyError)):
                summary(d)
        for d in (self.d[:3]+self.d[4:],self.d+self.d,[]):
            with self.assertRaises(ValueError):
                summary(d)

    def test_parallel_work_counted_once(self):
        x=self.d[0]
        orig=summary([x])['all']
        x['next_first'][0]=x['ack']-2
        new=summary([x])['all']
        self.assertEqual(new['post'],orig['post'])
        self.assertEqual((new['already_prepared'],new['prepare']),(1,0))

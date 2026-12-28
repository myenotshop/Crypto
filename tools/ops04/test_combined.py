import copy
import unittest
from combined import candidate, resolve
from handoff import Plan
from prepare import git_blob
from test_ops import EXAMPLE, PATH, PIN

OK='REUSE_ARITHMETIC_ONLY'


class Join(unittest.TestCase):
    def setUp(self):
        p=self.p=Plan('HM-V1-1',1,'HM-V1-2',PIN,PATH,git_blob(EXAMPLE),3,((2,2),(3,3)))
        self.f=dict(paused=False,existing=False,another_owner=False,prior_disclosed=False,
                    source_checked=True,current_final_read_back=True,timing_permitted=True,fresh_refs=True)
        c=self.c=candidate(p,11,PIN,EXAMPLE,'rules-1')
        base=dict(user='myenotshop',same_repo=True,base='main',draft=False)
        self.s=dict(all_states_complete=True,observed_externally=True,observed={c['digest']:15},
                    first_pr=11,last_pr=12,prs=[
                        dict(base,n=11,title='ENOT-HM-ASK HM-V1-1',head=PIN,ref='enot-hm-ask-HM-V1-1',created=10),
                        dict(base,n=12,title='ENOT-HM-ACK HM-V1-1',head='f'*40,ref='claude/a',created=20)],
                    results={p.current:dict(status='accepted',ask_head=PIN,ack_head='f'*40)},
                    branches=[],rules='rules-1',sources={PATH:EXAMPLE},prev_to=1,paused=False,
                    now=30,quota=dict(at=23,used=.7,included_only=True,live_policy_checked=True))

    def test_fixture_only(self):
        self.assertEqual(resolve(self.c,self.p,self.p,self.f,self.s),OK)

    def test_pause_overrides_conflicting_flags(self):
        self.assertEqual(resolve(self.c,self.p,self.p,self.f,dict(self.s,paused=True)),'PAUSED')

    def test_independent_failures(self):
        for change in (dict(observed={}),dict(observed={self.c['digest']:20}),dict(observed_externally=False),
                       dict(branches=['enot-hm-ask-HM-V1-2']),dict(paused=True),dict(quota=None),
                       dict(first_pr=10),dict(prev_to=0),dict(results={}),dict(rules='new'),
                       dict(sources={PATH:EXAMPLE+b' '}),dict(all_states_complete=False)):
            self.assertNotEqual(resolve(self.c,self.p,self.p,self.f,dict(self.s,**change)),OK)
        self.assertNotEqual(resolve(dict(self.c,note='hint'),self.p,self.p,self.f,self.s),OK)

    def test_unknown_quota_or_bad_identity(self):
        for changes in (dict(included_only=False),dict(used=False),dict(used=1),dict(at=31),
                        dict(live_policy_checked=False),dict(at=-880)):
            s=copy.deepcopy(self.s)
            s['quota'].update(changes)
            self.assertNotEqual(resolve(self.c,self.p,self.p,self.f,s),OK)
        for changes in (dict(draft=True),dict(ref='other'),dict(same_repo='false'),dict(head=PIN)):
            s=copy.deepcopy(self.s)
            s['prs'][1].update(changes)
            self.assertNotEqual(resolve(self.c,self.p,self.p,self.f,s),OK)

    def test_bad_time_in_original(self):
        with self.assertRaises(ValueError):
            raw=EXAMPLE.replace(b'01,200',b'00,100')
            candidate(Plan('HM-V1-1',1,'HM-V1-2',PIN,PATH,git_blob(raw),3,((2,3),)),11,PIN,raw,'rules-1')

"""Artificial counters only."""
from unittest import TestCase,main
from verify_counts_103ya21 import FIELDS, SKILLS, strict_json, verify

P,A='a'*64,'b'*64
PLAN={k:(100,0,0) for k in SKILLS}


def row(n=100,wrong=0,extra=0):
    return dict.fromkeys(FIELDS,0)|dict(correct=n-wrong,replacement=wrong,extra=extra,
        cases=n,denominator=n+extra,at_least_99=100*(n-wrong)>=99*(n+extra))


def sample(wrong=0,extra=0):
    skills={k:row() for k in SKILLS}
    skills['6']=row(100,wrong,extra)
    return dict(mode='V61-draft1',source_checked=True,source_or_reviews_incomplete=False,
        below_proposed_size=[],plan_sha256=P,answers_sha256=A,by_skill=skills,
        total=row(1200,wrong,extra))


class Counts(TestCase):
    def test_threshold(self):
        self.assertEqual(verify(sample(1),P,A,PLAN),[])
        self.assertEqual(verify(sample(2),P,A,PLAN),['6'])
        self.assertEqual(verify(sample(1,1),P,A,PLAN),['6'])
        self.assertEqual(verify(sample(13),P,A,PLAN),['6','total'])

    def test_bad_counts(self):
        for x in [-2,True,False,0.0,1.2,'0',None]:
            r=sample()
            r['by_skill']['6']['extra']=r['total']['extra']=x
            with self.assertRaises(ValueError):
                verify(r,P,A,PLAN)
        with self.assertRaises(ValueError):
            verify(sample(2,-2),P,A,PLAN)

    def test_binding(self):
        for k,v in [('source_checked','false'),('source_checked',1),('plan_sha256',A),
                    ('answers_sha256',P),('source_or_reviews_incomplete',0),('mode',None)]:
            with self.assertRaises(ValueError):
                verify(sample()|{k:v},P,A,PLAN)

    def test_summary(self):
        for k,v in [('cases',True),('denominator',1200.0),('at_least_99',1),
                    ('unchecked',1),('outside',1),('disputed',1)]:
            r=sample()
            r['total'][k]=v
            with self.assertRaises(ValueError):
                verify(r,P,A,PLAN)

    def test_plan(self):
        for plan in [PLAN|{'5':(101,0,0)},PLAN|{'1':(100,1,0)},PLAN|{'6':(100,0,False)},{}]:
            with self.assertRaises(ValueError):
                verify(sample(),P,A,plan)
        with self.assertRaises(ValueError):
            verify(sample(),P,A,PLAN,99)

    def test_json(self):
        for bad in ['{"a":0,"a":1}','{"x":NaN}','[Infinity]']:
            with self.assertRaises(ValueError):
                strict_json(bad)


def integration():
    """Run explicitly with the pinned V69 directory on PYTHONPATH."""
    from test_check import sample as case, plan, send
    from verify_counts_103ya21 import audit_first, need
    from hashlib import sha256
    import json
    def pack(value):
        raw=json.dumps(value).encode()
        return raw,sha256(raw).hexdigest()
    p=plan(*(case(i,1+i//100) for i in range(1200)))
    p['source_checked']=True
    locked=pack(p)
    raw=[dict(id=c['id'],first=send(c)['marks'][0],extra=[]) for c in p['cases']]
    def check(expected):
        converted,failed=audit_first(*locked,*pack(raw))
        need(failed==expected,'wrong failure list')
        return converted
    check([])
    raw[500]['first']=None
    check([])
    raw[501]['extra']=[raw[501]['first']]
    raw[501]['first']=dict(raw[501]['first'],price='114')
    result=check(['6'])
    need([result['by_skill']['6'][k] for k in FIELDS[:4]]==[98,1,1,1],'second reply')
    for args in [(*locked,*pack(raw[:-1])),(*locked,pack(raw)[0],A)]:
        try:
            audit_first(*args)
        except ValueError:
            continue
        raise AssertionError('bad log')
    print('V69 integration OK')


if __name__=='__main__':
    main()

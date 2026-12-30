"""Build an L1 evidence view, then run only guarded educational scenarios."""
from pathlib import Path
import csv, io, json
from gaps import Memory,sha,parse,observe,wire,digest

SRT='курс-транскрипции/1. Лекція Структура ринку.srt'
NOTES='tools/hq15/source.md'
ORIGINAL='tools/hq14/pack00.md'
CORRECTIONS='tools/hq14/l1_corrections.tsv'
PINS={
    SRT:'1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c',
    NOTES:'6bf7cd6c2378add5fe77d92f0049fefe18ee5136f8dd6df8b9e9faa356c42a1b',
    ORIGINAL:'51aeaccca32dfe820d5c7d1186e042da3b43ec9a9c1e72ee1b8fa403f2bdf059',
    CORRECTIONS:'1520289adc124ef667649956ba704431ba7ec52972816cf5975a52d792d423fe',
    'учебная-база/уроки/02.4.md':'facf32c57ea5f15336c614ece98058b10b42fbef0f9ca107876356f638891d04',
    'учебная-база/уроки/02.5.md':'0cafe6deedfaddcf1dcad04beb450ace7ea1b5adf89d162e479151f3b2eaee0d',
    'учебная-база/уроки/02.6.md':'b1556aef1bb075da8ddb94a2a324dafadb2e40b36c64311d53ec5908fe2991da'}
# New versions must go through review. Pinning is content identity, not evidence on its own.
WINDOWS=[(747,750),(754,757),(799,803),(1134,1135),(1232,1234),(1287,1302),
         (1371,1377),(1491,1496),(1645,1647),(2166,2168)]
SCOPE=[i for a,b in WINDOWS for i in range(a,b+1)]
FLAGS={1134:['missing_answer'],1645:['term_conflict'],1647:['term_conflict'],
       1494:['rule_conflict'],2166:['rule_conflict'],2167:['rule_conflict']}
def load_inputs(root):
    return {p:(Path(root)/p).read_bytes() for p in PINS}

def review(blobs):
    identities={p:sha(blobs[p]) for p in PINS}
    changed=sorted(p for p in PINS if identities[p]!=PINS[p])
    rows=parse(blobs[SRT])
    issues=observe(rows,SCOPE,reports=FLAGS)
    receipts={}
    if not changed:
        # Extract only previously reviewed, individually anchored findings.
        for fix in csv.DictReader(io.StringIO(blobs[CORRECTIONS].decode()),delimiter='\t'):
            i=int(fix['cue'])
            if i not in (1233,1645,1647) or rows[i]['text'].count(fix['old'])!=1:
                raise ValueError('correction does not match the original')
            receipts[i]=dict(kind='prior_audio_review' if i==1233 else 'prior_audio_visual_review',
                 interpretation=fix['proposed'],source=ORIGINAL,frames=fix['frames'],cue=i,
                 original_span=fix['old'],as_author_quote=False)
        # Never insert this reply into either neighbouring subtitle.
        if '«Да, це рахується»' not in blobs[NOTES].decode():raise ValueError('missing evidence')
        receipts[1134]=dict(kind='prior_audio_review',source=NOTES,window=[1134,1135],
                approximate='00:59:42',separate_reply='Да, це рахується',join_question=False,
                as_author_quote=False)
    for i in (1134,1233,1645,1647):
        if i not in issues:
            issues[i]=dict(cue=i,original=rows[i]['text'],start_ms=rows[i]['start_ms'],
                     end_ms=rows[i]['end_ms'],state='recheck',guesses=[],signals=[],supports={})
        if i in receipts:issues[i]['state']='review_on_file'
        if changed:issues[i]['state']='recheck'
    policy=digest({name:sha(Path(__file__).with_name(name).read_bytes()) for name in ('gaps.py','lesson.py','enot52.py')})
    for i,r in receipts.items():
        r['context_id']=digest([identities,policy,issues[i],r])
    return dict(policy=policy,source_versions=identities,changed=changed,coverage=SCOPE,
                observations=issues,evidence=receipts,exam=False,automatic_rules=[])

def refresh(memory,blobs):
    snapshot=review(blobs)
    old,_=memory.history('L1','review-52')
    if old and (old[-1]['policy']!=snapshot['policy'] or old[-1].get('policy_recheck')):
        snapshot['policy_recheck']=True
        snapshot['evidence']={}
        for item in snapshot['observations'].values():
            if item['state']=='review_on_file':item['state']='recheck'
    return memory.record('L1','review-52',snapshot)

def summary(version,view):
    return dict(version=version,policy_recheck=view.get('policy_recheck',False),changed=view['changed'],covered=len(view['coverage']),
          observations={k:dict(state=v['state'],signals=[x['kind'] for x in v['signals']],
                              options=[x['word'] for x in v['guesses']]) for k,v in view['observations'].items()},
          evidence=sorted(view['evidence'],key=int),new_author_rules=0,exam=False)

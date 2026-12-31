"""Teacher audit. No learner or exam data. Paths accept the pinned project layout."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import re
from verify_counts_103ya21 import strict_json,need
from check_listening_103ya20 import timeline,union,length,HERE

TYPES=('линия продолжения','линия слома')
FIVE=('5.1','5.2')


def line_mix(series,plan,assignments):
    """Call on separately frozen teacher manifest BEFORE delivery.
    May be called on the subset for Q5 only. Do not reveal this file to a learner.
    """
    need(series['линии_для_5']==list(TYPES),'both line types')
    counts=Counter()
    seen=set()
    for case in plan['cases']:
        if case['skill']!=5:
            continue
        key=case['id']
        code=key.rpartition('-')[0]
        need(code in FIVE and key not in seen,'Q5 id')
        seen.add(key)
        kind=assignments.get(key)
        need(kind in TYPES,'Q5 unassigned')
        states=[side['state'] for side in case['reviews']]
        need(len(states)==2 and states[0]==states[1] and states[0] in
             ('clear','disputed','outside'),'unresolved review')
        if states[0]=='clear':
            counts[code,kind]+=1
    need(set(assignments)==seen,'unknown assignment')
    need(all(counts[k,t]>0 for k in FIVE for t in TYPES),'missing kind in clear cases')
    return counts


def trials(series):
    cases=[]
    mapping={}
    for k in FIVE:
        for i,t in enumerate(TYPES):
            key=k+'-'+str(i)
            cases.append(dict(id=key,skill=5,reviews=[dict(state='clear') for _ in range(2)]))
            mapping[key]=t
    plan={'cases':cases}
    line_mix(series,plan,mapping)
    edits=[(series|{'линии_для_5':list(TYPES[:1])},plan,mapping),
           (series,plan,mapping|{'5.1-1':TYPES[0]}),
           (series,plan,mapping|{'5.2-0':TYPES[1]}),
           (series,plan,mapping|{'5.2-2':TYPES[0]}),
           (series,plan,{k:v for k,v in mapping.items() if k!='5.1-0'}),
           (series,{'cases':cases[:-1]+[cases[-1]|{'reviews':[dict(state='disputed')]*2}]},mapping)]
    for args in edits:
        try:
            line_mix(*args)
        except ValueError:
            continue
        raise AssertionError('missing protection')
    print('excluded controls',len(edits))


def check(g72,speech,books,q71,quotes):
    def rows(file):
        return [l.split('\t') for l in file.read_text(encoding='utf8').splitlines()[1:]]
    s=strict_json((g72/'series-g70.json').read_bytes())
    trials(s)
    records=rows(speech/'corrections.tsv')
    need([l[0] for l in records]==[f'R{i:03}' for i in range(1,129)],'journal')
    print(Counter(r[7] for r in records),Counter(r[11] for r in records))
    transcript=(speech/'L1-work.txt').read_text(encoding='utf8')
    words=re.findall(r'^\[[0-9:]+ · №([0-9]+)\] (.*)$',transcript,re.M)
    need([int(k) for k,w in words]==list(range(1,2325)),'time index')
    cues=timeline()[0]
    expected=rows(q71/'quotes-g71.tsv')
    actual=rows(quotes/'verbatim.tsv')
    need(sha256((quotes/'verbatim.tsv').read_bytes()).hexdigest()==
         '5754cf1afa09d765d1706eb4efaa388360b232b84e774e294a2d266a44828571','quotes')
    need(len(expected)==len(actual)==34,'count')
    windows={}
    for i,((k,g,x,y),(j,a,b,quote,doubt)) in enumerate(zip(expected,actual),1):
        need(k==j==str(i) and (x,y)==(a,b) and quote.strip() and doubt.strip(),'window')
        windows[k]=int(a),int(b)
    print('quoted samples',length(union(windows.values())))
    result=['вопрос\tписьменный_раздел\tреплики_с_фразой\tзаписи_второго_с_пересечением']
    criteria=rows(g72/'criteria-g72.tsv')
    need([r[0] for r in criteria]==list(s['вопросы']) and len(criteria)==13,'order')
    for code,_,_,_,book,quote,ranges,probe,_ in criteria:
        if book!='-':
            need(quote in (books/(book+'.md')).read_text(encoding='utf8'),'book '+code)
        else:
            need(code=='11' and quote=='-','missing source')
        ids=set()
        for pair in ranges.split(', '):
            a,b=map(int,pair.split('–'))
            need(1<=a<=b<=2324,'speech range')
            ids.update(range(a,b+1))
        hits=[str(i) for i in sorted(ids) if probe.lower() in words[i-1][1].lower()]
        need(hits,'missing speech probe '+code)
        links=[k for k,(x,y) in windows.items()
               if any(cues[i-1][0]<y and x<cues[i-1][1] for i in ids)]
        result.append('\t'.join([code,book,','.join(hits),','.join(links) or '-']))
    touched={i for row in result[1:] for i in row.split('\t')[-1].split(',') if i!='-'}
    need(set(windows)-touched==set(["1","2","3","5","11","12","13","14","15","16","17","34"]),'manual links to revisit')
    print('direct quote links',len(touched),'manual',len(windows)-len(touched))
    return '\n'.join(result)+'\n'


if __name__=='__main__':
    import sys
    data=check(*map(Path,sys.argv[1:]))
    need(data==(HERE/'evidence-103ya25.tsv').read_text(encoding='utf8'),'changed links')
    print('matched 13 questions')

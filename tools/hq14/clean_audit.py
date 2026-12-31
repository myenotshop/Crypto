"""Counterexample to using the public CLEAN-30 exercise set for an exam.
The answers are an independent human-readable interpretation, not Enot's.
Prediction uses only length, never prices. Do not recycle this material in a holdout.
"""
import csv,json,collections,re
from pathlib import Path
HERE=Path(__file__).resolve().parent

def rows():
    with (HERE/'clean_read.tsv').open(encoding='utf8') as f:
        data=list(csv.DictReader(f,delimiter='\t'))
    if [x['id'] for x in data]!=[f'{i:02}' for i in range(1,27)]: raise ValueError('ids')
    for x in data:
        for k in ('n','closed','bos0','bos'):x[k]=int(x[k])
        if x['n']-x['closed'] not in (0,1): raise ValueError('open bar')
        if x['event']!='-':
            match=re.fullmatch(r'(BOS|CONF)([1-9][0-9]*)',x['event'])
            if not match or int(match[2])>x['closed']: raise ValueError('future')
    return data

def most(items):
    # Tie-break: predict no event, then lexical order.
    counts=collections.Counter(items)
    return min(counts,key=lambda v:(-counts[v],v))

def diagnostic(data):
    result={}
    for field in ('n','closed'):
        groups=collections.defaultdict(collections.Counter)
        for x in data:groups[x[field]][x['event']]+=1
        full=0
        for train,test in [('HL','LH'),('LH','HL')]:
            seen=collections.defaultdict(list)
            for x in data:
                if x['start']==train:seen[x[field]].append(x['event'])
            for x in data:
                if x['start']==test:
                    full+=int(most(seen.get(x[field],['-']))==x['event'])
        result[field]=dict(groups=groups,opposite_direction_correct=full,
             single_label_lengths=sum(len(g)==1 for g in groups.values()))
    result.update(visible=sum(x['n'] for x in data),closed_count=sum(x['closed'] for x in data),
            n_rows=len(data),always_none=sum(x['event']=='-' for x in data),training=False,exam=False)
    return result

if __name__=='__main__':print(json.dumps(diagnostic(rows()),indent=2,sort_keys=True))

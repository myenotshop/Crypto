"""02.1 terms 1–6. Keep the author's consequence apart from an observation.
Experimental typed vocabulary only. L = explicitly broad zone, ? participant left
unspecified by omitting the owner edge. T = target resale at a lower price.
"""
from pathlib import Path
import json,sys,re
sys.path.insert(0,str(Path(__file__).resolve().parent))
from concept import infer

def apply(data):
    nodes,edges=data
    if not 1<=len(nodes)<=10 or set(nodes)-set('ADMUVWGSBRHPLT'):raise ValueError('nodes')
    if any(not re.fullmatch(r'[0-9][>~:/+?!][0-9]',s) or max(int(s[0]),int(s[2]))>=len(nodes) or s[0]==s[2] for s in edges):raise ValueError('relation')
    def ids(chars):return [i for i,c in enumerate(nodes) if c in chars]
    def result(k,why,*indices):
        return dict(term=k,reason=why,references=[[i,nodes[i]] for i in indices],relations=sorted(edges))
    def edge(i,r,j):return f'{i}{r}{j}' in edges
    if any(edge(j,'>',i) for i in range(len(nodes)) for j in range(len(nodes)) if edge(i,'>',j)):
        return result(0,'contradictory_time',*range(len(nodes)))
    acts=ids('BR')
    moves=ids('UVM')
    if len(acts)==1 and ids('WL'):
        a=acts[0]
        areas=[i for i in ids('WL') if edge(i,':',a)]
        if len(areas)!=1:return result(0,'ambiguous_width',a,*areas)
        w=areas[0]
        if nodes[w]=='L':return result(0,'wide_zone',w,a)
        owners=[i for i in ids('GS') if edge(i,':',a)]
        if not owners:return result(0,'actor_unknown',a)
        if len(owners)!=1:return result(0,'ambiguous_owner',a,*owners)
        g=owners[0]
        if nodes[g]!='G':return result(0,'small_actor',g,a)
        aims=[i for i in ids('HPT') if edge(a,'/',i)]
        if not aims:return result(0,'purpose_unknown',g,a)
        if len(aims)!=1:return result(0,'ambiguous_purpose',a,*aims)
        p=aims[0]
        if nodes[a]+nodes[p]=='BT':return result(0,'purpose_contradiction',a,p)
        if nodes[a]+nodes[p] not in ('BH','RP'):return result(0,'required_purpose_unsupported',a,p)
        n=4 if nodes[a]=='B' else 5
        expected='U' if n==4 else 'V'
        follow=[m for m in moves if edge(a,'>',m) or edge(w,'>',m)]
        if len(follow)>1:return result(0,'ambiguous_followup',*follow)
        if not follow:seen='not_provided'
        elif nodes[follow[0]]=='M':seen='direction_unknown'
        elif nodes[follow[0]]!=expected:seen='conflict'
        else:seen='consistent'
        out=result(n if seen!='conflict' else 0,
            ('build_to_resell' if n==4 else 'release_for_profit') if seen!='conflict' else 'followup_conflict',w,g,a,p,*follow)
        out.update(definition=n,course_effect='Виникає висхідний тренд.' if n==4 else 'Виникає низхідний тренд.',
                   observed_effect=seen)
        return out
    if ids('LT'):return result(0,'outside_format',*ids('LT'))
    if len(moves)==1 and not acts:
        m=moves[0]
        branches=[i for i in ids('AD') if edge(i,'>',m) or edge(m,'>',i) or edge(i,'~',m) or edge(m,'~',i)]
        if len(branches)>2:return result(0,'competing_paths',m,*branches)
    if len(moves)==2 and len(acts)==2:
        for a in acts:
            for m in moves:
                if edge(a,'+',m) and nodes[a]+nodes[m] not in ('BU','RV'):
                    return result(0,'conflicting_direction',a,m)
                if edge(a,'+',m) and (edge(a,'!',m) or edge(a,'?',m) or edge(m,'+',a)):
                    return result(0,'conflicting_evidence',a,m)
    return infer(data)
if __name__=='__main__':
    for line in sys.stdin:print(json.dumps(apply(json.loads(line)),ensure_ascii=False))

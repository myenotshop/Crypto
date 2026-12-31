"""Interpret declared observations only. No text or price recognition of actor intention."""
import json,sys,re
def infer(data):
    nodes,edges=data
    if not 1<=len(nodes)<=10 or set(nodes)-set('ADMU VWGSBRHP'.replace(' ','')):raise ValueError('nodes')
    rel={}
    for edge in edges:
        if not re.fullmatch(r'[0-9][>~:/+?!][0-9]',edge):raise ValueError(edge)
        a,r,b=edge
        if int(a)>=len(nodes) or int(b)>=len(nodes) or a==b:raise ValueError(edge)
        rel.setdefault(r,set()).add((int(a),int(b)))
    def linked(a,r,b):return (a,b) in rel.get(r,())
    def ids(chars):return [i for i,x in enumerate(nodes) if x in chars]
    def result(n,reason,*witness):
        return {'term':n,'reason':reason,'references':[[i,nodes[i]] for i in witness],'relations':sorted(edges)}
    phases,moves,actions,actors=map(ids,('AD','MUV','BR','GS'))
    if len(moves)==1 and not actions:
        m,=moves
        left=[i for i in phases if linked(i,'>',m)]
        right=[i for i in phases if linked(m,'>',i)]
        unordered=[i for i in phases if linked(i,'~',m) or linked(m,'~',i)]
        if len(left)==len(right)==1 and not unordered:
            a,b=left[0],right[0]
            if nodes[a]==nodes[b]:return result(0,'same_phase',a,m,b)
            if nodes[m]=='M':return result(1,'between',a,m,b)
            if (nodes[a],nodes[m],nodes[b])==('A','U','D'):return result(2,'up',a,m,b)
            if (nodes[a],nodes[m],nodes[b])==('D','V','A'):return result(3,'down',a,m,b)
            return result(0,'direction_conflict',a,m,b)
        if len(unordered)==2 and not left and not right:
            a,b=unordered
            if nodes[a]==nodes[b]:return result(0,'same_phase',a,m,b)
            if nodes[m]=='M':return result(1,'between',a,m,b)
            return result(0,'order_unknown',a,m,b)
        if len(left)==1 and not right and not unordered:return result(0,'missing_end',left[0],m)
        if len(right)==1 and not left and not unordered:return result(0,'missing_start',m,right[0])
        return result(0,'boundaries',m)
    if len(actions)==1 and not moves:
        a,=actions
        areas=[w for w in ids('W') if linked(w,':',a)]
        owners=[g for g in actors if linked(g,':',a)]
        goals=[p for p in ids('HP') if linked(a,'/',p)]
        if len(areas)!=1:return result(0,'width',a)
        if len(owners)!=1:return result(0,'actor_unknown',a)
        g=owners[0]
        if nodes[g]!='G':return result(0,'small_actor',g,a)
        if len(goals)!=1:return result(0,'purpose_unknown',g,a)
        w,p=areas[0],goals[0]
        if nodes[a]+nodes[p]=='BH':return result(4,'build_to_resell',w,g,a,p)
        if nodes[a]+nodes[p]=='RP':return result(5,'release_for_profit',w,g,a,p)
        return result(0,'purpose_mismatch',w,g,a,p)
    if len(actions)==len(moves)==2 and len(phases)==2:
        if any(nodes.count(n)!=1 for n in 'ADBRUV'):return result(0,'incomplete_sequence',*phases,*actions,*moves)
        proof=[]
        for group in ('ABU','DRV'):
            f,a,m=map(nodes.index,group)
            if not linked(f,':',a):return result(0,'phase_action',f,a)
            owner=[g for g in actors if linked(g,':',a)]
            if len(owner)!=1:return result(0,'actor_unknown',a)
            g,=owner
            if nodes[g]!='G':return result(0,'small_actor',g,a)
            forward=[r for r in '+?!' if linked(a,r,m)]
            if len(forward)>1 or (forward and linked(m,'+',a)):return result(0,'conflicting_evidence',a,m)
            if linked(m,'+',a):return result(0,'reversed_cause',m,a)
            if not forward:return result(0,'missing_cause',a,m)
            if forward[0]=='?':return result(0,'unknown_cause',a,m)
            if forward[0]=='!':return result(0,'cause_excluded',a,m)
            proof.extend([f,g,a,m])
        if not any(linked(i,'>',j) for i,j in [(proof[3],proof[4]),(proof[7],proof[0])]):
            return result(0,'unlinked_phases',*phases)
        return result(6,'causal_sequence',*proof)
    return result(0,'incomplete',*range(len(nodes)))
if __name__=='__main__':
    for line in sys.stdin:print(json.dumps(infer(json.loads(line)),separators=(',',':')))

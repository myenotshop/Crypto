"""Read-only audit fixture. Pin two observed summaries to their original inputs.
This does not give the unarchived intermediate inputs a trustworthy provenance.
"""
from checkpoint import source,PEOPLE,HERE,require
from review_delta import pin,KEY,ROOT
import json
FIELDS=('first','last','observations','rules','gaps')

def fingerprint(who,parts,final):
    require(who in PEOPLE and len(parts)==378 and set(final)==set(FIELDS[2:]),'identity')
    require(all(isinstance(x,str) and x.strip() for x in final.values()),'empty')
    leaves=[]
    for j,p in enumerate(parts):
        x=p[who]
        require(all(type(x[f]) is int for f in FIELDS[:2]) and x['first']<=x['last'],'part')
        require(all(type(x[f]) is str and x[f] for f in FIELDS[2:]),'note')
        leaves.append(pin([KEY,who,j,{k:x[k] for k in FIELDS}]))
    return {'leaves':leaves,'root':pin([KEY,who,leaves]),'final':pin([KEY,who,final])}

def compare(who,parts,final,known,proposed=()):
    require(all(type(i) is int and 0<=i<378 for i in proposed),'proposal')
    actual=fingerprint(who,parts,final)
    changed=[j for j,(a,b) in enumerate(zip(known['leaves'],actual['leaves'],strict=True)) if a!=b]
    require(pin([KEY,who,known['leaves']])==known['root'],'reference')
    return dict(changed=changed,root_same=known['root']==actual['root'],
                final_same=known['final']==actual['final'],pending=sorted(set(proposed)),
                unverified_merges=True,approved=False,training=False)

def audit():
    m,p,*_=source(ROOT)
    pending=json.loads((HERE/'delta_result.json').read_bytes())['parts_with_changes']
    res={}
    for who in PEOPLE:
        final=m['summary'][who]
        f=fingerprint(who,p,final)
        # Test every index in isolation without modifying a source file.
        mutations=0
        for j in range(len(p)):
            x={k:p[j][who][k] for k in FIELDS}
            x['rules']+=' [synthetic edit]'
            leaves=f['leaves'].copy()
            leaves[j]=pin([KEY,who,j,x])
            require(pin([KEY,who,leaves])!=f['root'],'unnoticed')
            mutations+=1
        res[who]=dict(input_root=f['root'],summary_hash=f['final'],mutations=mutations,
                original=compare(who,p,final,f,pending))
    require('2118–2120' in m['summary']['Claude Code']['rules'],'reference changed')
    return dict(candidate=KEY,observed_now=True,proves_original_lineage=False,readers=res,editor=False)
if __name__=='__main__':print(json.dumps(audit(),indent=2))

"""Find where changed projected notes break the first grouping. Never request a merge."""
import sys,zipfile,json,hashlib
from pathlib import Path
if not __debug__:raise RuntimeError()
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'shift20'))
import timing20 as t
env=t.load(Path(sys.argv[1]).read_bytes(),False)
flatten,group=env['flatten'],env['group_notes']
def plan(notes):
    pos=0
    layout=[]
    for batch in group(notes):
        end=pos+len(batch)
        layout.append((pos,end,t.digest(flatten(batch).encode())))
        pos=end
    assert pos==len(notes)
    return layout
def altered(notes,i,n):
    changed=dict(raw[i])
    for f in t.FIELDS:
        k=min(n,4200-len(changed[f]))
        assert k>=0
        changed[f]+='X'*k
        n-=k
    assert n==0
    return notes[:i]+[project(i,changed)]+notes[i+1:]
with open(sys.argv[2],'rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()=='6b91513e0af9cfc1fbc98c5873e39c2d6a565ae27eee36a6cf80113d816317e5'
with zipfile.ZipFile(sys.argv[2]) as z:
    for side in 'AB':
        data={r['label']:r for r in json.loads(z.read('notes/'+side+'.json'))}
        raw={}
        def project(i,fields=None):
            r=data[f'part-{i}']['reply']
            zoom=r['detail']
            q=data[f'zoom-{i}']['reply'] if zoom else r
            note={k:q[k] for k in ['first','last',*t.FIELDS]}
            raw.setdefault(i,dict(note))
            if fields is not None:note=dict(fields)
            links=sorted(set(map(tuple,q['links']))|{(n,k) for n,k in r['links'] if k not in zoom})
            if links:note['observations']+='\nСвязи SRT → кадр (гипотезы): '+', '.join(f'{n}→{k}' for n,k in links)
            else:note['gaps']+='\nНет проверяемой связи SRT с кадром в этой части.'
            return note
        notes=list(map(project,range(378)))
        old=plan(notes)
        assert len(old)==38 and all((a,b)==(10*j,min(10*j+10,378)) for j,(a,b,_) in enumerate(old))
        def compare(seq):
            new=plan(seq)
            return len(set(new)-set(old)),len(set(old)-set(new)),len([x for x in new if x[1]-x[0]==1])
        for j in [15,19,27,28]:
            a,b,_=old[j]
            room=52000-sum(len(flatten(q)) for q in notes[a:b])
            assert room>=0
            part=[i for i in [152,193,194,195,196,*range(279,287)] if a<=i<b]
            for i in part:
                capacity=sum(4200-len(raw[i][k]) for k in t.FIELDS)
                assert compare(altered(notes,i,min(room,capacity)))==(1,1,0)
                if capacity<=room:result='not reached within fixture'
                else:
                    result=compare(altered(notes,i,room+1))
                    assert result[1]>1
                print(side,j,i,'first overflow',room+1,'available growth',capacity,'(new,old lost,singleton)',result)
        # Two notes can reach overflow together even when either would fit.
        j=15
        room=52000-sum(len(flatten(q)) for q in notes[150:160])
        each=room//2+1
        assert compare(altered(notes,152,each))[1]==1 and compare(altered(notes,153,each))[1]==1
        combined=compare(altered(altered(notes,152,each),153,each))
        assert combined[1]>1
        print(side,'joint changes at 152 and 153',each,'chars each',combined)
        assert plan(notes)==old
dummy=[{'first':i,'last':i,'gaps':str(i)} for i in range(11)]
p=plan(dummy)
dummy[-1]['gaps']='x'
q=plan(dummy)
assert p[0]==q[0] and p[1]!=q[1] and p[1][1]-p[1][0]==1
print('trailing singleton changed although no merge at its position; always carry to next level')
print('0-based, no models. Added plain ASCII before link enrichment. No mock text counts as a valid reading. No reuse authorized.')

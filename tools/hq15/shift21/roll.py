"""Reconstruct first summary dependencies from final saved replies. No fabricated upper summaries."""
import json,hashlib,sys,zipfile,copy
from pathlib import Path
if not __debug__:raise ValueError()
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base.parent/'shift20'))
import timing20
env=timing20.load(Path(sys.argv[1]).read_bytes(),False)
group,flatten=env['group_notes'],env['flatten']
delta=(base.parent.parent/'hq14/delta_result.json').read_bytes()
assert timing20.digest(delta)=='935e796e2d7c5dfb14d5726bd1b32305a55f7bdf11f255ccf76305cd06047006'
affected=set(json.loads(delta)['parts_with_changes'])
with open(sys.argv[2],'rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()=='6b91513e0af9cfc1fbc98c5873e39c2d6a565ae27eee36a6cf80113d816317e5'
def batches(notes):
    idx=0
    result={}
    for pos,batch in enumerate(group(notes)):
        if len(batch)>1:result[pos]=(tuple(range(idx,idx+len(batch))),timing20.digest(flatten(batch).encode()))
        idx+=len(batch)
    assert idx==378
    return result
with zipfile.ZipFile(sys.argv[2]) as z:
    for side in 'AB':
        times=json.loads(z.read('index.json'))['summary_times_ns'][side]
        labels=[f'roll-{d}-{i}' for d,count in enumerate([38,5,1]) for i in range(count)]
        assert sorted(times,key=times.get)==labels
        assert len(set(times.values()))==44
        print(side,'archived summary timestamps by level 38 + 5 + 1, no corresponding bodies')
        rows=json.loads(z.read('notes/'+side+'.json'))
        data={r['label']:r['reply'] for r in rows}
        assert len(data)==len(rows)
        assert all(r['side']==side and timing20.digest(flatten(r['reply']).encode())==r['output'] for r in rows)
        notes=[]
        for i in range(378):
            overview=data['part-'+str(i)]
            zoom=overview['detail']
            result=data['zoom-'+str(i)] if zoom else overview
            pairs=sorted({(n,k) for n,k in overview['links'] if k not in zoom}|{tuple(p) for p in result['links']})
            note={k:result[k] for k in ('first','last',*timing20.FIELDS)}
            if pairs:note['observations']+='\nСвязи SRT → кадр (гипотезы): '+', '.join(f'{n}→{k}' for n,k in pairs)
            else:note['gaps']+='\nНет проверяемой связи SRT с кадром в этой части.'
            notes.append(note)
        prior=batches(notes)
        assert list(prior)==list(range(38))
        touched=[p for p,(idx,_) in prior.items() if affected.intersection(idx)]
        print(side,'first merges',len(prior),'potentially touched under fixed grouping',touched,'higher labels only',44-len(prior))
        def diff(other):return sorted(p for p in prior.keys()|other.keys() if prior.get(p)!=other.get(p))
        variant=copy.deepcopy(notes)
        for i in affected:
            s=variant[i]['rules']
            variant[i]['rules']=('X' if s[0]!='X' else 'Y')+s[1:]
        altered=batches(variant)
        assert diff(altered)==touched
        assert all(altered[p][0]==prior[p][0] for p in prior)
        print('same length changes',len(touched),'unaffected',len(prior)-len(touched))
        shifted=[]
        for i in affected:
            alt=copy.deepcopy(notes)
            for k in timing20.FIELDS:alt[i][k]='X'*4200
            d=diff(batches(alt))
            shifted.append((len(d),i,d))
        print('max changed keys after synthetic 3 x 4200 expansion at one selected part',max(shifted))
        assert not diff(batches(notes))
print('indices start at zero; no original summary replies, no automatic reuse, no model calls')

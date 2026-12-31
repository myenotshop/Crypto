"""Offline grouping test. Pure data comparison with group_notes; no output leaves memory."""
import io,contextlib,runpy,random,json,sys,collections,copy
from pathlib import Path
if not __debug__:raise RuntimeError()
base=Path(__file__).parent
with contextlib.redirect_stdout(io.StringIO()):
    e=runpy.run_path(str(base/'overlap.py'))
group=e['group']
encode=e['timing20'].encode
def note_bytes(note):
    return encode({k:note[k] for k in ('first','last',*e['timing20'].FIELDS)})
class TestFeed:
    """Accept an already checked note only at its original index. No external calls."""
    def __init__(self,reference):
        self.reference=tuple(map(note_bytes,reference))
        self.seen={}
        self.next=0
        self.ready=[]
        self.live=[]
        self.weight=0
        self.failed=False
    def require(self,x):
        if not x:
            self.failed=True
            raise ValueError('invalid item')
    def flush(self):
        self.ready.append((self.next,tuple(self.live)))
        self.live=[]
        self.weight=0
    def add(self,i,blob):
        self.require(not self.failed and type(i)==int and 0<=i<len(self.reference))
        self.require(type(blob)==bytes and blob==self.reference[i])
        if i in self.seen:return
        self.seen[i]=blob
        while self.next in self.seen:
            n=len(self.seen[self.next].decode('utf8'))
            if self.live and self.weight+n>52000:self.flush()
            self.live.append(self.next)
            self.weight+=n
            self.next+=1
            if len(self.live)==10 or self.next==len(self.reference):self.flush()
def trial(notes,order):
    feed=TestFeed(notes)
    expected=list(group(notes))
    actual=[]
    count=0
    for j in order:
        item=note_bytes(notes[j])
        feed.add(j,item)
        feed.add(j,item)
        for closed,ids in feed.ready[count:]:
            assert list(ids)==list(range(len(actual),len(actual)+len(ids)))
            batch=[json.loads(feed.seen[i]) for i in ids]
            assert batch==expected[count]
            assert b"["+b",".join(feed.seen[i] for i in ids)+b"]"==encode(expected[count])
            assert closed>=max(ids)+1
            if len(ids)<10 and closed<len(notes):
                assert closed in feed.seen
                assert sum(len(note_bytes(x).decode()) for x in batch+[notes[closed]])>52000
            actual.extend(ids)
            count+=1
    assert actual==list(range(len(notes))) and count==len(expected)
    assert not feed.live and not feed.failed
    return count
def audit(notes):
    rng=random.Random(20261231)
    n=len(notes)
    orders=[list(range(n)),list(reversed(range(n)))]
    for j in range(8):
        v=list(range(n))
        for i in range(0,n,8):
            v[i:i+8]=rng.sample(v[i:i+8],len(v[i:i+8]))
        orders.append(v)
    sizes=set(trial(notes,o) for o in orders)
    assert len(sizes)==1
    frozen=tuple(map(note_bytes,notes))
    count=0
    for j in range(n):
        f=TestFeed([])
        f.reference=frozen
        for i in [j+1,j-1]:
            if 0<=i<n:f.add(i,frozen[i])
        assert all(j not in ids for t,ids in f.ready)
        for i,b in [(j,frozen[(j+1)%n]),(j,frozen[j])]:
            try:f.add(i,b)
            except ValueError:count+=1
            else:raise AssertionError()
    return (len(orders),sizes.pop(),count)
for who in ['Codex','Claude Code']:
    source=e['source']
    data=[p[who] for h in e['manifest']['chunks'] for p in source(Path(sys.argv[4])/(h+'.json'),h)]
    notes=[{k:p[k] for k in ('first','last',*e['timing20'].FIELDS)} for p in data]
    print(who,'tested orders, exact groups, rejected attempts including after failure',audit(notes))
    expanded=copy.deepcopy(notes)
    for j in (9,26,152,196,201,377):
        for k in e['timing20'].FIELDS:expanded[j][k]='я'*4200
    print('expanded on copies only',audit(expanded))
def make(n,index):
    note=dict(first=index,last=index,rules='a',gaps='b',observations='')
    note['observations']='ж'*(n-len(note_bytes(note).decode()))
    assert len(note_bytes(note).decode())==n
    return note
for delta in (-1,0,1):
    notes=[make(10400,j) for j in range(4)]+[make(10400+delta,4),make(10200,5)]
    lengths=[len(g) for g in group(notes)]
    assert lengths==([4,2] if delta>0 else [5,1])
    trial(notes,[4,2,0,3,5,1])
    print('sum first five',52000+delta,'lengths',lengths)
print('Byte-identical note bodies only. Singleton must bypass merge. No original upper summaries, dispatch, service time or quality measurement.')

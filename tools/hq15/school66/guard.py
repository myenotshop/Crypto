"""Teacher-side integrity check of this slice. No hidden case or exam access."""
from pathlib import Path
from hashlib import sha256
import re,sys,json,zipfile
root=Path(__file__).resolve().parent
def read(path):return json.loads((root/path).read_bytes())
def require(condition,what):
    if not condition:raise ValueError(what)
def verify(cards,links,index,notes,baseline):
    rows=[list(map(str.strip,r.strip('|').split('|'))) for r in cards.splitlines() if re.match(r'^\| [0-9]',r)]
    ids=[r[0] for r in rows]
    require(ids==[f'{i:02d}' for i in range(1,28)],'card inventory')
    require(all(len(r)==4 and all(r) for r in rows),'missing field')
    require(all(a in ids and b in ids and a!=b and meaning.strip() for a,b,meaning in links),'bad endpoint')
    require([(a,b) for a,b,_ in links]==[tuple(s.split('-')) for s in
        '02-03 03-06 04-06 05-06 06-08 08-18 14-25 16-20 17-19 18-24 21-22 21-26 27-18'.split()],'missing link')
    expected=set(range(209,473))
    for i,j in [(895,903),(943,947),(1023,1034),(1307,1329),(1507,1514),(1544,1554),(1954,1967),(2036,2044),(2135,2142),(2287,2308)]:
        expected.update(range(i,j+1))
    prior=read('../school65/cue_index.json')['records']
    require(set(map(int,index['records']))==expected and not set(prior)&index['records'].keys(),'cue inventory')
    seen=set()
    for pos,(a,b,t,desc) in enumerate(notes,1):
        require(t and desc and a<=b,'empty note')
        for i in range(a,b+1):
            require(i not in seen and i in expected and index['records'][str(i)][0]==pos,'note mismatch')
            seen.add(i)
    require(seen==expected,'unaddressed')
    for _,src,_,_ in rows:
        for l,r in re.findall(r'№(\d+)–(\d+)',src):
            require(all(str(k) in prior or k in seen for k in range(int(l),int(r)+1)),'address missing')
    for f,content in [('cards.md',cards),('links.json',links),('cue_index.json',index),('cue_notes.json',notes)]:
        data=content if isinstance(content,str) else json.dumps(content,ensure_ascii=False,sort_keys=True)
        require(sha256(data.encode()).hexdigest()==baseline[f],f+' changed, review required')
    return len(ids),len(links),len(seen)
def descend(changes,links):
    affected=set(changes)
    while True:
        nxt=affected|{b for a,b,_ in links if a in affected}
        if nxt==affected:return sorted(affected)
        affected=nxt
def frames(path):
    with zipfile.ZipFile(path) as z:
        i=json.loads(z.read('index.json'))
        require(i['video']==read('../school53/verified.json')['video'],'different reference')
        group=sorted((t,k) for k,t in i['selected'].items() if 4550000<t<4585000)
        require(len(group)==12,'missing still')
        for t,k in group:
            require(sha256(z.read('frames/f%08d.png'%int(k))).hexdigest()==i['frame_hashes'][k],'frame changed')
        return group
if __name__=='__main__':
    args=[(root/'cards.md').read_text(),read('links.json'),read('cue_index.json'),read('cue_notes.json'),read('baseline.json')]
    print('cards, required links, newly routed cues',verify(*args))
    from copy import deepcopy
    def dropcue(a):del a[2]['records']['286']
    def dropcard(a):a[0]=a[0].replace('| 03 |','| xx |')
    def dropedge(a):a[1].pop(1)
    def wording(a):a[0]=a[0].replace('«бажано»','«всегда»')
    def reverse(a):a[1][1][:2]=['06','03']
    def lost(a):a[3].pop()
    def move(a):a[2]['records']['286'][1]+=1
    for fn in (dropcue,dropcard,dropedge,wording,reverse,lost,move):
        sample=deepcopy(args)
        fn(sample)
        try:verify(*sample)
        except ValueError as e:print('blocked',fn.__name__,str(e))
        else:raise RuntimeError(fn.__name__)
    affected=descend(['03'],args[1])
    require('24' in affected and '25' not in affected,'indirect review')
    print('revisit if 03 changes',affected)
    if len(sys.argv)==2:print('sampled frames only',frames(sys.argv[1]))
    print('source_complete=false exam=false')

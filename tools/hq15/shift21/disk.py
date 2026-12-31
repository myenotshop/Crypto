"""Demonstrate the old disk hit before timing20 and isolate namespaces in a test double."""
import sys,tempfile,hashlib,json
from pathlib import Path
from types import SimpleNamespace
if not __debug__:raise ValueError()
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'shift20'))
import timing20 as t
raw=Path(sys.argv[1]).read_bytes()
sha=t.digest
def key(source,model,client,prompt_version,render,side,item,images):
    if not all(type(x)==str and x.strip() for x in (model,client,prompt_version,render,item)):raise ValueError('missing identity')
    if side not in ('A','B') or type(source)!=str or len(source)!=64 or set(source)-set('0123456789abcdef'):raise ValueError('source')
    return sha(t.encode([source,model,client,prompt_version,render,side,item,images]))
def run(root,guard=True,change=-1,model='known1',client='1',side='B',source=sha(b'video'),crash=False,bad=False):
    # Fresh reader and no in-memory replay on every invocation.
    scope=t.load(raw,False)
    folder=t.directory(root,'parts')
    calls=[]
    blocks=[]
    for i in range(6):
        (folder/t.pic(i)).write_bytes(t.encode([i,change==i]))
        blocks.append(dict(first=i,last=i,shots=[dict(i=i,t=i)],lines=[dict(number=i+1,stamp=str(i),text=str(i))],context=[]))
    def fake(side,exe,prompt,pics,tmp):
        fmt,data=map(json.loads,prompt.splitlines()[-2:])
        stage='board' if 'detail' in fmt else 'zoom' if pics else 'merge'
        calls.append(stage)
        if crash:raise TimeoutError()
        if bad:return dict(fmt,observations='')
        signature=sha(t.encode([prompt,side,model,client,source,[sha(p.read_bytes()) for p in pics]]))
        if pics:fmt['links']=[[data['lines'][0][0],data['shots'][0][0]]]
        if stage=='board':fmt['detail']=fmt['anchors']
        return dict(fmt,**{k:k+signature for k in t.FIELDS})
    scope.update(request=fake)
    if guard:
        # Bind each persistent file BEFORE the native early return. Private fixtures only.
        class CheckedPath(type(root)):
            def __truediv__(self,name):
                if name.endswith('.json'):
                    images=[]
                    if name.startswith(('part-','zoom-')):
                        i=int(name.split('-')[1][:-5])
                        images=[[i,sha((folder/t.pic(i)).read_bytes())]]
                    name=key(source,model,client,t.EXPECTED,'fixed-sheet-v1',side,name,images)+'.json'
                return super().__truediv__(name)
        scope['directory']=lambda p,n:CheckedPath(t.directory(p,n))
        dump=scope['dump']
        def persist(path,obj):
            dump(path,obj)
            path.with_suffix('.pending').unlink()
        scope['dump']=persist
        # Place a durable intent before the fake service, no automatic resend.
        import ast,os
        node=next(n for n in ast.parse(raw).body if getattr(n,'name','')=='review_one')
        del node.body[0]
        src=ast.unparse(node)
        mark='limit.take(side, retry=bool(attempt), cancel=stopped)'
        assert src.count(mark)==1
        def reserve(path):
            with path.with_suffix('.pending').open('xb') as f:
                f.write(b'unknown')
                f.flush()
                os.fsync(f.fileno())
        scope.update(reserve=reserve)
        exec(src.replace(mark,'reserve(path); '+mark),scope)
    limit=SimpleNamespace(client=lambda side:side,width=1,gate=None,take=lambda *a,**kw:None,sheets=SimpleNamespace(materialize=t.materialize))
    progress=dict(parts=0,cues=0,pictures=0)
    try:
        out=scope['review_one'](folder,dict(revision='stable'),side,limit,blocks,None,progress)
    except (TimeoutError,FileExistsError,t.IntakeError) as e:return type(e).__name__,calls
    return sha(t.encode([out,progress])),calls
with tempfile.TemporaryDirectory() as td:
    root=Path(td)
    old=run(root,False)
    stale=run(root,False,change=2)
    assert old[0]==stale[0] and not stale[1]
    print('legacy: image replaced with same key, stale result, calls',len(stale[1]))
    base=run(root)
    assert base==old and run(root)==(base[0],[])
    fixed=run(root,change=2)
    assert fixed[0]!=base[0] and fixed[1]==['board','zoom','merge']
    assert run(t.directory(root,'clean'),change=2)==(fixed[0],base[1])
    print('scoped: cold',len(base[1]),'warm 0, changed',fixed[1],'same as cold modified')
    for kw in [dict(model='other'),dict(client='2'),dict(source=sha(b'other')),dict(side='A')]:
        b=run(root,**kw)
        assert b[0]!=base[0] and b[1]==base[1]
        assert run(root,**kw)==(b[0],[])
    for kw in [dict(model=''),dict(client=None),dict(source='wrong')]:
        try:run(root,**kw)
        except ValueError:continue
        raise AssertionError()
    print('model/client/source/side isolated, three missing or invalid identities blocked')
    for mode in ('crash','bad'):
        folder=t.directory(root,mode)
        a=run(folder,**{mode:True})
        b=run(folder)
        print(mode,a,b)
        assert a[0] in ('TimeoutError','IntakeError') and a[1]==['board'] and b==('FileExistsError',[])
    print('0 real requests. Fake pictures and declared identities. No process kill, concurrency or quality claim.')

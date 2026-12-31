"""Check the actual pinned decide() up to the entry into replay. No replay or GUI."""
import ast, hashlib, json, sys
from pathlib import Path
from types import SimpleNamespace
if not __debug__:raise RuntimeError('Assertions required')
root=Path(__file__).resolve().parent.parent
ui=Path(sys.argv[1]).resolve()
pin=json.loads((root/'dev73/pinned.json').read_text())
assert pin['commit']=='ee772f010ef00e8f8617ea00431ab6d5afc5071b'
deps=ui/'source/tools/enot-eval'
def pinned(p,data):
    key=p.relative_to(ui).as_posix()
    return hashlib.sha1(b'blob %d\0'%len(data)+data).hexdigest()==pin['files'][key]
for f in ('capital','panel','memory','costs'):
    p=deps/(f+'.py')
    assert pinned(p,p.read_bytes())
p=ui/'build.py'
src=p.read_bytes()
assert pinned(p,src)
sys.path.insert(0,str(deps))
import capital
from costs import require
class Passed(Exception): pass
def stop(*args,**kwargs): raise Passed
def compile_decide(code):
    tree=ast.parse(code)
    node,=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='decide']
    scope=dict(linked=SimpleNamespace(FEE=0,INITIAL=100),
               capital=SimpleNamespace(Batch=capital.Batch,select=capital.select,replay=stop),
               require=require)
    exec(compile(ast.Module(body=[node],type_ignores=[]),'build.py','exec'),scope)
    return scope['decide']
def probe(fn,field,age,available=0,verified=0,market=0):
    d=1800000000000
    at=d-2
    def item(delay,received,checked):
        return dict(value=7,event_ms=d-delay,available_ms=at+received,verified_ms=at+checked)
    inputs={k:item(10,0,0) for k in ('price','oi')}
    inputs[field]=item(age,available,verified)
    snapshot=dict(kind='snapshot',mode='fixture',id='T',at_ms=at,candidates=[dict(symbol='X',inputs=inputs)])
    selected={'X':dict(status='complete',available_ms=at+market)}
    row=dict(snapshot='T',decision_ms=d,symbols=['X'],selection=dict(selected=selected))
    try:fn('test','pin',dict(row=row,snapshot=snapshot))
    except Passed:return 'reached replay boundary'
    except ValueError as e:return str(e)
    raise AssertionError('boundary not observed')
yes='reached replay boundary'
no='unavailable quote'
fn=compile_decide(src)
for field in ('price','oi'):
    for args,expected in [((5000,),yes),((5001,),no),((10,0,1),no),((10,1,1),no),((10,0,0,1),'incomplete market')]:
        result=probe(fn,field,*args)
        assert result==expected,(field,args,result)
        print(field,args,result)
changed=src.replace(b'5000,5000,linked.FEE',b'60000,60000,linked.FEE')
assert changed!=src and not pinned(p,changed)
for field in ('price','oi'):
    assert probe(compile_decide(changed),field,5001)==yes
    print('negative control',field,'60000: pin rejected, 5001 crossed boundary on separate mutant')
assert p.read_bytes()==src

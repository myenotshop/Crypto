"""Two small artificial change-score tables. Use only the pinned, isolated choose function."""
import ast,bisect,contextlib,hashlib,io,math,runpy,sys
from pathlib import Path
if not __debug__:raise RuntimeError()
root=Path(__file__).resolve().parent
with contextlib.redirect_stdout(io.StringIO()):
    e=runpy.run_path(str(root/'layout.py'))
raw=Path(sys.argv[5]).read_bytes()
assert hashlib.sha256(raw).hexdigest()=='fda6ac0dbcd87e006f59816069f40412c900163b3f65f7531b0b8b7953e7f7a1'
fun=next(x for x in ast.parse(raw).body if isinstance(x,ast.FunctionDef) and x.name=='choose')
scope=dict(math=math,bisect=bisect)
exec(compile(ast.Module(body=[fun],type_ignores=[]),'<local choose>','exec'),scope)
origin=5775*60
target=[q['i'] for q in e['shots'] if 5775<q['t']<5790]
print("target",len(target))
assert len(target)==32
print(target)
def example(value):
    scores={346692:.4,346776:.1,346777:.1,346800:.1,346817:.1,346819:.1,346864:.7,
            346949:.1,346951:.1,347039:.1,347040:.1,347052:.38,347070:value,
            347073:.1,347074:.1,347177:1.3,347284:.35}
    # Extra endpoints are local sentinels. Calendar time translated by a multiple of five.
    timeline=[(k/60,scores.get(origin+k,0)) for k in range(901)]
    cues=[dict(r,start_ms=r['start_ms']-5775000,end_ms=r['end_ms']-5775000) for r in e['rows'][1930:1936]]
    picked=scope['choose'](timeline,cues)
    actual=[k+origin for k in picked[1:-1]]
    assert actual==target,(set(actual)-set(target),set(target)-set(actual))
    assert all(c['frame'] in picked for c in cues)
    start=e['bound']
    mask=sum((scores.get(e['shots'][start+36+j]['i'],0)>=2.5)<<j for j in range(12))
    before=e['winner'](start,mask,False)-start
    after=e['winner'](start,mask,True)-start
    print('score 347070',value,'identical inside picks',len(actual),'mask',mask,'old',before,'edited',after)
    return before,after
for value in [1.8,2.499,2.5,3.0]:
    assert example(value)==(44,46 if value>=2.5 else 48)
print('Synthetic local timeline only. No claim of recovering the full historical selection or RGB changes.')

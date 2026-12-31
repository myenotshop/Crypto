"""Work conservation checks. Only under fixed serial-proxy costs and common per-reader capacity."""
import ast,runpy,io,contextlib,sys,hashlib
from pathlib import Path
if not __debug__:raise RuntimeError()
root=Path(__file__).resolve().parent
with contextlib.redirect_stdout(io.StringIO()):
    env=runpy.run_path(str(root/'bottleneck.py'))
raw=Path(sys.argv[2]).read_bytes()
assert hashlib.sha256(raw).hexdigest()=='9898e5f222d8547fd5bbe4e3286ffee0bdf47857f7f7bbb4c8ca73e84b46c7f2'
tree=ast.parse(raw)
fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='lanes')
class Linux:
    name='posix'
    @staticmethod
    def cpu_count():return 128
scope={'os':Linux}
exec(compile(ast.Module(body=[fn],type_ignores=[]),'<lanes>','exec'),scope)
assert scope['lanes']('all',378)==1 and scope['lanes']('study',378)==8
dur=env['dur']
fixed=env['outside']+env['extra']
last=dur['roll-2-0']
before=sum(dur.values())-last
assert len(dur)==356
print('B, 0-based, longest complete pair by inter-write gaps')
pairs=sorted([(dur[f'part-{i}']+dur.get(f'zoom-{i}',0),i) for i in range(221,378)],reverse=True)
for sec,i in pairs[:4]:print(i,round(sec,3),'board',round(dur[f'part-{i}'],3),'zoom',round(dur.get(f'zoom-{i}',0),3))
print('fixed s',round(fixed,3),'pre-root work s',round(before,3),'root s',round(last,3))
def lower(w):
    return fixed+before/w+last
def validate(w,observed):
    if not 1<=w<=8 or observed+1e-6<lower(w):raise ValueError()
for w in range(1,9):
    serial=env['simulate'](w,w,0)
    validate(w,serial)
    print(w,'floor s',round(lower(w),3),'fixed-order s',round(serial,3),
          '10% per additional slot s',round(env['simulate'](w,w,(w-1)*.1),3))
    for under in (lower(w)-.01,serial/3,serial-env['saved']['roll-0']/w):
        try:validate(w,under)
        except ValueError:continue
        raise AssertionError()
assert lower(8)>1800 and lower(8)-env['extra']<1800
print('24 impossible schedules rejected. At width 8, need at least',round((lower(8)-1800)*8,3),
      's less pre-root work if fixed overhead and final cost stand.')
print('Removing the unassigned remainder from fixed costs alone lowers the floor to',round(lower(8)-env['extra'],3))
print('Bounds apply to this counterfactual only. No new throughput or feasibility measurement.')

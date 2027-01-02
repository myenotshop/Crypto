from pathlib import Path
import runpy,tempfile,shutil,hashlib
p=Path(__file__).resolve().parent
a=runpy.run_path(str(p/'minutes.py'))
old=a['events'](p)
def check(work,t):return a['verify'](p,work,old,t)
check(p,old)
def fail(t,work=p):
    try:check(work,t)
    except ValueError:return
    raise AssertionError('accepted')
x=old[0]
y=dict(x,owner=x['reviewer'],reviewer=x['owner'],state='reviewed',evidence='first.md',hash=hashlib.sha256((p/'first.md').read_bytes()).hexdigest())
check(p,old+[y])
fail(old[:-1])
fail(old[::-1])
fail(old+[x])
for diff in [dict(owner=y['reviewer']),dict(sha='f'*40),dict(state='accepted'),dict(hash='1'*64),dict(ids=['Q1']),dict(ids=['???']),dict(evidence='missing.md'),dict(next='')]:
    fail(old+[{**y,**diff}])
with tempfile.TemporaryDirectory() as d:
    f=Path(d)
    for e in old:shutil.copyfile(p/e['evidence'],f/e['evidence'])
    (f/x['evidence']).write_text('изменено')
    fail(old,f)
prev=check(p,old)
heads=sorted(set(e['sha'] for e in prev.values()))
a['current'](prev,heads)
try:a['current'](prev,heads[1:])
except ValueError:pass
else:raise AssertionError('stale')
print('3 normal cases, 13 rejected alterations')

"""Exercise teacher-only source detection on a disposable copy."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys,shutil,subprocess
here=Path(__file__).resolve().parent
def run(root):
    return subprocess.run([sys.executable,'-B','crosscheck.py'],cwd=root,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
with TemporaryDirectory() as td:
    r=Path(td)/'school99'
    r.mkdir()
    for f in ['sources.sha256','context.txt','context.md','crosswalk.tsv','review.txt','verify.py','crosscheck.py']:
        shutil.copyfile(here/f,r/f)
    for line in (here/'sources.sha256').read_text().splitlines():
        _,f=line.split('  ')
        (r/f).parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(here/f,r/f)
    ok=run(r)
    if ok.returncode:raise RuntimeError(ok.stdout)
    def test(f,old,new,why):
        p=r/f
        raw=p.read_bytes()
        if old.encode() not in raw:raise ValueError(f)
        p.write_bytes(raw.replace(old.encode(),new.encode(),1))
        result=run(r)
        if not result.returncode or ('ValueError: '+why).encode() not in result.stdout:raise ValueError(result.stdout)
        p.write_bytes(raw)
        print('rejected',f,why)
    test('context.txt','184-193','185-193','orphan 184')
    test('context.txt','184-193','184-410','overlap')
    test('context.txt','184-193|29|','184-193|22|','lost card link')
    test('context.md','Роли','Роль','context.md')
    test('crosswalk.tsv','184\t29','184\t22','crosswalk.tsv')
    test('review.txt','тело','тело!','unreviewed edits')
    test('../school98/final.tsv','2129','2130','../school98/final.tsv')
    if run(r).stdout!=ok.stdout:raise ValueError('restore')
    print('restored and verified')

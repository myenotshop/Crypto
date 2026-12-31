"""Use temporary copies to verify that a false role or a truncated answer is rejected."""
from pathlib import Path
import sys,subprocess,tempfile,shutil
from merge import here,must
data=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as path:
    base=Path(path)
    for name in ('school99','school100','school101'):
        (base/name).symlink_to(here.parent/name,target_is_directory=True)
    trial=base/'school102'
    shutil.copytree(here,trial)
    def run():
        return subprocess.run([sys.executable,'-BO','merge.py',str(data)],cwd=trial,text=True,capture_output=True)
    must(run().returncode==0,'base')
    for name,old,new in [
        ('first.txt','1-2,','2,'),
        ('second.txt','П34 50','П34 50,52'),
        ('first.txt','П34 50','П90 50'),
        ('decisions.txt','51|К34','50|К34'),
        ('decisions.txt','80|К68','80|П67'),
        ('notes.txt','753-822','753-779'),
        ('notes.txt','1783-1851','1809-1851'),
        ('notes.txt','1378-1421','1378-1417'),
        ('notes.txt','2096-2116','2096-2105'),
        ('notes.txt','1-2|1-5','1-2|2-5'),
        ('index.tsv','470\t5690','471\t5690'),
        ('topics.md','#r75)', '#r76)'),
        ('reading.md','[К68]', '[П68]'),
        ('comparison.tsv','К68','П68')]:
        f=trial/name
        raw=f.read_text()
        must(old in raw,'fixture '+name)
        f.write_text(raw.replace(old,new,1))
        x=run()
        must(x.returncode and 'ValueError:' in x.stderr,'accepted '+name)
        print('rejected',name,x.stderr.splitlines()[-1])
        f.write_text(raw)
    must(run().returncode==0,'restore')
    print('restored')

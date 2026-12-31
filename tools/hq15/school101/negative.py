"""No source edits. Reject reordered, lost and misclassified references."""
import sys,subprocess,shutil,tempfile
from pathlib import Path
from link import root,need
data=Path(sys.argv[1]).resolve()
def run(t):
    return subprocess.run([sys.executable,'-BO',str(t/'link.py'),str(data)],capture_output=True,text=True)
with tempfile.TemporaryDirectory() as d:
    t=Path(d)/'school101'
    shutil.copytree(root,t)
    for f in root.parent.glob('school*'):
        if f!=root:(t.parent/f.name).symlink_to(f,target_is_directory=True)
    need(run(t).returncode==0,'base')
    for f,edit in [
        ('corrections.txt',lambda x:x.replace('В №1124–1134 прямого ответа нет.', 'Есть ответ.')),
        ('draft.txt',lambda x:x.partition('\n')[-1]),
        ('routes.txt',lambda x:x.replace('68:838-863','68:838-861')),
        ('routes.txt',lambda x:x.replace('68:838-863','90:838-863')),
        ('routes.txt',lambda x:x.replace('1122|63,64:1135-1144|49:1137-1144 67,69:1124-1134','1122|63,64:1135-1144 67,69:1124-1134|49:1137-1144')),
        ('focus.txt',lambda x:x.replace('69:780-820','69:799-820')),
        ('addresses.tsv',lambda x:x.replace('70/20','70/21',1)),
        ('review.md',lambda x:x.replace('№705','№706',1)),
        ('by-card.md',lambda x:x.replace('#c48','#c47',1)),
        ('all.tsv',lambda x:'\n'.join(x.splitlines()[:1]+x.splitlines()[1:3][::-1]+x.splitlines()[3:])+'\n')]:
        path=t/f
        text=path.read_text()
        need(text!=edit(text),'no change')
        path.write_text(edit(text))
        v=run(t)
        need(v.returncode!=0 and 'ValueError:' in v.stderr,'accepted '+f)
        print('rejected',f,v.stderr.splitlines()[-1])
        path.write_text(text)
    need(run(t).returncode==0,'restore')
    print('restored')

"""One local read-only briefing. Invoke from the trusted previous checkout."""
from pathlib import Path
import sys,runpy,subprocess
p=Path(__file__).resolve().parent
if len(sys.argv)<8:sys.exit('briefing.py TREE BRIEF WORK MAIN L1 RISK DATA [ID ...]')
tree,brief,work=map(Path,sys.argv[1:4])
if work.resolve()==p:sys.exit('Нужна отдельная копия предыдущего брифинга')
heads=sys.argv[4:8]
if len(set(heads))!=4:sys.exit('Четыре разных среза обязательны')
a=runpy.run_path(str(p/'audit.py'))
a['run'](tree,brief,p,work)
sys.stdout.flush()
for name,args in [('minutes.py',[p,*heads]),('sweep.py',[p]),('impact.py',sys.argv[8:] or ['K02'])]:
    subprocess.run([sys.executable,'-IB',str(work/name),*args],check=True)
print('Сверка состава окончена. Проверить оригиналы, изменения, права и сессии отдельно.')

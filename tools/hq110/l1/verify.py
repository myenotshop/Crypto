"""Контроль df4bc179 в изолированных временных копиях. Аргумент — путь к orig73 Светочки."""
import subprocess,sys,tempfile
from pathlib import Path
if not __debug__:raise RuntimeError('Не отключайте проверки')
root=Path(sys.argv[1])
source=(root/'lines.py').read_text()
assert source.count("for i in range(k, end + 1):")==1
mark="с {K(q)}' for p, q in t if p != k"
assert source.count(mark)==1
versions=[source,source.replace("for i in range(k, end + 1):","for i in range(k + 1, end + 1):"),
 source.replace(mark,"с {K(next(b for a,b in t if a!=k))}' for p, q in t if p != k")]
with tempfile.TemporaryDirectory() as tmp:
 d=Path(tmp)/'tools/hq19/l1_4/orig73'; d.mkdir(parents=True)
 (d/'test_lines.py').write_bytes((root/'test_lines.py').read_bytes())
 (d.parent/'source').mkdir()
 (d.parent/'source/digitize.py').write_bytes((root.parent/'source/digitize.py').read_bytes())
 for i,v in enumerate(versions):
  (d/'lines.py').write_text(v)
  r=subprocess.run([sys.executable,'-B','test_lines.py'],cwd=d,capture_output=True,text=True)
  assert (r.returncode==0 and '36' in r.stdout) if i==0 else (r.returncode!=0 and 'AssertionError' in r.stderr),r
  print(i,r.stdout.strip() if not i else 'искажение поймано тестом')
a=(root/'branches.txt').read_text().split('Контроль')[-1]
events=[s for s in a.splitlines() if ' | линия ' in s and ' событие ' in s]
assert len(events)==19
for i in (0,1):
 passed=[r for r in events if r.split(' | ')[-1].split(' / ')[i]=='да']
 assert len(passed)==18
 print('Вариант',i,len(passed),'из',len(events),'исключение',next(x for x in events if x not in passed))

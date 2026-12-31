import sys,subprocess,json
from pathlib import Path
here=Path(__file__).resolve().parent
rows=json.loads((here/'reverse_input.json').read_bytes())
assert set(rows)==set('XYZ')
report={}
for label,(side,line,bars) in rows.items():
    report[label]=[]
    for t in range(1,len(bars)+1):
        visible=json.dumps([side,line,bars[:t]])+'\n'
        out=subprocess.run([sys.executable,'-B','-I',str(here/'reverse.py')],input=visible,
                text=True,capture_output=True,check=True)
        report[label].append(json.loads(out.stdout))
print(json.dumps(report,sort_keys=True))

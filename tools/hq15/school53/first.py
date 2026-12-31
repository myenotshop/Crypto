from pathlib import Path
import subprocess,sys,json
here=Path(__file__).resolve().parent
data=json.loads((here/'rows.json').read_bytes())
assert set(data)==set('ABCDEFGH')
# Never supply the names of the examples, nor the future, to the student process.
answers={}
for key,(h,l,bars) in data.items():
    inp=''.join(json.dumps([h,l,bars[:i]])+'\n' for i in range(1,len(bars)+1))
    result=subprocess.run([sys.executable,'-I','-B',str(here/'school.py')],input=inp,
              text=True,check=True,capture_output=True)
    answers[key]=[json.loads(r) for r in result.stdout.splitlines()]
    assert len(answers[key])==len(bars)
print(json.dumps(answers,sort_keys=True))

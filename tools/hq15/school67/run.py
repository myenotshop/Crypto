from pathlib import Path
from tempfile import TemporaryDirectory
import sys,json,subprocess,shutil,hashlib
root=Path(__file__).resolve().parent
def digest(rows):return hashlib.sha256(json.dumps(rows,separators=(',',':')).encode()).hexdigest()
def execute(data,path):
    with TemporaryDirectory() as d,open(path,'x') as log:
        p=Path(d)
        (p/'school65').mkdir()
        (p/'school67').mkdir()
        for n in ('prices.py','terms.py','memory.json'):
            shutil.copy(root.parent/'school65'/n,p/'school65'/n)
        shutil.copy(root/'clock67.py',p/'school67'/'clock67.py')
        with subprocess.Popen([sys.executable,'-I','-B','school67/clock67.py'],cwd=d,text=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE) as sub:
            for action,row in data:
                sub.stdin.write(json.dumps([action,row])+'\n')
                sub.stdin.flush()
                reply=sub.stdout.readline()
                if not reply:raise RuntimeError('no answer')
                log.write(reply)
                log.flush()
                json.loads(reply)
            sub.stdin.close()
            if sub.wait(timeout=10):raise RuntimeError('failure')
def work(folder):
    for group in json.loads((root/'market.json').read_bytes()):
        if not group['eligible']:continue
        rows=json.loads((Path(folder)/group['id']).read_bytes())
        if len(rows)!=360 or digest(rows)!=group['digest']:raise ValueError('changed')
        for cut in range(5,361,5):yield 'observe',rows[:cut]
if __name__=='__main__':
    if sys.argv[1]=='period':execute((('period',row) for row in json.loads((root/'cases.json').read_bytes())),'first.jsonl')
    else:execute(work(sys.argv[1]),'market-first.jsonl')

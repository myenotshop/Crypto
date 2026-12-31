from pathlib import Path
import subprocess,json,tempfile,shutil,sys
def run(items,out):
    if len(items)!=28:raise ValueError('size')
    with tempfile.TemporaryDirectory() as tmp,open(out,'x') as stream:
        root=Path(tmp)
        for folder,names in [('school64',['concept.py','complete.py']),('school65',['zones.py','terms.py','memory.json'])]:
            (root/folder).mkdir()
            for name in names:shutil.copyfile(Path(__file__).resolve().parent.parent/folder/name,root/folder/name)
        for i,row in enumerate(items):
            exe='zones.py' if i<4 else 'terms.py'
            s=subprocess.check_output([sys.executable,'-I','-B','school65/'+exe],input=json.dumps(row)+'\n',cwd=tmp,text=True,timeout=10)
            assert len(s.splitlines())==1
            json.loads(s)
            stream.write(s)
            stream.flush()
if __name__=='__main__':run(json.loads(Path('exam.json').read_bytes()),'exam-first.jsonl')

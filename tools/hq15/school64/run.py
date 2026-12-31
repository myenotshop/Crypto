"""Run one input per interpreter. Output must be a new file."""
import json,subprocess,sys,tempfile,shutil
from pathlib import Path
def run(rows,output,version='answer'):
    parent=Path(__file__).resolve().parent.parent
    if not rows or len(rows)!=len(set(rows)):raise ValueError('empty or duplicate')
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        files={'school63':['relations.py','context.py','frames.py','evidence.py'],
               'school64':['read_item.py','answer.py','memory.json']}
        if version!='answer':files['school64'].append(version+'.py')
        for d,names in files.items():
            (root/d).mkdir()
            for name in names:shutil.copyfile(parent/d/name,root/d/name)
        # The old import expects a file. No card contents are needed for extraction.
        (root/'school63'/'cards.json').write_text('[]')
        with open(output,'x',encoding='utf8') as out:
            for line in rows:
                cmd=[sys.executable,'-I','-B','school64/'+version+'.py']
                first=subprocess.check_output(cmd,input=line+'\n',cwd=root,encoding='utf8',timeout=10)
                data=json.loads(first)
                if data['object']!=line.split('[',1)[1].split(']',1)[0].strip():raise ValueError('target')
                out.write(first)
                out.flush()
if __name__=='__main__':run(Path(sys.argv[1]).read_text().splitlines(),*sys.argv[2:])

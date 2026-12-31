"""Only ship the relevant runtime to each fresh working directory."""
import json,sys,subprocess,tempfile,shutil
from pathlib import Path
def attempts(part,rows,out):
    where=Path(__file__).resolve().parent
    parts={'zones':(where.parent/'school64',['complete.py','concept.py']),
           'terms':(where,['terms.py','memory.json'])}
    folder,files=parts[part]
    with tempfile.TemporaryDirectory() as tmp,open(out,'x',encoding='utf8') as stream:
        for f in files:shutil.copyfile(folder/f,Path(tmp)/f)
        for row in rows:
            record=subprocess.check_output([sys.executable,'-I','-B',files[0]],input=json.dumps(row)+'\n',cwd=tmp,encoding='utf8',timeout=8)
            assert len(record.splitlines())==1 and type(json.loads(record)['term'])==int
            stream.write(record)
            stream.flush()
if __name__=='__main__':attempts(sys.argv[1],json.loads(Path(sys.argv[2]).read_bytes()),sys.argv[3])

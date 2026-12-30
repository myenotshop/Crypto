"""Read one fresh task at a time using only a frozen module. No teacher files."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess,json,sys,shutil
def run(module,items,target):
    if module not in ('boundary','concept'):raise ValueError(module)
    with TemporaryDirectory() as tmp, open(target,'x') as out:
        shutil.copyfile(Path(__file__).with_name(module+'.py'),Path(tmp)/'model.py')
        for item in items:
            record=subprocess.check_output([sys.executable,'-I','-B','model.py'],input=json.dumps(item)+'\n',encoding='utf-8',cwd=tmp,timeout=5)
            json.loads(record)
            out.write(record)
            out.flush()
if __name__=='__main__':run(sys.argv[1],json.loads(Path(sys.argv[2]).read_bytes()),sys.argv[3])

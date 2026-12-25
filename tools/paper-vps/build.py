"""Build the standalone Windows launcher without package downloads."""
from pathlib import Path
import sys
src=Path(__file__).resolve().parent
def source(name):
    return (src/name).read_text(encoding='utf-8')
def build():
    files={name:source(name) for name in ('enot-paper.service','enot-paper.timer','paper.py')}
    data='REMOTE = '+repr(source('remote.py'))+'\nBUNDLE = '+repr(files)
    result=source('window.py').replace('# BUNDLE',data)
    compile(result,'Enot24.py','exec')
    return result
if __name__=='__main__':
    Path(sys.argv[1] if len(sys.argv)>1 else 'Enot24.py').write_bytes(build().encode())

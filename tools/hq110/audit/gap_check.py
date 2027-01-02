import sys,runpy,tempfile
from pathlib import Path
Memory=runpy.run_path(str(Path(sys.argv[1])/'gaps.py'))['Memory']
def raw(word):
    return ('1\n00:00:00,000 --> 00:00:01,000\nтест '+word+' пример\n').encode()
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'temp.db'
    for i,word in enumerate(['[?]','новый','новый']):
        with Memory(p) as m:
            rev,s=m.scan('synthetic','isolated',raw(word),[1])
            assert rev==min(i+1,2) and s['training_permission'] is False
            pending=m.pending('synthetic','isolated')
            print(rev,pending)
            assert '1' in pending
            if i:assert pending['1']['state']=='recheck'

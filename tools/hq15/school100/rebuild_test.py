"""Probe exactly the four counterexamples raised in the review of 20001687."""
from pathlib import Path
import sys
import separate as s
from checklist import must
from unittest.mock import patch
from tempfile import TemporaryDirectory
from shutil import copytree
data=Path(sys.argv[1]).resolve()
for f,a,b in [('proposals.txt','P01|Люда и Света','P01|Хомяк'),('lines.txt','P06 28 52','P06 28 53'),('cautions.txt','64|','64|Автор прямо сказал. '),('cautions.txt',next(l for l in s.read('cautions.txt').splitlines(True) if l.startswith('12|')),'')]:
    with TemporaryDirectory() as t:
        folder=Path(t)/'school100'
        copytree(s.root,folder)
        for p in s.root.parent.glob('school*'):
            if p!=s.root:(folder.parent/p.name).symlink_to(p,target_is_directory=True)
        with patch.object(s,'root',folder):
            must(s.read(f).count(a)==1,f)
            (folder/f).write_text(s.read(f).replace(a,b))
            before={p.name:s.sha(p) for p in folder.iterdir() if p.is_file()}
            try:s.verify(data,True)
            except ValueError as e:
                must(str(e) in {'source or method changed','participant','caution list'},'unrelated refusal')
                print(f,a[:9],str(e))
            else:raise ValueError('rebuild accepted alteration')
            must(before=={p.name:s.sha(p) for p in folder.iterdir() if p.is_file()},'wrote files')
print('4 altered builds stopped, no writes')

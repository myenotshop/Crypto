"""Rebuild the temporary check from two matching, unmodified engineering snapshots."""
import json,hashlib,shutil,subprocess,tempfile,sys
from pathlib import Path
if len(sys.argv)!=3:
    raise SystemExit('Expected two directories from 4c995a78 and ca4506b4')
here=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as t:
    work=Path(t)
    for label,source in zip(('base','candidate'),sys.argv[1:]):
        dest=work/label
        dest.mkdir()
        src=Path(source)
        manifest=json.loads((src/'tools/hq110/integration/files.json').read_text(encoding='utf8'))
        for fn in ('learner.cjs','custodian.cjs','sentinel.cjs'):
            path='tools/hq110/learning/'+fn
            data=(src/path).read_bytes()
            if hashlib.sha256(data).hexdigest()!=manifest['sha256'][path]:raise ValueError(path)
            (dest/fn).write_bytes(data)
    for fn in ('cases.cjs','sqlite.cjs','refusal.cjs','diagnostic.cjs'):
        shutil.copyfile(here/fn,work/fn)
    for which in ('sqlite.cjs','refusal.cjs','diagnostic.cjs'):
        subprocess.run(['node',which],cwd=work,check=True)

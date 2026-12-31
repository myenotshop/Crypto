from pathlib import Path
import json,sys,subprocess,hashlib,tempfile,shutil
def run(folder,out):
    src=Path(folder)
    windows=json.loads((src/'bars.json').read_bytes())
    manifest=json.loads(Path('market.json').read_bytes())
    assert len(windows)==len(manifest)==3
    with tempfile.TemporaryDirectory() as tmp,open(out,'x') as log:
        for f in ('terms.py','memory.json','prices.py'):shutil.copyfile(f,Path(tmp)/f)
        for rows,meta in zip(windows,manifest):
            assert hashlib.sha256(json.dumps(rows,separators=(',',':')).encode()).hexdigest()==meta['sha256']
            if not meta['eligible']:
                log.write('null\n')
                continue
            assert len(rows)==360 and rows[0][0]==meta['start']
            r=subprocess.check_output([sys.executable,'-I','-B','prices.py'],cwd=tmp,text=True,input=json.dumps(rows)+'\n',timeout=12)
            assert len(json.loads(r))==sum(360//(tf*8) for tf in (1,3,5,15))
            log.write(r)
            log.flush()
if __name__=='__main__':run(sys.argv[1],'market-first.jsonl')

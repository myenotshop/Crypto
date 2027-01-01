"""Download only the public monthly archives named by the E82 questions."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import sys, json, re, time, urllib.request, zipfile, io

def fetch(root, dst):
    reserve = set((root/'practice81/coins-reserve.txt').read_text().split())
    files = sorted({json.loads(s)['файл'] for p in (root/'practice82/e').glob('*/tasks.jsonl') for s in p.read_text().splitlines()})
    if len(files)!=510 or not all(re.fullmatch(r'[A-Z0-9]+-15m-(2025-(0[1-9]|1[0-2])|2026-0[1-6])\.zip', f) and f.split('-')[0] in reserve for f in files):
        raise ValueError('unexpected filename, coin or period')
    dst.mkdir(parents=True,exist_ok=True)
    def one(f):
        path=dst/f
        for attempt in range(3):
            try:
                if path.exists(): data=path.read_bytes()
                else:
                    with urllib.request.urlopen(f'https://data.binance.vision/data/futures/um/monthly/klines/{f.split("-")[0]}/15m/{f}',timeout=24) as stream:
                        data=stream.read(5000000)
                with zipfile.ZipFile(io.BytesIO(data)) as z:
                    if z.namelist()!=[f[:-3]+'csv'] or z.testzip() is not None: raise ValueError(f)
                if not path.exists():
                    path.write_bytes(data)
                return
            except Exception as e:
                err=str(e)
                time.sleep(0.5+attempt)
        return f, err
    with ThreadPoolExecutor(12) as pool:
        bad=[row for row in pool.map(one,files) if row]
    print(len(files), 'archives, failures',len(bad),bad[:8])
    if bad: raise SystemExit(1)

if __name__=='__main__': fetch(Path(sys.argv[1]),Path(sys.argv[2]))

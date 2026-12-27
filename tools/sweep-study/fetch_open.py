"""Download only public USD-M archives, verify exchange SHA256 before reading."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib, subprocess, zipfile
BASE="https://data.binance.vision/data/futures/um/"
ROOT=Path('market')
COINS='BTC ETH SOL XRP BNB DOGE'.split()
MONTHS=[f'2025-{i:02d}' for i in range(6,12)]
def link(s,kind,when):
    symbol=s+"USDT"
    part={'1m':f'monthly/klines/{symbol}/1m','fundingRate':f'monthly/fundingRate/{symbol}','trades':f'daily/trades/{symbol}'}[kind]
    return f'{part}/{symbol}-{kind}-{when}.zip'
def verified(relative):
    path=ROOT/Path(relative).name
    chk=path.with_suffix('.zip.CHECKSUM').read_text().strip().split()
    assert len(chk)==2 and chk[1].lstrip('*')==path.name
    with path.open('rb') as f: assert hashlib.file_digest(f,'sha256').hexdigest()==chk[0]
    with zipfile.ZipFile(path) as z: assert z.namelist()==[path.stem+'.csv']
    return path
def get(rel):
    path=ROOT/Path(rel).name
    if path.exists():return
    tmp=path.with_suffix(path.suffix+'.part')
    res=subprocess.run(['curl','-fsS','--retry','2','--retry-delay','1','--max-time','120',BASE+rel,'-o',str(tmp)])
    if res.returncode: print('failed',rel,flush=True);return
    tmp.rename(path)
if __name__=='__main__':
    ROOT.mkdir(exist_ok=True)
    rels=[link(s,k,m) for s in COINS for m in MONTHS for k in ('1m','fundingRate')]
    rels += [link(s,'trades','2025-09-14') for s in COINS]
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(get,[r+ext for r in rels for ext in ('','.CHECKSUM')]))
    for r in rels:
        try:verified(r)
        except Exception as e:print('ERROR',r,str(e),flush=True)
    print(len(rels),'expected')

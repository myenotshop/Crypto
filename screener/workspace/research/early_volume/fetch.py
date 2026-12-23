"""Fixed public USD-M and spot kline archives for HQ-EARLY."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen
from hashlib import sha256
import time

ALTS = 'ETH SOL XRP DOGE LINK BNB ADA AVAX SUI LTC NEAR WIF OP ARB APT'.split()
MONTHS = ('2025-05','2025-06')
ROOT = Path('cache')


def path(market, symbol, month):
    assert month in MONTHS and market in ('spot','um')
    tf = '5m' if market == 'spot' else '1m'
    return ROOT / market / f'{symbol}USDT-{tf}-{month}.zip'


def verify(p):
    digest = sha256(p.read_bytes()).hexdigest()
    if digest != Path(str(p)+'.CHECKSUM').read_text().split()[0]:
        raise ValueError(str(p))
    return digest


def download(job):
    market,symbol,month = job
    p = path(*job)
    p.parent.mkdir(parents=True,exist_ok=True)
    part = 'spot' if market == 'spot' else 'futures/um'
    tf = p.name.split('-')[1]
    url = f'https://data.binance.vision/data/{part}/monthly/klines/{symbol}USDT/{tf}/{p.name}'
    for i in range(3):
        try:
            for ext in ['.CHECKSUM','']:
                f = Path(str(p)+ext)
                if not f.exists():
                    with urlopen(url+ext,timeout=35) as r:
                        data = r.read(5_000_000)
                    if not (data.startswith(b'PK') if not ext else len(data.split()[0])==64):
                        raise ValueError('invalid reply')
                    f.write_bytes(data)
            return f'{p.name} {verify(p)}'
        except Exception as exc:
            if i==2:
                return f'FAILED {p} {exc}'
            time.sleep(i+1)


if __name__=='__main__':
    jobs = [(k,s,m) for m in MONTHS for k in ['um','spot']
            for s in ALTS+(['BTC'] if k=='um' else [])]
    with ThreadPoolExecutor(6) as pool:
        for result in pool.map(download,jobs):
            print(result,flush=True)

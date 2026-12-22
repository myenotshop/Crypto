"""Build a portable offline terminal from the checked Binance USD-M monthly files."""
import csv, hashlib, io, json, sys, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
END = 1748736000000  # 1 June 2025 00:00 UTC
M5 = 300000

def candles(base, coin, minutes=5):
    step=minutes*60000
    file = base / (coin+f'USDT-{minutes}m-2025-05.zip')
    digest = hashlib.sha256(file.read_bytes()).hexdigest()
    if digest != Path(str(file)+'.CHECKSUM').read_text().split()[0]:
        raise ValueError(f'{coin}: wrong SHA256')
    with zipfile.ZipFile(file) as z, z.open(file.stem+'.csv') as raw:
        rows = list(csv.DictReader(io.TextIOWrapper(raw)))
    if len(rows) != 31*1440//minutes:
        raise ValueError('incomplete month')
    result = []
    for i, r in enumerate(rows):
        t = END - (len(rows)-i)*step
        if int(r['open_time']) != t or int(r['close_time']) != t+step-1:
            raise ValueError(f'{coin}: inconsistent time at {t}')
        o,h,l,c,v = (float(r[k]) for k in ('open','high','low','close','quote_volume'))
        if not (0 < l <= min(o,c) <= max(o,c) <= h and v >= 0):
            raise ValueError(f'{coin}: bad OHLCV')
        result.append((t,o,h,l,c,v))
    return result

def fold(rows, count):
    result = []
    for i in range(0, len(rows), count):
        group = rows[i:i+count]
        if group[0][0] % (count*M5) or len(group) != count:
            raise ValueError('incomplete or misaligned interval')
        result.append([group[0][0],group[0][1],max(r[2] for r in group),
                       min(r[3] for r in group),group[-1][4],round(sum(r[5] for r in group),2)])
    return result[-360:]

def build(base, target):
    archive = {}
    for coin in 'BTC ETH SOL XRP DOGE LINK'.split():
        rows = candles(base,coin)
        archive[coin+'USDT'] = {tf:fold(rows,n) for tf,n in [('5m',1),('15m',3),('1h',12),('4h',48)]}
        # Same last 30 hours as the M5 archive, including pre-event context.
        minutes=candles(base,coin,1)[-1800:]
        archive[coin+'USDT']['1m']=minutes
        for i,bar in enumerate(rows[-360:]):
            group=minutes[i*5:i*5+5]
            if ((group[0][0],group[0][1],max(r[2] for r in group),min(r[3] for r in group),group[-1][4])!=bar[:5]
                    or abs(sum(r[5] for r in group)-bar[5])>.005):
                raise ValueError(f'{coin}: M1 disagrees with M5')
        print(coin, rows[-1][4], round(100*(rows[-1][4]/rows[-288][1]-1),2))
    page = (ROOT/'index.html').read_text('utf8')
    for name in ['ui.css','../scr-core.js','../scr-live.js','records.js','activity.js','chart.js','terminal.js']:
        code = (ROOT/name).read_text('utf8')
        page = page.replace('/*'+name+'*/',code)
    page = page.replace('/*ARCHIVE*/',json.dumps(archive, separators=(',',':'),allow_nan=False))
    target.write_text(page,encoding='utf8')

if __name__ == '__main__':
    build(Path(sys.argv[1]),Path(sys.argv[2]))

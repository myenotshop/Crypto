import json,urllib.request as u,re
from concurrent.futures import ThreadPoolExecutor as T
N="hftbacktest nautilus_trader duckdb pyarrow polars numpy pandas numba ccxt cryptofeed tardis-dev tardis-client binance-sdk-derivatives-trading-usds-futures unicorn-binance-local-depth-cache unicorn-binance-websocket-api vectorbt backtesting backtrader freqtrade websockets aiohttp zstandard clickhouse-connect questdb order-book sortedcontainers".split()
def f(n):
    try:
        d=json.load(u.urlopen("https://pypi.org/pypi/%s/json"%n,timeout=25)); i=d['info']; fs=d['urls']
        w=[x['filename'] for x in fs]
        win=[x for x in w if 'win_amd64' in x]; pure=any('none-any' in x for x in w)
        tags=sorted({re.search(r'-(cp\d+t?|py3)-(\w+)-win',x).group(1)+'/'+re.search(r'-(cp\d+t?|py3)-(\w+)-win',x).group(2) for x in win if re.search(r'-(cp\d+t?|py3)-(\w+)-win',x)})
        lic=i.get('license_expression') or (i.get('license') or '')[:40].replace('\n',' ') or [c for c in i['classifiers'] if 'License' in c]
        return f"{n} {i['version']} {fs[0]['upload_time'][:10] if fs else '-'} | lic={lic} | py={i['requires_python']} | pure={pure} win={tags}"
    except Exception as e: return f"{n} ERR {e}"
with T(8) as t: print(*t.map(f,N),sep='\n')

"""Read bounded public sample prefixes. Run in a fresh, private directory."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen
import zlib


def fetch(pair):
    venue, kind = pair
    url = f'https://datasets.tardis.dev/v1/{venue}/{kind}/2025/05/01/ETHUSDT.csv.gz'
    path = Path(venue+'-'+kind+'.csv')
    with urlopen(url, timeout=45) as response:
        data = response.read(2 * 1024 * 1024)
    block = zlib.decompressobj(31).decompress(data).rsplit(b'\n', 1)[0]+b'\n'
    if not block.startswith(b'exchange,symbol,timestamp,local_timestamp,'):
        raise ValueError(f'Unexpected header for {path}')
    with path.open('xb') as f:
        f.write(block)
    print(venue, kind, len(data), block.count(b'\n') - 1)


if __name__ == '__main__':
    jobs = [(v, k) for v in ['binance', 'binance-futures']
            for k in ['incremental_book_L2', 'book_snapshot_5']]
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(fetch, jobs))

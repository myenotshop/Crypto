"""Что биржа заменила в архиве задним числом. python3 changed.py С_ДАТЫ [файл.csv] — все контракты из eval01/contracts.csv, M1 не смотрит, около минуты.
Читает только список файлов и даты их изменения, сами данные не качает. «Заменён» — изменён позже 10-го числа следующего месяца и не раньше С_ДАТЫ."""
import collections, concurrent.futures as cf, csv, re, sys, urllib.parse, urllib.request
from pathlib import Path

INDEX = 'https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?'
KINDS = ('klines/{}/15m', 'klines/{}/1h', 'klines/{}/4h', 'fundingRate/{}')


def listing(path):
    for attempt in range(4):
        try:
            x = urllib.request.urlopen(INDEX + urllib.parse.urlencode({'prefix': f'data/futures/um/monthly/{path}/', 'max-keys': 1000}), timeout=30).read().decode()
            assert '<IsTruncated>false' in x
            return [(path, k[-11:-4], t) for k, t in re.findall(r'<Key>([^<]+\.zip)</Key><LastModified>([^<]+)</LastModified>', x)]
        except OSError:
            if attempt == 3: raise


def late(month, stamp):
    y, m = map(int, month.split('-')); y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return stamp[:10] > f'{y}-{m:02}-10'


def main(since, out=None):
    with open(Path(__file__).parent.parent / 'eval01/contracts.csv', encoding='utf8', newline='') as f: names = [r['контракт'] for r in csv.DictReader(f)]
    with cf.ThreadPoolExecutor(32) as p: rows = [x for part in p.map(listing, [k.format(s) for k in KINDS for s in names]) for x in part]
    hit = sorted(x for x in rows if x[2] >= since and late(*x[1:]))
    print(len(rows), 'файлов,', len(hit), 'заменены с', since)
    for (day, kind, month), n in sorted(collections.Counter((t[:10], p.split('/')[0] + ' ' + p.split('/')[-1] if p.count('/') > 1 else p.split('/')[0], m) for p, m, t in hit).items()): print(day, kind, month, n)
    if out:
        with open(out, 'w', encoding='utf8', newline='') as f: w = csv.writer(f, lineterminator='\n'); w.writerow(['файлы', 'месяц', 'изменён']); w.writerows(hit)


if __name__ == '__main__': main(*sys.argv[1:])

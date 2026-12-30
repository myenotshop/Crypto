"""Self-contained H exit evidence, produced from the same 80 verified archives."""
import csv
import io
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from replay import BASE, PINS, SYMBOLS, M, check, minutes, pinned, replay, report, sha
from settlement import load_trials

# Integer multiples of a millionth of one quote unit. Refuse any truncation.
SCALE = 10**12

def pack(job):
    root, dest, s, xs = job
    data, faults = minutes(root, s)
    check(not any(faults.values()), 'data gaps')
    table = ['t_ms,ohlc_1e6_in_time_order']
    for x in xs:
        vals = [n for t in range(x.t+M,x.u+2*M,M) for n in data[t][:4]]
        check(all(n % SCALE == 0 for n in vals), 'precision')
        table.append(str(x.t)+','+' '.join(str(n//SCALE) for n in vals))
    b = ('\n'.join(table)+'\n').encode('ascii')
    with (dest/(s+'.csv')).open('xb') as f:
        f.write(b)
    return s,sha(b)

def build(root, trial_path, dest):
    xs = load_trials(trial_path)
    pinned(root/'manifest.json', PINS['manifest.json'])
    dest.mkdir(exist_ok=False)
    jobs = [(root,dest,s,[x for x in xs if x.symbol == s]) for s in sorted(SYMBOLS)]
    with ProcessPoolExecutor(3) as pool:
        hashes = dict(pool.map(pack,jobs))
    (dest/'checks.json').write_text(json.dumps(hashes,indent=2,sort_keys=True)+'\n', encoding='ascii')
    return hashes

def unpack(folder, hashes):
    check(set(hashes)==set(SYMBOLS), 'symbols')
    xs,quotes = [],{}
    for s in sorted(SYMBOLS):
        b = pinned(folder/(s+'.csv'),hashes[s])
        reader = csv.reader(io.StringIO(b.decode('ascii')))
        check(next(reader)==['t_ms','ohlc_1e6_in_time_order'], 'fixture columns')
        for stamp, cells in reader:
            t = int(stamp)
            numbers = [int(v)*SCALE for v in cells.split()]
            check(len(numbers) in (12,16,20,24,28), 'wrong number of bars')
            bars = {t+(i//4+1)*M:tuple(numbers[i:i+4]) for i in range(0,len(numbers),4)}
            x = replay(bars,s,t)
            check(max(bars)==x.u+M,'extra or missing prices')
            xs.append(x)
            for at,b in bars.items():
                check((s,at) not in quotes or quotes[s,at] == (b[0],b[3]), 'quote mismatch')
                quotes[s,at] = (b[0],b[3])
    xs.sort(key=lambda x:(x.t,x.symbol))
    check(report(xs)==json.loads((BASE/'results.json').read_bytes()), 'reproduce results')
    return xs,quotes

if __name__=='__main__':
    root,source,dest = map(Path,sys.argv[1:])
    manifest = build(root,source,dest)
    items,prices = unpack(dest,manifest)
    print(len(items),len(prices))


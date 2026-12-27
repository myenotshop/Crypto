"""Offline exploratory study. Python 3.10+. No execution of HTML, orders or networking."""
from collections import Counter, defaultdict
from datetime import datetime, timezone
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
from statistics import mean
import sys

SHA = '8b18cb027c9d0a43d6ed12a10a6f3dc9e2852a2f289c8ff141f02c362104c5a2'
NAMES = ('early', 'return', 'retest', 'impulse')
STEP = 900000


def load(path):
    data = Path(path).read_bytes()
    if sha256(data).hexdigest() != SHA:
        raise ValueError('Wrong source version')
    text = data.decode('utf8')
    raw = json.JSONDecoder().raw_decode(text[text.index('const raw={"BTC":') + 10:])[0]
    if sorted(raw) != sorted('BTC ETH SOL XRP DOGE LINK'.split()):
        raise ValueError('Wrong universe')
    for bars in raw.values():
        if len(bars) != 11520:
            raise ValueError('Incomplete')
        for i, (ts, o, h, l, c, v) in enumerate(bars):
            if not (ts == 1738368000000 + i * STEP and 0 < l <= min(o, c)
                    <= max(o, c) <= h and v >= 0 and all(map(isfinite, bars[i]))):
                raise ValueError('Invalid bar')
    return raw


def events(raw, counts):
    for coin, bars in raw.items():
        t = 16
        while t + 8 < len(bars):
            window = bars[t-16:t]
            bottom, top = min(b[3] for b in window), max(b[2] for b in window)
            down, up = bars[t][3] < bottom, bars[t][2] > top
            if not (down or up):
                t += 1
                continue
            if down and up:
                counts['both'] += 1
            else:
                atr = mean(max(bars[i][2], bars[i-1][4]) -
                           min(bars[i][3], bars[i-1][4]) for i in range(t-14, t))
                if atr <= 0:
                    raise ValueError('Flat history')
                # Reflect shorts so both paths use long arithmetic.
                path = [(o,h,l,c) if down else (-o,-l,-h,-c)
                        for ts,o,h,l,c,v in bars[t:t+9]]
                day = datetime.fromtimestamp(bars[t][0]/1000, timezone.utc).date().isoformat()
                yield coin, ('long' if down else 'short'), day, (bottom if down else -top), atr, path
            t += 9


def signals(path, level):
    r = next((i for i in range(3) if path[i][3] > level), None)
    if r is None:
        return (0, None, None, None)
    later = range(r+1, r+3)
    test = next((j for j in later if path[j][2] <= level < path[j][3]), None)
    move = next((j for j in later if path[j][3] > path[r][1]), None)
    return (0, r, test, move)


def play(path, j, stop, rate):
    if j is None:
        return (0, 'absent')
    entry = path[j+1][0]
    if entry <= stop or any(b[2] <= stop for b in path[1:j+1]):
        return (0, 'cancel')
    cost = abs(entry) * rate
    exit_px, status = path[8][3], 'time'
    for o,h,l,c in path[j+1:9]:
        if l <= stop:
            exit_px, status = min(o, stop), 'stop'
            break
    return ((exit_px-entry-cost)/(entry-stop+cost), status)


def evaluate(sample, buffer=.25, rate=.0014):
    rows = []
    prev = {}
    for coin, side, day, level, atr, path in sample:
        sig = signals(path, level)
        stop = path[0][2] - atr * buffer
        row = dict(coin=coin, side=side, month=day[:7], day=day,
                   depth='small' if level-path[0][2] < .25*atr else 'deep',
                   back='same' if sig[1] == 0 else 'outside')
        for name, j in zip(NAMES, sig):
            row[name] = play(path, j, stop, rate)
            if name != 'early':
                # Negative control: lag/abstention copied from previous event,
                # same symbol and side. Only previous information.
                key = coin, side, name
                row['lag_'+name] = play(path, prev.get(key), stop, rate)
                prev[key] = j
        rows.append(row)
    return rows


def entered(x):
    return x[1] in ('time','stop')


def metrics(rows, name, reference='early'):
    values = [r[name][0] for r in rows if entered(r[name])]
    missed = [r[reference][0] for r in rows if not entered(r[name]) and entered(r[reference])]
    common = [r[name][0]-r[reference][0] for r in rows if entered(r[name]) and entered(r[reference])]
    return dict(n=len(rows), entries=len(values), status=dict(Counter(r[name][1] for r in rows)),
                idea=round(sum(values)/len(rows),7), trade=round(mean(values),7) if values else None,
                missed_wins=sum(x>0 for x in missed), avoided_losses=sum(x<0 for x in missed),
                common=len(common), common_delta=round(mean(common),7) if common else None)


def report(raw):
    counts = Counter(both=0)
    sample = list(events(raw,counts))
    rows = evaluate(sample)
    out = dict(source=SHA, excluded=counts, total=len(rows))
    out['main'] = {n:metrics(rows, n) for n in (*NAMES, 'lag_return','lag_retest','lag_impulse')}
    out['vs_return'] = {n:metrics(rows,n,'return') for n in NAMES[2:]}
    for key in ['coin','month','side','back','depth']:
        groups = defaultdict(list)
        for row in rows:
            groups[row[key]].append(row)
        out[key] = {k:{n:metrics(g,n) for n in NAMES} for k,g in groups.items()}
    for buf,rate in [(.25,0),(.25,.0024),(0,.0014),(.5,.0014)]:
        other = evaluate(sample,buf,rate)
        out[f'buffer={buf},cost={rate}'] = {n:metrics(other,n) for n in NAMES}
    return out


if __name__ == '__main__':
    print(json.dumps(report(load(sys.argv[1])),sort_keys=True,indent=2))

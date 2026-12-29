"""Known synthetic fixture. This function receives no path, label or outcome."""
import json
from math import isfinite
from pathlib import Path

ROOT=Path(__file__).resolve().parent


def canonical(answer):
    return json.dumps(answer,sort_keys=True,separators=(',',':'),allow_nan=False).encode()


def answer(rows, cutoff, *, trend='up', flow=None, compare_background=True):
    bars=[]
    for end,received,bar in rows:
        if end>cutoff or received>cutoff:
            continue
        if end!=(len(bars)+1)*60000 or received<end:
            raise ValueError('clock or gap')
        o,h,l,c=bar
        if not (all(isfinite(x) for x in bar) and 0<l<=min(o,c)<=max(o,c)<=h):
            raise ValueError('OHLC')
        bars.append(bar)
    if len(bars)<3 or len(bars)!=cutoff//60000:
        raise ValueError('not enough closed data')
    result=dict(asof=cutoff,bars=bars,levels=[97,104],action='wait_or_skip',
                alternatives=['break_above','sweep_return','break_below','skip'],
                confirm='close above 104 or recovery above 97 after lower touch',
                cancel='lower close cancels immediate long', expires=360000,
                background=trend if compare_background else 'excluded',
                focus='observe_upper' if compare_background and trend=='up' else 'neutral',
                flow='unknown' if flow is None else 'synthetic_only',
                reason='upper_touch' if bars[2][1]==102.6 else 'other',
                order='unresolved',forced_liquidation='unverified')
    if len(bars)>3:
        seen=bars[3:]
        lo=next((i for i,b in enumerate(seen) if b[2]<=97),None)
        hi=next((i for i,b in enumerate(seen) if b[1]>=104),None)
        if lo is not None and hi is not None:
            result['order']='unknown' if lo==hi else ('low_first' if lo<hi else 'high_first')
        if result['order']=='unknown':
            result['reason']='ambiguous'
        elif lo is not None:
            result['reason']='recovered' if seen[-1][3]>97 else 'no_recovery'
        elif hi is not None:
            result['reason']='upper_without_sweep'
        else:
            result['reason']='inside'
    if cutoff>=result['expires']:
        result['action']='expired'
    return result


def stream(bars):
    return [(i*60000,i*60000,b) for i,b in enumerate(bars,1)]


def mirror(bars):
    return [[round(200-x,2) for x in (o,l,h,c)] for o,h,l,c in bars]


if __name__=='__main__':
    # First decision is serialized before any continuation is loaded.
    prefix=json.loads((ROOT/'prefix.json').read_text())
    first=canonical(answer(stream(prefix),180000))
    print(first.decode(),flush=True)
    for path in sorted((ROOT/'tails').glob('*.json')):
        rows=stream(prefix+json.loads(path.read_text()))
        if canonical(answer(rows,180000))!=first:
            raise RuntimeError('future leaked')
        print(path.stem,answer(rows,len(rows)*60000)['reason'])

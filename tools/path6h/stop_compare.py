"""Paired sensitivity analysis, offline only. Does not change any SCR-005 decision."""
from collections import Counter, defaultdict
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import sys

import loader
import path6h as p

DEFAULT = (F(1), F('1.5'), F(2))


def costs(stop, fee, long):
    # Price distance plus two fees, measured as percent of entry notional.
    sign = 1 if long else -1
    risk = stop + fee * (2 - sign * stop / 100)
    gain = p.MOVE - fee * (2 + sign * F(p.MOVE,100))
    return risk, gain


def paired(events, source, fee, stops=DEFAULT):
    if len(stops)<2 or stops[0]!=1 or list(stops)!=sorted(set(stops)) or not all(0<s<=3 for s in stops):
        raise ValueError('expected 1% reference and distinct wider scenarios up to 3%')
    by_symbol = defaultdict(list)
    seen = set()
    for e in events:
        key=e['symbol'],e['T']
        if key in seen or e['status'] not in p.SIGNALS:
            raise ValueError('duplicate or non-signal event')
        seen.add(key)
        by_symbol[key[0]].append(e)
    sums=defaultdict(Counter)
    missing=Counter()
    known=Counter()
    for symbol in sorted(by_symbol):
        bars=source(symbol)
        for e in by_symbol[symbol]:
            status=e['status']
            t=e['T']+p.MIN
            if not bars.usable(t,t+360*p.MIN):
                if e['path'] is not None:
                    raise ValueError('known path lost')
                missing[status]+=1
                continue
            if e['path'] is None:
                raise ValueError('unexpected complete path')
            candles=[bars.rows[t+i*p.MIN] for i in range(360)]
            known[status]+=1
            for name in ('long','short'):
                long=name=='long'
                outcomes=[p.side(candles,candles[0][0],long,stop,fee) for stop in stops]
                ref=outcomes[0]
                saved=e['path'][name]
                if (ref['first']!=saved['first'] or ref['minute']!=saved['minute']
                    or float(ref['worst'])!=float(saved['worst'])):
                    raise ValueError('1% reference differs from accepted run')
                clear=all(x['first']!='unclear' for x in outcomes)
                for stop,x in zip(stops,outcomes):
                    cell=sums[status,name,stop]
                    cell[x['first']]+=1
                    risk,gain=costs(stop,fee,long)
                    cell['worst']+=x['worst']
                    cell['worst_r']+=x['worst']/risk
                    cell['overrun']+=int(x['worst'] < -risk)
                    if clear:
                        cell['clear']+=1
                        cell['net']+=x['net']
                        cell['net_r']+=x['net']/risk
                    if ref['first']=='stop':
                        cell['after_ref_stop_'+x['first']]+=1
    rows=[]
    for status in p.SIGNALS:
        n=known[status]
        if not n and not missing[status]:
            continue
        for name in ('long','short'):
            for stop in stops:
                c=sums[status,name,stop]
                risk,gain=costs(stop,fee,name=='long')
                rows.append(dict(group=status,side=name,stop_pct=float(stop),known=n,
                    unknown=missing[status],common_clear=c['clear'],
                    outcomes={k:c[k] for k in ('target','stop','none','unclear')},
                    after_1pct_stop={k:c['after_ref_stop_'+k] for k in ('target','stop','none','unclear')},
                    planned_loss_pct=float(risk),target_net_pct=float(gain),
                    target_r=float(gain/risk),loss_over_1r_count=c['overrun'],
                    mean_common_net_pct=float(c['net']/c['clear']) if c['clear'] else None,
                    mean_common_r=float(c['net_r']/c['clear']) if c['clear'] else None,
                    mean_conservative_net_pct=float(c['worst']/n) if n else None,
                    mean_conservative_r=float(c['worst_r']/n) if n else None))
    return rows


def offline(folder,stops=DEFAULT):
    def no_network(url):
        raise RuntimeError('offline only')
    ld=loader.Loader(folder,get=no_network)
    base=ld.folder
    original=json.loads((base/'result.json').read_text(encoding='utf-8'))
    if original['params']!=ld.params or original['mismatches']!=0 or F(ld.params['stop_pct'])!=1:
        raise ValueError('requires checked SCR-005 with 1% reference')
    for key in ('selection','manifest'):
        if hashlib.sha256((base/(key+'.json')).read_bytes()).hexdigest()!=original[key+'_sha256']:
            raise ValueError('source file changed: '+key)
    if not (base/'symbols.json').exists():
        raise ValueError('offline symbol list required')
    symbols=set(ld.universe())
    manifest=json.loads((base/'manifest.json').read_text(encoding='utf-8'))
    if not all(e['symbol'] in symbols for e in original['events']):
        raise ValueError('unexpected symbol')
    def load_symbol(s):
        for _,label,_,_ in ld.files:
            f=base/f'{s}-1m-{label}.zip'
            digest=hashlib.sha256(f.read_bytes()).hexdigest() if f.is_file() else None
            if digest!=manifest[f.name]:
                raise ValueError('archive mismatch')
        return ld.bars(s)
    rows=paired(original['events'],load_symbol,F(ld.params['fee_pct_per_side']),stops)
    loader.save_json(base/'stop-comparison.json',dict(params=ld.params,
        manifest_sha256=original['manifest_sha256'],rows=rows))
    return rows


if __name__=='__main__':
    if len(sys.argv)!=2:
        raise SystemExit('python stop_compare.py DATA_FOLDER')
    print(json.dumps(offline(sys.argv[1]),ensure_ascii=False,indent=2))

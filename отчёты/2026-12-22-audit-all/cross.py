"""Compare BT-LEVEL-02 outcomes against necessary SCR-001 candle conditions. Python 3.10+.
python cross.py PATH_TO_AUDIT_ZIP DIRECTORY_OF_BINANCE_ZIPS
Read only. Times UTC. The three tests are necessary, not sufficient to produce a live event.
"""
import csv, hashlib, io, statistics, sys, zipfile
from collections import Counter
from datetime import datetime
from decimal import Decimal as D
from pathlib import Path

def ms(t):
    return int(datetime.fromisoformat(t.replace('Z','+00:00')).timestamp()*1000)

def read(z, name, sep=';'):
    with z.open(name) as f:
        yield from csv.DictReader(io.TextIOWrapper(f, encoding='utf-8-sig'),delimiter=sep)

def bars(folder,symbol,tf):
    for month in range(2,6):
        p=folder/f'{symbol}-{tf}m-2025-{month:02d}.zip'
        assert hashlib.sha256(p.read_bytes()).hexdigest()==Path(str(p)+'.CHECKSUM').read_text().split()[0]
        with zipfile.ZipFile(p) as z:
            yield from read(z,p.stem+'.csv',',')

def main(archive, folder):
    with zipfile.ZipFile(archive) as z:
        signals={r['id']:r for r in read(z,'signals.csv') if r['independent']=='1'}
        outcomes=[r for r in read(z,'outcomes.csv') if r['role']=='signal']
    assert len(signals)==1318 and len(outcomes)==4*len(signals)
    total=Counter()
    for symbol in sorted(set(r['symbol'] for r in signals.values())):
        five={int(r['close_time'])+1:r for r in bars(folder,symbol,5)}
        items={k:r for k,r in signals.items() if r['symbol']==symbol}
        times={ms(r['signal_t']) for r in items.values()}
        one={int(r['open_time']):r for r in bars(folder,symbol,1) if int(r['open_time']) in times}
        c=Counter()
        for k,r in items.items():
            t=ms(r['signal_t'])
            f=five[t]
            assert D(f['close'])==D(r['signal_close'])
            q=D(f['quote_volume'])
            median=statistics.median(D(five[t-300000*i]['quote_volume']) for i in range(1,13))
            flags=[q>=100000,q>=2*median,100*(D(f['high'])-D(f['low']))>=D(f['open'])]
            for tag,match in zip(['all','q','q_ratio','q_ratio_range'],[True,flags[0],all(flags[:2]),all(flags)]):
                c[tag]+=int(match)
        for r in outcomes:
            if r['id'] not in items or r['exit']!='3pct' or r['entry']!='A':continue
            t=ms(items[r['id']]['signal_t'])
            assert ms(r['entry_t'])==t and D(one[t]['open'])==D(r['entry_price'])
            c['at_boundary']+=1
            c['stop_in_first_minute']+=int(D(one[t]['low'])<=D(r['stop']) if r['side']=='long' else D(one[t]['high'])>=D(r['stop']))
            c['cost_at_least_1R']+=int(D(r['cost_r'])>=1)
        print(symbol,dict(c))
        total.update(c)
    print('TOTAL',dict(total))
    for a in ('A','B'):
        for g in ('3pct','2R'):
            rows=[r for r in outcomes if r['entry']==a and r['exit']==g]
            assert len(rows)==len(signals)
            print(a,g,'n',len(rows),'net per event, %',round(sum(D(r['pct'] or '0') for r in rows)/len(rows),6))

if __name__=='__main__':
    main(Path(sys.argv[1]),Path(sys.argv[2]))

"""В54. Запуск из tools/bos17/coins или передать путь к этой папке."""
import csv, sys
from datetime import datetime, timedelta
from itertools import combinations
from pathlib import Path

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('.')
def rows(name):
    with (root / (name+'.csv')).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))
def moment(s):
    return datetime.fromisoformat(s.replace('Z','+00:00'))
blocks = ('train','control')
coins = ('BTC','ETH','LINK','SOL','XRP')
counts = {(r['block'],r['basket']): r for r in rows('coverage')
          if r['tf']=='15m' and r['block'] in blocks and r['basket'] in coins}
cells = list(counts['train','BTC'])[6:]
assert len(counts)==10 and len(cells)==10
def covers(group):
    return all(any(int(counts[b,c][k])>0 for c in group)
               for b in blocks for k in cells)
groups = [g for n in range(1,6) for g in combinations(coins,n) if covers(g)]
print('groups with all ten cells in both halves:',groups)
assert [len(g) for g in groups]==[3,4,4,4,5] and groups[0]==('BTC','LINK','XRP')
def key(r): return r['event_id_teacher'],r['chart_id_teacher']
addr = rows('review_addresses')
time = rows('review_timing')
timing = {key(r):r for r in time}
base = [key(r) for r in rows('review_paths') if r['basket']=='five' and r['route']=='review']
assert len(time)==len(addr)==len(timing)==len({key(r) for r in addr})==176
assert set(timing)==set(map(key,addr)) and len(base)==len(set(base))==20 and set(base)<=set(timing)
data = []
for a in addr:
    r={**a,**timing[key(a)]}
    r['start']=moment(r['first_bar_open_utc'])
    r['end']=moment(r['end_exclusive_utc'])
    assert r['end']-r['start']==timedelta(hours=32)
    r['lag']=int(r['P_to_C1_bars'])
    assert moment(r['C1_open_utc'])-moment(r['P_open_utc'])==timedelta(minutes=15*r['lag'])
    data.append(r)
assert len({r['event_id_teacher'] for r in data})==136
retry=[r for r in data if r['two_then_back_then_reclose_C4_C6']=='yes']
gap=[r for r in data if r['two_closes_as_bodies_1_and_2_then_gap']=='yes']
assert len(retry)==16 and len(gap)==3
assert len({r['event_id_teacher'] for r in retry+gap})==19
assert all(r['gap_only_doji_beyond_level']=='yes' and r['coin']=='SOL' for r in gap)
def direct(items,b): return [r for r in items if r['block']==b and r['lag']==0]
for b in blocks:
    immediate=direct(retry,b)
    assert all(r['two_then_third_close_strictly_back']=='yes' for r in immediate)
    demo=[r for r in retry if r['block']==b and key(r) in base]
    print(b,'retry / direct / demo / direct demo / doji / direct doji',
          sum(r['block']==b for r in retry),len(immediate),len(demo),len(direct(demo,b)),
          sum(r['block']==b for r in gap),len(direct(gap,b)))
    for r in immediate+direct(gap,b):
        print(r['coin'],r['C1_open_utc'],r['end_exclusive_utc'])
def overlap(x,y): return max(timedelta(), min(x['end'],y['end'])-max(x['start'],y['start']))
def compatible(b):
    return [(x,y) for x in direct(retry,b) for y in direct(gap,b) if not overlap(x,y)]
x,=direct(retry,'control')
y,=direct(gap,'control')
assert overlap(x,y)==timedelta(hours=17)
assert not compatible('control') and len(compatible('train'))==4
print('direct pairs without overlap:', *(len(compatible(b)) for b in blocks))
print('control overlap:',overlap(x,y))

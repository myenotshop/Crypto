"""Independent contract test. Usage: python cross.py /path/to/tools/a1 /path/to/may.json"""
import json,sys,subprocess
from decimal import Decimal
from pathlib import Path
from collections import Counter
from random import Random
sys.path.insert(0,sys.argv[1])
import detector as peer

M=900000
def paths():
    for coin,rows in json.loads(Path(sys.argv[2]).read_text()).items():
        yield coin,[r[:6] for r in rows]
    examples=json.loads((Path(sys.argv[1])/'examples.json').read_text('utf8'))
    for n,item in enumerate(examples):
        yield 'fixture'+str(n),[[t,*map(float,ohlc),0] for t,*ohlc in item['bars']]
    rng=Random(228742)
    for n in range(100):
        price=900; path=[]
        for t in range(1200):
            o=price+rng.choice([0,0,0,1,-1])
            price=max(20,o+rng.randint(-7,7))
            path.append([M*t,o,max(o,price)+rng.randint(0,3),min(o,price)-rng.randint(0,3),price,1])
        yield 'random'+str(n),path

def expected(coin,bars):
    ticks=[peer.bar(t,*map(str,r[0:4])) for t,*r in bars]
    records={}
    for e in peer.detect(coin,ticks):
        key=(e['side'],*e['key'][2:])
        line=records.setdefault(key,[None,None,None,None,None])
        if e['kind']=='sweep': line[0]=e['T']
        if e['kind']=='choch': line[1]=e['T']
        if e['fvg']:line[2]=e['fvg']['made']
        if e['kind'] in ('reject','reaction'):
            line[3:]=[e['T'],e.get('reason','reaction')]
    return records

js="""
const detect=require('./detect.js').detect;
const codes={jump:'zone_jumped',pivot:'no_swing',level:'no_choch_level',sweep:'no_sweep',broken4:'h4_close_beyond_zone',
broken1:'h1_close_beyond_sweep',timeout1:'choch_timeout',timeout15:'retest_timeout',nozone:'no_fvg',used:'fvg_touched_before_choch',
jump15:'retest_jumped',weak:'retest_closed_inside',reaction:'reaction'};
const map=rows=>detect(rows).map(x=>[x.side>0?'long':'short',x.zone.t,x.touch-3600000,x.sweep,
    ['nozone','used'].includes(x.code)?null:x.confirm,x.fvg?.t,x.code==='pending'?null:x.at,codes[x.code]]);
console.log(JSON.stringify(JSON.parse(require('fs').readFileSync(0,'utf8')).map(map)));
"""
items=list(paths())
actual=json.loads(subprocess.check_output(['node','-e',js],cwd=Path(__file__).resolve().parent,
    input=json.dumps([r for _,r in items]).encode()))
errors=Counter(); totals=Counter()
for (coin,rows),got in zip(items,actual,strict=True):
    a=expected(coin,rows)
    b={tuple(row[:3]):row[3:] for row in got}
    if len(b)!=len(got): raise ValueError('duplicate')
    totals['market' if coin in ('BTC','ETH','SOL','XRP','DOGE','LINK') else 'fixtures' if coin.startswith('fixture') else 'random']+=len(a)
    for key in a.keys()|b.keys():
        if a.get(key)!=b.get(key):
            errors[(a[key][-1] if key in a else '-',b[key][-1] if key in b else '-')]+=1
            if sum(errors.values())<=3:print(coin,key,a.get(key),b.get(key))
print('Cases',totals,'disagreements',errors)
if errors:raise SystemExit(1)

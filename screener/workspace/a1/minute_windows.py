"""Select four hours of verified M1 OHLC per eligible confirmation."""
from pathlib import Path
import json,subprocess
from .data import read,month_start,pack

def windows(folder,raw):
    path=Path(__file__).resolve().parent
    js="""
const A=require('./detect'),out={};
for(const [coin,r] of Object.entries(JSON.parse(require('fs').readFileSync(0,'utf8')))){
  out[coin]=A.detect(r.map(x=>x.slice(0,6))).filter(e=>e.sweep>=Date.UTC(2025,2,1)&&e.sweep<=Date.UTC(2025,4,31,8)&&e.confirm&&e.confirm<e.at).map(e=>e.confirm)
}
console.log(JSON.stringify(out))
"""
    schedule=json.loads(subprocess.run(['node','-e',js],input=raw,cwd=path,capture_output=True,text=True,check=True).stdout)
    result={}
    source=json.loads(raw)
    for coin,starts in schedule.items():
        refs={r[0]:r for r in source[coin]}
        needed={t+i*60000 for t in starts for i in range(240)}
        rows={}
        for m in (3,4,5):
            if any(month_start(m)<=t<month_start(m+1) for t in needed):
                rows.update({r[0]:r for r in read(folder,coin,m,1,[]) if r[0] in needed})
        if rows.keys()!=needed:
            raise ValueError('incomplete M1 windows')
        for t in starts:
            segment=[rows[t+i*60000] for i in range(240)]
            for j in range(0,240,15):
                stamp,*vals=pack(segment[j:j+15])
                if [stamp,*map(float,vals)]!=refs[stamp]:
                    raise ValueError(f'M1 vs M15 at {stamp}')
            result[f'{coin}:{t}']=[list(map(float,r[1:5])) for r in segment]
    if sum(map(len,schedule.values()))!=30:
        raise ValueError('unexpected confirmation count')
    return json.dumps(result,separators=(',',':'),allow_nan=False)

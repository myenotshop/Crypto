"""Exact HYP01 history, phase 1. Build the decision ledger without pricing outcomes."""
from collections import Counter
import csv,hashlib,io,json,sys,zipfile
from datetime import datetime,timezone
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from fetch import SYMBOLS,MONTHS,verify
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'hq13'/'original'))
from hyp01 import load_core,classify
k=load_core(HERE.parent/'hq13'/'original'/'path6h.py')
M,S,D=k.MIN,k.M5,k.DAY
def epoch(date):
    return int(datetime.fromisoformat(date).replace(tzinfo=timezone.utc).timestamp()*1000)
START,MID,END=map(epoch,['2025-12-01','2026-03-01','2026-06-01'])
def check(b,message):
    if not b: raise ValueError(message)
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(x):return json.dumps(x,sort_keys=True,allow_nan=False,separators=(',',':'))+'\n'
def manifest(root):
    data=json.loads((root/'manifest.json').read_text())
    index={x['name']:x for x in data}
    check(len(data)==len(index)==80 and set(index)=={f'{s}-1m-{m}.zip' for s in SYMBOLS for m in MONTHS},'source list')
    return index
def minutes(root,sym):
    index=manifest(root)
    rows={};bad=Counter()
    for month in MONTHS:
        name=f'{sym}-1m-{month}.zip'
        item=index[name]
        if 'error' in item:
            bad['missing_archive']+=1;continue
        b=(root/name).read_bytes()
        verify(b,name,item['sha256'])
        lo=epoch(month+'-01')
        hi=epoch((MONTHS[MONTHS.index(month)+1] if month!=MONTHS[-1] else '2026-07')+'-01')
        with zipfile.ZipFile(io.BytesIO(b)) as z,z.open(name[:-4]+'.csv') as f:
            reader=csv.reader(io.TextIOWrapper(f,encoding='ascii'))
            fields=next(reader)
            check(fields[:8]==['open_time','open','high','low','close','volume','close_time','quote_volume'],'layout')
            for a in reader:
                t=int(a[0])
                check(lo<=t<hi and t%M==0 and int(a[6])==t+M-1,'outside archive')
                if not START-1795*M<=t<END+2*M: continue
                if t in rows:
                    bad['duplicate']+=1;rows[t]=None;continue
                rows[t]=k.minute(*a[1:5],a[7])
                if rows[t] is None:bad['invalid']+=1
    bad['missing_minute']=(END-START)//M+1797-len(rows)
    return rows,dict(bad)
def label(b,t,status):
    if status[t] in k.NO_DATA:return 'UNKNOWN','current'
    if status[t] not in k.SIGNALS:return 'NONE',status[t]
    past=range(t-71*S,t,S)
    if any(status[p] in k.NO_DATA for p in past):return 'UNKNOWN','incomplete_history'
    p=next((x for x in reversed(past) if status[x] in k.SIGNALS),None)
    if p is None:return 'FIRST','no_raw_signal_in_open_6h'
    if p==t-S:return 'CLUSTER','adjacent_spikes'
    if b.turnover(t-S,t)<=b.turnover(t-2*S,t-S):return 'REPEAT','no_reacceleration'
    before=[b.rows[z] for z in range(p-13*S,p-S,M)]
    top=max(x[1] for x in before);bottom=min(x[2] for x in before)
    prev,now,last=[b.rows[u-M][3] for u in (p,t,t-S)]
    if prev>top and now>max(top,last):return 'REPEAT','up_after_break'
    if prev<bottom and now<min(bottom,last):return 'REPEAT','down_after_break'
    return 'REPEAT','break_unconfirmed'

def scan(args):
    root,out,sym=args
    rows,issues=minutes(root,sym)
    b=k.Bars(rows)
    status={t:k.status_at(b,t)[0] for t in range(START-71*S,END,S)}
    groups=Counter();sampling=Counter()
    dest=out/(sym+'.csv')
    with dest.open('x',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['t','status','label','reason'])
        for t in range(START,END,S):
            lab,why=label(b,t,status)
            w.writerow([t,status[t],lab,why])
            groups[lab]+=1
            if status[t] in k.SIGNALS and sampling[why]<4 and b.usable(t-1795*M,t):
                stream=[(j,j+M,rows[j]) for j in range(t-1795*M,t,M)]
                check(classify(k,stream,t)==(lab,why),'HYP01 mismatch')
                sampling[why]+=1
    return sym,dict(quality=issues,labels=dict(groups),reference_checks=dict(sampling),sha256=sha(dest.read_bytes()))

def main(root,out):
    out.mkdir(parents=True,exist_ok=True)
    index=manifest(root)
    sources=sha(''.join(n+','+index[n].get('sha256','missing')+'\n' for n in sorted(index)).encode())
    result={}
    with ProcessPoolExecutor(3) as pool:
        for sym,data in pool.map(scan,[(root,out,s) for s in SYMBOLS]):
            result[sym]=data
            print(sym,data['quality'],data['labels'],flush=True)
    with (out/'pin.json').open('x') as f:f.write(enc(dict(archives=sources,inputs=result)))
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))

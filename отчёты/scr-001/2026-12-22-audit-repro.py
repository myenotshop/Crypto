# -*- coding: utf-8 -*-
"""Independent diagnostic reproducer for D2/SCR-002/SCR-004 (22.12.2026).
Run from the root of the checked-out screener branch. Needs Python 3 and Node.
Uses synthetic data only; no network, no source edits, no trading.
Outputs actual behavior, not an acceptance test for future fixed versions.
"""
import csv
import importlib.util
import json
import pathlib
import subprocess
import tempfile
from datetime import datetime, timezone

JS = "const assert=require('node:assert/strict');\nconst S=require(process.cwd()+'/screener/scr-core.js');\nrequire(process.cwd()+'/screener/scr-live.js');const L=global.SCRLive;\nconst T=Date.UTC(2026,11,21,18,0,0), sym='TESTUSDT';\nconst row=(status)=>({symbol:sym,status,m:{},src:{}});\nconst snap=(offset,status,ver='0.1')=>({T:T+Math.floor(offset/300000)*300000,asOf:T+offset,evalAt:T+offset,active:status==='active'?[row(status)]:[],hidden:status==='active'?[]:[row(status)],cfg:{...S.DEFAULT_CFG,version:ver},checked:1,detailed:1});\nasync function main(){\n const now=T+3000;\n const klines=Array.from({length:65},(_,i)=>{let t=T-(65-i)*60000;return [t,'1','1.02','1','1.01','100000',t+59999,'100000']});\n const f=async(url)=>{const p=new URL(url).pathname;const data=p.endsWith('/time')?{serverTime:now}:p.endsWith('/exchangeInfo')?{symbols:[{symbol:sym,contractType:'PERPETUAL',status:'TRADING',quoteAsset:'USDT'},{symbol:'BTCUSDT',contractType:'PERPETUAL',status:'TRADING',quoteAsset:'USDT'}]}:p.endsWith('/ticker/24hr')?[]:p.endsWith('/klines')?klines:p.endsWith('/ticker/bookTicker')?[]:null;return {ok:true,status:200,json:async()=>data}};\n const live=new L.LiveSource({fetch:f,now:()=>now,minRefreshMs:0});let r=await live.refresh();\n console.log('QA-D2-01',JSON.stringify({checked:r.checked,active:r.active.length,noTicker:r.quality.noTicker,noData:r.noData,sourceErrors:r.quality.sourceErrors,kind:S.sliceRecord(r).kind}));\n let j=S.emptyJournal();for(const [o,status] of [[3000,'active'],[6000,'stale'],[9000,'active']])j=S.journalApply(j,snap(o,status)).journal;\n console.log('QA-J-01',JSON.stringify(j.ideas.map(i=>({state:i.state,why:i.closeReason,detectedAt:i.detectedAt-T}))));\n let v=S.journalApply(S.emptyJournal(),snap(3000,'active')).journal;v=S.journalApply(v,snap(6000,'active','0.2')).journal;\n console.log('QA-J-02',JSON.stringify(v.ideas.map(i=>({rules:i.rulesVersion,seen:i.seenCount}))));\n const makeMeta=()=>{let m=new Map();return {getItem:k=>m.get(k)??null,setItem:(k,v)=>m.set(k,String(v))}};\n const meta=makeMeta(),got=[];let rows=[{key:T+9000}];\n const store={getAll:async(a,n)=>rows.filter(x=>a==null||x.key>a).sort((a,b)=>a.key-b.key).slice(0,n)};\n const fetch=async(u,o)=>{got.push(JSON.parse(o.body).key);return {ok:true,status:200,json:async()=>({ok:true})}};\n let d=new L.DiskSink({meta,fetch});await d.sync(store);rows.push({key:T+6000});await d.sync(store);\n console.log('QA-S-01',JSON.stringify({sent:got.map(x=>x-T),stored:rows.map(x=>x.key-T),watermark:d.sentUpTo()-T}));\n const bs=makeMeta();const rejectFetch=async()=>({ok:false,status:400,json:async()=>({ok:false,error:'schema'})});\n let d2=new L.DiskSink({meta:bs,fetch:rejectFetch});await d2.sync({getAll:async(a)=>a==null?[{key:T+1}]:[]});let d3=new L.DiskSink({meta:bs,fetch:rejectFetch});\n console.log('QA-S-02',JSON.stringify({old:d2.rejected,new:d3.rejected,watermark:d3.sentUpTo()-T}));\n}\nmain().catch(e=>{console.error(e);process.exitCode=1});"

def main():
    subprocess.run(["node", "-e", JS], check=True)
    spec = importlib.util.spec_from_file_location("summary", "tools/scr-slices-summary.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    T = int(datetime(2026, 12, 21, 18, 0, tzinfo=timezone.utc).timestamp() * 1000)
    def rec(t, status="active"):
        return {"v":"SLICE/0.1","kind":"ok","key":t+3000,"T":t,"evalAt":t+3000,
                "checked":2,"detailed":1,"cols":["symbol","status"],"rows":[["AAA",status]],
                "active":["AAA"] if status=="active" else [],"pre":[],"noTicker":["BBB"],"rules":"0.1"}
    with tempfile.TemporaryDirectory() as p:
        d=pathlib.Path(p)
        a=d/"scr-slices-a.ndjson"
        b=d/"scr-slices-b.ndjson"
        a.write_text(json.dumps(rec(T))+"\n", encoding="utf-8")
        b.write_text(json.dumps(rec(T,"gap"))+"\n", encoding="utf-8")
        for order in [[str(a),str(b)],[str(b),str(a)]]:
            r,files,bad=m.read_records(order)
            print("QA-PY-01",r[0]["rows"],"bad",bad)
        u=d/"scr-slices-u.ndjson"
        u.write_text(json.dumps(dict(rec(T),v="SLICE/9"))+"\n",encoding="utf-8")
        r,files,bad=m.read_records([str(u)])
        print("QA-PY-02",r[0]["v"],"bad",bad)
        corrupt=d/"scr-slices-c.ndjson"
        corrupt.write_text("[]\n",encoding="utf-8")
        try:
            m.read_records([str(corrupt)])
            print("QA-PY-03 no exception")
        except Exception as e:
            print("QA-PY-03",type(e).__name__,str(e))
        out=d/"out"
        m.summarize([rec(T),rec(T+600000)],[],0,str(out))
        with (out/"границы.csv").open(encoding="utf-8-sig") as f:
            gl=list(csv.reader(f,delimiter=";"))
        with (out/"пары-по-дням.csv").open(encoding="utf-8-sig") as f:
            per=list(csv.reader(f,delimiter=";"))
        print("QA-PY-04 row widths",[len(x) for x in gl])
        print("QA-PY-05 BBB in pair/day?",any("BBB" in row for row in per),"no_ticker column?","no_ticker" in gl[0])

if __name__=="__main__":
    main()

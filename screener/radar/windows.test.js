'use strict';
const A=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const {execFileSync}=require('node:child_process');
const M=60000,T=1800000000000;
const script=['radar.js','bridge_form.js'].map(f=>fs.readFileSync(path.join(__dirname,f),'utf8')).join('\n');
function replay(journal,packets){
 const py='import json,sys,paper_frames as pf; j,p=json.load(sys.stdin); print(json.dumps(pf.replay(j,p)))';
 return JSON.parse(execFileSync('python3',['-B','-c',py],{cwd:path.resolve(__dirname,'../../tools/brain02'),input:JSON.stringify([journal,packets])}));
}
function capture(side,version,edit=()=>{}){
 const journal='fixture-'+(side===1?'long':'short')+'-v'+version;
 const series=[],frames=[],packets=[],ctx=vm.createContext({series,frames,edit});
 const step=vm.runInContext(script+`
 const readSeries=Radar.series,actualStep=Paper.step;
 Radar.series=(rows,t)=>{series.push(rows);return readSeries(rows,t)};
 Paper.step=(s,scan)=>{edit(scan);frames.push(scan);return actualStep(s,scan)};
 paperFrame`,ctx);
 let state=replay(journal,[]);
 for(let i=0;i<4;i++){
   const packet=step(state,side);
   packets.push(JSON.parse(JSON.stringify(packet)));
   state=replay(journal,packets);
 }
 return {journal,series,frames,packets,state};
}
function inspect(frames,symbol){
 const seen=new Map();let comparisons=0;
 for(const f of frames){
   const a=new Map(f.res).get(symbol);
   A.equal(a.c.length,95);A.equal(a.T,f.T);
   for(let i=0;i<95;i++){
     const minute=(a.T-T)/M-94+i;
     const old=seen.get(minute)||[];
     for(const pair of old){A.deepEqual([a.c[i],a.v[i]],pair);comparisons++}
     old.push([a.c[i],a.v[i]]);seen.set(minute,old);
   }
 }
 A.equal(seen.size,100);A.equal(comparisons,554);
 return [...seen.values()].map(x=>x[0][0]);
}

const {test}=require('node:test');
for(const side of [1,-1]){
 test('one M1 tape per symbol, quotes and execution across restart, side '+side,()=>{
   const old=capture(side,1);
   const {frames,series,packets,state}=capture(side,2);
   A.equal(series.length,8);
   A.ok(old.packets.every(p=>!('window' in p)));
   A.deepEqual(inspect(old.frames,'STRKUSDT').slice(-6),side===1?
     [102.1,100,100.37,101.14,100,101.93]:[97.9,100,.08516,.08597,100,.08575]);
   A.deepEqual(inspect(frames,'SOLUSDT'),Array(100).fill(100));
   const prices=inspect(frames,'STRKUSDT');
   A.deepEqual(prices.slice(-6),side===1?
     [100.2,100.28,100.37,101.14,101.55,101.93]:[.0853,.08523,.08516,.08597,.08586,.08575]);
   // Bound for these examples only, not a market rule.
   for(let i=1;i<prices.length;i++)A.ok(Math.abs(prices[i]/prices[i-1]-1)<.01);
   for(const [k,p] of packets.entries()){
     A.equal(p.last,T+[0,2,3,5][k]*M);
     for(const [i,r] of p.window.entries()){
       const bars=series[2*k+1-i];
       A.equal(bars.length,95);
       for(const [j,b] of bars.entries()){
         A.equal(b[0],p.last-(95-j)*M);A.equal(b[6],b[0]+M-1);
         A.equal(+b[4],r.c[j]);A.equal(+b[7],r.v[j]);
       }
       if(k===3)A.equal(r.quote,null);
       else{
         const {bidPrice:b,askPrice:a,time}=r.quote;
         A.ok(a>b&&Math.abs((a+b)/2-r.c.at(-1))<1e-12);A.equal(time,p.last+1998);
       }
     }
   }
   A.equal(state.training_eligible,false);
   A.deepEqual(state.report.counts,{confirmed:1,error:0,unprovable:0,no_trade:1});
   A.equal(state.state.log[0].net,old.state.state.log[0].net);
   A.equal(state.comparisons[0].delta_pp,old.state.comparisons[0].delta_pp);
   A.equal(state.comparisons[0].status,'paired');
 });
 test('replay rejects edits in every v2 window, side '+side,()=>{
   const {journal,packets}=capture(side,2);
   const py=`
import json,sys,paper_frames as pf
j,p=json.load(sys.stdin)
def reject(obj,key,value):
    original=obj[key]
    obj[key]=value
    try:
        pf.replay(j,p)
    except ValueError:
        return
    finally:
        obj[key]=original
    raise AssertionError((key,value))
cells=0
for packet in p:
    for row in packet["window"]:
        for key in ("c","v"):
            for i,v in enumerate(row[key]):
                reject(row[key],i,v+1)
                cells+=1
        reject(row,"T",row["T"]+60000)
        reject(row,"quote",{} if row["quote"] is None else None)
        if row["quote"]:
            for key,v in row["quote"].items():
                reject(row["quote"],key,v+1)
    reject(packet,"window",packet["window"][::-1])
    for mark in packet["closes"]:
        reject(mark,"close","1")
    reject(packet,"closes",packet["closes"]+[{}])
reject(p[0]["rows"][0],"score",0)
reject(p[0]["rows"][0],"eligible",True)
reject(p[-1]["rows"][-1],"eligible",False)
reject(p[-1],"rows",p[-1]["rows"][:1])
assert pf.replay(j,p)["comparisons"][0]["status"]=="paired"
print(cells)
`;
   const count=execFileSync('python3',['-B','-c',py],{cwd:path.resolve(__dirname,'../../tools/brain02'),
     input:JSON.stringify([journal,packets])});
   A.equal(+count,1520);
 });
}

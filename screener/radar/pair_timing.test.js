'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const {page,T,M,key}=require('./scan_fixture.js');
const alt='enot-paper-alternative-v1';
const read=(p,k)=>JSON.parse(p.data.get(k));
const summary=p=>p.els.altSummary.textContent;
const view=p=>p.els.altTiming.textContent;
const fixed=(a,b,side=1)=>(side*100*(b-a)-.07*(a+b))/a;
async function sample(missed=[5],{bundle=false,side=1,lag=0,reverse=false,leader=false}={}){
 const store=new Map();
 let p;
 for(let i=0;i<3;i++){
   const base=T+i*120*M;
   const moves=[[1,.5],[.3,1.5],[1,1]][i];
   const steps=i===0?[0,2,5]:i===1?[0,2,5,6]:[0,2,5,50,99,100];
   for(const d of steps){
     const now=base+d*M;
     p=page(null,now,store,{bundle});
     const get=p.ctx.fetch;
     p.ctx.fetch=async url=>{
       const res=await get(url),u=new URL(url),s=u.searchParams.get('symbol');
       if(d&&u.pathname.endsWith('bookTicker'))return {...res,json:async()=>[]};
       if(!['AUSDT','BUSDT'].includes(s))return res;
       const rows=await res.json(),a=s==='AUSDT';
       for(const row of rows){
         const m=(row[6]+1-base)/M;
         const index=reverse?(a?1:0):(a?0:1);
         const move=m<=0?Math.max(-15,m)*(a ? .55 : .19):m===5?moves[index]:0;
         row[4]=(100+side*move).toFixed(3);
       }
       return {...res,json:async()=>rows};
     };
     const miss=i===1&&missed.includes(d),gone=i===2&&[5,50,99].includes(d);
     const pairs={AUSDT:miss&&leader?'short':0,BUSDT:gone||(miss&&!leader)?'short':0};
     await p.scan(pairs,{late:i===1&&d===5?lag:0},now);
   }
 }
 const q=page(null,T+340*M,new Map(p.data),{bundle});
 assert.deepEqual(p.data,q.data);
 assert.equal(summary(p),summary(q));
 assert.equal(view(p),view(q));
 assert.equal(p.els.altRecent.textContent,q.els.altRecent.textContent);
 return q;
}

function mean(values){
 const n=values.length;
 if(!n)return 'n = 0';
 const avg=values.reduce((sum,x)=>sum+x,0)/n;
 return 'n = '+n+' · средняя разница '+(avg>0?'+':'')+avg.toFixed(3).replace('.',',')+' п.п.';
}
function check(p,timely,late,unknown=[]){
 const full=[...timely,...late,...unknown];
 assert.equal(view(p),['Все четыре вовремя · '+mean(timely),'Есть задержка · '+mean(late),
   'Время неизвестно · '+mean(unknown)].join('\n'));
 assert.ok(summary(p).includes('полных сравнений '+full.length+' · из них поздних '+late.length));
 assert.ok(summary(p).endsWith(mean(full).split(' · ')[1]));
 assert.match(summary(p),/нет наблюдения 1/);
}
const diffs=(side=1)=>[[1,.5],[.3,1.5]].map(([a,b])=>fixed(100,100+side*b,side)-fixed(100,100+side*a,side));
test('paired mean can hide the opposite sign of reads before one minute',async()=>{
 for(const side of [1,-1])for(const reverse of [true,false]){
   const p=await sample([5],{side,reverse,bundle:true});
   const [a,b]=diffs(side).map(n=>reverse?-n:n);
   assert.ok((a+b)*a<0);
   check(p,[a],[b]);
   const records=read(p,alt).records;
   assert.equal(records.length,3);
   assert.equal(records[1].exit.now-(records[1].T+5*M),62622);
   assert.equal(records[2].exit,null);
   assert.equal(read(p,key).log.filter(x=>x.status==='closed').length,3);
   assert.match(p.els.altRecent.textContent,/позднее чтение \(выход второго\)/);
 }
});
test('one delayed leg suffices, regardless of symbol, and both late legs count once',async()=>{
 const [a,b]=diffs();
 for(const leader of [true,false])for(const missed of [[2],[5],[2,5]]){
   const p=await sample(missed,{leader});
   check(p,[a],[b]);
   const names=missed.map(d=>(d===2?'вход ':'выход ')+(leader?'лидера':'второго'));
   assert.ok(p.els.altRecent.textContent.includes('позднее чтение ('+names.join(', ')+')'));
 }
});
test('time at end of the pass: 59999 ms is timely, 60000 ms is late',async()=>{
 const [a,b]=diffs();
 for(const amount of [0,59999,60000,60001]){
   const p=await sample([],{lag:amount?amount-2622:0});
   const x=read(p,alt).records[1];
   assert.equal(x.exit.now-(x.T+5*M),amount||2622);
   if(amount<M)check(p,[a,b],[]);
   else{
     check(p,[a],[b]);
     assert.match(p.els.altRecent.textContent,/позднее чтение \(выход лидера, выход второго\)/);
   }
 }
});
test('missing first timestamp is unknown unless a different leg is already late',async()=>{
 const p=await sample(),[a,b]=diffs();
 for(const erase of [x=>delete x.entryAudit,x=>x.entryAudit.first=null]){
   const data=new Map(p.data),db=read(p,key);
   for(const row of db.log.filter(x=>x.status==='closed').slice(0,2))erase(row);
   data.set(key,JSON.stringify(db));
   const q=page(null,T+340*M,new Map(data),{bundle:true});
   assert.deepEqual(q.data,data);
   check(q,[],[b],[a]);
   assert.match(q.els.altRecent.textContent,/позднее чтение \(выход второго\) · время неизвестно \(вход лидера\)/);
 }
});
test('no comparison yet has no artificial zero return',async()=>{
 const p=page();
 await p.scan({AUSDT:.4,BUSDT:.2});
 assert.match(summary(p),/ждём 1/);
 assert.equal(view(p).split('n = 0').length,4);
 assert.doesNotMatch(view(p),/п\.п\.|средняя/);
});

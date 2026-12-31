'use strict';
const fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const {test}=require('node:test'),assert=require('node:assert/strict');
const {Radar,Paper}=vm.runInNewContext(fs.readFileSync(path.join(__dirname,'radar.js'),'utf8')+'\n;({Radar,Paper})');
const T=1800000000000,M=60000,S='STRKUSDT',L='SOLUSDT';
function series(p,t=T){
 const bars=Array.from({length:95},(_,i)=>{
   const open=t+(i-95)*M;
   const value=100*Math.pow(1+p/100,Math.max(i-79,0));
   return [open,0,0,0,String(value),0,open+M-1,'30000'];
 });
 return Radar.series(bars,t);
}
const feeds=[[S,.5],[S,-.5],[S,.6],[S,.14],[S,0],[S,-.5,T-M],[L,.2],[L,.5,T-M]]
  .map(([s,r,t])=>[s,series(r,t)]);
const quote=t=>({bidPrice:'99.99',askPrice:'100.01',time:t+1200});
function scan(res,t=T,prior=Paper.fresh()){
 return Paper.step(prior,{res,T:t,now:t+2000,books:new Map([[S,quote(t)],[L,quote(t)]])});
}
function matrix(){
 const sets=new Map();
 for(let n=1;n<=4;n++)for(let i=0;i<8**n;i++){
   const ids=[...i.toString(8).padStart(n,'0')].map(Number);
   const key=ids.slice().sort().join('');
   const row=scan(ids.map(x=>feeds[x])).log[0];
   const unique=new Set(ids.filter(x=>x<5));
   const disputed=unique.size>1;
   const strk=unique.size===1,sol=ids.includes(6),strong=strk&&[...unique][0]<3;
   const symbol=strong?S:sol?L:strk&&unique.has(3)?S:undefined;
   const side=!symbol?undefined:symbol===S&&unique.has(1)?-1:1;
   const expected=[symbol,side,Number(strk)+Number(sol),Number(strk&&!unique.has(4))+Number(sol)];
   const actual=[row.symbol,row.side,row.checked,row.eligible];
   if(!sets.has(key))sets.set(key,{disputed,answers:new Set(),wrong:false,used:false});
   const group=sets.get(key);
   group.answers.add(JSON.stringify([actual,row.drift,row.score]));
   group.wrong ||= actual.some((v,k)=>v!==expected[k]);
   group.used ||= disputed&&row.symbol===S;
 }
 const all=[...sets.values()],count=fn=>all.filter(fn).length;
 return {groups:all.length,conflicts:count(x=>x.disputed),wrongClean:count(x=>!x.disputed&&x.wrong),
   wrongConflict:count(x=>x.disputed&&x.wrong),variable:count(x=>x.answers.size>1),used:count(x=>x.used)};
}

test('all 4680 orderings agree on the usable symbols and the winner',()=>{
 assert.deepEqual(matrix(),{groups:494,conflicts:285,wrongClean:0,wrongConflict:0,variable:0,used:0});
});
test('volume conflicts, price conflicts and bad arrays quarantine only their symbol',()=>{
 for(const field of ['c','v']){
   const bad=structuredClone(feeds[0]);bad[1][field][0]+=1;
   for(const other of [bad,[S,{T}], [S,{...bad[1],c:Array(95)}]]){
     const res=[feeds[0],other,feeds[6],feeds[0]];
     for(const order of [res,res.slice().reverse()]){
       const row=scan(order).log[0];
       assert.equal(row.symbol,L);assert.equal(row.seriesConflicts,1);
       assert.equal(row.checked,1);assert.equal(row.eligible,1);
     }
   }
 }
});
test('conflicting prices cannot enter or close an open plan, a later clean scan can recover',()=>{
 const start=scan([feeds[0]]);
 for(const reversed of [false,true]){
   const advance=(state,n,conflict)=>{
     const t=T+n*M,res=[[S,series(.5,t)],[S,series(-.5,t-M)]];
     if(conflict)res.push([S,series(-.5,t)]);
     return scan(reversed?res.reverse():res,t,state);
   };
   const blocked=advance(start,2,true);
   assert.equal(blocked.log[0].status,'planned');assert.equal(blocked.disputed,true);
   const entered=advance(blocked,3,false);
   assert.equal(entered.log[0].entry,series(.5,T+3*M).c[93]);
   const pending=advance(entered,5,true);
   assert.equal(pending.log[0].status,'entered');assert.equal(pending.log[0].net,undefined);
   const closed=advance(pending,6,false);
   assert.equal(closed.log[0].exit,series(.5,T+6*M).c[93]);
   assert.equal(closed.log[0].entry,entered.log[0].entry);
   assert.equal(closed.log[0].status,'closed');
   assert.equal(advance(start,97,true).log[0].status,'gap');
 }
});
test('conflicting quotes stay excluded in the batch, next batch and other symbols remain usable',()=>{
 const a={...quote(T),symbol:S},b={...a,time:T+2000},c={...a,symbol:L};
 for(const order of [[a,b,c,a],[b,c,a,b]]){
   const books=Radar.bookIndex(order);
   assert.equal(books.get(S),null);assert.equal(books.get(L),c);
   const snap={T,now:T+3000,res:[feeds[0],feeds[6]],books};
   const x=Paper.step(Paper.fresh(),snap).log[0];
   assert.equal(x.symbol,L);assert.equal(x.quoteConflicts,1);
   assert.equal(x.checked,2);assert.equal(x.eligible,1);
   assert.equal(Paper.step(Paper.fresh(),snap,true).log[0].symbol,S);
 }
 assert.equal(Radar.bookIndex([a]).get(S),a);
});

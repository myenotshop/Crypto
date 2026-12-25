'use strict';
const {test}=require('node:test'), assert=require('node:assert/strict'), vm=require('node:vm');
const {page,T,M,key}=require('./scan_fixture.js');
async function scenario(cases,pending=true){
 let raw=null,d=0;
 async function pass(i,pairs,options={}){
   const at=T+i*M,p=page(raw,at);
   await p.scan(pairs,options,at);
   raw=p.data.get(key);
 }
 for(const {exit,partial=false,delay=2600,side=1,first=2,entry=102,review=entry} of cases){
   await pass(d,{AAAUSDT:side*.14,BBBUSDT:0},partial?{noQuote:'BBBUSDT'}:{});
   await pass(d+first,{AAAUSDT:0},{closes:{[d+2]:entry}});
   const closes={[d+2]:review,[d+5]:exit};
   await pass(d+5+Math.floor((delay-2600)/M),{AAAUSDT:0},{closes,late:(delay-2600)%M});
   d+=6+Math.floor((delay-2600)/M);
 }
 if(pending)await pass(d,{AAAUSDT:.14});
 const p=page(raw,T+d*M);
 assert.equal(p.els.paperFile.disabled,false);
 return {db:JSON.parse(raw),p};
}
const example=(a,b)=>[{exit:a},{exit:b,partial:true,delay:M+2600}];
// Prices from the synthetic example in #90. Reconstruct with one missing
// quote for partial scans and simulate two pre-coverage records at reload.
const matrix=[
 {exit:101.5},{exit:102.4},{exit:98.6,side:-1,entry:98},
 {exit:103,delay:35*M+2600},{exit:97.4,entry:98,side:-1,delay:M+2600},
 {exit:103.2,partial:true},{exit:101.8,partial:true},{exit:97,side:-1,entry:98,partial:true},
 {exit:103.1,partial:true,delay:35*M+2600},{exit:102,partial:true,delay:35*M+2600},
 {exit:102.6},{exit:101.7,delay:35*M+2600}
];
async function restored(){
 const {db}=await scenario(matrix);
 const closed=db.log.filter(x=>x.status==='closed');
 assert.equal(closed.length,12);
 for(const x of closed.slice(-2))delete x.coverage;
 const p=page(JSON.stringify(db),db.last);
 assert.equal(p.els.paperFile.disabled,false);
 return {p,db};
}
const calc=({exit,entry=102,side=1})=>100*(exit-entry)*side/entry-.07*(1+exit/entry);
const mean=cases=>cases.reduce((sum,c)=>sum+calc(c),0)/cases.length;
function groups({db,p}){
 const pairs=vm.runInContext('paperCohorts',p.ctx)(db.log);
 return Object.fromEntries(pairs);
}
test('paper totals can match while the timely full-coverage result changes sign',async()=>{
 const a=await scenario(example(101.5,103)),b=await scenario(example(103,101.5));
 assert.equal(a.p.els.paperTotals.textContent,b.p.els.paperTotals.textContent);
 assert.match(a.p.els.paperTotals.textContent,/Закрыто 2 · пропусков 2 .*\+0,105%/);
 assert.match(a.p.els.cohortTables.innerHTML,/Полный<\/th><td>-0,630%.*<td>—<\/td>/);
 assert.match(b.p.els.cohortTables.innerHTML,/Полный<\/th><td>\+0,840%/);
 assert.equal(a.db.log.at(-1).status,'planned');
 assert.equal(groups(a).matched.count,2);
});
test('six cells reconcile with 12 closed attempts and unrounded costs after reload',async()=>{
 const x=await restored(),g=groups(x).matched;
 assert.equal(g.count,12);
 assert.ok(Math.abs(g.sum/g.count-mean(matrix))<1e-11);
 const html=x.p.els.cohortTables.innerHTML;
 assert.equal(x.p.els.paperCohorts.hidden,false);
 assert.match(x.p.els.paperTotals.textContent,/\+0,215%/);
 const cells=[g.cells.full,g.cells.partial,g.cells.unknown].flatMap(row=>[row.timely,row.late]);
 const bounds=[0,3,5,8,10,11,12];
 for(const [i,cell] of cells.entries()){
   const cases=matrix.slice(bounds[i],bounds[i+1]);
   assert.equal(cell.count,cases.length);
   assert.ok(Math.abs(cell.sum/cell.count-mean(cases))<1e-11);
 }
 assert.deepEqual(Array.from(html.matchAll(/<td>(.*?) <small>n = (\d+)/g),m=>m[1]+'/'+m[2]),
   ['-0,377%/3','+0,656%/2','+0,527%/3','+0,399%/2','+0,448%/1','-0,434%/1']);
 assert.match(html,/Неизвестен/);
});
test('boundary uses settlement scan end including a stale decision, never next coverage',async()=>{
 const x=await scenario([{exit:101,delay:59999,partial:true},{exit:103,delay:60000}],false);
 const [one,two,three,four]=x.db.log;
 assert.equal(two.now-one.exitAt,59999);
 assert.equal(four.now-three.exitAt,60000);
 assert.equal(four.status,'stale');
 assert.equal(two.coverage.quoted,two.coverage.total);
 const {cells}=groups(x).matched;
 assert.equal(cells.partial.timely.count,1);
 assert.equal(cells.full.late.count,1);
 assert.equal(cells.full.timely,undefined);
 assert.match(x.p.els.paperTotals.textContent,/пропусков 2/);
});
test('keep distinct entry evidence and exclude gaps, plans and damaged journals',async()=>{
 const x=await scenario([{exit:101,review:103},{exit:103,first:3},{exit:101},{exit:102}]);
 delete x.db.log[4].entryAudit;
 delete x.db.log[6].entryAudit.review;
 x.p=page(JSON.stringify(x.db),x.db.last);
 const result=groups(x);
 assert.equal(x.p.els.paperFile.disabled,false);
 assert.deepEqual(Object.keys(result),['changed','late','unchecked','legacy']);
 for(const g of Object.values(result))assert.equal(g.cells.full.timely.count,1);
 assert.equal(x.p.els.cohortTables.innerHTML.match(/<caption>/g).length,4);
 x.db.log[0].net=1000;
 const bad=page(JSON.stringify(x.db),x.db.last);
 assert.equal(bad.els.paperCohorts.hidden,true);
 assert.equal(bad.els.cohortTables.innerHTML,'');
 const p=page();
 await p.scan({AAAUSDT:.14});
 assert.equal(p.els.paperCohorts.hidden,true);
 await p.scan({AAAUSDT:0},{},T+100*M);
 assert.match(p.els.paperTotals.textContent,/пробелов 1/);
 assert.equal(p.els.paperCohorts.hidden,true);
});

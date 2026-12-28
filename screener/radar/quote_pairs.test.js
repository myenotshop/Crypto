'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const {page,T,M,key}=require('./scan_fixture.js');
const quoteKey='enot-paper-quotes-v1';
// Fixed integer cents, independent of the production return calculation.
const cases=[
 [1,10400,10480,10402,10470], [1,10400,10340,10402,10330,'missingIn'],
 [-1,9600,9520,9596,9528], [-1,9600,9660,9596,9668,'missingOut'],
 [1,10400,10470,10403,10461], [1,10400,10330,10403,10321,'stale'],
 [-1,9600,9530,9595,9537], [-1,9600,9670,9595,9677,'conflict']
];
async function series(mode='partial',rows=cases){
 const p=page(null,T,new Map(),{bundle:true}),base=p.ctx.fetch;
 let books;
 p.ctx.fetch=async url=>url.endsWith('bookTicker')?{ok:true,status:200,json:async()=>books}:base(url);
 for(const [i,[direction,a,b,x,y,loss]] of rows.entries()){
   const side=mode==='mirror'?-direction:direction,start=i*6;
   for(const d of [0,2,5]){
     const at=T+(start+d)*M,time=at+2600,bid=d===5?y:x;
     const q={symbol:'AUSDT',time,bidPrice:String(bid/100),askPrice:String((bid+2)/100)};
     books=[q];
     if(d&&mode!=='full'){
       if(mode==='none'||d===2&&loss==='missingIn'||d===5&&loss==='missingOut')books=[];
       if(d===5&&loss==='stale')q.time-=5500;
       if(d===2&&loss==='conflict')books.push({...q,time:time-1});
     }
     const closes={[start+2]:a/100,[start+5]:b/100};
     const last=await p.scan({AUSDT:d?0:side*.55},{closes},at);
     if(!d)assert.equal(last.side,side);
   }
 }
 return page(null,T+rows.length*6*M,new Map(p.data),{bundle:true});
}
function check(p){
 const ledger=JSON.parse(p.data.get(key)).log.filter(r=>r.status==='closed');
 const observations=JSON.parse(p.data.get(quoteKey)).records;
 const pairs=[],rest=[],quotes=[],diff=[],all=[];
 const mean=a=>a.length?a.reduce((s,x)=>s+x,0)/a.length:null;
 const net=(side,a,b,charge)=>(side*10000*(b-a)-charge*(a+b))/(100*a);
 for(const row of ledger){
   const {side}=row,raw=net(side,Math.round(row.entry*100),Math.round(row.exit*100),7);
   assert.ok(Math.abs(raw-row.net)<1e-10);
   all.push(raw);
   const o=observations.find(x=>x.T===row.T);
   if(o?.entry?.state!=='observed'||o.exit?.state!=='observed'){rest.push(raw);continue}
   const a=Math.round(o.entry.book[side===1?'ask':'bid']*100);
   const b=Math.round(o.exit.book[side===1?'bid':'ask']*100);
   const q=net(side,a,b,5);
   pairs.push(raw);quotes.push(q);diff.push(q-raw);
 }
 return [ledger.length,pairs.length,mean(all),mean(pairs),mean(rest),mean(quotes),mean(diff)];
}

const means=p=>p.els.quoteMeans.textContent;
const round=x=>x===null?null:Number(x.toFixed(6));
for(const [mode,expected,shown] of [
 ['partial',[8,4,-.089918,.611223,-.791060,.511012,-.100211],['+0,611','+0,511','-0,100','-0,791','-0,090']],
 ['mirror',[8,4,-.190079,-.891181,.511023,-.751041,.140139],['-0,891','-0,751','+0,140','+0,511','-0,190']]
])test('opposite sign from mixing samples, '+mode,async()=>{
 const p=await series(mode),values=check(p);
 assert.deepEqual(values.map(round),expected);
 const [n,k,all,paired,other,q,diff]=values;
 assert.ok((q-all)*diff<0);
 assert.ok(Math.abs(q-all-diff-(n-k)/n*(paired-other))<1e-12);
 const [a,b,c]=shown;
 assert.deepEqual(means(p).split('\n'),[
   'Сопоставимые (n = 4) · M1 '+a+'% · bid/ask '+b+'% · средняя разность (bid/ask − M1) '+c+' п.п.',
   'Остальные закрытые (n = 4) · M1 '+shown[3]+'%',
   'Все закрытые (n = 8) · M1 '+shown[4]+'%'
 ]);
 assert.match(p.els.quoteSummary.textContent,/нет котировки 2 · старше 5 с 1 · конфликт котировок 1/);
 assert.equal(p.els.quoteRecent.textContent.split('\n\n').length,5);
 assert.equal(JSON.parse(p.data.get(quoteKey)).training_eligible,false);
});
test('same closed rows with full and zero coverage, no implicit zero observations',async()=>{
 const full=await series('full'),none=await series('none'),partial=await series();
 // A skip on the settlement scan also records changed quote availability.
 const closed=p=>JSON.parse(p.data.get(key)).log.filter(x=>x.status==='closed');
 assert.deepEqual(closed(full),closed(none));
 assert.deepEqual(closed(full),closed(partial));
 assert.deepEqual(check(full).map(round),[8,8,-.089918,-.089918,null,-.190150,-.100231]);
 assert.match(means(full),/Остальные закрытые \(n = 0\) · M1 нет расчёта/);
 assert.deepEqual(check(none).map(round),[8,0,-.089918,null,-.089918,null,null]);
 assert.match(means(none),/Сопоставимые \(n = 0\) · нет расчёта/);
 assert.doesNotMatch(means(none),/п\.п\.|0,000%/);
});
test('unavailable or broken quote storage leaves all closed rows in the unpaired group',async()=>{
 const p=await series();
 for(const v of [null,'broken']){
   const storage=new Map(p.data);
   if(v===null)storage.delete(quoteKey);else storage.set(quoteKey,v);
   const q=page(null,T+50*M,storage);
   assert.match(means(q),/Остальные закрытые \(n = 8\) · M1 -0,090%/);
   assert.match(q.els.quoteSummary.textContent,/без записи 8/);
   assert.equal(q.data.get(key),p.data.get(key));
   if(v!==null)assert.equal(q.data.get(quoteKey),v);
 }
});
test('do not include an open, skipped or gap attempt even with both observed quotes',async()=>{
 const p=page(null,T,new Map());
 const advance=(n,s)=>p.scan({AUSDT:s},{},T+n*M);
 for(const [n,s] of [[0,.6],[2,'short'],[5,'short'],[100,0],[101,.4]]){
   await advance(n,s);
   assert.match(means(p),/Все закрытые \(n = 0\) · M1 нет расчёта/);
   assert.doesNotMatch(means(p),/п\.п\./);
 }
 assert.deepEqual(JSON.parse(p.data.get(key)).log.map(r=>r.status),['gap','skip','planned']);
 assert.match(p.els.quoteRecent.textContent,/пробел M1.*по bid\/ask/);
});
test('quote retention drops only the oldest pair, not its M1 outcome',async()=>{
 const p=page(null,T,new Map());
 const advance=(n,slope)=>p.scan({AUSDT:slope},{},T+n*M);
 await advance(0,.5);
 for(let i=0;i<257;i++){
   await advance(5*i+2,0);
   await advance(5*i+5,i===256?0:.5);
 }
 const q=page(null,T+1285*M,new Map(p.data));
 assert.equal(JSON.parse(q.data.get(quoteKey)).records.length,256);
 assert.equal(JSON.parse(q.data.get(key)).log.filter(x=>x.status==='closed').length,257);
 assert.match(q.els.quoteSummary.textContent,/Сравнимы 256 из 257 закрытых · без сравнения 1 · без записи 1/);
 assert.match(means(q),/Остальные закрытые \(n = 1\) · M1 \+/);
 assert.equal(means(p),means(q));
});

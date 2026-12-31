// node mutants.cjs ПАПКА_ЕНОТА — нарочные поломки memory.js. Сначала проверяет целый код.
const fs=require('fs'),path=require('path'),os=require('os'),{spawn}=require('child_process');
const C=process.argv[2],src=fs.readFileSync(C+'/memory.js','utf8');
const M=[['NEAR=7*DAY','NEAR=0'],['OLD=365*DAY','OLD=3650*DAY'],['LIMIT=1','LIMIT=3'],['LEAST=30','LEAST=2'],['WEEKS=10','WEEKS=9'],['WEEKS=10','WEEKS=11'],['SPEAK=20','SPEAK=5'],['STOP=5','STOP=500'],['HISTORY=168','HISTORY=160'],
['if(i<HISTORY)return null;',''],['i<HISTORY','i<=HISTORY'],['T.atr(rows,i,14)','T.atr(rows,i,15)'],['c-stop','c+stop'],['k=i-HISTORY+1','k=i-HISTORY'],['k>i-24','k>=i-24'],['day+=rows[k][5]','day+=rows[k][4]'],['gap>0&&',''],['day>0&&past>0','true'],
['Math.log(gap/a)','gap/a'],['d*(c-rows[i-24][4])','(c-rows[i-24][4])'],['d*(c-rows[i-HISTORY][4])','(c-rows[i-HISTORY][4])'],['rows[i-24][4]','rows[i-23][4]'],['Math.sqrt(24)','24'],['Math.sqrt(HISTORY)','HISTORY'],['day*6/past','day/past'],
['t-4*DAY','t'],['toFixed(9)','toFixed(0)'],['a.opened-b.opened||',''],["typeof c.id!=='string'||",''],['||ids.has(c.id)',''],['!Number.isSafeInteger(c.opened)||',''],['Number.isFinite(c.r)&&',''],['&&c.closed>c.opened',''],['c.closed>c.opened','c.closed>=c.opened'],['c.x.length===4&&',''],['&&c.x.every(Number.isFinite)',''],['.sort(order)',''],
["if(!q.x)return {...out,why:'blank'};",'if(!q.x)q={...q,x:[0,0,0,0]};'],['new Set([mine])','new Set()'],["if(c.id===q.id)drop(c,'self');\n  else ",''],['c.r===null||',''],['c.closed>=now','c.closed>now'],['c.closed>=now','false'],['c.opened<now-OLD','c.opened<=now-OLD'],['c.closed>now-NEAR','c.closed>=now-NEAR'],['c.closed>now-NEAR','c.opened>now-NEAR'],["else if(!c.x)drop(c,'blank');",'else if(!c.x){}'],["else if(seen.has(c.key))drop(c,'copy');",''],['seen.add(c.key);',''],
['fit.length<LEAST','fit.length<=LEAST'],['fit.length<LEAST','false'],["for(const c of fit)drop(c,'far');return",'return'],['s/=n;','s=0;'],['Math.sqrt(q2/n)','q2/n'],['e/sd[k]','e'],['sd[k]>0?','true?'],['e?Infinity:0','0'],['!(far<=LIMIT*LIMIT)','far>=LIMIT*LIMIT*4'],['voices.get(w)||',''],['v[1]++','v[1]=1'],
['far:Math.sqrt(far)','far'],['a.far-b.far||','b.far-a.far||'],['voices.size<WEEKS','false'],['s+=sum/m','s+=sum'],['s/voices.size','s'],['out.value>0','out.value>=0'],["if(log)out.fate[c.id]='chosen';",''],
['x.opened>=from&&',''],['&&x.opened<=now',''],["x.answer==='yes'&&x.r!==null",'x.r!==null'],['&&x.closed<=now',''],['x.closed<=now','x.closed<now'],['SPEAK*++tries*(tries+1)','(++tries,SPEAK)'],['proof=[...proof.slice(-1),','proof=[...proof,'],['proof=[...proof.slice(-1),','proof=['],['D.bettor(-1,0)','D.bettor(-1,-.5)'],['D.bettor(-1,0)','D.bettor(1,0)'],['D.bettor(1,claim)','D.bettor(1,-1)'],['D.bettor(1,claim)','D.bettor(1,claim*2)'],
['begin(proof.at(-1).at+OLD)','begin(t)'],['while(t>=doubt.at(-1).at+OLD)guard(doubt.at(-1).at+OLD)','{}'],['age(t);\n',';\n'],['if(doubt&&!broken)for','if(doubt)for'],["if(x.answer!=='unknown')spoken",'spoken'],["filter(x=>x.answer==='yes')",'filter(x=>true)'],['if(x.r<D.FLOOR)broken=true;',''],['Math.min(D.TOP,x.r)','x.r'],['p.mine?.has(x.id)','p.mine'],
['p.b.worth()>=STOP','p.b.worth()>=STOP*50'],["turns.push({t,state:'stopped'});doubt=null;","turns.push({t,state:'stopped'});"],['proof=[];begin(t)','begin(t)'],['p.b.worth()>=p.need','p.b.worth()>=SPEAK'],['if(p&&!broken)','if(p)'],['p.sum/p.n/2','p.sum/p.n'],['p.sum/p.n/2','0'],['if(now<Infinity)age(now);',''],["broken?'broken':",''],["turns.length?'stopped':",'']];
if(process.argv[3])M.splice(0,M.length,...M.filter(([a])=>process.argv.slice(3).some(x=>a.includes(x))));
const run=(text,name)=>new Promise(ok=>{
 const d=fs.mkdtempSync(os.tmpdir()+'/m-');for(const f of ['memory.test.js','memory.cjs','memory.json','drift.cjs','drift.js','backtest.js','market.js','trade.js'])fs.copyFileSync(C+'/'+f,d+'/'+f);fs.writeFileSync(d+'/memory.js',text);
 spawn('node',['--test','memory.test.js'],{cwd:d,timeout:60000,stdio:'ignore'}).on('close',code=>{fs.rmSync(d,{recursive:true});ok(code!==0)});
});
(async()=>{
 if(await run(src)){console.log('ТЕСТЫ НЕ ПРОХОДЯТ БЕЗ ПОРЧИ');process.exit(1)}
 let n=0,i=0;const work=async()=>{while(i<M.length){const [a,b]=M[i++];if(!src.includes(a)){console.log('НЕТ МЕСТА',a);continue}if(await run(src.replace(a,()=>b)))n++;else console.log('ПРОПУЩЕНА',a,'=>',b)}};
 await Promise.all([1,2,3,4].map(work));console.log(n,'из',M.length);
})();

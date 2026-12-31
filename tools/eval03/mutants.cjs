'use strict';
// node mutants.cjs ПАПКА_ЕНОТА [номер] — портит exam.js, exam.cjs, world.js, exam_recount.py по одной правке, тесты обязаны упасть. Около трёх минут.
const fs=require('node:fs'),os=require('node:os'),path=require('node:path'),{spawn}=require('node:child_process');
const src=path.resolve(process.argv[2],'screener/core'),only=process.argv[3];
const J='exam.js',C='exam.cjs',W='world.js',P='exam_recount.py';
const M=[
[J,"PAY=8*36e5,FIRST","PAY=16*36e5,FIRST"],[J,"FIRST=Date.UTC(2027,0,1)","FIRST=Date.UTC(2026,6,1)"],[J,"AGAINST=20","AGAINST=10"],[J,"i=>20*i*(i+1)","i=>40"],[J,"i=>20*i*(i+1)","i=>20*(i+1)"],
[J,"v.interval[0]>0&&","v.interval[0]>=0&&"],[J,"v.interval[0]>0&&","v.netR>0&&"],[J,"v.coin.beaten>=.95","v.coin.beaten>.95"],[J,"v.coin.beaten>=.95","true"],[J,"m<=v.interval[0]","m<=v.netR"],[J,"m<=v.interval[0]","m<v.interval[0]"],
[J,"e.n!==n||",""],[J,"e.prev!==prev||",""],[J,"id!==sha(rest)||",""],[J,"||e.t<t)throw Error('Журнал",")throw Error('Журнал"],[J," check(log);\n if(!Number.isSafeInteger(t)"," if(!Number.isSafeInteger(t)"],[J,"log.length&&t<log.at(-1).t","false"],[J,"if(!Number.isSafeInteger(t)||log.length","if(log.length"],
[J,"if(kind!=='real'&&kind!=='rehearsal')throw","if(false)throw"],[J,"if(!good.length)throw","if(false)throw"],[J,"if(!v)throw","if(false)throw"],[J,"const v=good.find","const v=versions.find"],[J,"x.tf===pick.tf&&x.width","x.width"],
[J,"if(mu===null)throw","if(false)throw"],[J,"years>0&&",""],[J,"years<=10","years<=20"],[J,"start%DAY||",""],[J,"!(start>now)||",""],[J,"start>now","start>=now"],[J,"!(start>=seenTo)||",""],[J,"start>=seenTo","start>seenTo"],[J,"||kind==='real'&&start<FIRST",""],
[J,"if(!symbols.length||","if("],[J,"new Set(symbols).size!==symbols.length","false"],[J,"||kind==='real'&&coins!==COINS",""],[J,"!(Number.isSafeInteger(coins)&&coins>0)||",""],[J,"protocols(log).length+1","1"],[J,"need:need(attempt)","need:40"],[J,"cfg:{...Trade.base,width:v.width}","cfg:{...Trade.base,width:v.width,fee:0}"],
[J,"symbols:[...symbols].sort()","symbols:[...symbols]"],[J,"Math.round(years*365)*DAY","Math.round(years*360)*DAY"],[J,"tried:versions.length","tried:good.length"],
[J,"if(canon(sets.map(s=>s.symbol).sort())!==canon(p.symbols))throw","if(false)throw"],[J,"  Market.validate(s.rows,'15m');\n",""],[J,"s.rows[0]?.[0]!==p.start||",""],[J,"last===p.end:","last<=p.end:"],[J,"last===p.end:","last>=p.end:"],[J,"&&ended>last-M15",""],[J,"&&ended<=last)",")"],[J,"if(!Array.isArray(s.funding))throw","if(false)throw"],
[J,"!Number.isFinite(rate)||",""],[J,"at>=p.start&&",""],[J,"at<last&&",""],[J,"&&at>t)",")"],[J,"||at-t>PAY+60000)throw",")throw"],[J,"if(t<p.start||last-t","if(last-t"],[J,"if(t<p.start||last-t>PAY+60000)","if(t<p.start)"],[J,".sort((a,b)=>a.symbol<b.symbol?-1:1);\n}","; }"],
[J,"if(x.r!==null)slot","if(true)slot"],[J,"[...at].sort((a,b)=>a[0]-b[0])","[...at]"],
[J,"x<Drift.FLOOR","x<=Drift.FLOOR"],[J,"x<Drift.FLOOR","x<Drift.FLOOR-1"],[J,"x>Drift.TOP","x>=Drift.TOP"],[J,"x>Drift.TOP","x>Drift.TOP+1"],[J,"yes=!low&&","yes="],[J,"no=!high&&","no="],[J,"bad=!high&&","bad="],[J,"up>=bar","up>bar"],[J,"up>=bar","up>=40"],[J,"worth(trades,-1,0)","worth(trades,-1,-.05)"],[J,"worth(trades,1,mu)","worth(trades,1,0)"],[J,"loss=worth(trades,1,0)","loss=worth(trades,1,mu)"],[J,"below>=AGAINST","below>=2"],[J,"loss>=AGAINST","loss>=2"],[J,"no?'less':'yes'","'yes'"],
[J,"events.push(...Trade.finish(state,rows,p.tf,p.cfg,opt,'delisted',true))","events.push(...Trade.finish(state,rows,p.tf,p.cfg,opt,'delisted',false))"],[J,"if(s.ended!==null)events","if(false)events"],[J,"funding:s.funding,flip}","funding:null,flip}"],[J,"Trade.advance(state,rows,p.tf,p.cfg,opt)","Trade.advance(state,rows,p.tf,Trade.base,opt)"],
[J,"refused[e.why]=(refused[e.why]||0)+1","refused[e.why]=0"],[J,"r:e.netR,gross","r:e.r,gross"],[J,"costs:e.costs/money","costs:e.costs"],[J,"funding:e.funding/money","funding:0"],[J,"  if(state.pos)trades.push","  if(false)trades.push"],[J,"2*p.cfg.slip)/","p.cfg.slip)/"],[J,"x.r-x.costs*more","x.r"],[J,"rnd()<.5","false"],[J,"x!==null&&x<net","x!==null&&x>net"],[J,"net=mean(done.map(x=>x.r))","net=mean(done.map(x=>x.gross))"],[J,"left:sum(got.map(x=>x.state.equity))","left:0"],
[J,"if(!p)throw","if(false)throw"],[J,"&&x.type==='protocol'),p",") ,p"],[J,"if(p.kind==='real')throw","if(false)throw"],[J,"now<p.end","now<p.end-1"],[J,"if(!Number.isSafeInteger(now)||now","if(now"],[J,"if(canon(p.code)!==canon(code()))throw","if(false)throw"],[J,"if(was&&was.body.data!==data)throw","if(false)throw"],[J,"if(!was){","if(true){"],[J,"log=add(log,'open',now,{protocol:id,data});save(log)","log=add(log,'open',now,{protocol:id,data})"],[J,"if(old&&old.body.report!==mark)throw","if(false)throw"],[J,"if(!old){","if(true){"],[J,"answer:answer.answer})","answer:'yes'})"],
[C,"k<=0)return 1","k<=0)return 0"],[C,"if(i>=k)q+=","if(i>k)q+="],[C,"1-tail(k+1,n,p)","1-tail(k,n,p)"],[C,"tail(k,n,p)<a)","tail(k,n,p)<2*a)"],[C,"/3/(r.filter","/2/(r.filter"],[C,"d<0?-3:3","3"],[C,"if(!(p<=1))throw","if(false)throw"],[C,"+held[i]),top","),top"],[C,"b.forEach(x=>x.open(open));const",";const"],[C,"while(k<ends.length&&t>ends[k])","while(k<ends.length&&t>=ends[k])"],[C,">=.8)return",">=.86)return"],[C,"atLeast(got.filter(x=>x.got[k].end[0]>=bar).length,got.length,a)","got.filter(x=>x.got[k].end[0]>=bar).length/got.length"],
[W,"t%PAY===0","t%(2*PAY)===0"],[W,"norm()),top","norm()+.02),top"],[W,"vol*(pull*way+norm())","vol*(.05*way+norm())"],[W,"Math.sqrt(x*x-2*vol*vol*Math.log(1-u())))/2,low","Math.sqrt(x*x-9*vol*vol*Math.log(1-u())))/2,low"],[W,"seed*100+i","seed*100"],
[P,"if not p['start'] <= x['opened']","if not 0 <= x['opened']"],[P,"p['need'] != 20","p['need'] < 0 * 20"],[P,"word != rep['answer'] or not","not"],[P,"or x['costs'] <= 0",""],[P,"if done and not near(sum","if False and not near(sum"]
];
const name=m=>m[0]+' · '+m[1].slice(0,60).replace(/\n/g,'⏎')+' → '+m[2].slice(0,40);
function test(dir){return new Promise(ok=>{const p=spawn(process.execPath,['--test','--test-concurrency=1','exam.test.js'],{cwd:dir,stdio:'ignore'});const t=setTimeout(()=>p.kill(),9e4);p.on('close',c=>{clearTimeout(t);ok(c===0)})})}
(async()=>{
 const root=fs.mkdtempSync(path.join(os.tmpdir(),'mut-')),miss=[];let bad=0,at=0;
 const make=k=>{const d=path.join(root,'w'+k);fs.mkdirSync(d);for(const f of ['market.js','trade.js','drift.js','drift.cjs','backtest.js','exam.js','exam.cjs','exam.test.js','world.js','exam_recount.py','progress.json'])fs.copyFileSync(path.join(src,f),path.join(d,f));return d};
 const dirs=[0,1,2,3].map(make);
 if(!await test(dirs[0])){console.log('Целый код не проходит тесты.');process.exit(1)}
 const list=only?[M[+only]]:M;
 for(const m of list){const s=fs.readFileSync(path.join(src,m[0]),'utf8');if(s.split(m[1]).length<2){console.log('НЕТ МЕСТА: '+name(m));bad++}}
 await Promise.all(dirs.map(async d=>{while(at<list.length){const m=list[at++],f=path.join(d,m[0]),s=fs.readFileSync(f,'utf8');if(!s.includes(m[1]))continue;fs.writeFileSync(f,s.replace(m[1],()=>m[2]));if(await test(d))miss.push(M.indexOf(m)+' '+name(m));fs.writeFileSync(f,s)}}));
 fs.rmSync(root,{recursive:true,force:true});
 console.log(`поймано ${list.length-bad-miss.length} из ${list.length}`);miss.forEach(x=>console.log('ПРОПУЩЕНО '+x));process.exitCode=miss.length||bad?1:0;
})();

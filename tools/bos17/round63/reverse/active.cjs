'use strict';
// No orders, no modifications to the chart. Freeze each comparison at the BOS close.
const fs=require('node:fs'),path=require('node:path'),A=require('node:assert/strict');
const hash=b=>require('node:crypto').createHash('sha256').update(b).digest('hex');
const [data,moduleFile,target]=process.argv.slice(2);
A.ok(data&&moduleFile&&target,'usage: node active.cjs DATA CORE/structure.js NEW_OUTPUT_DIRECTORY');
const root=path.resolve(__dirname,'../..');
const engine=path.resolve(moduleFile);
A.equal(hash(fs.readFileSync(engine)),fs.readFileSync(path.join(root,'structure/structure.sha256'),'utf8').trim());
const {scan}=require(engine),{three,validate}=require(path.join(root,'round2/sim.cjs'));
const table=f=>fs.readFileSync(path.join(root,f),'utf8').trim().split(/\r?\n/).slice(1).map(line=>line.split(','));
const manifests=table('binance/manifest.csv'),coverage=table('structure/selection.csv');
A.equal(manifests.length,30);
A.equal(new Set(manifests.map(m=>m[0])).size,30);
const cases=[],counts=[];
function through(rows,at,end,level,sign,allowReturn){
 let hits=[];
 for(let i=at+1;i<=end;i++){
   const [,o,,,c]=rows[i];
   if(o===c||!(sign>0?Math.max(o,c)>level:Math.min(o,c)<level))continue;
   hits.push(i);
   if(hits.length>=3&&(allowReturn||sign*(c-level)>0))return {at:i,hits};
 }
 return {at:null,hits};
}
// Controls: wick only, doji, an exact touch and a pause cannot count.
// A third returning body is only accepted in the return variant.
const bar=(o,c)=>[0,o,130,60,c];
const test=[bar(94,91),bar(91,94),bar(100,100),bar(99,101),bar(101,101),bar(96,99),
            bar(99,100),bar(101,102),bar(102,99),bar(99,101)];
for(const sign of [1,-1]){
 const rows=sign>0?test:test.map(([t,o,h,l,c])=>[t,200-o,200-l,200-h,200-c]);
 A.deepEqual(through(rows,0,8,100,sign,false),{at:null,hits:[3,7,8]});
 A.deepEqual(through(rows,0,9,100,sign,true),{at:8,hits:[3,7,8]});
 A.deepEqual(through(rows,0,9,100,sign,false),{at:9,hits:[3,7,8,9]});
 A.equal(through(rows,0,9,100+2*sign,sign,true).hits.length,0);
}
function analyse(input,asset,tf,period,allowReturn){
 validate(input,tf);
 const {t,o,h,l,c}=input,rows=t.map((s,i)=>[s*1000,o[i],h[i],l[i],c[i]]);
 const step=t[1]-t[0],known=i=>i==null?'':t[i]+step;
 const variant=allowReturn?'thirdReturn':'held',options={allowReturn};
 const all=scan(rows,options);
 A.equal(all.ambiguous.length,0);
 const n=cases.length;
 for(const [k,bos] of all.events.entries()){
   if(bos.type!=='BOS')continue;
   const sign=-bos.d,tag=sign===1?'HH':'LL',i=bos.at;
   const before=scan(rows.slice(0,i),options),now=scan(rows.slice(0,i+1),options);
   A.equal(before.events.length,k);A.equal(before.guard,bos.level);
   A.equal(now.events.length,k+1);A.deepEqual(now.events.at(-1),bos);
   A.equal(now.against,0);
   // Strict edge. A historical mark remains visible after its CONF, but level is reset.
   const last=before.events.at(-1);
   A.equal(last.d,sign);
   const shown=before.marks.filter(x=>x.confirm>last.at&&x.tag===tag);
   A.ok(shown.length<=1);
   const m=shown[0];
   A.equal(m?.p,before.level);
   const kind=!m?'no_edge':m.i>last.at?'after_event':'formed_earlier';
   if(m){
     A.ok(m.i>bos.from&&m.i<m.confirm&&m.confirm<i);
     A.equal(m.p,(sign>0?h:l)[m.i]);
     if(last.type==='CONF')A.notEqual(m.i,last.extreme);
     const atKnown=scan(rows.slice(0,m.confirm+1),options);
     A.equal(atKnown.level,m.p);
     A.equal(atKnown.events.length,k);
   }
   const actual=now.guard;
   // The scan uses (broken support index, BOS candle] and folds an empty interval to the BOS bar.
   const tail=rows.slice(Math.min(bos.from+1,i),i+1);
   A.equal(actual,sign>0?Math.max(...tail.map(x=>x[2])):Math.min(...tail.map(x=>x[3])));
   const wickIndex=(sign>0?h:l)[i]===actual?i:(sign>0?h:l).indexOf(actual,bos.from+1);
   A.ok(wickIndex>bos.from&&wickIndex<=i);
   const delta=m?sign*(actual-m.p):undefined;
   const rel=!m?'absent':delta===0?'equal':delta>0?'edge_nearer':'edge_further';
   const crossed=m&&delta>0?(tail.some(x=>Math.max(sign*(x[1]-m.p),sign*(x[4]-m.p))>0&&x[1]!==x[4])?'body':'no_body'):'';
   // This following event only caps evaluation. It cannot affect either frozen level.
   const next=all.events[k+1],end=next?.at??rows.length-1;
   A.ok(!next||['BOS','CONF'].includes(next.type));
   const base=through(rows,i,end,actual,sign,allowReturn),alt=m?through(rows,i,end,m.p,sign,allowReturn):null;
   if(next)A.equal(next.type==='BOS'?next.from:next.previousIndex,wickIndex);
   A.equal(base.at,next?.type==='BOS'?end:null);
   if(base.at!==null)A.deepEqual(base.hits,next.bodies);
   if(rel==='equal')A.deepEqual(alt,base);
   const result=!m?'no_tag':alt.at===base.at?(base.at===null?'neither':'same_bar'):
       alt.at===null?'wick_only':base.at!==null?'earlier':
       !next?'named_only_censored':alt.at===end?'tie_CONF':'before_CONF';
   if(m&&alt.at!==null&&alt.at<end)A.equal(scan(rows.slice(0,alt.at+1),options).events.length,k+1);
   cases.push({variant,asset,tf,period,bos_close_s:known(i),bos_direction:bos.d,tag,kind,on_event:m?.i===last.at,relation:rel,last_type:last.type,last_known_s:known(last.at),
     named:m?.p??'',named_open_s:m?t[m.i]:'',named_known_s:known(m?.confirm),wick:actual,wick_open_s:t[wickIndex],broken_open_s:t[bos.from],crossed,
     next:next?.type??'end',end_close_s:known(end),named_reverse_s:known(alt?.at),result});
 }
 const expected=coverage.filter(r=>r[0]===variant&&r[1]===asset&&r[2]===tf&&r[3]===period);
 A.equal(expected.length,1);A.equal(cases.length-n,Number(expected[0][7]));
}
for(const [file,n,,,digest] of manifests){
 const raw=fs.readFileSync(path.join(data,file));
 A.equal(hash(raw),digest);const input=JSON.parse(raw);A.equal(input.t.length,Number(n));
 const [,old,symbol,tf]=file.match(/^(older)?([A-Z]+)(15m|1h|1m)\.json$/),period=old?'older':'recent';
 for(const allow of [false,true]){
  analyse(input,symbol,tf,period,allow);
  if(tf==='1m')analyse(three(input),symbol,'3m',period,allow);
 }
}
const key=x=>[x.asset,x.tf,x.period,x.bos_close_s,x.bos_direction].join('/');
const prior=fs.readFileSync(path.join(__dirname,'held.csv'),'utf8').trim().split(/\r?\n/);
const labels=prior.shift().split(',');
const old=new Map(prior.map(line=>{
 const values=line.split(','),row=Object.fromEntries(labels.map((k,i)=>[k,values[i]]));
 return [key(row),row];
}));
A.equal(old.size,573);
const changed=x=>['earlier','before_CONF','wick_only','tie_CONF'].includes(x);
const details=[];
for(const x of cases)if(x.variant==='held'){
 const orig=old.get(key(x));A.ok(orig);old.delete(key(x));
 A.equal(String(x.wick),orig.wick);
 if(x.kind!=='no_edge'){
   A.equal(String(x.named),orig.named);A.equal(String(x.named_open_s),orig.named_open_s);
   A.equal(String(x.named_known_s),orig.named_known_s);
   A.equal(x.result,orig.result);
 }
 if(changed(orig.result)||orig.result==='named_only_censored')details.push({
  asset:x.asset,tf:x.tf,period:x.period,bos_close_s:x.bos_close_s,
  tag:x.tag,prior_D60:orig.result,old_known_s:orig.named_known_s,
  last_type:x.last_type,last_known_s:x.last_known_s,kind:x.kind,
  active_open_s:x.named_open_s,edge:x.named,wick:x.wick,
  next:x.next,end_close_s:x.end_close_s,active_reverse_s:x.named_reverse_s,
  decision:x.kind==='after_event'?x.result:'exclude_strict'
 });
}
A.equal(old.size,0);
A.equal(details.filter(x=>changed(x.prior_D60)).length,15);
A.equal(details.length,16);
for(const variant of ['held','thirdReturn']){
 const all=cases.filter(x=>x.variant===variant);
 A.equal(all.length,variant==='held'?573:635);
 for(const kind of ['all','no_edge','formed_earlier','after_event','all_active']){
   const a=all.filter(x=>kind==='all'||kind===x.kind||kind==='all_active'&&x.kind!=='no_edge');
   const count=f=>a.filter(f).length;
   const row={variant,kind,total:a.length};
   for(const rel of ['absent','equal','edge_nearer','edge_further'])row[rel]=count(x=>x.relation===rel);
   for(const r of ['earlier','before_CONF','tie_CONF','wick_only','named_only_censored','same_bar','neither'])
     row[r]=count(x=>x.relation!=='equal'&&x.result===r);
   row.same_event_index=count(x=>x.on_event);
   row.no_edge_after_CONF=count(x=>x.kind==='no_edge'&&x.last_type==='CONF');
   row.no_body=count(x=>x.crossed==='no_body');
   row.both_silent_at_end=count(x=>x.relation!=='equal'&&x.result==='neither'&&x.next==='end');
   row.equal_other_bar=count(x=>x.relation==='equal'&&x.named_open_s!==x.wick_open_s);
   A.equal(row.total,row.absent+row.equal+row.edge_nearer+row.edge_further);
   A.equal(row.edge_nearer+row.edge_further,row.earlier+row.before_CONF+row.tie_CONF+
    row.wick_only+row.named_only_censored+row.same_bar+row.neither);
   counts.push(row);
 }
}
fs.mkdirSync(target,{recursive:true});
function write(name,rows){
 const data=[Object.keys(rows[0]),...rows.map(r=>Object.values(r))].map(r=>r.join(',')).join('\n')+'\n';
 fs.writeFileSync(path.join(target,name),data);
}
write('active.csv',counts);
write('active_delta.csv',details);
console.log('OK: compared all 573 baseline and 635 sensitivity breaks');

'use strict';
// Teacher-only, open reference data. No student runs or orders.
const fs=require('node:fs'),P=require('node:path'),A=require('node:assert/strict');
const hash=b=>require('node:crypto').createHash('sha256').update(b).digest('hex');
const [input,reference,prepared]=process.argv.slice(2).map(x=>P.resolve(x));
const read=(dir,n,expected)=>{
 const buf=fs.readFileSync(P.join(dir,n));
 A.equal(hash(buf),expected,n);
 return buf.toString();
};
const lines=(n,h)=>read(reference,n,h).trim().split(/\r?\n/).slice(1).map(x=>x.split(','));
const manifest=lines('manifest.csv','8ed35c610d4e8c661b2f32dfde0a9e464803818cf01259342f5a2e1537fb4ef2');
const prior=lines('held.csv','3753d8b4f2ae27876ca14897572a7fb94b108614af9a0b50d14cd5198ce21cb6');
read(reference,'structure.js','558f78eb286570403c1147364ec6288c14cd8e5931dc431b297797d997a4a6c4');
read(reference,'review.js','23bf2c0d9f4698c387f259f4dedfaf65e2af3267f4ad43833c8eedcc43801fdb');
read(prepared,'review.js','8d9ecb6946d9eb3e0f93ffcd9a46950d8ad2ca20a90df9a0eb2d6328a211a759');
const {scan,swings}=require(P.join(reference,'structure.js'));
const old=require(P.join(reference,'review.js')),fresh=require(P.join(prepared,'review.js'));
A.equal(manifest.length,30);A.equal(prior.length,573);
const key=r=>r.slice(1,6).join('/');
const known=new Map(prior.map(r=>[key(r),r]));A.equal(known.size,573);
const counts={same:0,different:0,unset:0},out=[],stats={};
const inc=k=>stats[k]=(stats[k]||0)+1;
function checkOne(rows,symbol,tf,block){
 const step=rows[1][0]-rows[0][0];
 const time=i=>new Date(rows[i][0]).toISOString().slice(0,16);
 const close=i=>new Date(rows[i][0]+step).toISOString().slice(0,16);
 const state=scan(rows),a=old(rows,state),b=fresh(rows,state);
 const strip=({equalBars,...note})=>note;
 A.deepEqual(b.notes.map(strip),a.notes);
 A.deepEqual([...b.byBar.keys()],[...a.byBar.keys()]);
 A.equal(state.ambiguous.length,0);
 const index=new Map(state.events.map((e,i)=>[e.at,i]));
 const swing=new Set(swings(rows).map(m=>[m.i,m.low].join('/')));
 for(const m of state.marks){
  if(!['HH','LL'].includes(m.tag))continue;
  inc('all_marks');
  // Independently use the last confirmed boundary. No use of the future outcome.
  const prev=state.events.findLast(v=>v.at<m.confirm);
  const column=m.low?3:2;
  let lo;
  if(prev.type==='CONF')lo=prev.point+1;
  else if(prev.type==='start')lo=prev.at-11;
  else {
   const at=scan(rows.slice(0,prev.at+1));
   const col=m.low?2:3;
   const wick=rows[prev.at][col]===at.guard?prev.at:
      rows.findIndex((r,i)=>i>prev.from&&i<prev.at&&r[col]===at.guard);
   A.ok(wick>prev.from);
   lo=Math.max(wick+1,prev.bodies[0]);
  }
  A.ok(lo<=m.i&&m.i<m.confirm);
  const eq=rows.slice(lo,m.confirm+1).flatMap((r,i)=>r[column]===m.p?[lo+i]:[]);
  A.deepEqual(b.equalAt.get(m),eq.length>1?eq:undefined);
  const strictHere=j=>j>0&&j+1<=m.confirm&&(m.low?
    rows[j][3]<rows[j-1][3]&&rows[j][3]<rows[j+1][3]:
    rows[j][2]>rows[j-1][2]&&rows[j][2]>rows[j+1][2]);
  for(const j of eq)A.equal(strictHere(j),j+1<=m.confirm&&swing.has([j,m.low].join('/')));
  if(!swing.has([m.i,m.low].join('/'))){
   inc('non_swing_mark');
   if(eq.length<2)inc('no_equal');
  }
  if(eq.length>1){
   inc('tied_marks');
   const at=scan(rows.slice(0,m.confirm+1)),before=scan(rows.slice(0,m.confirm));
   A.deepEqual(at.marks.at(-1),m);
   A.ok(!before.marks.some(v=>v.i===m.i&&v.tag===m.tag&&v.confirm===m.confirm));
   A.deepEqual(fresh(rows.slice(0,m.confirm+1),at).equalAt.get(at.marks.at(-1)),eq);
  }
 }
 for(const note of b.notes){
  const i=note.at,k=index.get(i),e=state.events[k],prev=state.events[k-1];
  const rowKey=[symbol,tf,block,(rows[i][0]+step)/1000,e.d].join('/');
  const ref=known.get(rowKey);A.ok(ref);known.delete(rowKey);
  const before=scan(rows.slice(0,i)),seen=rows.slice(0,i+1),now=scan(seen);
  const at=fresh(seen,now).active;
  A.equal(before.level,note.named);A.equal(now.guard,note.wick);
  A.equal(Number(ref[12]),note.wick);
  A.equal(at.at,i);A.equal(at.status,note.status);
  A.deepEqual(at.equalBars,note.equalBars);
  counts[note.status]++;
  if(note.named===undefined){A.equal(at.equalBars,undefined);continue}
  const m=before.marks.at(-1);
  A.equal(m.tag,note.tag);A.ok(m.confirm>prev.at&&m.confirm<i);
  A.equal(+ref[10]*1000,rows[m.i][0]);
  const col=m.low?3:2;
  const same=[],extreme=[];
  for(let j=e.from+1;j<=i;j++){
   if(rows[j][col]===note.named)same.push(j);
   if(rows[j][col]===note.wick)extreme.push(j);
  }
  const frozen=same.filter(j=>j<=m.confirm);
  const strict=frozen.filter(j=>j+1<=m.confirm&&swing.has([j,m.low].join('/')));
  A.deepEqual(note.equalBars,frozen.length>1?frozen:undefined);
  const chosen=extreme.includes(i)?i:extreme[0];
  A.equal(+ref[13]*1000,rows[chosen][0]);
  if(!swing.has([m.i,m.low].join('/')))inc('all_named_not_swing');
  if(same.length<2&&extreme.length<2)continue;
  inc('repeat_any');
  if(frozen.length<2)inc('retest_only');
  else {
   inc('repeat_'+note.status);
   inc('strict_'+strict.length);
   if(!strict.includes(m.i))inc('named_not_swing');
   if(note.status==='same'&&chosen!==m.i)inc('different_bar');
   const reflected=seen.map(([t,o,h,l,c])=>[t,-o,-l,-h,-c]);
   const mirror=scan(reflected),mirrorNote=fresh(reflected,mirror).active;
   A.equal(mirrorNote.tag,m.tag==='HH'?'LL':'HH');
   A.deepEqual(mirrorNote.equalBars,frozen);
   A.equal(mirrorNote.status,note.status);
   A.equal(mirrorNote.named,-note.named);
   A.equal(mirrorNote.wick,-note.wick);
  }
  const format=ids=>ids.map(time).join(',')||'-';
  out.push([symbol,tf,block,close(i),m.tag,note.named,time(m.i),close(m.confirm),
            format(frozen),format(strict),format(same.filter(j=>j>m.confirm)),
            note.wick,time(chosen),format(extreme),note.status,frozen.length>1?'review':'retest_only']);
 }
}
for(const [file,n,start,end,digest] of manifest){
 const [,oldBlock,symbol,tf]=file.match(/^(older)?([A-Z]+)(15m|1h|1m)\.json$/);
 const x=JSON.parse(read(input,file,digest));
 A.equal(x.t.length,Number(n));A.equal(x.t.length,8000);
 const step={'1m':60,'15m':900,'1h':3600}[tf];
 const rows=x.t.map((t,i)=>{
  A.equal(t*1000,Date.parse(start)+1000*i*step);
  const prices=[x.o[i],x.h[i],x.l[i],x.c[i]];
  A.ok(prices.every(Number.isFinite));
  A.equal(Math.min(...prices),prices[2]);A.equal(Math.max(...prices),prices[1]);
  return [t*1000,...prices];
 });
 A.equal(rows.at(-1)[0],Date.parse(end));
 const block=oldBlock?'older':'recent';
 checkOne(rows,symbol,tf,block);
 if(tf==='1m'){
  const triples=[];
  for(let j=0;j+2<rows.length;j++)if(rows[j][0]%180000===0)
    triples.push([rows[j][0],x.o[j],Math.max(...x.h.slice(j,j+3)),Math.min(...x.l.slice(j,j+3)),x.c[j+2]]);
  checkOne(triples,symbol,'3m',block);
 }
}
A.equal(known.size,0);A.deepEqual(counts,{same:474,different:86,unset:13});
A.equal(stats.all_marks,1792);A.equal(stats.tied_marks,67);A.equal(stats.non_swing_mark,41);
A.equal(stats.no_equal,undefined);A.equal(stats.all_named_not_swing,12);
A.deepEqual([stats.strict_0,stats.strict_1,stats.strict_2],[10,3,5]);
A.equal(stats.retest_only,6);A.equal(stats.different_bar,1);
A.equal(out.length,24);A.equal(stats.repeat_same,13);A.equal(stats.repeat_different,5);
const header='asset tf block bos_close_utc tag price marked_open_utc known_close_utc equal_open_utc strict_swing_open_utc later_open_utc wick_price wick_open_utc all_wick_open_utc relation action'.split(' ');
console.error(JSON.stringify({counts,stats}));
console.log([header,...out].map(r=>r.join('\t')).join('\n'));

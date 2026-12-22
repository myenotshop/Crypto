'use strict';
// node test_blind.js ctx.json (raw object passed to mountBlind, or the compiled HTML)
const fs=require('node:fs'),assert=require('node:assert/strict'),crypto=require('node:crypto');
const A=require('./detect'),F=require('./context'),B=require('./blind');
const src=fs.readFileSync(process.argv[2],'utf8');
const data=JSON.parse(src.trimStart().startsWith('<')?src.split('const raw=').at(-1).split(', $=id=>')[0]:src),map={broken1:'h1_close_beyond_sweep',reaction:'reaction',nozone:'no_fvg',used:'fvg_touched_before_choch',timeout1:'choch_timeout',timeout15:'retest_timeout',weak:'retest_closed_inside'};
let out='',refs=[];
for(const [coin,r] of Object.entries(data))for(const e of A.detect(r.map(x=>x.slice(0,6))))if(e.sweep>=Date.UTC(2025,2,1)&&e.sweep<=Date.UTC(2025,4,31,8)){
  out+=[coin+'USDT',e.side===1?'long':'short',e.sweep,map[e.code],e.at].join(',')+'\n';refs.push({...e,coin});
}
assert.equal(crypto.createHash('sha256').update(out).digest('hex'),'236e630c0120cca4b65b2c3d56e8f83fe73b2623a899198ded6a2312d1688539');
refs.sort((a,b)=>a.sweep-b.sweep||a.coin.localeCompare(b.coin)||b.side-a.side);
const make=d=>B.make(d,A,F),m=make(data),ops=[],book={format:B.fmt,ops};
const response=v=>({type:'answer',id:v.id,stage:v.stage,tf:15,why:'пример',known:false,choice:'watch',plan:null,at:1});
const next={type:'next'},step={type:'step'};
let s=m.fresh(),starts=0,checks=0,ends=0,ticks=0,other,prefix,last=-1;
const move=op=>{let t=s.t;s=m.advance(s,op);assert(s.t>=t);ops.push(op)};
const seenEnds=new Set();
for(;;){
  const v=m.frame(s,15),x=refs[v.id-1];
  assert.equal(x.sweep+v.elapsed*60000,s.t);
  if(v.needs){
    if(v.stage==='sweep')starts++;else checks++;
    assert.equal(v.result,null);assert(!seenEnds.has(s.t));
    assert.throws(()=>m.advance(s,next));assert.throws(()=>m.advance(s,step));
    const op=response(v);
    assert.throws(()=>m.advance(s,{...op,why:' '}));
    if(v.stage==='confirm'){
      const plan={entry:100,stop:100-v.side,target:100+v.side};
      m.advance(s,{...op,choice:'plan',plan});
      assert.throws(()=>m.advance(s,{...op,choice:'plan',plan:{...plan,stop:100}}));
    }
    if(s.t!==last){
      last=s.t;ticks++;
      const alter=f=>Object.fromEntries(Object.entries(data).map(([c,rs])=>[c,f(rs)]));
      other=make(alter(rs=>rs.map(r=>r[0]<s.t?r:[r[0],1,1,1,1,12,12,6])));
      prefix=make(alter(rs=>rs.filter(r=>r[0]<s.t)));
    }
    for(const alt of [other,prefix]){
      const replay=alt.restore(book);assert.deepEqual(replay,s);
      for(const tf of [15,60,240]){
        const view=m.frame(s,tf);
        assert(view.bars.every(b=>b.t+tf*60000<=B.origin+view.elapsed*60000));
        const diff=alt.frame(replay,tf);
        for(const k of Object.keys(view))assert(JSON.stringify(view[k])===JSON.stringify(diff[k]),[ticks,v.id,v.stage,tf,k].join(' '));
      }
    }
    move(op);assert.throws(()=>m.advance(s,op));
  }else{
    assert(v.final);ends++;assert.equal(x.at,s.t);assert(v.result);seenEnds.add(s.t);
  }
  if(v.finished)break;
  move(next);
}
assert.deepEqual([starts,checks,ends,ticks],[120,30,120,124]);
assert.deepEqual(m.restore(book),s);assert.throws(()=>m.advance(s,next));
assert.throws(()=>m.extend(book,{format:B.fmt,ops:[]}));
assert.throws(()=>m.extend(book,{...book,ops:ops.map((o,i)=>i?o:{...o,why:'подмена'})}));
let sk=m.advance(m.fresh(),{type:'exposed'}),count=0;
while(true){
  const v=m.frame(sk,15);
  if(v.needs){
    assert.equal(v.stage,'sweep');count++;
    sk=m.advance(sk,{...response(v),choice:'skip'});
    assert(sk.answers.every(a=>a.known));
  }
  if(v.finished)break;
  const t=sk.t;
  sk=m.advance(sk,step);if(!v.final)assert(sk.t-t<=900000);
}
assert.equal(count,120);
console.log('OK', {starts,checks,ends,ticks,skip:count,frames:6*(starts+checks)});

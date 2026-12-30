// AI02 v1.1 port for bounded anonymous SIM/M1 input. Exact-Python comparison in tests.
function reader(input) {
  const {rows,t,length,tolerance,shelf}=input, int=Number.isSafeInteger;
  if(!int(t)||t<1||!int(length)||length<1||typeof shelf!=='boolean')throw Error('clock');
  const tol=int(tolerance)&&tolerance>=0?tolerance:null;
  const slots=new Map(),issues=[],sides={};
  for(const r of rows){
    if(!int(r.received)||r.received>t)continue;
    const k=r.end;
    if(Object.keys(r).sort().join(',')!=='c,end,final,h,l,o,received,stream'||!int(k)||k<1||k>length)
      issues.push(['schema',k??null]);
    else if(r.stream!=='SIM/M1'||typeof r.final!=='boolean')issues.push(['source_or_flag',k]);
    else if(!r.final)continue;
    else if(r.received<k||k>t)issues.push(['early_final',k]);
    else if(![r.o,r.h,r.l,r.c].every(int)||r.l<=0||r.l>Math.min(r.o,r.c)||r.h<Math.max(r.o,r.c))
      issues.push(['price',k]);
    else if(slots.has(k))issues.push(['duplicate',k]);
    else slots.set(k,r);
  }
  const missing=[];
  for(let k=1;k<=Math.min(t,length);k++)if(!slots.has(k))missing.push(k);
  if(missing.length)issues.push(['missing',missing]);
  const a={version:'1.1',t,tolerance:tol,issues,sides};
  if(issues.length)return {...a,action:'abstain'};
  const bars=[...slots.values()].sort((p,q)=>p.end-q.end);
  const clock=(i,j)=>Math.max(...bars.slice(i,j).map(r=>r.received));
  a.complete_at=clock(0);
  const states=new Set();
  for(const field of ['h','l']){
    const sign=field==='h'?1:-1,x=bars.map(b=>sign*b[field]);
    const groups=[],comparisons=[];
    let anchor=null,pending=false,latest_anchor_breach=null;
    const beyond=idx=>x.findIndex((y,k)=>k>idx&&y>x[idx]);
    for(let i=0,j;i<x.length;i=j+1){
      j=i;
      while(j+1<x.length&&x[j+1]===x[i])j++;
      if(!i||j+1===x.length||x[i]<=Math.max(x[i-1],x[j+1]))continue;
      const flat=i!==j,kind=flat?'flat':'pivot';
      if(flat&&!shelf)continue;
      groups.push({start:i+1,end:j+1,price:sign*x[i],kind,confirmed:clock(i-1,j+2)});
      if(anchor!==null){
        const d=x[i]-x[anchor],b=beyond(anchor);
        const state=tol===null?'unknown_tolerance':b>=0&&b<=j+1?'crossed':
          Math.abs(d)>tol?'outside':b>=0?'breached_later':flat?'shelf_candidate':'pair';
        states.add(state);
        comparisons.push({first:anchor+1,second:i+1,last:j+1,delta_ticks:sign*d,kind,
          known:clock(0,j+2),state,breach:b<0?null:{slot:b+1,price:sign*x[b],known:clock(0,b+1)}});
      }
      if(!flat)anchor=i;
    }
    if(anchor!==null){
      const b=beyond(anchor);
      if(b>=0)latest_anchor_breach={first:anchor+1,slot:b+1,price:sign*x[b],known:clock(0,b+1)};
      else pending=x.at(-1)>=x.at(-2);
    }
    sides[field]={groups,comparisons,pending,latest_anchor_breach};
  }
  if(tol===null)issues.push(['tolerance',null]);
  a.action=tol===null?'abstain':states.has('pair')?'mark':states.has('shelf_candidate')?'candidate':
    bars.length<3||sides.h.pending||sides.l.pending?'wait':'no_match';
  return a;
}

function cut(rows,t){
  if(!Number.isInteger(t)||t<5||t>8)throw Error('expired snapshot');
  const seen=new Set(),filtered=[];
  for(const r of rows.filter(r=>Number.isSafeInteger(r.received)&&r.received<=t).sort((a,b)=>a.received-b.received)){
    const key=JSON.stringify(Object.keys(r).sort().filter(k=>k!=='received').map(k=>[k,r[k]]));
    if(!seen.has(key)){seen.add(key);filtered.push(r)}
  }
  return {rows:filtered,t,length:8,tolerance:2,shelf:true};
}

function rank(radar){
  const pool=Object.keys(radar.volumes).filter(s=>radar.volumes[s]>=radar.filter);
  if(!pool.length||pool.some(s=>!Number.isFinite(radar.oi[s])))throw Error('incomplete');
  return pool.sort((a,b)=>radar.oi[b]-radar.oi[a]||a.localeCompare(b))[0];
}

function evolution(episode,t){
  if(!Number.isInteger(t)||t<5||t>8)throw Error("expired snapshot");
  const focus=rank(episode.radar);
  if(focus!==episode.radar.focus)throw Error('profile');
  const log=[];
  for(let k=5;k<=t;k++){
    const input=cut(episode.streams[focus],k);
    const decision=reader(input),transitions=[];
    if(!decision.issues.length&&decision.complete_at!==k)throw Error("stale");
    for(const [side,v] of Object.entries(decision.sides)){
      for(const c of v.comparisons){
        if(c.state!=='breached_later'||c.kind!=='pivot')continue;
        const old=log.find(row=>row.decision.sides[side]?.comparisons.some(prev=>
          prev.state==='pair'&&c.first===prev.first&&c.second===prev.second));
        transitions.push([side,c.first,c.second,old?.decision.t??null]);
      }
    }
    log.push({input,decision,transitions});
  }
  return log;
}
if(typeof module!=='undefined')module.exports={reader,cut,rank,evolution};

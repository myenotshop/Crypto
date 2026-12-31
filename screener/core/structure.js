'use strict';
// Input: contiguous CLOSED candles [time ms, open, high, low, close, ...].
// Only the bootstrap and numeric conventions below are research assumptions.
const StructureL1=(()=>{
function swings(rows){
 const out=[];
 for(let i=1;i+1<rows.length;i++)for(const low of [false,true]){
  const k=low?3:2,d=low?-1:1,p=rows[i][k];
  if(d*(p-rows[i-1][k])>0&&d*(p-rows[i+1][k])>0)
   out.push({i,p,low,tag:low?'SL':'SH',confirm:i+1,reason:'Swing · одна соседняя свеча с каждой стороны'});
 }
 return out;
}
// Select clear starts only. No later price information is used for selection.
function direction(rows,i){
 if(i<23)return 0;
 const a=i-23;let path=0;
 for(let j=a+1;j<=i;j++)path+=Math.abs(rows[j][4]-rows[j-1][4]);
 const move=rows[i][4]-rows[a][4],d=Math.sign(move);
 if(!d||Math.abs(move)<.42*path)return 0;
 const extremes=(l,r)=>{let h=-Infinity,b=Infinity;
  for(let j=l;j<=r;j++){h=Math.max(h,rows[j][2]);b=Math.min(b,rows[j][3])}
  return [h,b]};
 const x=extremes(a,i-12),y=extremes(i-11,i);
 return y.every((v,k)=>d*(v-x[k])>0)?d:0;
}
function scan(rows,{allowReturn=false}={}){
 const marks=[],events=[],ambiguous=[];
 let boundary,seekFrom=0,pending=[];
 let d=0,peak=null,edge=null,guard=null,correction=0,up=[],down=[],prior=null,lastBreak=-1;
 const extreme=(i,sign)=>({i,p:rows[i][sign>0?2:3],low:sign<0});
 function mark(a,confirm,tag,reason,extra={}){
  const m={...a,confirm,tag,reason,...extra};marks.push(m);return m;
 }
 function count(hit,i,sign,level){
  const [,o,,,c]=rows[i];
  if(o===c||Math.max(sign*(o-level),sign*(c-level))<=0)return false;
  hit.push(i);
  return hit.length>=3&&(allowReturn||sign*(c-level)>0);
 }
 for(let i=0;i<rows.length;i++){
  const [,o,,,c]=rows[i];
  if(!d){
   if(i<seekFrom+23)continue;
   d=direction(rows,i);if(!d)continue;
   boundary=extreme(i,-d).p;
   for(let k=i-23;k<i;k++)if(d*(extreme(k,-d).p-boundary)<0)boundary=extreme(k,-d).p;
   peak=extreme(i,d);
   for(let k=i-11;k<i;k++)if(d*(extreme(k,d).p-peak.p)>0)peak=extreme(k,d);
   events.push({type:'start',at:i,d});continue;
  }
  const hi=extreme(i,d),lo=extreme(i,-d);
  // No protected level exists before the first CONF. Discard a failed
  // orientation after three bodies through the far edge of its seed range.
  // This is a restart, not a BOS. Keep the immutable history of observations.
  if(!guard&&count(pending,i,-d,boundary)){
   d=0;peak=null;edge=null;correction=0;up=[];down=[];pending=[];seekFrom=i;
   continue;
  }
  if(allowReturn&&guard&&edge&&down.length===2&&up.length===2&&
     Math.min(d*o,d*c)<d*guard.p&&Math.max(d*o,d*c)>d*edge.p){
   // Neither OHLC nor a first-arrival assumption settles both confirmations.
   ambiguous.push({at:i,guard:guard.p,level:edge.p});
   break;
  }
  if(guard&&count(down,i,-d,guard.p)){
   // The last pullback can contain a wick beyond the named vertex.
   // Keep the actual extreme of the move as provisional reverse protection.
   let old=hi;
   for(let k=guard.i+1;k<i;k++)if(d*(extreme(k,d).p-old.p)>0)old=extreme(k,d);
   events.push({type:'BOS',at:i,d:-d,level:guard.p,from:guard.i,bodies:down.slice()});
   d=-d;lastBreak=i;prior=null;guard=old;
   peak=lo;
   for(let k=Math.max(old.i+1,down[0]);k<i;k++)if(d*(extreme(k,d).p-peak.p)>0)peak=extreme(k,d);
   if(old.i===i)peak=null;
   edge=null;up=[];down=[];correction=0;continue;
  }
  if(edge){
   if(d*(lo.p-peak.p)<0)peak=lo;
   if(!count(up,i,d,edge.p))continue;
   const swept=!!guard&&d*(peak.p-guard.p)<0;
   const support=mark(peak,i,d>0?'HL':'LH',
    (d>0?'Минимум от HH до CONF':'Максимум от LL до CONF')+(swept?' · вынос прежней опоры без подтверждённого слома':''),
    {level:edge.p,bodies:up.slice(),swept,from:edge.i});
   events.push({type:'CONF',at:i,d,extreme:edge.i,level:edge.p,point:peak.i,ref:peak.p,
    previous:guard?.p,previousIndex:guard?.i,afterBreak:lastBreak,swept,bodies:up.slice()});
   prior=edge;guard=support;peak=hi;
   for(let k=guard.i+1;k<i;k++)if(d*(extreme(k,d).p-peak.p)>0)peak=extreme(k,d);
   if(guard.i===i)peak=null; // OHLC cannot order both extremes of the same candle.
   edge=null;up=[];down=[];correction=0;continue;
  }
  if(!peak||d*(hi.p-peak.p)>0){peak=hi;correction=0;continue}
  if(hi.p===peak.p){correction=0;continue}
  // Consecutive opposite bodies with successively advancing closes.
  correction=d*(c-o)<0&&d*(c-rows[i-1][4])<0?correction+1:0;
  if(correction<3||peak.i===0||d*(peak.p-extreme(peak.i-1,d).p)<=0||
     (prior&&d*(peak.p-prior.p)<=0))continue;
  edge=mark(peak,i,d>0?'HH':'LL',d>0?'Вершина после трёх встречных вниз':'Дно после трёх встречных вверх');
  peak=lo;
  for(let k=edge.i+1;k<i;k++)if(d*(extreme(k,-d).p-peak.p)<0)peak=extreme(k,-d);
  up=[];correction=0;
 }
 return {marks,events,ambiguous,d,level:edge?.p,guard:guard?.p,toward:up.length,against:down.length};
}
// Context only. A lower-period break is NOT automatically a CHoCH (L1 1833–1846).
// This research flag is never used to change the senior trend or trigger an order.
function context(rows,tf,local){
 const periods={'1m':1,'3m':3,'5m':5,'15m':15,'1h':60,'4h':240,'1d':1440};
 const higher={'1m':'15m','3m':'15m','5m':'15m','15m':'1h','1h':'4h','4h':'1d'}[tf];
 const flags=[];
 if(!higher)return {flags};
 const step=periods[tf]*60000,span=periods[higher]*60000,n=span/step,group=[];
 for(let i=0;i+n<=rows.length;i++){
  if(rows[i][0]%span)continue;
  const part=rows.slice(i,i+n);
  if(!part.every((r,j)=>r[0]===rows[i][0]+j*step))continue;
  group.push([rows[i][0],rows[i][1],Math.max(...part.map(x=>x[2])),Math.min(...part.map(x=>x[3])),part.at(-1)[4]]);
  i+=n-1;
 }
 const senior=scan(group);
 let k=0,last=null;
 for(const e of local.events){
  if(e.type!=='BOS')continue;
  const known=rows[e.at][0]+step;
  while(k<senior.events.length&&group[senior.events[k].at][0]+span<=known)last=senior.events[k++];
  if(last?.type==='CONF'&&last.d!==e.d&&last.d*(rows[e.at][4]-last.ref)>0)
   flags.push({at:e.at,d:e.d,higher,ref:last.ref,known:group[last.at][0]+span});
 }
 return {higher,flags};
}
return {scan,direction,swings,context};
})();
if(typeof module!=='undefined')module.exports=StructureL1;

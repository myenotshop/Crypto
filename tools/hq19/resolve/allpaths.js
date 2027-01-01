'use strict';
// При каждом переносе можно сохранить текущую линию или принять новую.
// Это ограниченная проверка разногласий по CONF. Остальные параметры фиксируются снаружи.
const {tracked,state}=require('./paths');
function variant(Base){return class extends tracked(Base,false){
 look(i){
  const prev=this.lead;super.look(i);
  if(prev&&this.lead!==prev)this.alternative=prev;
 }
 confirm(i){
  const level=this.lead,src=this.tries.find(t=>t.k===level.k);
  if(!src||this.known.get(src)!==level.since)throw Error('нет исходной точки');
  super.confirm(i);
  const e=this.log.at(-1);
  e.crossed={k:src.k,price:src.price,known:level.since};
 }
}}
function duplicate(c){
 // После переноса обе копии начнут следующую свечу с одинаковым графиком, но разными линиями.
 const other=Object.assign(Object.create(Object.getPrototypeOf(c)),c);
 for(const name of ['log','bars','bases','tips','fakes','legs','tries'])other[name]=c[name].slice();
 other.known=new Map(c.known);other.seen={};other.calm=other.dip=null;
 if(c.guard)other.guard=Object.assign(Object.create(Object.getPrototypeOf(c.guard)),c.guard,{hit:c.guard.hit.slice()});
 return other;
}
const key=c=>JSON.stringify(state(c));
function project(c){
 const e=c.log.at(-1);
 if(!e||e.at!==c.bars.length-1)return null;
 const x={...e};
 if(e.kind==='точка')x.role=e.side>0?'HH':'LL';
 if(e.kind==='продолжение'){
  x.role=e.side>0?'HL':'LH';
  x.legMarker={kind:'конец хода',role:e.side>0?'HH':'LL',...e.end,at:e.at,replaces:e.recent.k};
 }
 return x;
}
class AllPaths{
 constructor(Base,limit=1024,b3=false){
  this.b3=b3;
  this.states=[new (variant(Base))()];this.since=null;this.limit=limit;this.at=-1;this.overflow=false;
 }
 add(bar){
  const at=++this.at;
  const blocked=()=>({at,status:'неполный перебор',answer:null,since:this.since??at});
  if(this.overflow)return blocked();
  const next=new Map(),events=new Map(),branches=[];
  for(const c of this.states){
   c.add(bar);
   branches.push(c);
   if(this.b3&&c.fork){
    const alt=c.other();c.fork=null;
    Object.setPrototypeOf(alt,Object.getPrototypeOf(c));
    alt.known=new Map(c.known||[]);
    branches.push(alt);
   }
   if(c.alternative){
    const keep=c.alternative;delete c.alternative;
    const alt=duplicate(c);alt.lead=keep;
    branches.push(alt);
   }
  }
  for(const c of branches){
   const e=project(c);
   events.set(JSON.stringify(e),e);next.set(key(c),c);
  }
  if(next.size>this.limit){this.since??=at;this.overflow=true;this.states=[];return blocked();}
  this.states=[...next.values()];
  if(next.size>1||events.size>1)this.since??=at;
  if(this.since!==null){
   const since=this.since,converged=next.size===1;
   if(converged)this.since=null;
   return {at,status:'спорно',answer:null,since,converged,states:next.size,events:[...events.values()],
    fields:['линия','время','точки','направление','продолжение','слом','тип отката']};
  }
  const [c]=this.states;
  return {at,status:'совпало по выбору линии',answer:{side:c.side,direction:c.direction(),event:project(c)}};
 }
}
module.exports={AllPaths,key};

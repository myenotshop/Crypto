'use strict';
// Два последовательных чтения: линия CONF смещается по А9 или остаётся на первой точке до события.
// В обоих случаях ищем конец хода и откат по всему отрезку. Не выбираем вариант по будущей цене.
const {separate}=require('./anchors');
const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const tracked=(Base,keep)=>class extends separate(Base){
 look(i){
  const old=this.lead;
  super.look(i);
  if(!this.lead||old===this.lead)return;
  this.known??=new Map();
  this.known.set(this.tip,i);
  if(keep&&old)this.lead=old;
 }
 confirm(i){
  const first=this.tries[0],last=this.tip,source=keep?first:last;
  super.confirm(i);
  const e=this.log.at(-1),leg=this.legs.at(-1).end;
  const stamp=t=>({k:t.k,price:t.price,known:this.known.get(t)});
  Object.assign(e,{interval:stamp(first),crossed:stamp(source),end:stamp(leg),recent:stamp(last)});
  if(last!==leg||first!==last)e.lineStatus='спорно';
 }
};
function state(c){
 // В расчёте точек не участвуют старые законченные ходы. Незакрытая серия хранится полностью.
 const line=l=>l&&[l.k,l.price,l.since,l.side,l.hit,!!l.short,!!l.fake];
 return [c.state(),line(c.lead),line(c.guard),c.tip&&c.tries.map(t=>[t.k,t.price,c.known.get(t)])];
}
const role=e=>e.kind==='точка'?(e.side>0?'HH':'LL'):e.kind==='продолжение'?(e.side>0?'HL':'LH'):null;
function display(e){
 if(!e)return null;
 const d={...e,role:role(e)};
 if(e.kind==='продолжение'){
  // Отдельное событие для показа. Никогда не менять задним числом старую точку.
  d.legMarker={kind:'конец хода',role:e.side>0?'HH':'LL',...e.end,at:e.at,replaces:e.recent.k};
 }
 return d;
}
class Paths{
 constructor(Base){this.a=new (tracked(Base,false))();this.b=new (tracked(Base,true))();this.open=null;}
 add(bar){
  const one=c=>{const n=c.log.length;c.add(bar);return n===c.log.length?null:display(c.log.at(-1));};
  const a=one(this.a),b=one(this.b),at=this.a.bars.length-1;
  const diff=!eq(state(this.a),state(this.b)),split=diff||!eq(a,b);
  if(split&&this.open==null)this.open=at;
  const since=this.open,held=since!=null;
  if(!diff)this.open=null; // в самой свече схождения прежние различия не снимаются
  if(held)return {at,status:'спорно',since,converged:!diff,answer:null,
    fields:['линия','время','точки','направление','продолжение','слом','тип отката'],moved:a,initial:b};
  return {at,status:'совпало по выбору линии',answer:{event:a,side:this.a.side,direction:this.a.direction()}};
 }
}
module.exports={Paths,tracked,state};

'use strict';
// Урок 1: структура рынка свеча за свечой, те же правила, что у Енота на экзамене Э82 (../practice80/step2.md).
// Без страницы и сети. Строка свечи: [время, O, H, L, C, ...], как в screener/core/market.js. Только закрытые свечи.
const Lesson1=(()=>{
class Line{                                                   // линия и счёт свечей, у которых за ней хотя бы часть тела
 constructor(price,k,since,side){Object.assign(this,{price,k,since,side,bodies:0});}
 feed(o,c){
  if(o===c||Math.max(this.side*(o-this.price),this.side*(c-this.price))<=0)return false;
  return ++this.bodies===3;
 }
}
// Один счёт. opt.first: из равных краёв берётся первый; opt.any: любые три встречные.
class Count{
 constructor(opt={}){
  Object.assign(this,{opt,bars:[],log:[],side:0,lead:null,guard:null,tip:null,base:null,start:0,tips:[],bases:[],legs:[],fakes:[],sure:false});
 }
 far(k,s){return s*this.bars[k][s>0?2:3];}
 near(k,s){return s*this.bars[k][s>0?3:2];}
 // Самый дальний край на свечах a..b по мерке f. one: край единственный.
 edge(a,b,f){
  let k=a,one=true;
  for(let j=a+1;j<=b;j++){
   const d=f(j)-f(k);
   if(d>0){k=j;one=true;}else if(d===0){one=false;if(!this.opt.first)k=j;}
  }
  return {k,one};
 }
 turned(from,s){                                              // край признан тремя встречными свечами
  const last=this.bars.length-1,{k,one}=this.edge(from,last,j=>this.far(j,s));
  for(let j=k,chain=0,prev=null;j<=last;j++){
   const o=s*this.bars[j][1],c=s*this.bars[j][4];
   if(c>=o)continue;
   chain=prev===null||this.opt.any||c<prev?chain+1:1;prev=c;
   if(chain===3)return {k,one,price:s*this.far(k,s)};
  }
  return null;
 }
 note(kind,x){this.log.push({kind,at:this.bars.length-1,side:this.side,...x});}
 add(bar){
  this.bars.push(bar);
  this.step(bar[1],bar[4]);
  if(this.direction())this.sure=true;
 }
 step(o,c){
  const i=this.bars.length-1;
  if(!this.side)return this.begin(i);
  for(const [name,x] of [['CONF',this.lead],['BOS',this.guard]])this.fake(name,x,i,o,c);
  const go=this.lead?.feed(o,c),broke=this.guard?.feed(o,c);
  if(go)return this.confirm(i);
  if(broke)return this.reverse(i);
  this.look(i);
 }
 fake(name,x,i,o,c){                                        // ложный пробой: за линией только тень. Первый по каждой линии
  if(!x||x.fake||Math.max(x.side*o,x.side*c)>x.side*x.price||this.far(i,x.side)<=x.side*x.price)return;
  x.fake=true;this.fakes.push({name,k:i,side:x.side,line:x.price,from:x.k});
 }
 begin(i){
  const found=[1,-1].map(s=>[s,this.turned(0,s)]).filter(x=>x[1]);
  if(!found.length)return;
  const [s,p]=found.length>1&&found[1][1].k>found[0][1].k?found[1]:found[0];
  this.side=-s;this.base=p;this.bases=[p.price];this.start=p.k;
  this.guard=new Line(p.price,p.k,i,s);
  this.note('начало',{k:p.k,price:p.price,one:p.one});
 }
 look(i){
  const p=this.turned(this.start,this.side);
  if(!p||p.k===this.start||p.k===this.tip?.k)return;
  // А9, ответ Стаса: новый признанный край заменяет прежнюю точку этого же хода, линия CONF идёт за ней.
  const moved=!!this.tip;
  this.tip=p;this.tips.splice(moved?-1:this.tips.length,1,p.price);
  this.lead=new Line(p.price,p.k,i,this.side);
  this.note('точка',{k:p.k,price:p.price,one:p.one,moved});
 }
 confirm(i){
  const s=this.side,e=this.edge(this.tip.k+1,i,j=>-this.near(j,s)),p={...e,price:s*this.near(e.k,s)};
  this.legs.push({begin:this.base,end:this.tip,pull:p});
  this.note('продолжение',{k:p.k,price:p.price,one:p.one,line:this.lead.price,from:this.tip.k});
  this.base=p;this.bases.push(p.price);this.start=p.k;this.tip=this.lead=null;
  this.guard=new Line(p.price,p.k,i,-s);
 }
 reverse(i){
  const s=this.side,old=this.tip;
  this.note('слом',{line:this.guard.price,from:this.guard.k});
  this.guard=old&&new Line(old.price,old.k,i,s);
  // Тень ушла дальше точки, а слом пришёл раньше трёх встречных: где теперь линия слома, никто не сказал.
  if(old)for(let k=old.k+1;k<=i;k++)if(this.far(k,s)>s*old.price)this.guard.short=true;
  if(old)this.base=old;
  else{                                                      // прежняя вершина отработана: линии слома нет, ждём точку
   const e=this.edge(this.start,i,j=>this.far(j,s));
   this.base={...e,price:s*this.far(e.k,s)};
  }
  Object.assign(this.log.at(-1),{base:{k:this.base.k,price:this.base.price}});
  this.side=-s;this.bases=[this.base.price];this.start=this.base.k;
  this.tip=this.lead=null;this.tips=[];this.legs=[];
 }
 // Цена уже ушла дальше точки, но трёх встречных ещё нет: точка перейдёт туда позже.
 beyond(){
  if(!this.tip)return null;
  const e=this.edge(this.tip.k,this.bars.length-1,j=>this.far(j,this.side)),price=this.side*this.far(e.k,this.side);
  return this.side*price>this.side*this.tip.price?price:null;
 }
 direction(){
  const s=this.side,up=v=>v.length>1&&s*(v.at(-1)-v.at(-2))>0;
  return s&&up(this.tips)&&up(this.bases)?s:0;
 }
 range(){                                                     // боковик: 30 тихих свечей и по два захода к каждой линии
  const e=this.log.at(-1),n=this.bars.length;
  if(e?.kind!=='точка'||!this.lead||!this.guard||n-1-e.at<30)return null;
  const s=this.side,top=this.lead.price,low=this.guard.price,width=Math.abs(top-low),seq=[];
  for(let k=this.tip.k;k<n;k++){
   const up=3*(s*top-this.far(k,s))<=width,down=3*(this.near(k,s)-s*low)<=width;
   if(up!==down&&seq.at(-1)!==up)seq.push(up);
  }
  return seq.length>3&&seq[0]?[Math.min(top,low),Math.max(top,low)]:null;
 }
 move(){                                                      // тип последнего движения, 02.3
  if(!this.sure)return {wait:'направление'};
  const edges=this.range();
  if(edges)return {type:'боковик',edges};
  const g=this.legs.at(-1);
  if(!g)return {wait:'откат'};
  const part=100*Math.abs(g.end.price-g.pull.price),whole=Math.abs(g.end.price-g.begin.price);
  return {type:part<=30*whole?'импульсное':part<45*whole?'без названия':part<=75*whole?'классическое':'глубже 75%',part:part/whole,...g};
 }
}
const ROLE={'точка1':'HH','точка-1':'LL','продолжение1':'HL','продолжение-1':'LH'};
// Swing High и Swing Low, 02.6: средняя из трёх свечей выше или ниже обеих соседних. Известен после третьей свечи.
const swings=rows=>rows.flatMap((r,k)=>{
 const a=rows[k-1],b=rows[k+1];if(!a||!b)return [];
 return [...(r[2]>a[2]&&r[2]>b[2]?[{k,high:true}]:[]),...(r[3]<a[3]&&r[3]<b[3]?[{k,high:false}]:[])];
});
// Часовые свечи из четырёх закрытых М15 одного часа UTC. Неполный час не берётся.
const hours=rows=>rows.flatMap((r,i)=>{
 const p=rows.slice(i,i+4),H=3600000;
 return r[0]%H===0&&p.length===4&&p[3][0]===r[0]+H*3/4?[[r[0],r[1],Math.max(...p.map(x=>x[2])),Math.min(...p.map(x=>x[3])),p[3][4]]]:[];
});
const role=e=>ROLE[e.kind+e.side]||null;
const SHORT='слом случился раньше, чем вершина или минимум перешли на конец тени, место линии слома не определено';
const DOUBTS=[
 ['равные края, неясно, какая свеча считается',{first:true}],
 ['встречные свечи считаются двумя способами',{any:true}]];
// Оба прочтения сразу: причина называется, только если по одному они ничего не меняют.
const MIXED=[{first:true,any:true}];
class Enot{
 constructor(){this.main=new Count();this.others=DOUBTS.map(([why,opt])=>[why,new Count(opt)]);this.mixed=MIXED.map(opt=>new Count(opt));}
 add(bar){this.main.add(bar);for(const x of [...this.others.map(([,o])=>o),...this.mixed])x.add(bar);}
 doubt(){                                                     // причины, по которым другой счёт сейчас даёт другой ответ
  const key=c=>[c.sure&&c.direction(),c.side,c.lead?.price,c.lead?.k,c.guard?.price,c.guard?.k].join();
  const mine=key(this.main);
  const out=this.others.filter(([,c])=>key(c)!==mine).map(([why])=>why);
  if(this.main.guard?.short)out.push(SHORT);
  return out.length||this.mixed.every(c=>key(c)===mine)?out:['при сочетании двух прочтений ответ другой'];
 }
 say(){                                                       // 1 рост, -1 снижение, 0 жду с причиной
  const c=this.main,d=c.sure?c.direction():0,doubt=this.doubt();
  let why=null;
  if(!c.side)why='первой точки ещё нет';
  else if(!c.sure)why='направление ещё ни разу не сложилось';
  else if(doubt.length)why='спорное место: '+doubt.join('; ');
  else if(!d)why=c.tips.length<2||c.bases.length<2?'после слома новые вершины и минимумы ещё не сложились':'вершины и минимумы пошли в разные стороны';
  // plain: ответ сданного счёта; agree: направление у всех счётов одно, спорна только линия
  return {direction:why?0:d,why,doubt,plain:d,agree:[...this.others.map(([,o])=>o),...this.mixed].every(o=>(o.sure?o.direction():0)===d)};
 }
}
// Записи без точек, которые потом перешли на новый край своего хода.
const standing=log=>log.filter((e,n)=>!(e.kind==='точка'&&log[n+1]?.moved));
return {Count,Enot,role,swings,hours,standing};
})();
if(typeof module!=='undefined')module.exports=Lesson1;

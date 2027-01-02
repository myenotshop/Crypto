'use strict';
const test=require('node:test'),A=require('node:assert/strict');
const {match,families}=require('./match.cjs'),{inspect}=require('./inspect.cjs');
const when={asOf:100},p=(id,k,more={})=>({id,k,role:'HL',price:10,knownAt:20,...more});
const q=(id,k,more={})=>p(id,k,{at:80,...more});
test('на две цели один ответ, два ответа, пустой ответ и лишний далеко за окном',()=>{
 const want=[p('w0',0),p('w2',2)];
 const d=match(want,[q('a',1),q('b',100)],when);
 A.deepEqual(d.summary,{targets:{matched:1,miss:1},answers:{matched:1,extra:1}});
 A.deepEqual(d.targets[1].reasons,['competing']);
 A.equal(match(want,[q('a',0),q('b',2)],when).pairs.length,2);
 A.equal(match(want,[],when).summary.targets.miss,2);
 A.equal(match([], [q('z',0)],when).summary.answers.extra,1);
});
test('точный адрес уступает двум совместимым парам, перестановка входа не влияет',()=>{
 const w=[p('w1',1),p('w2',2)],g=[q('a',1),q('b',0)];
 const pairs=match(w,g,when).pairs;
 A.deepEqual(pairs,[{want:'w1',got:'b',delta:-1},{want:'w2',got:'a',delta:-1}]);
 A.deepEqual(match(w.reverse(),g.reverse(),when).pairs,pairs);
 A.equal(match(w,g,{...when,bars:0}).pairs.length,1);
});
test('при одинаковом количестве пар предпочитается меньшее суммарное смещение',()=>{
 const g=[q('a',0),q('b',1),q('c',2)];
 A.deepEqual(match([p('x',1),p('y',2)],g,when).pairs.map(e=>e.delta),[0,0]);
});
test('неверная роль и цена фиксируются отдельно, округления нет',()=>{
 const d=match([p('w',4)],[q('m',4,{role:'LH'}),q('n',4,{price:10.00000001})],when);
 A.equal(d.pairs.length,0);A.deepEqual(d.targets[0].reasons,['role','price']);
 A.deepEqual(d.answers.map(r=>r.reasons),[['role'],['price']]);
});
test('время получения, подтверждения и среза проверяется по отдельности',()=>{
 const w=[p('w',0,{knownAt:100})];
 const g=[q('a',0,{at:99}),q('b',1,{knownAt:100,at:90}),q('c',0,{at:101})];
 const d=match(w,g,when);
 A.deepEqual(d.summary.answers,{early:2,afterCut:1});A.equal(d.pairs.length,0);
 A.equal(match(w,[q('z',0,{knownAt:100,at:100})],when).pairs.length,1);
 A.equal(match([p('w',0,{knownAt:101})],g,when).summary.targets.afterCut,1);
});
test('неизвестный индекс, пробелы в массивах, неизвестная роль, цена и время не исчезают',()=>{
 const w=[p('x',-1),p('y',undefined),p('z',0,{role:'?'}),p('a',1,{price:NaN}),p('b',2,{knownAt:null}),,p('c',0)];
 const g=[q('g',0),q('s',1,{at:null})];
 const d=match(w,g,when);
 A.equal(d.targets.length,w.length);A.equal(d.answers.length,g.length);
 A.deepEqual(d.summary.targets,{unresolved:6,matched:1});A.equal(d.answers[1].reason,'at');
 A.equal(d.pairs[0].want,'c');
 A.throws(()=>match(w,g,{}));A.throws(()=>match(w,g,{...when,bars:-1}));
});
test('дубликаты не увеличивают число пар, более поздняя запись не исправляет преждевременную',()=>{
 const w=[p('x',0,{knownAt:90}),p('y',2,{knownAt:90})];
 const g=[q('b',1,{at:100}),q('a',1,{at:80})];
 const d=match(w,g,when);A.equal(d.pairs.length,0);A.deepEqual(d.summary.answers,{duplicate:1,early:1});
 const own=match(w,[q('b',1,{at:100}),q('a',1,{at:80,knownAt:90})],when);
 A.equal(own.pairs.length,0);A.deepEqual(own.summary.answers,{duplicate:1,early:1});
 const z=match([p('a',0),p('b',0)],[q('x',1),q('y',1)],when);
 A.equal(z.pairs.length,1);A.equal(z.summary.answers.duplicate,1);A.equal(z.summary.targets.duplicate,1);
});
test('конфликт ID не присваивает ответ, события позже среза не меняют прошлое',()=>{
 const w=[p('w',1)];
 const d=match(w,[q('a',1),q('a',2)],when);
 A.equal(d.pairs.length,0);A.equal(d.summary.answers.unresolved,2);
 A.equal(match(w,[q('a',1),q('a',2,{at:101})],when).pairs.length,1);
});
test('группы по активу и времени учитывают вложение, касание и транзитивность',()=>{
 const f=(id,start,end,asset='BTC')=>({id,start,end,asset});
 const w=[f('a',1,5),f('b',2,3),f('c',5,7),f('d',6,8),f('e',9,12),f('f',1,11,'SUI')];
 const groups=families(w.reverse());
 A.deepEqual(groups.map(x=>x.ids),[['a','b','c','d'],['e'],['f']]);
 A.throws(()=>families([f('a',0,1),f('a',2,3)]));A.throws(()=>families([f('a',2,1)]));
});
test('опись оставляет нулевой индекс и показывает ненайденные адреса без реконструкции знания',()=>{
 const first='2024-01-01T00:00Z';
 const d=inspect({x:{инструмент:'BTC',начало:first,конец:'2024-01-01T02:00Z',период:'1h',перевёрнут:false,
  точки:[['HH',first,8],['HH','2024-01-01T00:01Z',8],['HL','2024-02-31T00:00Z',10],null]}});
 A.deepEqual(d.addresses.map(a=>a.k),[0,null,null,null]);A.equal(d.summary.zero,1);
 A.equal(d.summary.unknownAvailability,4);A.equal(d.summary.unresolvedAddress,3);
});

// Независимый полный перебор частичных назначений для малых входов без повторных адресов.
function enumerate(w,g,i=0,used=0){
 if(i===w.length)return [0,0];
 let best=enumerate(w,g,i+1,used);
 for(let j=0;j<g.length;j++){
  const a=w[i],b=g[j],d=Math.abs(a.k-b.k);
  if((used&(1<<j))||d>1||a.role!==b.role||a.price!==b.price||a.knownAt>b.at)continue;
  const [n,cost]=enumerate(w,g,i+1,used|(1<<j));
  if(n+1>best[0]||n+1===best[0]&&cost+d<best[1])best=[n+1,cost+d];
 }
 return best;
}
test('1024 сочетания подмножеств, каждый максимум и сумма отклонений сверены полным перебором',()=>{
 const subset=(bits,make)=>[0,1,2,3,4].filter(i=>bits&(1<<i)).map(i=>make(String(i),i));
 for(let u=0;u<32;u++)for(let v=0;v<32;v++){
  const w=subset(u,p),g=subset(v,q);
  for(const varied of [false,true]){
   if(varied){
    for(const a of w)a.knownAt=20+((a.k*13+v)%70);
    for(const b of g)b.at=20+((b.k*19+u)%75);
   }
   const pairs=match(w,g,when).pairs;
   A.equal(new Set(pairs.map(x=>x.want)).size,pairs.length);A.equal(new Set(pairs.map(x=>x.got)).size,pairs.length);
   A.deepEqual([pairs.length,pairs.reduce((a,b)=>a+Math.abs(b.delta),0)],enumerate(w,g));
  }
 }
});

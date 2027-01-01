'use strict';
// Правила урока 1 на коротких рядах. Полная сверка со сданным Енотом: tools/hq15/lesson1/check.py.
const {test}=require('node:test'),A=require('node:assert/strict'),{Count,Enot,role,swings,standing}=require('./lesson1.js');
const run=(rows,opt)=>{const c=new Count(opt);rows.forEach((r,i)=>c.add([i,...r]));return c};
const up=(o,c)=>[o,Math.max(o,c)+1,Math.min(o,c)-1,c];
const noise=n=>{let s=7,p=1000;const r=()=>(s=s*48271%2147483647)/2147483647;return Array.from({length:n},()=>{const o=p,c=p=Math.max(50,Math.round(o+(r()-.5)*40));return [o,Math.max(o,c)+Math.round(r()*15),Math.min(o,c)-Math.round(r()*15),c]})};
// Минимум 89, три встречные вверх, вершина 131, три встречные вниз, три свечи за вершиной.
const rise=[up(100,90),up(90,100),up(100,110),up(110,120),up(120,130),up(130,125),up(125,120),up(120,115),up(115,132),up(132,135),up(135,140)];
test('первая точка, вершина, продолжение и точка отката',()=>{
 const c=run(rise);
 A.deepEqual(c.log.map(e=>[role(e)||e.kind,e.at,e.price]),[['начало',3,89],['HH',7,131],['HL',10,114]]);
 A.equal(c.guard.price,114);A.equal(c.lead,null);
});
test('одна тень за линией не событие, свеча без тела не считается',()=>{
 const flat=[...rise.slice(0,8),[115,140,110,116],[116,141,110,117],[140,141,110,140],[117,141,110,118]];
 A.deepEqual(run(flat).log.map(e=>e.kind),['начало','точка']);
});
test('слом: три тела за линией, линия слома переходит на вершину',()=>{
 const c=run([...rise.slice(0,8),up(115,88),up(88,86),up(86,84)]);
 const e=c.log.at(-1);A.equal(e.kind,'слом');A.equal(e.line,89);A.equal(c.side,-1);A.equal(c.guard.price,131);A.equal(c.direction(),0);
});
test('сказанное не меняется от будущих свечей, метки не двигаются',()=>{
 const rows=noise(600),a=new Enot(),b=new Enot(),said=[];
 rows.forEach((r,i)=>{a.add([i,...r]);said.push(JSON.stringify([a.say(),a.main.log.length]))});
 rows.slice(0,300).forEach((r,i)=>b.add([i,...r]));
 A.equal(JSON.stringify([b.say(),b.main.log.length]),said[299]);
 A.deepEqual(a.main.log.slice(0,b.main.log.length),b.main.log);A.ok(a.main.log.length>20);
});
test('«жду» всегда с причиной, направление всегда без неё',()=>{
 const e=new Enot(),seen=new Set();
 noise(3000).forEach((r,i)=>{e.add([i,...r]);const s=e.say();A.equal(!!s.why,!s.direction);seen.add(s.direction);if(s.doubt.length&&e.main.sure)A.equal(s.direction,0)});
 A.deepEqual([...seen].sort(),[-1,0,1]);
});
test('вершина переходит на конец тени после трёх встречных, это та же вершина, линия и счёт за ней новые',()=>{
 // HH 131 на свече 5. Свеча 8 тенью до 140, телом не вышла. Потом три встречные, каждая дальше.
 const rows=[...rise.slice(0,8),[116,140,115,125],[125,126,121,122],[122,123,117,118]],two=run(rows.slice(0,10));
 A.equal(two.tip.price,131);A.equal(two.beyond(),140);
 const wait=run(rows);A.equal(wait.tip.price,131);
 const c=run([...rows,[118,119,113,114]]);
 A.deepEqual([c.tip.price,c.tip.k,c.lead.price,c.lead.bodies,c.tips.length],[140,8,140,0,1]);A.equal(c.beyond(),null);
 A.deepEqual(standing(c.log).map(e=>[role(e)||e.kind,e.at,e.price]),[['начало',3,89],['HH',11,140]]);
});
test('свечи телом за линией вершину не двигают: на третьей CONF, а не перенос',()=>{
 A.deepEqual(standing(run(rise).log).map(e=>[role(e)||e.kind,e.price]),[['начало',89],['HH',131],['HL',114]]);
});
test('ACT, 25.10.2025: слом без признанной вершины, два равных максимума, берётся последний',()=>{
 const c=run([[234300,237300,234300,237300],[237300,238800,236500,237700],[237900,239700,236800,238200],[238200,239100,234600,234600],[234700,235200,233700,234600],
  [234500,234900,233100,233300],[233300,238700,230200,235800],[235700,235800,233100,235400],[235400,236900,234000,236600],[236600,236700,234600,235300],
  [235400,239300,235100,238000],[238100,239700,236200,236400],[236300,236600,235700,236100],[236100,236200,233200,233300]]);
 A.equal(c.log.at(-1).kind,'слом');A.equal(c.base.k,11);A.equal(c.base.price,239700);
});

test('ложный пробой: только тень за линией, один раз на линию',()=>{
 const c=run([...rise.slice(0,8),[115,140,110,116],[116,141,110,117],[117,120,80,118]]);
 A.deepEqual(c.fakes,[{name:'CONF',k:8,side:1,line:131,from:5},{name:'BOS',k:10,side:-1,line:89,from:1}]);
 A.equal(run(rise).fakes.length,0);
});
test('свинг: средняя свеча строго дальше обеих соседних',()=>{
 A.deepEqual(swings([[0,5,6,4,5],[1,5,9,4,5],[2,5,8,3,5],[3,5,8,4,5]]),[{k:1,high:true},{k:2,high:false}]);
});
// Б3: слом раньше переноса. Спор жив, пока два пути не дали одно состояние, а не до следующего продолжения.
test('YGG, М15: спорный слом помнится после продолжения, пока пути не сойдутся',()=>{
 const rows=require('./lesson1.b3.json').свечи;
 for(const side of [1,-1]){
  const e=new Enot(),seen=new Set(),top=1e6;let split=0;
  rows.forEach(([o,h,l,c],i)=>{
   e.add(side>0?[i,o,h,l,c]:[i,top-o,top-l,top-h,top-c]);
   const s=e.say(),dirs=new Set(e.paths.all.map(x=>x.sure?x.direction():0));
   if(dirs.size>1){split++;A.equal(s.direction,0,i);A.match(s.doubt.join(),/сломов место линии|место линии слома/)}
   if(e.paths.rest.length)seen.add(!!e.main.guard?.short);
  });
  A.equal(split,18);A.deepEqual([...seen].sort(),[false,true]);A.equal(e.paths.rest.length,0);A.equal(e.paths.full,false);
 }
});
test('второй путь: линия на конце тени, сданный счёт не тронут, хвост ничего не меняет',()=>{
 const rows=[[92,95,90,94],[94,97,93,96],[96,100,95,99],[108,110,104,106],[106,108,102,104],[104,105,100,102],[95,98,86,88],[88,89,84,85],[102,114,98,105],[99,103,80,83]];
 const e=new Enot(),main=run(rows);rows.forEach((r,i)=>e.add([i,...r]));
 A.equal(e.main.guard.price,110);A.deepEqual(e.paths.rest.map(c=>[c.guard.price,c.guard.k,c.base.price]),[[114,8,114]]);
 A.deepEqual(e.main.log,main.log);A.equal(e.main.state(),main.state());A.equal(e.moved(),true);
});

// Для check.py: ряды свечей из stdin, ответы модуля в stdout. Режим: tasks (ответ в конце ряда) или steps (на каждой свече).
const {Count,Enot,role}=require('../../../screener/core/lesson1.js');
const line=x=>x&&[x.price,x.k];
const point=p=>p&&[p.one?p.k:null,p.price];
const move=m=>m.wait?m:m.edges?[m.type,m.edges]:[m.type,...['begin','end','pull'].map(k=>point(m[k]))];
const entry=e=>[role(e)||e.kind,e.at,e.price??null,e.k==null||!e.one?null:e.k,e.line??null];
for(const text of require('fs').readFileSync(0,'utf8').split('\n').filter(Boolean)){
 const {rows,mode,opt,cut}=JSON.parse(text);
 if(mode==='say'){                                            // что сказано на каждой свече и метки на свече cut
  const e=new Enot(),out=[];
  for(const r of rows){e.add(r);const s=e.say();out.push([s.direction,s.why,s.plain,s.agree]);}
  console.log(JSON.stringify(out));continue;
 }
 const c=new Count(opt),out=[];
 for(const r of rows){c.add(r);if(mode==='steps')out.push([c.sure?c.direction():null,c.side,line(c.lead),line(c.guard),c.log.length]);}
 console.log(JSON.stringify({steps:out,log:c.log.map(entry),move:move(c.move())}));
}

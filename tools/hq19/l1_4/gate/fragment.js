'use strict';
// node fragment.js points.json СВЕЧИ.json SUI_BTC.json КЭШ — большой фрагмент и последний откат раздельно. Меры фрагмента без порогов: ход к ширине, сдвиг верха и низа второй половины к ширине.
const fs=require('node:fs'),{execFileSync}=require('node:child_process'),L=require('../../../../screener/core/lesson1.js'),[P,Q,R]=process.argv.slice(2,5).map(f=>JSON.parse(fs.readFileSync(f))),dir=process.argv[5],T=Date.parse;
const load=(tf,ms)=>ms.flatMap(m=>execFileSync('unzip',['-p',dir+'/BTC-'+tf+'-'+m+'.zip'],{encoding:'utf8',maxBuffer:1e9}).split('\n').filter(l=>/^\d/.test(l)).map(l=>{const r=l.split(',').slice(0,5).map(Number);return [r[0],...r.slice(1).map(v=>Math.round(v*10))]}));
const cut=(rows,a,b)=>rows.filter(r=>r[0]>=T(a)&&r[0]<=T(b)),pc=v=>Math.round(100*v)+'%';
function show(name,author,rows){
 const H=Math.max(...rows.map(r=>r[2])),W=H-Math.min(...rows.map(r=>r[3])),m=rows.length>>1,a=rows.slice(0,m),b=rows.slice(m),hi=x=>Math.max(...x.map(r=>r[2])),lo=x=>Math.min(...x.map(r=>r[3]));
 const c=new L.Count();rows.forEach(r=>c.add(r));const g=c.legs.at(-1),mv=c.move();
 console.log(name,'| автор:',author,'| свечей',rows.length,'| ход/ширина',pc((rows.at(-1)[4]-rows[0][1])/W),'· верх сдвинут',pc((hi(b)-hi(a))/W),'· низ сдвинут',pc((lo(b)-lo(a))/W),'| последний откат Енота',g?pc(Math.abs(g.end.price-g.pull.price)/Math.abs(g.end.price-g.begin.price)):'нет','→',mv.type||'ждать: '+mv.wait);
}
show('02.3 слева, BTC 30м','классический',cut(Q['02.4 рост'],P['02.4 рост'].начало,P['02.4 рост'].конец));
show('02.3 в середине, BTC 2ч','боковик',cut(load('2h',['2023-03','2023-04']),'2023-03-19T10:00Z','2023-04-10T08:00Z'));
show('02.3 справа, BTC 30м','импульсный',cut(load('30m',['2023-03']),'2023-03-12T16:30Z','2023-03-14T18:00Z'));
show('02.5 BTC 8ч','снижение, тип не назван',cut(Q['02.5 снижение'],P['02.5 снижение'].начало,'2023-06-15T08:00Z'));
show('02.5 SUI 4ч','рост, тип не назван',cut(R.SUI4h,'2024-12-04','2025-01-13T08:00Z'));
show('Лекция BTC 1Д до HH 14.04','рост, «відкат 50%»',cut(R.BTC,'2021-01-22','2021-04-14'));

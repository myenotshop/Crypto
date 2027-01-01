'use strict';
// node types.js points.json СВЕЧИ.json SUI.json ПАПКА_КЭША — как автор назвал движение и что говорит Енот. Доля отката между соседними точками автора и тип по Еноту.
const fs=require('node:fs'),{execFileSync}=require('node:child_process'),L=require('../../../../screener/core/lesson1.js'),[P,Q,R]=process.argv.slice(2,5).map(f=>JSON.parse(fs.readFileSync(f))),dir=process.argv[5];
const pct=(a,b,c)=>Math.round(100*(b-c)/(b-a));
for(const [n,p] of Object.entries(P)){const v=p.точки.map(t=>t[2]),out=[];for(let i=2;i<v.length;i+=1)if((p.точки[i][0]==='HL'||p.точки[i][0]==='LH')&&i>=2)out.push(pct(v[i-2],v[i-1],v[i])+'%');console.log(n,'откаты по точкам автора:',out.join(', '))}
console.log('SUI 4ч откаты:',pct(3.335,4.9591,3.4915)+'%');
const load=(tf,ms)=>ms.flatMap(m=>execFileSync('unzip',['-p',dir+'/BTC-'+tf+'-'+m+'.zip'],{encoding:'utf8',maxBuffer:1e9}).split('\n').filter(l=>/^\d/.test(l)).map(l=>{const r=l.split(',').slice(0,5).map(Number);return [r[0],...r.slice(1).map(v=>Math.round(v*10))]}));
const run=(name,rows,a,b)=>{for(const from of [0,rows.findIndex(r=>r[0]>=a)]){const e=new L.Enot(),n={},part=rows.slice(from).filter(r=>r[0]<=b);let dirs={};
 for(const r of part){e.add(r);if(r[0]<a)continue;const m=e.main.move(),t=m.type||'ждать: '+m.wait;n[t]=(n[t]||0)+1;const d=e.main.sure?e.main.direction():0;dirs[d]=(dirs[d]||0)+1}
 console.log(name,from?'счёт с рисунка':'счёт с начала месяца раньше','· тип, свечей:',JSON.stringify(n),'· направление:',JSON.stringify(dirs))}};
run('02.3 боковик, BTC 2ч',load('2h',['2023-02','2023-03','2023-04']),Date.parse('2023-03-19T10:00Z'),Date.parse('2023-04-10T08:00Z'));
run('02.3 классический (он же 02.4 рост), BTC 30м',load('30m',['2023-04','2023-05']),Date.parse('2023-05-01T22:30Z'),Date.parse('2023-05-06T13:00Z'));
// 02.6: шесть правильных рисунков и два неправильных. Три свечи [O,H,L,C].
const S=(o,h,l,c)=>[0,o,h,l,c],shape={'High 1':[S(1,5,1,4),S(4,6,3,3),S(3,3.9,1,1)],'High 2':[S(1,5.5,1,4),S(4,7,2,3.5),S(3.5,5.5,1,1)],'High 3':[S(1,3.5,1,2.6),S(2.6,7,2.6,4.7),S(4.7,5.4,1,1)]};
for(const [n,r] of Object.entries(shape)){const low=r.map(([t,o,h,l,c])=>[t,10-o,10-l,10-h,10-c]);console.log('02.6',n,JSON.stringify(L.swings(r)),'зеркало Low',JSON.stringify(L.swings(low)))}
console.log('02.6 неправильный: две свечи',JSON.stringify(L.swings([S(1,6,1,5),S(5,6.1,1,1)])),'· равные края',JSON.stringify(L.swings([S(1,6,1,5),S(5,6,1,1),S(1,2,1,1.5)])));

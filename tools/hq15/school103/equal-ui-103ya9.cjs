'use strict';
// Test the actual patched mark() function, not the entire released application.
const A=require('node:assert/strict'),fs=require('node:fs'),P=require('node:path');
const {chromium}=require('playwright');
const [data,ref,dst]=process.argv.slice(2);
const read=(base,file)=>fs.readFileSync(P.join(base,file),'utf8');
const chart=read(dst,'chart.js'),structure=read(ref,'structure.js');
const render=chart.slice(chart.indexOf('function reviewReverse('),chart.indexOf('function show(symbol'));
A.ok(render.includes('function mark(){')&&render.includes('equalBars'));
function bars(file,stop){
 const d=JSON.parse(read(data,file));
 return d.t.slice(0,stop).map((t,i)=>[t*1000,d.o[i],d.h[i],d.l[i],d.c[i]]);
}
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM||'/usr/bin/chromium',headless:true});
 try {
  const page=await browser.newPage();
  page.on("pageerror",e=>console.error(e.message));
  await page.route('**/*',route=>route.abort());
  const ids=['Mode','Layer','Width','Back','Forward','Study','Neighbors','Wait','Note','Context'];
  await page.setContent(ids.map(id=>'<div id="'+id+'"></div>').join(''));
  await page.addScriptTag({content:structure+'\n'+render+`
  const el=id=>document.getElementById(id),root=document.body;
  const colors={},names={},money=p=>String(p),stamp=t=>new Date(t).toISOString().slice(11,16);
  const labels={setMarkers(){}},link={setData(){}},tell=()=>{},Market={next:t=>t+60000};
  const view={layer:true,mode:'all'},visible=()=>shown.rows;
  let shown,keptPoint=null,current=[],chosen=-1,digits=4;
  window.inspectCase=({rows,pick,mode})=>{
    el('Study').value=mode;
    shown={tf:'1m',rows};chosen=-1;keptPoint=null;current=[];
    mark();chosen=current.findIndex(m=>m.i===pick);mark();
    return ['Note','Wait','Context'].map(k=>el(k).textContent);
  };`});
  async function view(rows,pick,mode='structure'){
    return page.evaluate(arg=>window.inspectCase(arg),{rows,pick,mode});
  }
  const x=bars('olderXRP1m.json',2660);
  const edge=2534,known=2543;
  const stop=x.findIndex(r=>new Date(r[0]).toISOString().startsWith('2026-12-21T16:48'));
  A.ok(stop>known);
  const brief=await view(x.slice(0,known),edge);
  A.doesNotMatch(brief[0],/Равных экстремумов/);
  const at=await view(x.slice(0,known+1),edge);
  A.match(at[0],/Равных экстремумов к подтверждению 4.*15:30, 15:31, 15:34, 15:35/);
  A.doesNotMatch(at[0],/подтверждено ✓/);
  const ready=await view(x.slice(0,stop),edge);
  A.match(ready[1],/0.7458.*Начало линии без оценки/);
  A.match(ready[2],/BOS/);
  const swing=await view(x.slice(0,stop),edge,'swing');
  A.doesNotMatch(swing.join(' '),/Равных экстремумов|Начало линии без оценки/);
  A.deepEqual(await view(x.slice(0,known+1),edge),at);
  const late=await view(bars('LINK1m.json',7419),7341);
  A.match(late[0],/LL.*7.5/);
  A.doesNotMatch(late[0],/Равных экстремумов/);
  const seed=Array.from({length:24},(_,j)=>[80+j,82+j,79+j,81+j]);
  const series=seed.concat([[104,106,100,101],[101,106,99,100],[100,103,97,98],
                     [98,101,96,97],[97,100,95,96],[96,106,95,99]]);
  for(const mirror of [true,false]){
   const z=series.map(([o,h,l,c],i)=>[60000*i,...(mirror?[250-o,250-l,250-h,250-c]:[o,h,l,c])]);
   const at=await view(z.slice(0,29),24);
   A.match(at[0],/Равных экстремумов к подтверждению 2/);
   A.match(at[0],/00:24, 00:25/);
   A.equal((await view(z,24))[0],at[0]);
   const changed=z.map(r=>r.slice());
   changed[25][mirror?3:2]+=mirror?1:-1;
   const plain=await view(changed,24);
   A.doesNotMatch(plain[0],/Равных экстремумов/);
   A.match(plain[0],/подтверждено ✓/);
  }
  console.log('Chromium: mark(), XRP replay, Swing toggle, retest, synthetic and reflected checks passed');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});

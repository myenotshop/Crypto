'use strict';
const path=require('node:path'),{execFileSync}=require('node:child_process'),assert=require('node:assert/strict');
const core=path.resolve(process.env.ENOT_CORE||'source/screener/core');
const {Enot,standing,role}=require(path.join(core,'lesson1.js'));
const base=[[92,95,90,94],[94,97,93,96],[96,100,95,99],[108,110,104,106],[106,108,102,104],[104,105,100,102]];
const a9=base.concat([[108,114,105,107],[107,109,103,105],[105,106,101,103]]);
const conf=base.concat([[113,114,106,107],[112,113,103,105],[111,112,101,103]]);
const both=base.concat([[108,116,107,114],[114,119,112,118],[91,96,87,88],[90,94,84,85],[86,120,80,115]]);
const bos=both.slice(0,-1).concat([[86,120,80,105]]);
const b3tail=[[95,98,86,88],[88,89,84,85],[102,114,98,105],[99,103,80,83]];
const b3=base.concat(b3tail);
const rise=base.concat([[108,114,105,113],[113,116,111,115],[115,118,112,117],[122,124,118,120],[120,121,114,117],[117,118,110,114]]);
const b3sure=rise.concat([[101,102,96,98],[98,99,94,96],[110,128,107,112],[106,107,91,93]]);
const mirror=x=>x.map(([o,h,l,c])=>[200-o,200-l,200-h,200-c]);
const quiet=n=>Array.from({length:n},()=>[100,105,95,100]);
const long=base.concat(quiet(1015));
function eth(){
 const zip=process.env.ETH_ZIP||'../prices/ETHFIUSDT-15m-2026-11.zip';
 const csv=execFileSync('unzip',['-p',zip],{encoding:'utf8'}).split('\n').map(s=>s.split(','));
 const raw=csv.filter(r=>+r[0]>=1794211200000).slice(0,160).map(r=>[+r[0]/1000,...r.slice(1,5).map(x=>Math.round(+x*1e7))]);
 const digest=require('node:crypto').createHash('sha256').update(JSON.stringify(raw).replaceAll(',',', ')).digest('hex').slice(0,16);
 assert.equal(digest,'6470952d12fd649b');return raw.map(r=>r.slice(1).map(x=>x/1e7));
}
function run(rows,unit=1){
 const bot=new Enot(),c=bot.main;
 const snapshots=rows.map((r,i)=>{
   bot.add([i,...r.map(v=>Math.round(v*unit))]);
   return {at:i,...bot.say(),guard:c.guard?.price/unit||null,lead:c.lead?.price/unit||null,
     short:!!c.guard?.short,marks:standing(c.log).filter(role).map(e=>[role(e),e.k,e.at,e.price/unit]),
     events:c.log.filter(e=>e.line!==undefined).map(e=>[e.kind,e.from,e.at,e.line/unit])};
 });return {snapshots,c};
}
module.exports={core,base,a9,conf,both,bos,b3,rise,b3sure,mirror,quiet,long,eth,run};

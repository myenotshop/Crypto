'use strict';
// Synthetic-only parsing and end-to-end integration of the generated production HTML.
// node chart-retry-ows1180.cjs Enot-SYNTHETIC.html
const fs=require('node:fs'),vm=require('node:vm');
const {sim,NOW,tick}=require('./chart-backoff1173.cjs');
const text=fs.readFileSync(process.argv[2],'utf8');
const start=text.indexOf('function readRetryAfter(response){'),end=text.indexOf('\nconst requestPause=(()=>{',start);
if(start<0||end<0)throw Error('Parser anchors missing');
class Clock extends Date{static now(){return NOW}}
const parse=vm.runInNewContext(text.slice(start,end)+'\nreadRetryAfter',{Date:Clock});
const read=raw=>parse({headers:{get:k=>k==='Retry-After'?raw:null}});
let n=0,bad=0;const ck=(s,ok)=>{n++;if(!ok)bad++;console.log(ok?'PASS':'FAIL',s)};
const date=new Date(NOW+60000).toUTCString();
const invalid=['\u00a0','\u1680','\u2000','\u2007','\u2028','\u2029','\u202f','\u205f','\u3000','\ufeff','\r','\n','\v','\f','\u0000'];
(async()=>{
 // All byte values at both boundaries; only SP and HTAB are permitted OWS.
 for(let byte=0;byte<256;byte++){
  const c=String.fromCharCode(byte),valid=byte===9||byte===32;
  for(const [name,value] of [['delay','60'],['date',date]]){
   // Extra ASCII digits prefix/suffix are legitimate delay-seconds, not OWS; test their actual numeric result.
   const pre=name==='delay'&&byte>=48&&byte<=57?NOW+Number(c+value)*1000:valid?NOW+60000:null;
   const post=name==='delay'&&byte>=48&&byte<=57?NOW+Number(value+c)*1000:valid?NOW+60000:null;
   for(const [pos,input,want] of [['before',c+value,pre],['after',value+c,post]]){
    const r=read(input);ck(name+' byte '+byte+' '+pos,r.present&&r.target===want)
   }
  }
 }
 for(const x of invalid)for(const value of ['60',date])for(const inp of [x+value,value+x,' '+x+value+'\t']){
  const r=read(inp);ck('bad Unicode/control '+JSON.stringify(inp),r.present&&r.target===null)
 }
 for(const x of ['60','0060',' \t60\t ',date,'\t '+date+' \t']){
  const r=read(x);ck('valid OWS '+JSON.stringify(x),r.present&&r.target===NOW+60000)
 }
 ck('absent distinct',!read(null).present&&read(null).target===null);
 ck('OWS only invalid present',read(' \t ').present&&read(' \t ').target===null);
 const marker=h=>h.store.has('enot-radar-pause-v1:unknown');
 const stopped=h=>h.ids.swAuto.textContent==='Включить рынок';
 for(const code of [503,429,418])for(const ra of ['\u00a060','60\u00a0','\u00a0'+date,date+'\u00a0','\u202f60','\ufeff60','60\r\n']){
  const h=sim({code,ra});await tick();
  ck(code+' '+JSON.stringify(ra)+' sticky and no known time',marker(h)&&stopped(h)&&/срок.*неизвестен/i.test(h.ids.swStatus.textContent));
  h.mode(null);await h.advance(181000);await h.click('Refresh');ck(code+' '+JSON.stringify(ra)+' no GET after guessed deadline',h.calls.length===1);
  const peer=sim(null,h.store,NOW+181000);await tick();ck(code+' '+JSON.stringify(ra)+' reload blocked',peer.calls.length===0&&stopped(peer));
 }
 for(const code of [503,429,418]){
  const h=sim({code,ra:' \t60\t '});await tick();
  ck(code+' SP/HTAB normal valid',!marker(h)&&h.calls.length===1&&[...h.store.values()].some(v=>JSON.parse(v).until===NOW+(code===503?60000:120000)));
 }
 console.log((n-bad)+'/'+n);if(bad)process.exitCode=2
})().catch(e=>{console.error(e);process.exitCode=1});

'use strict';
const fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const code=['radar.js','history.js','feed.js','view.js','journal.js']
 .map(name=>fs.readFileSync(path.join(__dirname,name),'utf8')).join('\n');
const T=1700000040000,M=60000,key='enot-paper-v1';
function page(raw=null,at=T,storage=null,{bundle=false}={}){
 let now=at+2600,settings;
 const data=storage??new Map([[key,raw]]),els={},requested=[];
 const listeners={};
 const document={hidden:false,addEventListener(name,fn){(listeners[name]??=[]).push(fn)},
   dispatchEvent(e){for(const f of listeners[e.type]??[])f(e)},getElementById(id){
   return els[id]??={value:'',checkValidity:()=>true,classList:{toggle(){},add(){},remove(){}}};
 }};
 const localStorage={get length(){return data.size},key:i=>[...data.keys()][i]??null,
   removeItem:k=>data.delete(k),getItem:k=>data.get(k)??null,setItem:(k,v)=>data.set(k,v)};
 async function fetch(url){
   const u=new URL(url),route=u.pathname.split('/').at(-1);
   const {pairs,budget=1200,late=0,noQuote}=settings;
   let value,status=200;
   if(route==='time')value={serverTime:now};
   else if(route==='exchangeInfo')value={
     symbols:Object.keys(pairs).map(symbol=>({symbol,status:'TRADING',underlyingType:'COIN',contractType:'PERPETUAL',quoteAsset:'USDT'})),
     rateLimits:[{rateLimitType:'REQUEST_WEIGHT',interval:'MINUTE',intervalNum:1,limit:budget}]
   };
   else if(route==='bookTicker'){
     now+=late;
     value=Object.keys(pairs).filter(s=>s!==noQuote).map(symbol=>({symbol,time:now,bidPrice:'99.99',askPrice:'100.01'}));
   }else if(route==='klines'){
     const s=u.searchParams.get('symbol'),slope=pairs[s]??0,end=Number(u.searchParams.get('endTime'))+1;
     if(s!=='BTCUSDT')requested.push(s);
     if(slope==='error')status=500;
     value=Array.from({length:slope==='short'?94:95},(_,i)=>{
       const t=end-(95-i)*M;
       const px=s==='BTCUSDT'?undefined:settings.closes?.[(t+M-T)/M];
       return [t,0,0,0,String(px??(100+Math.max(0,i-79)*(Number(slope)||0))),0,t+M-1,'30000'];
     });
   }else throw Error(route);
   return {ok:status===200,status,json:async()=>value};
 }
 const ctx=vm.createContext({document,window:{addEventListener:document.addEventListener},localStorage,fetch,Date:class extends Date{static now(){return now}},
   setTimeout(fn,ms){if(ms>0&&ms<=100){now+=ms;fn()}},setInterval(){},clearTimeout(){},URL,AbortController});
 if(bundle){
   const html=fs.readFileSync(path.join(__dirname,'Enot-Radar.html'),'utf8');
   for(const [,script] of html.matchAll(/<script>([\s\S]*?)<\/script>/g))vm.runInContext(script,ctx);
 }else vm.runInContext(code,ctx);
 vm.runInContext("for(const id of Object.keys(fields))$(id).value=fields[id][1];$('mode').value='now';",ctx);
 function configure(pairs,options={},time=at){
   settings={pairs,...options};now=time+2600;requested.length=0;
 }
 return {els,requested,data,ctx,configure,async scan(pairs,options={},time=at){
   configure(pairs,options,time);
   await vm.runInContext('scan(new AbortController().signal)',ctx);
   return JSON.parse(data.get(key)).log.at(-1);
 }};
}

module.exports={page,T,M,key};

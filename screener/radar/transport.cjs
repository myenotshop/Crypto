'use strict';
// Only local paths. Separate observation concurrency avoids starving decision requests.
function createTransport(fetcher,{slots=3,timeout=1800,tries=3,pause=100,maxQueue=500}={}){
 let busy=0;const queue=[];
 const sleep=ms=>new Promise(resolve=>setTimeout(resolve,ms));
 async function run(kind,body){
   for(let n=1;;n++){
     try{
       const r=await fetcher('/api/bridge/'+kind,{method:'POST',headers:{'Content-Type':'application/json'},body,signal:AbortSignal.timeout(timeout)});
       if(r.status>=400&&r.status<500){let e={};try{e=await r.json()}catch{}throw Object.assign(Error(typeof e.error==='string'?e.error:'Запрос отклонён: '+r.status),{permanent:true,rejected:e.rejected===true,requestId:e.requestId});}
       if(!r.ok)throw Error('HTTP '+r.status);
       return await r.json();
     }catch(e){if(e.permanent||n>=tries)throw e;await sleep(pause*n)}
   }
 }
 function drain(){while(busy<slots&&queue.length){busy++;const f=queue.shift();f().finally(()=>{busy--;drain()})}}
 return (kind,payload)=>{
   if(!['select','observe','decide'].includes(kind))return Promise.reject(Error('Неизвестное действие'));
   const body=JSON.stringify(payload);
   if(kind!=='observe')return run(kind,body);
   if(queue.length>=maxQueue)return Promise.reject(Error('Очередь заполнена'));
   return new Promise((ok,no)=>{queue.push(()=>run(kind,body).then(ok,no));drain()});
 };
}
if(typeof module!=='undefined')module.exports={createTransport};

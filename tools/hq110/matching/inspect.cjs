'use strict';
// Опись по метаданным рисунков. Ни отсчётов цен, ни запусков ученика.
const fs=require('node:fs'),{families}=require('./match.cjs');
function utc(s){
 if(typeof s!=='string'||!/^\d{4}-\d\d-\d\dT\d\d:\d\dZ$/.test(s))return null;
 const t=Date.parse(s);
 return Number.isFinite(t)&&new Date(t).toISOString()===s.slice(0,-1)+':00.000Z'?t:null;
}
function inspect(docs){
 const windows=[],addresses=[],overlaps=[];
 const key2=new Set(),key3=new Set();
 for(const [id,d] of Object.entries(docs)){
  const start=utc(d.начало),end=utc(d.конец),asset=d.инструмент;
  const frame=/^([1-9]\d*)([mh])$/.exec(d.период);
  const step=frame&&Number(frame[1])*(frame[2]==='h'?3600000:60000);
  if(start===null||end===null||end<start||!Number.isSafeInteger(step)||(end-start)%step!==0||
     typeof d.перевёрнут!=='boolean'||!Array.isArray(d.точки))throw Error('Проверь границы и формат рисунка '+id);
  windows.push({id,asset,start,end,period:d.период,inverted:d.перевёрнут});
  const anchors=[];
  for(const [index,p] of d.точки.entries()){
   const [role,label,price,field4]=Array.isArray(p)?p:[];
   const t=utc(label),k=t===null?null:(t-start)/step;
   const ok=Number.isInteger(k)&&k>=0&&t<=end&&['HH','HL','LH','LL'].includes(role)&&Number.isFinite(price)&&price>0;
   const row={figure:id,index,role,label,price,field4,k:ok?k:null,knownAt:null};
   addresses.push(row);
   if(!ok)continue;
   key2.add(JSON.stringify([asset,t,price]));key3.add(JSON.stringify([asset,t,price,role]));
   anchors.push(row);
  }
  anchors.sort((a,b)=>a.k-b.k);
  for(let i=0;i<anchors.length;i++)for(let j=i+1;j<anchors.length&&anchors[j].k-anchors[i].k<=2;j++){
   const a=anchors[i],b=anchors[j];
   overlaps.push({figure:id,targets:[a.k,b.k],common:[Math.max(0,b.k-1),Math.min((end-start)/step,a.k+1)]});
  }
 }
 const groups=families(windows),rows=addresses.length;
 return {summary:{figures:windows.length,rows,distinctTimePrice:key2.size,distinctTimePriceRole:key3.size,
  unresolvedAddress:addresses.filter(r=>r.k===null).length,zero:addresses.filter(r=>r.k===0).length,
  unknownAvailability:rows,overlappingPairs:overlaps.length,groups:groups.length},
  windows,groups,overlaps,addresses};
}
module.exports={inspect};
if(require.main===module){
 const doc=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
 console.log(JSON.stringify(inspect(doc),null,2));
}

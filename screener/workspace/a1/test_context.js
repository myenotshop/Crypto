'use strict';
const assert=require('node:assert/strict'),{index,snapshot}=require('./context');
const M=900000,Z=Date.UTC(2025,4,18);
function series(base,tail){
  return [...Array.from({length:92},()=>[base,base,base,base,10*base,10,5*base]),...tail]
    .map((r,i)=>[Z+(i-96)*M,...r]);
}
const a=series(100,[
 [100,102,99,101,2010,20,1200],[101,103,100,102,3045,30,1500],[102,102,100,101,2020,20,800],[101,104,101,104,4120,40,3000],[104,105,103,104,1040,10,500],[104.5,106,104,106,2100,20,1500],[106,106,104,105,3150,30,1000],[105,108,105,107,4260,40,3000],[107,110,107,109,5430,50,4000],[109,200,50,150,120000,1000,100000]]);
const b=series(100000,[
 [100000,100300,99900,100200,2002000,20,1100000],[100200,100400,100100,100100,2004000,20,900000],[100100,100200,99700,99800,2999400,30,1000000],[99800,100500,99800,100400,4008000,40,2500000],[100400,100600,100200,100500,1004000,10,600000],[100450,100500,100000,100100,2004000,20,800000],[100100,100900,100100,100800,3015000,30,2000000],[100800,101000,100600,100700,2016000,20,1000000],[100700,101300,100700,101200,4040000,40,3000000],[101200,150000,50000,60000,90000000,1000,1000000]]);
const calc=(i,x=a,y=b)=>snapshot(index(x),index(y),Z+i*M);
const round=x=>x==null?null:+x.toFixed(6);
for(const [i,expected] of [
 [0,[4,11195,1805,100.189320,.4,11013400,-13400,100013.009709,3.6]],
 [1,[2.970297,10225,1375,104,.299401,10015400,-15400,100400,2.670896]],
 [5,[4.306220,14940,4060,106.533333,.746640,11075000,2525000,100658.333333,3.559580]]]){
 const s=calc(i),out=[...Object.values(s.coin),...Object.values(s.btc),s.spread].map(round);
 assert.deepEqual(out,expected);console.log(i,out.join(' '));
 const closed=r=>r[0]<Z+i*M;
 assert.deepEqual(calc(i,a.filter(closed),b.filter(closed)),s);
}
for(const [i,gap,hour,day] of [[5,2,false,false],[5,1,false,false],[5,4,false,false],[5,0,true,false],[1,-1,false,true],[0,-56,true,false]]){
 const ref=calc(i),s=calc(i,a,b.filter(r=>r[0]!==Z+gap*M));
 assert.deepEqual(s.coin,ref.coin);
 for(const k of ['change','turnover','delta'])assert.equal(s.btc[k],hour?ref.btc[k]:null);
 assert.equal(s.spread,hour?ref.spread:null);
 assert.equal(s.btc.vwap,day?ref.btc.vwap:null);
 console.log(i,gap,s.btc.change!==null,s.btc.vwap!==null,round(s.spread));
}
const zero=calc(1,a.map(r=>r[0]===Z?[Z,104,104,104,104,0,0,0]:r));
assert.deepEqual(Object.values(zero.coin).map(round),[2.970297,9185,1415,null]);
assert.equal(calc(5,a,[...b,b[100]]).spread,null);
assert.equal(calc(5,a,[]).btc.delta,null);
assert.equal(calc(5,a,a).spread,0);
assert.throws(()=>snapshot(index(a),index(b),Z+1));
console.log('OK, gaps, midnight, future, duplicates, zero and alignment');

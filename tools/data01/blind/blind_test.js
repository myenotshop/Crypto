// Blind: expectations only from rules/WEEKS.md. Output field names were learnt by running study(), source unread.
const {study}=require('./bt/screener/core/backtest.js');
const V={tf:'1h',width:1},DAY=86400000,W=7*DAY,M15=900000,T0=1704067200000;
let s=1;const R=()=>{s=(s*1103515245+12345)%2147483648;return s/2147483648};
const coin=(sym,a,b,flat)=>{let p=100,o=[];for(let t=a;t<b;t+=M15){const c=flat?p:p*(1+(R()-.5)*.01),h=Math.max(p,c)*(1+(flat?0:R()*.002)),l=Math.min(p,c)*(1-(flat?0:R()*.002));o.push([t,p,h,l,c,1000*(1+(flat?0:R()*3))]);p=c}return{symbol:sym,rows:o,funding:[]}};
const near=(a,b,e=1e-9)=>typeof a=='number'&&typeof b=='number'?Math.abs(a-b)<=e:a&&b&&typeof a=='object'&&typeof b=='object'?Object.keys(a).length===Object.keys(b).length&&Object.keys(a).every(k=>near(a[k],b[k],e)):a===b;
let n=0,fail={},ok={};const note=(k,c,i)=>{n++;(c?ok:fail)[k]=((c?ok:fail)[k]||0)+1;if(!c&&fail[k]<4)console.log('BAD',k,JSON.stringify(i))};
for(let q=0;q<60;q++){s=q*7919+1;
 const days=40+Math.floor(R()*50),E=T0+days*DAY,k=2+q%3,sets=[];
 for(let i=0;i<k;i++){const a=i==k-1?T0:T0+Math.floor(R()*20)*DAY+(q%2?Math.floor(R()*24)*3600000:0),b=i==0?E:E-Math.floor(R()*10)*DAY;sets.push(coin('ABCD'[i],a,b))}
 const start=Math.min(...sets.map(x=>x.rows[0][0])),end=Math.max(...sets.map(x=>x.rows.at(-1)[0]+M15));
 const r=study(V,sets);
 for(const p of [[...sets].reverse(),[...sets.slice(1),sets[0]]]){const z=study(V,p);for(const f of Object.keys(r))note('order:'+f,near(r[f],z[f],1e-7),[q,f,r[f],z[f]])}
 note('curve-last=sum',Math.abs(r.curve.at(-1)-r.netR*r.trades)<.0051,[q,r.curve.at(-1),r.netR*r.trades]);
 note('totalR=sum',Math.abs(r.totalR-r.netR*r.trades)<1e-6,[q]);
 note('weeks-count',r.curve.length===Math.ceil((end-start)/W),[q,r.curve.length,(end-start)/W]);
 // additivity with a flat (tradeless) coin that pins the shared window
 const flat=coin('ZFLAT',start,end,true),parts=sets.map(c=>study(V,[flat,c]));
 const f0=study(V,[...sets,flat]);note('flat-neutral',near(f0.curve,r.curve,.0101)&&near(f0.halves,r.halves,1e-9),[q,f0.curve,r.curve,f0.halves,r.halves]);
 note('curve-additive',r.curve.every((c,i)=>Math.abs(c-parts.reduce((a,p)=>a+(p.curve[i]??0),0))<.0051*(k+1)),[q,r.curve,parts.map(p=>p.curve)]);
 let h=[0,0],m=[0,0],good=true;for(const p of parts){const[a,b]=p.halves;if(!p.trades)continue;if(a==null||b==null||a===b||isNaN(a)||isNaN(b)){good=false;break}const x=(p.netR-b)*p.trades/(a-b);if(Math.abs(x-Math.round(x))>1e-5)good=false;h[0]+=a*x;m[0]+=x;h[1]+=b*(p.trades-x);m[1]+=p.trades-x}
 if(good)note('halves-additive',Math.abs(h[0]/m[0]-r.halves[0])<1e-6&&Math.abs(h[1]/m[1]-r.halves[1])<1e-6,[q,h,m,r.halves]);
}
console.log('checks',n,'ok',ok,'fail',fail);

'use strict';
// Учебный мир для проверок keeper.js: рынок, журнал в памяти, часы, счётчик и сон. Общий для keeper.test.js и lag.test.js.
const Keeper=require('./keeper.js'),{market}=require('./lesson.cjs');
const H=36e5,T0=Date.UTC(2026,0,5),START=T0+300*H,own={id:'d1',role:'owner'},two={id:'d2',role:'owner'},eye={id:'d3',role:'view'};
function world(seed=7,{at=START+20*60000,source='учёба',engine='e1',tf='1h'}={}){
 const m=market(seed,T0,900*60);m.now=at;
 const f={text:'',full:0,noread:false,read(){if(f.noread)throw Error('EIO');return f.text},size:()=>Buffer.byteLength(f.text),
  cut(n){if(f.full)throw Error('ENOSPC');f.text=Buffer.from(f.text).subarray(0,n).toString()},
  append(t){if(f.full){if(f.full===2)f.text+=t.slice(0,20);throw Error('ENOSPC')}f.text+=t}};
 const w={m,f,k:null,ids:0,skew:0,slept:0,open(more={}){return w.k=Keeper.open({io:f,get:m.get,local:()=>m.now+w.skew,mono:()=>m.now+.25-w.slept,engine,source,plan:{symbol:'BTCUSDT',tf,risk:.01},...more})},
  async go(ms,step=15000){for(const end=m.now+ms;m.now<end;){m.now=Math.min(end,m.now+step);await w.k.look()}return w.k.view()},
  // До появления сделки: plan или pos.
  async until(ok,max=300*H){for(const end=m.now+max;m.now<end;){m.now+=30000;await w.k.look();if(ok(w.k.view()))return w.k.view()}throw Error('Не дождались.')},
  send(who,action,more={}){const v=w.k.view();return w.k.command(who,{id:'command-'+ ++w.ids,account:v.account,action,at:v.now,...(action==='close'?{deal:v.deal,version:v.version}:action==='resume'?{version:v.modeVersion}:{}),...more})},
  log:()=>f.text.split('\n').slice(0,-1).map(x=>JSON.parse(x.slice(17)))};
 w.open();return w;
}
const has=v=>!!v.holding&&v.deal!==null;
module.exports={H,T0,START,own,two,eye,world,has};

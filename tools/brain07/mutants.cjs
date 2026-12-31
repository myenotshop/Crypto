// node mutants.cjs ПАПКА_ЕНОТА — нарочные поломки drift.js. Сначала проверяет целый код.
const fs=require('fs'),path=require('path'),os=require('os'),{spawnSync}=require('child_process');
const C=process.argv[2],src=fs.readFileSync(C+'/drift.js','utf8');
const M=[['TOP=3','TOP=2'],['FLOOR=-3','FLOOR=-1'],['NEED=20','NEED=10'],['YEAR=365*864e5','YEAR=3650*864e5'],['1/SIZES.length','1'],['side>0?TOP-m:m-FLOOR','TOP-m'],['Math.min(s,1/(ids.length*worst))','s'],['ids.length*worst','worst'],
['Math.max(0,free[k]-x*worst*ids.length)','free[k]-x*worst'],['side*(m-r)','(m-r)'],['worst+side','side'],
["typeof x.id!=='string'||ids.has(x.id)","typeof x.id!=='string'"],["typeof x.id!=='string'||",''],['!Number.isSafeInteger(x.opened)||',''],['&&x.closed>x.opened',''],['&&x.closed>x.opened','&&x.closed>=x.opened'],['Number.isFinite(x.r)&&',''],
['||x.opened>now',''],['&&x.closed<=now',''],['x.closed<=now','x.closed<now'],['a.id<b.id?-1:1','0'],['sort((a,b)=>a[0]-b[0])','slice()'],['low>0&&',''],['low>0','low>=0'],['mu>=low&&',''],
['x.opened<from||',''],['x.opened<from','x.opened<=from'],['if(x.r>TOP)over=true;',''],['!over&&',''],['x.r<FLOOR||',''],['||x.r>TOP',''],['!Number.isSafeInteger(from)||',''],['||Number.isNaN(now)',''],["typeof now!=='number'||",''],['back||over','back'],['need=NEED,','need=5,'],['back=null;hold=','hold='],['b:bettor(-1,mu/2)}];peak','b:bettor(-1,mu)}];peak'],
['t>=hold.at(-1).at+YEAR','false'],['hold=[hold.at(-1),{','hold=[...hold,{'],['if(!back)age(t);',''],
['if(x.r<FLOOR||x.r>TOP)broken=true;',''],['against.worth()>=need){turns','against.worth()>=NEED){turns'],['against.worth()>=need){turns','against.worth()>need*2){turns'],["back=bettor(-1,mu/2);peak","back=bettor(-1,mu);peak"],['!broken&&back.worth()>=need','back.worth()>=need'],['back.worth()>=need','back.worth()>=1.5'],['need*=2;',''],['need*=2','need*=4'],
['start(t)}','back=null}'],['if(!back&&now<Infinity)age(now);',''],["!broken&&hold[0].b.worth()>=NEED?'holds'","hold[0].b.worth()>=NEED?'holds'"],["hold[0].b.worth()>=NEED?'holds'","hold.at(-1).b.worth()>=NEED?'holds'"],["hold[0].b.worth()>=NEED?'holds'","hold[0].b.worth()>=1?'holds'"],["?'holds':'unknown'","?'holds':'holds'"],
['e.open.length;','1;'],['seen++;waiting--;','seen++;'],['held===null&&!broken&&','held===null&&'],[')held=t;',')held=0;'],['for(const h of hold)h.b.open(ids)','hold[0].b.open(ids)'],
["waiting+=e.open.length;\n  if(back)back.open(ids);else{against.open(ids);for(const h of hold)h.b.open(ids)}\n  for(const x of e.close){","WAIT"]];
M.push(['against=bettor(1,mu)','against=bettor(1,mu/2)']);M.unshift(['TOP=3','TOP=3']);let n=0;for(const [a,b] of M){if(b==='WAIT')continue;if(!src.includes(a)){console.log('НЕТ МЕСТА',a);continue}
 const d=fs.mkdtempSync(os.tmpdir()+'/m-');for(const f of ['drift.test.js','backtest.js','market.js','trade.js'])fs.copyFileSync(C+'/'+f,d+'/'+f);fs.writeFileSync(d+'/drift.js',src.replace(a,()=>b));
 const p=spawnSync('node',['--test','drift.test.js'],{cwd:d,timeout:20000});if(a===b){if(p.status){console.log('ТЕСТЫ НЕ ПРОХОДЯТ БЕЗ ПОРЧИ');process.exit(1)}continue}if(p.status)n++;else console.log('ПРОПУЩЕНА',a,'=>',b);fs.rmSync(d,{recursive:true})}
console.log(n,'из',M.length-2);

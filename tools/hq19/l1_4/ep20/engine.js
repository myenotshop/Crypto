// node engine.js ПАПКА_ЦЕН — что рабочий счёт говорит на том же отрезке и когда. Дата: закрытие дневной свечи, UTC.
const L=require('../../../../screener/core/lesson1.js'),{execFileSync}=require('child_process'),{Whole,deep}=require('../source/variants.js');
const R=['2023-09','2023-10','2023-11','2023-12','2024-01','2024-02','2024-03'].flatMap(m=>execFileSync('unzip',['-p',process.argv[2]+'/BTC-1d-'+m+'.zip'],{encoding:'utf8'}).split('\n').filter(l=>/^\d/.test(l)).map(l=>{const r=l.split(',').slice(0,5).map(Number);return [r[0],...r.slice(1).map(v=>Math.round(v*10))]}));
const d=t=>new Date(t+864e5).toISOString().slice(0,10);
for(const [n,C] of [['рабочее',Whole],['с откатом 0,5',deep(.5)]]){const c=new C();let last='';console.log(n);for(const r of R){c.add(r);const m=c.move(),k=(m.type||'ждать '+m.wait)+(m.part?' '+m.part.toFixed(1)+'% от '+m.begin.price/10+'→'+m.end.price/10+'→'+m.pull.price/10:'');if(k!==last&&d(r[0])>='2024-01-10')console.log('  ',d(r[0]),k);last=k}}

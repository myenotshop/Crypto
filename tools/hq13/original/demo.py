"""Generate an offline illustrated exercise. Only built-in synthetic data."""
import json
import sys

from hyp01 import load_core
from radar import read_radar


def sample(k, pulse=-30, direction=1):
    # Identical last 30 minutes for FIRST and an upward REPEAT.
    T, u = 2*k.DAY, k.UNIT
    for i in range(-1795, 0):
        high_volume = i >= -5 or (pulse is not None and pulse-5 <= i < pulse)
        q = 20000 if high_volume else 10000
        o = 100*u - (direction*u if i <= -31 else 0)
        c = 100*u if i == -31 else o
        if i == -1:
            c += direction*u//10
        bar = o, max(o,c)+u//100, min(o,c)-u//100, c, q*u
        yield T+i*k.MIN, T+(i+1)*k.MIN, bar


def delay(s, index, extra):
    t, a, row = s[index]
    s[index] = t, a+extra, row


def cases(k):
    at = 2*k.DAY
    for pulse, direction in [(-30,1), (-30,-1), (None,1), (-5,1)]:
        for lag in (0,1,300001,1800001):
            s = list(sample(k, pulse, direction))
            delay(s,-31,lag)
            r = read_radar(k, s, at)
            groups = [s[i:i+5] for i in range(len(s)-60,len(s),5)]
            yield dict(label=r.verdict, past=r.reconstructed[0],
                       reason=r.reason, missed=[(x-at)//k.MIN for x in r.missed_closes],
                       volume=[sum(v[2][4] for v in g)//(1000*k.UNIT) for g in groups],
                       price=[g[-1][2][3]/k.UNIT for g in groups])


PAGE = """<!doctype html>
<html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Енот · Радар на закрытии M5</title>
<style>
*{box-sizing:border-box}body{background:#0e151d;color:#f1f6fa;margin:0;font:16px/1.5 system-ui,sans-serif}
main{max-width:960px;margin:auto;padding:30px 22px}header,.row{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}
header{color:#6be4c2;font:bold 14px monospace;letter-spacing:.09em}small,footer,p{color:#adc0d2}
h1{font-size:clamp(26px,4.8vw,42px);letter-spacing:-.04em;line-height:1.13;margin:27px 0 10px}
p{margin:6px 0 20px}section{background:#151f2b;border:1px solid #2c3b4c;border-radius:18px;padding:20px;margin:14px 0}
select,button{border:1px solid #405267;font:inherit;border-radius:9px;padding:9px 12px;background:#172534;color:#edf4fa;cursor:pointer}
button[aria-pressed=true]{background:#70e0c5;border-color:#70e0c5;color:#0a2525;font-weight:650}
button:hover,select:hover{border-color:#70e0c5}.buttons{display:flex;gap:7px;flex-wrap:wrap}
select{max-width:100%}svg{width:100%;display:block;margin:12px 0 2px}svg text{font:15px monospace;fill:#a5bdd3}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin:15px 0}.grid>div{padding:17px 20px;background:#192735;border-radius:13px}
b{font-size:clamp(21px,3vw,28px);display:block;line-height:1.2;margin:7px 0}#live{color:#70e0c5}
#why{color:#e1eaf2;margin:0}footer{font-size:13px;margin:16px 3px}.key{color:#70e0c5}.amber{color:#fbc677}
@media(max-width:610px){main{padding:18px 12px}section{padding:14px}.grid{grid-template-columns:1fr;gap:8px}
button,select{font-size:14px}.grid>div{padding:12px 15px}svg text{font-size:20px}small{font-size:13px}}
</style>
<main><header><span>ЕНОТ / РАЗВЕДЧИК</span><span>РАДАР · M5</span></header>
<h1>Что радар знал на закрытии?</h1>
<p>Попробуй задержать одну минутную свечу. Цена и объём в полном архиве останутся прежними.</p>
<section><div class="row"><label for="scenario">Сценарий</label><select id="scenario">
<option>Повтор после пробоя вверх</option><option>Повтор после пробоя вниз</option>
<option>Первый всплеск за 6 часов</option><option>Два всплеска подряд</option></select></div>
<div class="row" style="margin-top:20px"><small><span class="key">●</span> Цена закрытия &nbsp; ▮ Оборот, тыс. USDT</small><small>Полный архив · минуты до решения</small></div>
<svg id="chart" viewBox="0 0 760 218" role="img" aria-label="Цена закрытия и оборот каждого пятиминутного интервала"></svg>
<small class="amber">Выделена свеча M5 за 30 минут до решения. Меняем время прихода её последней минуты.</small></section>
<section><div class="row"><span>Задержка доставки</span><div class="buttons" id="buttons">
<button>Вовремя</button><button>+1 мс</button><button>+5 мин 1 мс</button><button>+30 мин 1 мс</button></div></div>
<div aria-live="polite"><div class="grid"><div><small>По данным к моменту решения</small><b id="past"></b></div>
<div><small>С учётом прошлых сроков</small><b id="live"></b></div></div><p id="why"></p></div></section>
<footer>Учебный стенд HYP01-R · 16 расчётов на искусственных данных. Для сравнения нужны 71 предыдущее закрытие M5 и текущее. На каждом сроке учитываются только поступившие к нему минуты за сутки. В этом эксперименте допуска на задержку нет. Высота линии цены нормирована по минимуму и максимуму выбранного примера. Результат относится к качеству данных и не задаёт вход в сделку.</footer>
</main>
<script>
const data=DATA_HERE, by=id=>document.getElementById(id), sel=by('scenario'), buttons=[...document.querySelectorAll('button')];
const labels={FIRST:'Первый всплеск',REPEAT:'Повтор',CLUSTER:'Серия без паузы',UNKNOWN:'Недостаточно данных'};
let chosen=1;
function render(){
 let d=data[sel.selectedIndex*4+chosen];
 buttons.forEach((el,i)=>el.setAttribute('aria-pressed',String(i===chosen)));
 by('past').textContent=labels[d.past];by('live').textContent=labels[d.label];
 by('live').style.color=d.label==='UNKNOWN'?'#fbc677':'#70e0c5';
 by('why').textContent=d.missed.length?'Неполные данные на закрытиях M5 — '+d.missed.length+' ('+d.missed.join(', ')+' мин). К моменту решения свеча уже пришла, но восстановленный сигнал нельзя засчитать как своевременный.':
 chosen===3?'К моменту решения эта минута ещё не поступила. Даже текущая проверка суточного оборота неполна. График выше показывает архив после дозагрузки.':
 ['Оба всплеска были видны вовремя. После паузы вырос оборот, цена продолжила движение вверх.','Оба всплеска были видны вовремя. После паузы вырос оборот, цена продолжила движение вниз.','Все прошлые закрытия проверены. Внутри шестичасового окна более раннего всплеска нет.','Всплески идут подряд. Между ними не было тихой пятиминутки.'][sel.selectedIndex];
 let x=i=>32+60*i, lo=Math.min(...d.price), hi=Math.max(...d.price), y=v=>20+66*(hi-v)/(hi-lo);
 let str='<rect x="364" y="2" width="56" height="179" rx="7" fill="#fbc677" opacity=".13"/>';
 for(let h of [20,86,180])str+='<path stroke="#33455a" d="M8 '+h+' H752"/>';
 d.volume.forEach((v,i)=>{let color=i===6?'#fbc677':v>=100?'#64b9f6':'#48647e';
 str+='<rect x="'+(x(i)-17)+'" y="'+(180-v*.67)+'" width="34" height="'+v*.67+'" rx="3" fill="'+color+'"/>';
 if(i%3===0||i===11)str+='<text x="'+x(i)+'" y="208" text-anchor="middle">'+(i===11?'0':(i-11)*5)+'</text>';
 if(v>=100||i===6)str+='<text x="'+x(i)+'" y="'+(175-v*.67)+'" text-anchor="middle">'+v+'</text>';});
 str+='<polyline fill="none" stroke="#70e0c5" stroke-width="3" points="'+d.price.map((v,i)=>x(i)+','+y(v)).join(' ')+'"/>';
 d.price.forEach((v,i)=>str+='<circle cx="'+x(i)+'" cy="'+y(v)+'" r="4" fill="#70e0c5"/>');
 by('chart').innerHTML=str;
}
buttons.forEach((b,i)=>b.onclick=()=>{chosen=i;render()});sel.onchange=render;render();
</script></html>"""

if __name__ == "__main__":
    print(PAGE.replace("DATA_HERE",json.dumps(list(cases(load_core(sys.argv[1]))))))

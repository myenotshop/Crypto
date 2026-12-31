"""Add frozen IANA labels to an exported UI02 classroom replay. Read-only source."""
from datetime import datetime, timezone, timedelta
from pathlib import Path
from io import BytesIO
from zoneinfo import ZoneInfo,TZPATH
from hashlib import sha256
import json,sys
ZONES={'Europe/Kyiv':'Киев','UTC':'UTC','Europe/London':'Лондон','America/New_York':'Нью-Йорк','Europe/Berlin':'Франкфурт','Asia/Tokyo':'Токио'}
FIELDS={'priceTime':'Событие','received':'Цена получена','verified':'Проверена','at':'Снимок','decision':'Решение'}
EPOCH=datetime(1970,1,1,tzinfo=timezone.utc)
def instant(ms):
    if type(ms)!=int or not 946684800000<=ms<4102444800000:
        raise ValueError('UI02 expects Unix milliseconds in 2000–2099')
    return EPOCH+timedelta(milliseconds=ms)
def zone(key):
    for root in TZPATH:
        path=Path(root)/key
        if path.is_file():
            raw=path.read_bytes()
            return ZoneInfo.from_file(BytesIO(raw),key=key),sha256(raw).hexdigest()
    raise ValueError('missing zone file '+key)
def label(t,z):
    return t.astimezone(z).isoformat(timespec='milliseconds').replace('T',' ')
def snapshot(plan):
    if plan.get('source')!='fixture-m1-count-v1':raise ValueError('UI02 fixture only')
    stamps=[instant(plan.get(k)) for k in FIELDS]
    if stamps!=sorted(stamps):raise ValueError('time order')
    data={}
    for key in ZONES:
        z,pin=zone(key)
        data[key]=dict(times=[label(t,z) for t in stamps],offset=[int(t.astimezone(z).utcoffset().total_seconds()//60) for t in stamps],tzif=pin)
    return data
def render(html,plan):
    clocks=snapshot(plan)
    if html.count('<script>')!=1 or '/*EPISODE*/null' in html:raise ValueError('expected exported UI02')
    embedded=json.JSONDecoder().raw_decode(html.split('const data=',1)[1])[0]
    if embedded['plan']!=plan:raise ValueError('wrong episode')
    def insert(mark,value):
        nonlocal html
        if html.count(mark)!=1:raise ValueError('unexpected template')
        html=html.replace(mark,value+mark)
    insert('</style>',"""
.schooltime{display:flex;flex-wrap:wrap;align-items:center;gap:6px 12px;margin:12px 0;color:#bccee1;font-size:13px}
.schooltime select{color:#edf3fa;background:#1c2b3c;border:1px solid #476078;border-radius:6px;padding:6px;font:inherit;max-width:100%}
#decisionLabel{color:#77eacc;overflow-wrap:anywhere}
#zoneLog{display:grid;gap:6px;padding:10px 0}
#zoneLog div{display:flex;flex-wrap:wrap;justify-content:space-between;gap:3px 10px;font-size:13px}
#zoneLog b{font-weight:500;overflow-wrap:anywhere}
""")
    options=''.join(f'<option value="{k}">{v}</option>' for k,v in ZONES.items())
    insert('<svg id="chart"',f'<div class="schooltime"><label for="schoolZone">Часовой пояс</label><select id="schoolZone">{options}</select><span id="decisionLabel" aria-live="polite"></span></div>')
    insert('<ol id="history">','<div id="zoneLog"></div><p id="zoneInfo" class="sub"></p>')
    insert('const key=',"""
const schoolClocks="""+json.dumps(clocks)+""";
const fields="""+json.dumps(list(FIELDS.values()),ensure_ascii=False)+""";
const sourceMs=[p.priceTime,p.received,p.verified,p.at,p.decision];
for(const z of Object.values(schoolClocks)){
 sourceMs.forEach((ms,i)=>{
   const minutes=z.offset[i],a=Math.abs(minutes);
   const suffix=(minutes<0?'-':'+')+String(Math.floor(a/60)).padStart(2,'0')+':'+String(a%60).padStart(2,'0');
   const expected=new Date(ms+minutes*60000).toISOString().slice(0,-1).replace('T',' ')+suffix;
   if(!Number.isInteger(minutes)||a>840||z.times[i]!==expected){
     $('decisionLabel').textContent='Время не совпадает с журналом. Повтор остановлен.';
     throw Error('clock mismatch');
   }
 });
}
function showClock(){
 const zone=$('schoolZone').value||'Europe/Kyiv';
 const z=schoolClocks[zone];
 $('decisionLabel').textContent='Решение · '+z.times[4];
 $('zoneLog').innerHTML=fields.map((k,i)=>'<div><span>'+k+'</span><b>'+z.times[i]+'</b></div>').join('');
 $('zoneInfo').textContent='Показ · '+zone+' · исходная шкала UTC, мс · учебные данные';
}
$('schoolZone').onchange=showClock;showClock();
""")
    return html
if __name__=='__main__':
    src,plan,dest=map(Path,sys.argv[1:])
    result=render(src.read_text(),json.loads(plan.read_bytes()))
    with dest.open('x',encoding='utf8') as f:f.write(result)

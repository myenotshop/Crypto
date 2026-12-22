"""Reconstruct only closed pre-signal Binance USD-M candles for pilot.csv."""
import csv,json,re,time
from datetime import datetime,timezone
from urllib.parse import urlencode
from urllib.request import urlopen
from urllib.error import HTTPError
from collect import BASE,table

def candles(symbol,tf,stamp,get=urlopen):
    if not re.fullmatch('[A-Z0-9]{1,24}USDT',symbol):raise ValueError('symbol')
    step={'1m':1,'5m':5,'15m':15,'1h':60,'4h':240}[tf]*60000
    dt=datetime.fromisoformat(stamp)
    if not dt.tzinfo:raise ValueError('UTC')
    cutoff=int(dt.timestamp()*1000)
    end=cutoff//step*step-1
    url='https://fapi.binance.com/fapi/v1/klines?'+urlencode(dict(symbol=symbol,interval=tf,endTime=end,limit=100))
    with get(url,timeout=18) as f:rows=json.load(f)
    if not isinstance(rows,list):raise ValueError('response')
    rows=[r for r in rows if int(r[6])<=end and int(r[0])+step-1==int(r[6])]
    if not rows or int(rows[-1][6])!=end:raise ValueError('no closed bar')
    if any(int(y[0])-int(x[0])!=step for x,y in zip(rows,rows[1:])):raise ValueError('gap')
    return rows
def render(rows,title):
    data=[[float(v) for v in r[1:5]] for r in rows]
    low=min(r[2] for r in data);hi=max(r[1] for r in data)
    def y(v):return 405-340*(v-low)/max(hi-low,1e-14)
    svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1180 490" font-family="sans-serif">',
        '<rect width="100%" height="100%" fill="#101d2c"/>',
        f'<text x="32" y="32" fill="white" font-size="20">{title}</text>']
    for k in range(6):
        v=low+(hi-low)*k/5
        svg.append(f'<path d="M30 {y(v)}h1010" stroke="#293d52"/><text x="1050" y="{y(v)+5}" fill="#ddd">{v:.8g}</text>')
    for i,(op,h,l,cl) in enumerate(data):
        x=35+i*10;color='#35dabb' if cl>=op else '#ff7981'
        svg.append(f'<path d="M{x} {y(h)}V{y(l)}" stroke="{color}"/><rect x="{x-3}" y="{min(y(op),y(cl))}" width="6" height="{max(1,abs(y(op)-y(cl)))}" fill="{color}"/>')
        if i%20==0:
            label=datetime.fromtimestamp(rows[i][0]/1000,timezone.utc).strftime('%d.%m %H:%M')
            svg.append(f'<text x="{x}" y="430" fill="#ccd">{label}</text>')
    svg.append('<text x="32" y="467" fill="#98acbf">Binance USD-M · реконструкция · UTC · только закрытые свечи до отметки сигнала · без стакана</text></svg>')
    return ''.join(svg)
def main():
    data=BASE/'data';dest=data/'blind'
    if not (data/'pilot.csv').exists():print('Сначала нужен data/pilot.csv');return
    dest.mkdir(exist_ok=True);results=[]
    with (data/'pilot.csv').open(encoding='utf-8-sig') as f:pilot=list(csv.reader(f,delimiter=';'))[1:11]
    for uid,sym,_,stamp in pilot:
        if not re.fullmatch('[0-9a-f]{32}',uid) or not stamp:
            results.append([uid,sym,'','нет времени или ID']);continue
        for tf in ('1m','5m','15m','1h','4h'):
            path=dest/(uid+'_'+tf+'.svg')
            if path.exists():results.append([uid,sym,tf,'кэш']);continue
            try:
                rows=candles(sym,tf,stamp)
                path.write_text(render(rows,sym+' · '+tf+' · '+datetime.fromisoformat(stamp).isoformat()),encoding='utf8')
                results.append([uid,sym,tf,len(rows)])
            except HTTPError as e:
                results.append([uid,sym,tf,str(e.code)])
                if e.code in (403,418,429,451):
                    print('Binance HTTP',e.code);table(dest/'log.csv',['ID','Монета','ТФ','Статус'],results);return
            except (ValueError,OSError,IndexError,TypeError) as e:results.append([uid,sym,tf,str(e)])
            time.sleep(.45)
    table(dest/'log.csv',['ID','Монета','ТФ','Свечи или статус'],results)
    print('Результаты:',dest)
if __name__=='__main__':main()

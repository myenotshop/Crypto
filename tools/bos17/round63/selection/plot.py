"""Compare written teacher answers. Draw plots from blinded coordinates."""
from pathlib import Path
import csv
base=Path(__file__).parent
def read(name):
    return list(csv.DictReader((base/name).open(encoding="utf8")))
keys={r['start_utc']:r for r in read('picked12.csv')}
parts={r['alias']:keys[r['start_utc']] for r in read('blind.csv')}
answers=read('second.csv')
assert len(parts)==len(keys)==len(answers)==len({r['alias'] for r in answers})==12
assert all(r['direction']==parts[r['alias']]['direction'] for r in answers)
chosen={(r['direction'],int(r['rank'])):r['alias'] for r in answers if r['rank']}
assert {parts[k]['id'] for k in chosen.values()}=={'V62-'+i for i in ['01','05','12','03','06','11']}
shapes=read('shape.csv')
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="1070" viewBox="0 0 1440 1070" font-family="Arial, sans-serif"><rect width="1440" height="1070" fill="#0a1725"/>']
def label(x,y,t,size=20,color='#e8f2ff',weight=400):
    svg.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{weight}">{t}</text>')
label(42,46,'ЕНОТ     /     УРОК 1      •      РАЗБОР ДЛЯ ПРЕПОДАВАТЕЛЕЙ',17,'#8cc9dc',700)
label(42,94,'Как менялась цена на последних 24 свечах',36,'#ffffff',700)
label(42,132,'Слева видны 72 предыдущие свечи. У каждого графика своя шкала. Линии структуры в этом задании не оцениваем.',20,'#adbfce')
for (d,rank),k in chosen.items():
    v=parts[k]
    bars=[r for r in shapes if r['alias']==k]
    assert [int(r['bar']) for r in bars]==list(range(1,97))
    x=42+694*(d=='down');y=166+(rank-1)*284
    svg.append(f'<rect x="{x}" y="{y}" width="661" height="266" rx="12" fill="#112439"/>')
    label(x+20,y+34,v['instrument']+'   ·   '+{'1h':'H1','15m':'M15'}[v['tf']],21,'#fff',700)
    label(x+513,y+34,'ВВЕРХ' if d=='up' else 'ВНИЗ',17,'#62dfbb' if d=='up' else '#ff9b92',700)
    svg.append(f'<rect x="{x+485}" y="{y+48}" width="155" height="171" fill="#264461"/>')
    for dy in (48,105,162,219):
        svg.append(f'<path d="M{x+20} {y+dy}h620" stroke="#36526a" stroke-width="0.85"/>')
    for j,b in enumerate(bars):
        a=x+20+(j+.5)*620/96
        o,h,l,c=[y+216-165*int(b[f])/10000 for f in 'ohlc']
        color='#59d9b5' if o>=c else '#ff8986'
        svg.append(f'<path stroke="{color}" d="M{a:.1f} {h:.1f}V{l:.1f}"/><rect x="{a-2:.1f}" y="{min(o,c):.1f}" width="4" height="{max(1,abs(o-c)):.1f}" fill="{color}"/>')
    t=v['last24_start_utc'].replace('T',' ')[:16];u=v['end_exclusive_utc'].replace('T',' ')[:16]
    label(x+20,y+248,'Выделено с '+t+' до '+u+' UTC',16,'#b6cce0')
label(42,1049,'Binance USDⓈ-M    /    Конечная граница исключена. Подборка для объяснения движения, без торговых сигналов.',17,'#adbfce')
(base/'six.svg').write_text('\n'.join(svg+['</svg>']),encoding='utf-8')
print('12 agreed, top six identical')

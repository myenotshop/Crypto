"""Offline SCR-005 HTML summary. No third-party dependencies or external requests."""
from html import escape
import json
from pathlib import Path
import sys


def fmt(x, suffix='', signed=False):
    if x is None:
        return '—'
    return (format(x,'+.2f' if signed else '.2f').replace('.',',').replace('-', '−')+
            (' '+suffix if suffix else ''))


def pp(x):
    return fmt(x,'п.п.',True)


def ratio(hits,n):
    return fmt(100*hits/n if n else None,'%')


def table(columns, rows):
    head=''.join('<th>'+escape(k)+'</th>' for k in columns)
    body=''.join('<tr>'+''.join('<td>'+escape(str(v))+'</td>' for v in r)+'</tr>' for r in rows)
    return '<div class="scroll"><table><thead><tr>'+head+'</tr></thead><tbody>'+body+'</tbody></table></div>'


def render(r):
    if r.get('mismatches')!=0:
        raise ValueError('нет сверки двух расчётов')
    p=r['params']
    g=r['groups']['narrow_range']
    d=r['diagnostics']
    synthetic=p.get('by') in ('fixture','test','тест') or p['start']<'2010'
    kind='ИСКУССТВЕННЫЕ ДАННЫЕ · ПРОВЕРКА КОДА' if synthetic else 'АРХИВ M1 · МОДЕЛЬНЫЙ РАСЧЁТ'
    effect=g.get('effect_pp')
    interval=g.get('interval_pp',[None,None])
    title='Проверка расчёта' if synthetic else escape(g['verdict'].capitalize())
    daylist=list(d['days'].items())
    daily=table(['Дата UTC','Сравнения','Разница в этот день','Общий итог без дня'],
                [(day,row['n'],pp(row['pp']),pp(row['without_pp'])) for day,row in daylist])
    checks=[('Все пригодные сравнения',g['pairs'],pp(effect))]
    for k,label in [('exclude_stress_windows','Без окон 10–11 октября 2025'),
                    ('no_recent_signal','Без монет с недавним сигналом в группе сравнения'),
                    ('complete_controls','Только с полными данными по всей группе')]:
        if d[k] is not None:
            checks.append((label,d[k]['n'],pp(d[k]['pp'])))
    sensitivity=table(['Выборка','Сравнения','Разница'],checks)
    moves=[]
    for k,label in [('up','Вверх'),('down','Вниз'),('unclear','В обе стороны')]:
        x=r['moves_summary'][k]
        n=x['background_known']
        moves.append((label,n,ratio(x['before_matched'],n),ratio(x['background_signal'],n),pp(x['matched_diff_pp'])))
    reverse=table(['Направление','Сопоставлено','Сигнал заранее','Сутками ранее','Разница'],moves)
    sides=[]
    for k,label in [('long','Лонг'),('short','Шорт')]:
        v=g[k]
        sides.append((label,*[v.get(i,0) for i in ('target','stop','none','unclear')],
                      fmt(v['mean_net'],'%',True),fmt(v['mean_worst'],'%',True)))
    trades=table(['Сторона','Цель','Стоп','По времени','Неясно','Среднее¹','Со стопом²'],sides)
    miss=len(r['missing_archives'])
    lost=g['events']-g['pairs']
    warn=('<p class="warn">Отсутствуют архивы ('+str(miss)+'). Перед выводами проверь покрытие данных.</p>' if miss else '')
    tag=escape(str(p['start'])+' — '+str(p['end']))+' UTC'
    css="""*{box-sizing:border-box}body{background:#0c131b;color:#e7eef5;margin:0;font:16px/1.5 system-ui,sans-serif;font-variant-numeric:tabular-nums}
    main{max-width:1000px;margin:auto;padding:34px 22px 56px}header{display:flex;flex-wrap:wrap;justify-content:space-between;gap:8px;align-items:center;border-bottom:1px solid #314454;padding-bottom:14px}
    b,small{color:#73dcc8}small{font-weight:650;letter-spacing:.06em}h1{font-size:clamp(26px,4vw,42px);line-height:1.14;margin:24px 0 10px}
    h2{font-size:21px;margin:30px 0 12px}p{color:#b2c3d2;margin:8px 0 14px}.grid{display:grid;gap:10px;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));margin-top:20px}
    section{border:1px solid #2b4053;background:#12202d;padding:16px;border-radius:12px;color:#bdd0e0}strong{font-size:26px;display:block;color:#f4f8ff}section:first-child strong{color:#73dcc8}
    .scroll{overflow:auto}table{width:100%;border-collapse:collapse;white-space:nowrap;font-size:15px}
    th,td{padding:10px 12px;border-bottom:1px solid #273849;text-align:right}th{background:#182738;color:#bdd0e0;font-size:13px;font-weight:600}
    th:first-child,td:first-child{text-align:left}tr:hover{background:#152737}
    .warn{padding:10px;border-left:3px solid #ffc073;background:#30271c;color:#ffd193}
    details{margin-top:22px}summary{cursor:pointer;color:#73dcc8;font-weight:600;padding:10px 0}footer{margin-top:24px;color:#a0b5c9;font-size:13px}
    @media print{body{background:white;color:#111}main{padding:0}section,th{background:white}p,th,small,b,section,strong,section:first-child strong,summary,footer{color:#222}.scroll{overflow:visible}td,th{font-size:10px;padding:5px}h2{break-after:avoid}tr{break-inside:avoid}}"""
    return f"""<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <meta http-equiv="Content-Security-Policy" content="default-src 'none';style-src 'unsafe-inline'">
    <title>Енот · Путь за 6 часов</title><style>{css}</style><main>
    <header><b>ЕНОТ / SCR-005</b><small>{kind}</small><span>{tag}</span></header>
    <h1>{title}</h1>
    <p>Как часто после всплеска оборота при узком диапазоне M5 цена проходила 3% вверх или вниз за шесть часов? Сравнение с монетами похожего размаха в тот же момент.</p>
    {warn}<div class="grid"><section>Разница<strong>{pp(effect)}</strong></section>
    <section>Всплеск оборота<strong>{fmt(g.get('paired_touch_pct'),'%')}</strong></section>
    <section>Обычный оборот<strong>{fmt(g.get('control_touch_pct'),'%')}</strong></section>
    <section>Сравнений / дней<strong>{g['pairs']} / {g['days']}</strong></section></div>
    <p>95%-й интервал по дням ({pp(interval[0])} … {pp(interval[1])}). Порог для новой проверки ({pp(p['min_effect_pp'])}). Каждое событие имеет одинаковый вес.</p>
    <p>Монет в исследовании {r['symbols']}. Из {g['events']} узких событий без пригодной пары осталось {lost} ({ratio(lost,g['events'])}). Не хватает пути для {g['path_unknown']} событий. Спред и свежесть котировок по архиву неизвестны.</p>
    <h2>Что влияет на результат</h2>{sensitivity}
    <p>Проверки устойчивости показаны отдельно. У {d['recent_slots']} из {d['control_slots']} выбранных сравнений был недавний сигнал. Из-за паузы после сигнала active пропущено {r['suppressed_by'].get('active->narrow_range',0)} узких срезов.</p>
    <h2>Как часто сигнал появлялся заранее</h2>{reverse}
    <p>Здесь учитываются оба типа сигналов. Сравниваем час до начала движения с тем же часом сутками раньше на одних и тех же наблюдениях.</p>
    <h2>Что было бы при фиксированном направлении</h2>{trades}
    <p>Цель 3%, стоп {fmt(float(p['stop_pct']),'%')}, затраты {fmt(float(p['fee_pct_per_side']),'%')} на сторону. Вход через минуту. ¹ Без спорных минут. ² Среднее, если в каждой спорной минуте первым сработал стоп. Стороны считаются отдельно для всех узких событий с известным исходом. Фандинг и проскальзывание не учтены.</p>
    <details><summary>По дням UTC · {len(daylist)}</summary>{daily}</details>
    <footer>Проверка двух расчётов прошла. Прочерк означает отсутствие данных. Касание цены само по себе не гарантирует исполнения. Исследование не даёт сигнала на сделку.</footer></main></html>"""


if __name__=='__main__':
    path=Path(sys.argv[1])
    html=render(json.loads(path.read_text(encoding='utf-8')))
    path.with_suffix('.html').write_text(html,encoding='utf-8')

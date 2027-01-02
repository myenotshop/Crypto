"""Сравнение адресов уже раскрытых заданий. Без запуска ученика и пересчёта оценки."""
import contextlib,io,json,runpy,sys
from datetime import datetime,timedelta
from pathlib import Path

def study(hq,lesson):
    helpers=runpy.run_path(str(Path(__file__).with_name('check.py')))
    read,require=helpers['read'],helpers['require']
    lesson=Path(lesson)/'tools/hq19/l1_4/source'
    points=json.loads(read(lesson/'points.json','4538d56d8f6d9a2c5534ab2a973c88dc308296c3f1f186cc37de17e543b60373'))
    code=read(lesson/'variants.js','e889ddabcd0afac1084909e1f0928764fe287a4f4d7ea9ea6417321186da8792')
    log=read(Path(hq)/'tools/hq19/recheck/variants.log','0fb6ecc9523019ab36ce61a4db16dd93c48cb758de9ca25c82db1b7bd890716f')
    ts=helpers['addresses'](points,code)
    with contextlib.redirect_stdout(io.StringIO()):
        blocks,rows=helpers['parse'](log,ts)
    slots={}
    # These three views are declared as one episode in the pinned source.
    # Inversion swaps both the extremum and its relation to the prior extremum.
    for name in ['02.4 снижение','02.5 рост','02.5 снижение']:
        data=points[name]
        tf=data['период']
        for role,stamp,price,_ in data['точки']:
            if data['перевёрнут']:
                role=role.translate(str.maketrans('HL','LH'))
            start=datetime.fromisoformat(stamp.replace('Z','+00:00'))
            end=start+timedelta(hours=int(tf.removesuffix('h')))
            key=data['инструмент'],price,role
            entry=slots.setdefault(key,[])
            for origin in ['рисунка','января']:
                address=(f'{name} {tf}, счёт с {origin}',start.strftime('%m-%d %H:%M'))
                require(address[1] in ts[address[0]],address)
                entry.append((start,end,address))
    require(len(slots)==8,'число семейств')
    ordered=sorted(slots.items(),key=lambda item:min(x[0] for x in item[1]))
    family=set()
    for key,items in ordered:
        left=max(i[0] for i in items)
        right=min(i[1] for i in items)
        require(left<right and len({i[2][0] for i in items})==len(items)==6,key)
        family.update(i[2] for i in items)
        print(left.date(),key[1],key[2],left.strftime('%H:%M'),right.strftime('%H:%M'))
    require(len(family)==48,'адреса не уникальны')
    outside={(label,t) for label,times in ts.items() for t in times}-family
    require(len(outside)==23,'остальные строки')
    matrix=[]
    for n,(hits,extras,events) in enumerate(blocks):
        counts=[sum(x[2] in hits for x in items) for _,items in ordered]
        flips=[sum((items[i][2] in hits)!=(items[i+1][2] in hits) for i in (0,2,4)) for _,items in ordered]
        print(rows[n*10].rsplit(' ',3)[0],counts,'6/6',counts.count(6),'1–5',sum(0<x<6 for x in counts),
              '0/6',counts.count(0),'изменение начала',sum(flips),'за пределами',len(hits&outside))
        matrix.append(counts)
    require(matrix[0]==[6,4,4,6,6,0,0,4] and matrix[3]==[6,4,4,6,6,6,6,4],'состав изменился')
    require(matrix[3]==matrix[4]==matrix[5],'порог')
    require((blocks[0][0]&outside)==(blocks[3][0]&outside) and len(blocks[3][0]&outside)==20,'изменение вне эпизода')
    for idx in [1,2,7]:
        print(ordered[idx][0][1], 'пропуск при 0,4', [s[2][0] for s in ordered[idx][1] if s[2] not in blocks[3][0]])
    # Номинальные шаги времени. Наличие каждого бара в исходном массиве не предполагается.
    utc=lambda stamp:datetime.fromisoformat(stamp.replace('Z','+00:00'))
    s8,l8=points['02.4 снижение'],points['02.5 снижение']
    require(s8['период']==l8['период']=='8h' and not s8['перевёрнут'] and not l8['перевёрнут'],'схема')
    require([p[:3] for p in s8['точки']]==[p[:3] for p in l8['точки']],'изменились ориентиры 8ч')
    require(s8['конец']==s8['точки'][-1][1] and utc(l8['конец'])-utc(s8['конец'])==timedelta(hours=21*8),'конец')
    cols=[name+' 8h, счёт с января' for name in ['02.4 снижение','02.5 снижение']]
    for n,(hits,_,_) in enumerate(blocks):
        change=[t for t in ts[cols[0]] if ((cols[0],t) in hits)!=((cols[1],t) in hits)]
        print('два конца при старте с января',1+10*n,change)
    for n in range(len(blocks)):
        hits=blocks[n][0]
        require([(label,t) in hits for label in cols for t in ['06-15 08:00']]==[False,True],n)
        require(all(((cols[0],t) in hits)==((cols[1],t) in hits) for t in ts[cols[0]][:-1]),n)
    # Предъявления на самом конце двух рисунков с разными периодами.
    end_rows=set()
    for name,data in points.items():
        if data['конец']!=data['точки'][-1][1]:continue
        for label in ts:
            if label.startswith(name+' '):end_rows.add((label,ts[label][-1]))
    require(len(end_rows)==3 and all(not (hits&end_rows) for hits,_,_ in blocks),'последняя точка')
    print('последние цели без соседа во всех семи вариантах',sorted(end_rows))
if __name__=='__main__':
    study(*sys.argv[1:])

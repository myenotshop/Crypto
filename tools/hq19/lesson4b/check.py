"""Локальный контроль программы Э82. python3 -B check.py ПУТЬ_К_tools/hq15"""
from pathlib import Path
from hashlib import sha256
import json
import subprocess
import sys
from tempfile import TemporaryDirectory

from fixtures import T, WAIT, thresholds, bridges, closed_hours, legs, early_transfer


SOURCES = ('practice73/pupil.py', 'practice74/move/mover.py', 'practice75/mover75.py',
           'practice82/mover77.py', 'practice78/ask78.py', 'practice79/ask79.py')
# У отдельного процесса только копия 6 файлов. Ключи, ID, признаки групп и опоры не передаются.
RUN = """import json, os, sys
sys.path.insert(0,os.getcwd())
import ask79, mover77
for line in sys.stdin:
    p = json.loads(line)
    if set(p)=={'ряды'}:
        out = mover77.solve(p['ряды'])
    elif p['вопрос']=='12':
        out = [ask79.solve(p),ask79.hours(p['свечи'])]
    else:
        out = ask79.solve(p)
    print(json.dumps(out,ensure_ascii=True))
"""


def require(test, note):
    if not test:
        raise ValueError(note)


def call(src, prompts, change=None):
    with TemporaryDirectory(dir=Path(__file__).resolve().parent) as tmp:
        files = dict(src)
        if change:
            name, original, altered = change
            require(files[name].count(original)==1, 'подмена не совпадает с редакцией')
            files[name] = files[name].replace(original,altered)
        for name, content in files.items():
            (Path(tmp)/name).write_text(content, encoding='utf8')
        payload = ''.join(json.dumps(p)+'\n' for p in prompts)
        done = subprocess.run([sys.executable,'-I','-B','-c',RUN], cwd=tmp, input=payload,
                              text=True,encoding='utf8',check=True,capture_output=True,timeout=40)
        got = list(map(json.loads,done.stdout.splitlines()))
        require(len(got)==len(prompts),'длина ответов')
        return got


def check_rows(prompts):
    for p in prompts:
        rows = p.get('ряды',p.get('свечи'))
        for i,(t,o,h,l,c) in enumerate(rows):
            require(0<l<=min(o,c)<=max(o,c)<=h, 'OHLC')
            if i:
                require(t-rows[i-1][0]==900 and o==rows[i-1][4], 'стык свечей')


def movement(src):
    tags, prompts, targets = [], [], []
    for tag, rows, expected in thresholds():
        tags.append(tag)
        prompts.append({'ряды':rows})
        targets.append(expected)
    check_rows(prompts)
    require(call(src,prompts)==targets,'ошибка типа или опоры исходной программы')
    print('02.3 · 18 окон по 15 свечей · тип и три опоры с временем совпали')
    for original, altered, affected in (
            ('<= 30 * whole','< 30 * whole',{3000}),
            ('< 45 * whole','<= 45 * whole',{4500}),
            ('<= 75 * whole','< 75 * whole',{7500}),
            ('<= 30 * whole','< 45 * whole',{3001,4499})):
        got = call(src,prompts,('mover75.py',original,altered))
        require(all(a['опори']==b['опори'] for a,b in zip(got,targets,strict=True)), 'сменились опоры')
        wrong = {tag for tag,a,b in zip(tags,got,targets,strict=True) if a!=b}
        require(wrong=={(bp,d) for bp in affected for d in (1,-1)},(altered,wrong))
        print('Подмена',original,'→',altered,'· обнаружена в обе стороны при',
              ', '.join(f'{bp/100:.2f}%' for bp in sorted(affected)))


def periods(src):
    tags, prompts, targets = [], [], []
    for (end,d), rows, expected in bridges():
        hours = closed_hours(rows)
        require(len(rows)==720 and len(hours)==(179 if end%4 else 180),'длина')
        tags.append((end,d))
        prompts.append({'вопрос':'12','свечи':rows})
        targets.append([expected,hours])
    check_rows(prompts)
    require(call(src,prompts)==targets,'ответ 12 или часовые свечи')
    print('02.2 · 12 окон по 720 М15 · проверены все OHLC и три поля ответа')
    print('Конец окна, часы, М15, Н1 (1 рост, −1 снижение, 0 ждать)')
    for (end,d),(answer,hours) in zip(tags,targets,strict=True):
        print(end,len(hours),*[answer['периоды'][tf].get('направление',0) for tf in ('15m','1h')])
    # Нарочно включаем последний незаконченный час на 1–3 свечах.
    extra = """n = (rows[-1][0]//900+1)%4
    if n:
        g = rows[-n:]
        out.append([g[0][0],g[0][1],max(x[2] for x in g),min(x[3] for x in g),g[-1][4]])
    return out"""
    got = call(src,prompts,('ask79.py','return out',extra))
    # Сбой в ответе, а не только разница длин или ошибка выполнения.
    changed = set()
    for tag,(a,h),(b,ref) in zip(tags,got,targets,strict=True):
        if a!=b:
            require(a['старший']==a['периоды']['1h']==WAIT and
                    a['периоды']['15m']==b['периоды']['15m'] and h[:-1]==ref,tag)
            changed.add(tag)
        else:
            require(h==ref,tag)
    require(changed=={(end,d) for end in (717,718,719) for d in (1,-1)},changed)
    print('Подмена с неполным часом · 6 преждевременных ожиданий на Н1')


def transfer(src):
    prompts, tags = [], []
    for d in (1,-1):
        for edge in (None,20000,20100):
            rows = early_transfer(d) if edge is None else legs(4500,d,edge)
            tags.append((d,edge))
            prompts.append({'вопрос':'график','свечи':rows,'начало':rows[0][0]})
    check_rows(prompts)
    baseline = call(src,prompts)
    for (d,edge), a in zip(tags,baseline,strict=True):
        point = 'HH' if d==1 else 'LL'
        value = lambda x: x if d==1 else 40000-x
        if edge is None:
            require(a['направление']==WAIT and a['события']==[['продолжение',value(13500),T+11*900]]
                    and [p[:2] for p in a['точки'][:2]]==[[point,value(13000)],[point,value(13500)]], 'ранний тренд')
        else:
            require(a['направление']=={'направление':d} and
                    a['линия продолжения']=={'цена':value(edge),'от':T+12*900}
                    and a['точки'][-1][:2]==[point,value(edge)] and a['точки'][-1][-1]==T+14*900,
                    'перенос линии')
    print('А9 · 6 графиков · перенос до второй независимой точки, равный край и дальняя тень')
    duplicate = ('mover77.py','self.tip, self.tips[-1] = (k, price), price',
                 'self.tip = (k, price); self.tips.append(price)')
    changed = call(src,prompts,duplicate)
    for (d,edge), a, b in zip(tags,changed,baseline,strict=True):
        require(a['точки']==b['точки'] and a['события']==b['события'],'изменился журнал')
        if edge is None:
            require(a['направление']=={'направление':d}, 'дубль не дал преждевременный тренд')
        elif edge == 20000:
            require(a['направление']==WAIT, 'дубль не подавил тренд')
        else:
            require(a==b,'отрицательный контроль дальней тени')
    print('Подмена с удвоением · 2 ложных направления, 2 ложных ожидания, 2 неизменных ответа')


def main(root):
    src = {Path(p).name:(root/p).read_text(encoding='utf8') for p in SOURCES}
    digest = sha256(json.dumps(src,sort_keys=True).encode()).hexdigest()
    print('SHA-256 текстов шести файлов в JSON',digest)
    movement(src)
    periods(src)
    transfer(src)
    print('Совпали ответы на 36 искусственных окнах. Обнаружены все 6 подмен.')


if __name__ == '__main__':
    main(Path(sys.argv[1]))

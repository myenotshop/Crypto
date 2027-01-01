"""Контрпримеры Э82. Нет сети, записи результатов ученика или модификации файлов."""
import ast
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from types import SimpleNamespace

from quota import count, deficits, manifest, QUOTA

E, G, P = map(Path, sys.argv[1:])
home = E / 'practice82/e'
sys.path[:0] = [str(E / d) for d in ('practice82', 'practice81', 'practice78',
                                    'practice75', 'practice74/move', 'practice73')] + [str(G)]
import key, key78, second, mover77, mover75, prices
from replay_a9 import Revised, hours


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def parts(path, names, **scope):
    # В снимке нет series*.py и key75. Исполняем только указанные определения
    # из исходных файлов, не подменяя сами правила.
    tree = ast.parse(path.read_text(encoding='utf8'))
    tree.body = [n for n in tree.body
                 if (isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name in names)
                 or (isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id in names for t in n.targets))]
    exec(compile(tree, str(path), 'exec'), scope)
    return SimpleNamespace(**{name: scope[name] for name in names})


def check_plan():
    found = count(manifest(home))
    plan = (home / 'plan.txt').read_text(encoding='utf8')
    require(sha256(plan.encode()).hexdigest() ==
            '982ba20d86bfda3d72613f5dfd73e7f9502fd8640dd353fb4ae66422d882a102', 'план не Э82')
    offer = {}
    for line in plan.splitlines():
        if re.match(r'^\d+ участков', line):
            series = int(line.split()[0])
        m = re.fullmatch(r'\s+(.+) есть (\d+) взято (\d+) из (\d+)', line)
        if not m:
            continue
        label, total, picked, limit = m.groups()
        q, g = label.split('|') if series == 78 else (
            '02.3' if series == 77 else '12' if label.startswith('М15 ') else 'график', label)
        require((q,g) not in offer and found[q,g] == int(picked) <= int(total)
                and QUOTA[q,g] == int(limit), label)
        offer[q,g] = int(total)
    require(offer.keys() == QUOTA.keys(), 'неполная сверка плана')
    gaps = deficits(found)
    require((len(found),len(gaps),sum(gaps.values())) == (50,8,71), 'квоты')
    wait = ('12','М15 ждать, Н1 ждать')
    impulse = ('02.3','імпульсний вгору')
    for k in (wait, impulse):
        print(k[1], 'предложено', offer[k], 'выбрано', found[k], 'квота', QUOTA[k])
    # Без установленного направления возможны только группы со словом «ждать».
    # Процедура plan рассматривает пару (окно, группа) не более одного раза.
    lost = int(re.search(r"'02.2: направление ни разу не сложилось': (\d+)", plan)[1])
    other = sum(n-found[q,g] for (q,g),n in offer.items()
                if q == '12' and 'ждать' in g and (q,g) != wait)
    require((lost, other) == (52,42), 'граница отказов')
    print('При одинаковом окне pair и drop минимум отказов из-за отсутствия прежнего направления',
          lost-other, 'из', offer[wait])
    require(sum(found.values())==1209, 'число заданий')
    print('Сверены все 51 квоты плана и 1209 записей ключей')
    checked = Counter()
    for entry in map(json.loads, (home/'77/expected.jsonl').read_bytes().splitlines()):
        anchors = entry['ответ'].get('опори')
        if not anchors:
            continue
        a, b, c = (anchors[k][1] for k in ('початок','кінець','відкат'))
        require(a != b, 'нулевой ход')
        part, whole = abs(b-c)*100, abs(b-a)
        require(part <= 30*whole or 45*whole <= part <= 75*whole, 'глубина вне типа')
        typ = 'імпульсний' if part <= 30*whole else 'класичний'
        group = typ + (' вгору' if b > a else ' вниз')
        require(entry['группа']==group, entry['id'])
        checked[group] += 1
    require(sum(checked.values())==186 and checked[impulse[1]]==36,'фактические опоры')
    print('По опорам 36 импульсов вверх, среди 186 заданий с опорами ни одного строго между 30 и 45%')


def wave(segments):
    rows, p = [], 2000
    for n, delta in segments:
        for _ in range(n):
            q = p + delta
            rows.append([900*(len(rows)+3), p, max(p,q)+(2 if delta>0 else 1),
                         min(p,q)-(2 if delta<0 else 1), q])
            p = q
    return rows


def pair_controls():
    rules = parts(E/'practice79/key79.py', ('SIDE','direction','trend','pair'),
                  key78=key78, READINGS=key78.READINGS, CLOSE=key78.CLOSE)
    second.BASE['moving'] = 'замена'   # как при запуске exam82
    line = parts(E/'practice81/exam81.py', ('line',), json=json).line
    for segments, expected in [([(560,5),(32,-4),(48,7),(80,-6)], None),
                               ([(720,5)], 'направление ни разу не сложилось')]:
        small = wave(segments)
        big = hours(small)
        require(len(big) == 179 and big == second.hours(small), 'агрегация')
        tail = small[-3:]
        partial = big + [[tail[0][0], tail[0][1], max(r[2] for r in tail),
                          min(r[3] for r in tail), tail[-1][4]]]
        got = rules.pair(small, big, partial)
        require(got and got[1]=='М15 ждать, Н1 ждать', 'pair')
        data = {'test-15m-synth':small, 'test-1h-synth':big}
        fn = parts(E/'practice82/exam82.py', ('drop',), key78=key78, line=line, second=second,
                   series79=SimpleNamespace(rows_of=lambda path: data[path.name]))
        t = {'вопрос':'12','файл':'test-15m-synth','с':small[0][0],'свечей':720}
        require(fn.drop(Path('.'),t) == expected, 'drop')
        require(got[0] == second.answer(small,t,second.BASE) == Revised(small).answer(t), 'два расчёта')
        if expected is None:
            for rows, shifts in [(small,(0,200,400)), (big,(0,10,20))]:
                for r in key78.READINGS:
                    for f in shifts:
                        v = key78.view(rows,r,f,0)
                        require(v and v['broken'] and not v['doubt'], 'нужен прежний тренд и слом')
        print('Синтетика 720 М15, 179 Н1 ·', got[1], '· drop', expected or 'пропускает')


def mutation():
    spec = parts(E/'practice82/exam82.py', ('NEW','STAY'))
    filename, old, new = spec.NEW['перенос как вторая вершина']
    src = (E/'practice82'/filename).read_text(encoding='utf8')
    require(src.count(old) == 1, 'точка мутации')
    tree = ast.parse(src.replace(old,new))
    tree.body = [n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Mover']
    env = dict(vars(mover77))
    env['mover'] = SimpleNamespace(Mover=mover77.Mover.__bases__[0])
    exec(compile(tree,'<копия А9>','exec'),env)
    return env['Mover']


def model(rows, cls=mover77.Mover):
    m = cls()
    for r in rows:
        m.add(r)
    return m


def a9_controls(bad):
    seed = [(92,95,90,94),(94,97,93,96),(96,100,95,99),
            (108,110,104,106),(106,108,102,104),(104,105,100,102)]
    # Одно тело выше старой линии, затем две встречные. Тело нельзя
    # перенести в счётчик новой линии.
    tail = [(113,114,106,107),(107,109,103,105),(105,106,101,103)]
    for d in (1,-1):
        rows = [[900*i,o,h,l,c] if d>0 else [900*i,200-o,200-l,200-h,200-c]
                for i,(o,h,l,c) in enumerate(seed+tail)]
        old,new = 100+10*d,100+14*d
        for i in range(3):
            m = model(rows[:6+i])
            require(m.tips == [old] and m.lead.price==old and m.lead.since==5
                    and m.lead.bodies==min(1,i), 'ранний перенос')
        m, mutant, other = model(rows), model(rows,bad), Revised(rows)
        history = [(e['at'],e['price']) for e in m.log if e['kind']=='точка хода']
        require(history==[(5,old),(8,new)] and m.log==mutant.log, 'журнал признаний')
        require(m.tips == [new] and m.tip==other.top==(6,new) and len(other.tops)==1, 'активный край')
        require((m.lead.price,m.lead.origin,m.lead.since,m.lead.bodies)==(new,6,8,0), 'линия')
        require(mutant.tips==[old,new], 'не поймана подмена А9')
        print('HH' if d==1 else 'LL', 'история',history,'активно',m.tips,'подмена',mutant.tips)
    expected = ['імпульсний','без назви','без назви','класичний']
    points = (30,31,44,45)
    require([mover75.zone(x,100) for x in points]==expected, 'границы А3')
    wrong = ['імпульсний' if x<45 else mover75.zone(x,100) for x in points]
    require([p for p,x,y in zip(points,expected,wrong) if x!=y]==[31,44], 'подмена 45%')
    print('А3 · 30, 31, 44, 45% · контроль подмены до 45% на 31 и 44%')


def known_examples(bad):
    raw = (home/'79/second.jsonl').read_bytes()
    require(sha256(raw).hexdigest()=='b21439f69e08c0b2a9ca295590b515c17232ce3d9b544f9de929c9cda6bc5c47',
            'изменились источники')
    tasks = {t['id']:t for t in map(json.loads,raw.splitlines())}
    def bars(ident, allowed):
        t = tasks[ident]
        require(t['файл']==allowed, 'допущены только два старых окна')
        rows = prices.candles(P,t)
        require(len(rows)==t['свечей'] and all(r[0]==t['с']+i*900 for i,r in enumerate(rows)), ident)
        return rows
    rows = bars('Э79-005','DEGENUSDT-15m-2025-06.zip')[:182]
    m, altered = model(rows), model(rows,bad)
    require(m.tips==[28430] and altered.tips==[28400,28430] and m.log==altered.log, 'Э79-005')
    print('Э79-005 · индекс 181 · активные',m.tips,'с подменой',altered.tips)
    h = hours(bars('Э79-097','FXSUSDT-15m-2025-05.zip'))
    m, altered = model(h),model(h,bad)
    require(m.direction()==1 and altered.direction()==0 and altered.tips[-2:]==[3314800]*2
            and m.tips==altered.tips[:-1], 'Э79-097')
    print('Э79-097 · Н1',m.tips,'с подменой',altered.tips,'рост → ждать')


if __name__ == '__main__':
    require(key78.key is key and Path(key.__file__).resolve()==(E/'practice82/key.py').resolve(),'редакция')
    check_plan()
    pair_controls()
    bad = mutation()
    a9_controls(bad)
    known_examples(bad)

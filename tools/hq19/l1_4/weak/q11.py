"""Вопрос 11 «хватает ли данных для направления»: python3 -B q11.py ПАПКА_practice80 ПАПКА_ЦЕН ПАТЧ
Кандидат Людочки накладывается на копию ask78.py. Сверка со счётом экрана lesson1.js, он написан отдельно от ученика и second.py."""
import json, subprocess, sys, tempfile
from collections import Counter
from pathlib import Path
from types import ModuleType
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[3]; E = ROOT / 'tools/hq15'
sys.path[:0] = [sys.argv[1]] + [str(E / p) for p in ('practice82', 'practice78', 'practice75', 'practice74/move', 'practice73')]
from prices import candles
import mover77, ask78
with tempfile.TemporaryDirectory() as d:
    f = Path(d) / 'tools/hq15/practice78/ask78.py'; f.parent.mkdir(parents=True); f.write_text((E / 'practice78/ask78.py').read_text())
    subprocess.run(['patch', '-s', '-p1', '-i', str(Path(sys.argv[3]).resolve())], cwd=d, check=True)
    new = ModuleType('new'); exec(compile(f.read_text(), 'new', 'exec'), new.__dict__)
KIND = 'направление структуры'
tasks = [json.loads(l) for l in (E / 'practice82/e/78/second.jsonl').read_text().splitlines()]
keys = {k['id']: k for k in map(json.loads, (E / 'practice82/e/78/expected.jsonl').read_text().splitlines())}
JS = '''const L=require(process.argv[1]),R=JSON.parse(require("fs").readFileSync(0));
console.log(JSON.stringify(R.map(rows=>{const e=new L.Enot(),o=[];for(const r of rows){e.add(r);const c=e.main,d=e.paths.all.map(x=>x.sure?x.direction():0);o.push([c.sure?c.direction():0,+c.sure,new Set(d).size>1?1:0])}return o})))'''
flip = lambda rs: [[t, 10**9 - o, 10**9 - l, 10**9 - h, 10**9 - c] for t, o, h, l, c in rs]
rows = {t['id']: candles(sys.argv[2], t) for t in tasks}
def screen(rs): return json.loads(subprocess.run(['node', '-e', JS, str(ROOT / 'screener/core/lesson1.js')], input=json.dumps(rs), text=True, capture_output=True, check=True).stdout)
ask = lambda m, rs, q='11': m.solve({'вопрос': q, 'вид': KIND if q == '11' else None, 'начало': rs[0][0], 'свечи': rs})
count = Counter(); b3 = []
for name, turn in (('прямо', lambda x: x), ('зеркало', flip)):
    data = [turn(rows[t['id']]) for t in tasks]
    for t, rs, s in zip(tasks, data, screen(data)):
        d, sure, split = s[-1]
        want = {'достаточно': KIND} if d else {'ждать': 'направление'}
        old, got = ask(ask78, rs), ask(new, rs)
        count[name, 'верно' if got == want else 'НЕ ВЕРНО'] += 1
        count[name, 'старый ответ неверен'] += old != want
        count[name, 'ждёт сейчас, хотя раньше направление было'] += bool(not d and sure)
        if t['вопрос'] == '11' and name == 'прямо':
            count['40 заданий экзамена', 'совпали с ключом' if old == got == keys[t['id']]['ответ'] else 'НЕТ'] += 1
        if split and name == 'прямо': b3.append(t['id'])
        if t['id'] == 'Э78-536':
            print(name, 'Э78-536', t['файл'], 'свечей', len(rs), '| старый', old, '| кандидат', got, '| вопрос 1', ask(ask78, rs, '1'), '| направление было раньше', bool(sure))
for k in sorted(count): print(*k, count[k])
print('спор Б3, направление зависит от ветви:', b3, [ask(new, rows[i]) for i in b3])
# Каждая свеча: ответ 11 обязан меняться вместе с направлением, в обе стороны.
pick = [t for t in tasks if t['id'] in ('Э78-536', 'Э78-117', 'Э78-168', 'Э78-273')] + tasks[::40]
bad = n = gone = 0
for t, s in zip(pick, screen([rows[t['id']] for t in pick])):
    for i in range(5, len(rows[t['id']]) + 1):
        got = ask(new, rows[t['id']][:i]); n += 1
        bad += ('достаточно' in got) != bool(s[i - 1][0])
        gone += bool(s[i - 2][0] and not s[i - 1][0])
print('по свечам: рядов', len(pick), 'ответов', n, 'расхождений', bad, '· раз достаточно снова стало недостаточно', gone)
for bad_kind in (None, 'вход', ''):
    try: print('вид', repr(bad_kind), new.solve({'вопрос': '11', 'вид': bad_kind, 'начало': rows['Э78-117'][0][0], 'свечи': rows['Э78-117']}))
    except ValueError as e: print('вид', repr(bad_kind), 'отказ:', e)
r = rows['Э78-117']; i = next(i for i in range(5, len(r)) if 'достаточно' in ask(new, r[:i]))
try: print('вид «вход» при направлении:', new.solve({'вопрос': '11', 'вид': 'вход', 'начало': r[0][0], 'свечи': r[:i]}), '| старый:', ask78.solve({'вопрос': '11', 'вид': 'вход', 'начало': r[0][0], 'свечи': r[:i]}))
except ValueError as e: print('вид «вход» при направлении, отказ:', e, '| старый:', ask78.solve({'вопрос': '11', 'вид': 'вход', 'начало': r[0][0], 'свечи': r[:i]}))

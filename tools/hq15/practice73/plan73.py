"""Открытая практика: отбор заданий и эталон одной стороны. Ученик не участвует и этот файл не получает.

python3 -B plan73.py ПАПКА   пишет tasks.jsonl и expected.jsonl
Одно непересекающееся окно - одно семейство - одно задание. Ожидаемый ответ есть, только если согласны все прочтения (agree.py).
Сырые цены в файлы не пишутся: только адреса и ответы.
"""
import json, sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import agree, key
from survey import load

HERE = Path(__file__).resolve().parent
SIZE, TAIL = 160, 20
QUOTA = 14


def window(job):
    path, a = job
    rows = load(path)[0][a:a + SIZE]
    found = defaultdict(list)
    before = {}
    for cut in range(SIZE // 2, SIZE):
        w = rows[:cut + 1]
        got = agree.expected(w, cut - TAIL)
        add = lambda q, kind, answer, tag: found[q, tag].append((cut, kind, answer))
        t = lambda x: x
        if got:
            s = got['side']
            if got.get('1'):
                add('1', None, {'направление': got['1']}, 'рост' if got['1'] > 0 else 'снижение')
            if '6' in got and '7' in got:
                for q, name in (('6', 'линия продолжения'), ('7', 'линия слома')):
                    v = got[q]
                    yes = v != 'нет'
                    ans = {'уровень': v[0], 'свеча': v[1]} if yes else {'нет': True}
                    # похожее место без события: у линии уже есть одно или два закрытия или тень за ней
                    near = yes or tempting(w, got, q)
                    if near:
                        tag = 'событие' if yes else 'похоже, события нет'
                        add(q, None, ans, tag)
                        add('5.2', name, ans, f'{name}, {tag}')
                if got['6'] != 'нет' and '4' in got and got['4'] != 'нет':
                    p = got['4']
                    if p[1] is not None:
                        add('4', None, {'цена': p[0], 'свеча': p[1], 'известно': p[2], 'роль': 'HL' if s > 0 else 'LH'}, 'точка')
                if before.get('cut') == cut - 1 and (got['6'] != 'нет' or got['7'] != 'нет') and before['тихо']:
                    kind, v = ('продолжение', got['6']) if got['6'] != 'нет' else ('слом', got['7'])
                    price = got['4'][0] if kind == 'продолжение' and '4' in got else None
                    if kind == 'слом' or price is not None:
                        add('10', None, [{'установлено': 'нового нет', 'сторона': before['side']},
                                         {'установлено': kind, 'уровень': v[0], 'цена': price}], kind)
            if '3' in got:
                v = got['3']
                if v != 'нет' and v[2] == rows[cut][0] and v[1] is not None:
                    add('3', None, {'цена': v[0], 'свеча': v[1], 'известно': v[2], 'роль': 'HH' if s > 0 else 'LL'}, 'точка')
                    add('2', None, {'цена': v[0], 'свеча': v[1]}, 'HH' if s > 0 else 'LL')
            if '3' in got and '4' in got and got['3'] == 'нет' == got['4']:
                pass
            for name, q in (('линия продолжения', '5.1 продолжение'), ('линия слома', '5.1 слом')):
                v = got.get(q)
                if v and v[1] is not None:
                    add('5.1', name, {'цена': v[0], 'от': v[1]}, name)
                    if name == 'линия слома' and got.get('8'):
                        add('8', name, {'цена': v[0], 'от': v[1], 'с': got['8'][1]}, 'рост' if s > 0 else 'снижение')
            v = got.get('9')
            if v and all(x[0] is not None for x in v[:3]):
                add('9', None, {'начало': list(v[0]), 'конец': list(v[1]), 'откат': list(v[2]), 'доля': [v[3], v[4]]}, 'измерима')
            add('11', 'направление структуры', {'достаточно': 'направление структуры'}, 'достаточно') if got.get('1') else None
        before = dict(cut=cut, side=got.get('side'), тихо=got.get('6') == got.get('7') == 'нет' and got.get('3') == 'нет' or
                      (got.get('6') == got.get('7') == 'нет' and got.get('4') == 'нет' and got.get('3', 1) != 1 and got['3'][2] != rows[cut][0])) if got else {}
    # мало истории: ни одно прочтение не устанавливает направления
    short = rows[:16]
    if all(not agree.view(short, r, 0, 0)['side'] for r in agree.READINGS):
        found['11', 'недостаточно'].append((15, 'направление структуры', {'ждать': 'направление'}))
        found['1', 'недостаточно'].append((15, None, {'ждать': 'направление'}))
    return str(path.name), rows[0][0], {f'{q}|{tag}': v[len(v) // 2] for (q, tag), v in found.items()}


def tempting(w, got, q):
    line = got.get('5.1 продолжение' if q == '6' else '5.1 слом')
    if not line:
        return False
    s = got['side'] if q == '6' else -got['side']
    far, close = (w[-1][2 if s > 0 else 3] - line[0]) * s, (w[-1][4] - line[0]) * s
    return far > 0 or close > 0


def main(folder):
    jobs = [(p, a) for p in sorted(folder.glob('*-15m-*.zip')) for a in range(0, len(load(p)[0]) - SIZE, SIZE)]
    cache = folder / 'found73.json'                     # расчёт отбора хранится рядом с ценами, не в репозитории
    if not cache.exists():
        with ProcessPoolExecutor() as pool:
            cache.write_text(json.dumps(list(pool.map(window, jobs, chunksize=8)), ensure_ascii=False))
    found = json.loads(cache.read_text())
    supply = Counter(k for _, _, f in found for k in f)
    order = sorted(supply, key=lambda k: supply[k])
    used, tasks, keys = set(), [], []
    count = Counter()
    for k in [k for _ in range(QUOTA) for k in order]:  # по одному на каждый вид задания, сначала редкое
        q, tag = k.split('|')
        for n, (name, t0, f) in enumerate(found):
            if n in used or k not in f:
                continue
            cut, kind, answer = f[k]
            used.add(n)
            count[k] += 1
            i = f'{q}-{sum(x["вопрос"] == q for x in tasks):03}'
            tasks.append({'id': i, 'вопрос': q, 'файл': name, 'с': t0, 'срез': cut, 'вид': kind})
            keys.append({'id': i, 'группа': tag, 'ответ': answer})
            break
    (HERE / sys.argv[2]).mkdir(exist_ok=True)
    write = lambda n, rows: (HERE / sys.argv[2] / n).write_text('\n'.join(json.dumps(r, ensure_ascii=False, sort_keys=True) for r in rows) + '\n', encoding='utf-8')
    write('tasks.jsonl', tasks)
    write('expected.jsonl', keys)
    print('окон', len(jobs), 'заданий', len(tasks))
    for k in sorted(supply):
        print(f'  {k}: есть {supply[k]}, взято {count[k]}')


if __name__ == '__main__':
    main(Path(sys.argv[1]))

"""Э82 без монет, знакомых Еноту под другим именем. python3 slice82.py [ссылка Git на ветку урока 1], секунды. Цен не читает: только задания, ключ и первые ответы уже открытого экзамена."""
import collections, json, subprocess, sys, types
import seen

REF = sys.argv[1] if len(sys.argv) > 1 else 'origin/claude/enot-hq19-lesson1-4'
BEFORE = 'L1-73 L1-74 L1-75 L1-77-79 L1-USED L1-LESSON L1-81 L1-KNOWN25 L1-LIVE'.split()      # на чём урок 1 учился и проверялся до Э82
SKILL = lambda q: {'12': '02.2', '02.3': '02.3', 'график': '02.7'}.get(q, '02.4–02.6')
NEED = {'02.2': 60, '02.3': 200, '02.4–02.6': 300, '02.7': 80}


def show(path):
    return subprocess.run(['git', 'show', f'{REF}:tools/hq15/{path}'], check=True, capture_output=True, text=True).stdout


def main():
    check = types.ModuleType('check'); check.__file__ = str(seen.HERE / 'x'); exec(show('practice80/check.py').split("if __name__")[0], check.__dict__)
    rows = {r['id']: r for r in seen.load()}
    ever = lambda s: [i for i in BEFORE if seen.has(rows[i], seen.coin(s))]
    got = {k: collections.Counter() for k in ('все', 'верно', 'знакомых', 'осталось', 'осталось верно')}; ask = collections.Counter(); coins = collections.defaultdict(set)
    for n in ('77', '78', '79'):
        read = lambda f: [json.loads(x) for x in show(f'practice82/e/{n}/{f}.jsonl').splitlines()]
        for t, k, a in zip(read('tasks'), read('expected'), read('first'), strict=True):
            assert t['id'] == k['id'] == a['id']
            q = t.get('вопрос') or '02.3'; s, pair = SKILL(q), t['файл'].split('-')[0]; good = not check.wrong(k['ответ'], a['ответ']); was = ever(pair)
            got['все'][s] += 1; got['верно'][s] += good
            if was: got['знакомых'][s] += 1; coins[pair] |= set(was)
            else: got['осталось'][s] += 1; got['осталось верно'][s] += good; ask[q] += 1
    for s in NEED: print(s, *(f'{k} {v[s]}' for k, v in got.items()), '· нужно', NEED[s], 'хватает' if got['осталось'][s] >= NEED[s] else 'МАЛО')
    print('всего', *(f'{k} {sum(v.values())}' for k, v in got.items()))
    print('знакомые:', *(f'{c} ({" ".join(sorted(v))})' for c, v in sorted(coins.items())))
    print('по вопросам осталось', dict(sorted(ask.items())))


if __name__ == '__main__': main()

"""Сверка ответов Людочки. Запускать только после того, как её answers.jsonl закоммичен: печатает ключ.

python3 -B check.py answers.jsonl      строка ответа: {"id": "77-000", "ответ": {...}}
"""
import hashlib, json, sys
from collections import Counter
from pathlib import Path
HERE = Path(__file__).resolve().parent
read = lambda p: [json.loads(l) for l in p.read_text(encoding='utf-8').splitlines() if l.strip()]


def keys():
    out = {}
    for d in ('practice77/f', 'practice78/g', 'practice79/h'):
        p = HERE.parent / d / 'expected.jsonl'
        assert hashlib.sha256(p.read_bytes()).hexdigest() == p.with_suffix('.sha256').read_text().split()[0], f'ключ изменён: {p}'
        out |= {k['id']: k for k in read(p)}
    return out


def wrong(want, got):
    if isinstance(want, dict) and 'движение' in want and isinstance(got, dict):   # пустое движение в ключе не оценивается
        return [k for k, v in want.items() if not (k == 'движение' and v is None) and got.get(k) != v]
    return [] if got == want else ['ответ']


def main(path):
    tasks, key, rows = read(HERE / 'tasks.jsonl'), keys(), read(path)
    got = {r['id']: r['ответ'] for r in rows}
    assert len(got) == len(rows), 'повтор id'
    extra = set(got) - {t['id'] for t in tasks}
    assert not extra, f'лишние id: {sorted(extra)[:5]}'
    c = Counter()
    for t in tasks:
        q, i = t['вопрос'], t['id']
        c[q, 'всего'] += 1
        if i not in got:
            c[q, 'нет ответа'] += 1
            continue
        bad = wrong(key[i]['ответ'], got[i])
        c[q, 'разошлось' if bad else 'совпало'] += 1
        if bad:
            print('РАЗОШЛОСЬ', i, 'вопрос', q, bad, '\n   ключ', json.dumps(key[i]['ответ'], ensure_ascii=False), '\n   у тебя', json.dumps(got[i], ensure_ascii=False))
    for q in dict.fromkeys(t['вопрос'] for t in tasks):
        print(f"{q}: совпало {c[q, 'совпало']} из {c[q, 'всего']}, разошлось {c[q, 'разошлось']}, нет ответа {c[q, 'нет ответа']}")
    print('всего совпало', sum(v for k, v in c.items() if k[1] == 'совпало'), 'из', len(tasks))


if __name__ == '__main__':
    main(Path(sys.argv[1]))

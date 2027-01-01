"""Строгая полнота типов Э82. Не читает ответы ученика и не выставляет оценку."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys


# До чтения ключей. Верхние квоты Э82 здесь означают именно полное покрытие.
DIRECTIONS = ('рост', 'снижение', 'ждать')
KINDS = {
    '1': ('рост', 'снижение', 'после слома', 'недостаточно'),
    '2': ('HH', 'LL'),
    '3': ('HH', 'LL', 'похоже, точки нет'),
    '4': ('HL', 'LH', 'похоже, точки нет'),
    '5.1': ('линия продолжения', 'линия слома', 'линии продолжения ещё нет'),
    '5.2': tuple(f'линия {line}, {what}' for line in ('продолжения', 'слома')
                 for what in ('событие', 'похоже, события нет')),
    '6': ('событие', 'похоже, события нет'),
    '7': ('событие', 'похоже, события нет'),
    '8': ('рост', 'снижение', 'после слома'),
    '9': ('измерима',),
    '10': ('продолжение', 'слом'),
    '11': ('достаточно', 'недостаточно'),
}
MOVES = {'боковик': 100, 'ждать: відкат': 40, 'ждать: напрямок': 40,
         **{f'{m} {d}': 50 for m in ('класичний', 'імпульсний') for d in ('вгору', 'вниз')}}
QUOTA = {
    **{('12', f'М15 {a}, Н1 {b}'): 20 for a in DIRECTIONS for b in DIRECTIONS},
    **{('02.3', k): n for k, n in MOVES.items()},
    **{(q, k): 20 for q, groups in KINDS.items() for k in groups},
    **{('график', k): 25 for k in ('боковик', 'рост без слома', 'снижение без слома', 'со сломом')},
}


def count(rows):
    """(ID, номер вопроса, группа из ключа). Пропущенные группы имеют счёт 0."""
    found, seen = Counter(), set()
    for ident, q, group in rows:
        if not isinstance(ident, str) or not ident or ident in seen:
            raise ValueError(f'пустой или повторный ID {ident!r}')
        if (q, group) not in QUOTA:
            raise ValueError(f'неизвестный тип {q!r} {group!r}')
        seen.add(ident)
        found[q, group] += 1
    return found


def deficits(found):
    return {k: n - found.get(k, 0) for k, n in QUOTA.items() if found.get(k, 0) < n}


def manifest(home):
    """Сверка состава заданий с закрытым ключом. Проверяются только метаданные."""
    windows = set()
    for kind in (77, 78, 79):
        folder = home / str(kind)
        raw = (folder / 'expected.jsonl').read_bytes()
        if sha256(raw).hexdigest() != (folder / 'expected.sha256').read_text().split()[0]:
            raise ValueError(f'отпечаток ключа {kind}')
        tasks = (folder / 'tasks.jsonl').read_text(encoding='utf8').splitlines()
        for task, key in zip(map(json.loads, tasks), map(json.loads, raw.splitlines()), strict=True):
            q = task.get('вопрос') if kind != 77 else '02.3'
            if task['id'] != key['id'] or key.get('вопрос', '02.3') != q:
                raise ValueError(f'ID или вопрос расходятся {task["id"]}')
            if {**dict.fromkeys(KINDS, 78), '02.3': 77, '12': 79, 'график': 79}.get(q) != kind:
                raise ValueError(f'чужая серия {q}')
            episode = (kind, q if kind == 79 else '', task['файл'], task['с'])
            if episode in windows:
                raise ValueError(f'повтор начала окна в навыке {task["id"]}')
            windows.add(episode)
            yield task['id'], q, key['группа']


def check(rows):
    found = count(rows)
    gaps = deficits(found)
    for q, group in gaps:
        print(f'{q} · {group} · {found[q, group]}/{QUOTA[q, group]}')
    print(f'Типы с примерами {len(found)}/{len(QUOTA)} · выполнены квоты '
          f'{len(QUOTA)-len(gaps)}/{len(QUOTA)} · не хватает {sum(gaps.values())}')
    print('ПОКРЫТИЕ НЕПОЛНОЕ' if gaps else 'КВОТЫ ЗАПОЛНЕНЫ')
    return 1 if gaps else 0


if __name__ == '__main__':
    try:
        sys.exit(check(manifest(Path(sys.argv[1]))))
    except (ValueError, TypeError, KeyError, IndexError, OSError) as exc:
        print('ОШИБКА ВХОДА', exc, file=sys.stderr)
        sys.exit(2)

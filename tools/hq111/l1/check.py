"""Только разбор сохранённых открытых журналов. Код ученика не вызывается."""
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path
import hashlib
import json
import re
import sys


def read(path, digest):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"Изменилась версия {path}")
    return raw.decode("utf-8")


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def addresses(points, code):
    result = {}
    for name, chart in points.items():
        times = [p[1][5:16].replace('T', ' ') for p in chart['точки']]
        prefix = f"{name} {chart['период']}, счёт с "
        result[prefix+'рисунка'] = times
        if name != '02.4 рост':
            result[prefix+'января'] = times
    # Только строки построения открытых ориентиров, без выполнения JavaScript.
    lines = code.splitlines()
    result['SUI 4ч'] = [t[5:16].replace('T', ' ') for t in re.findall(
        r"'(20\d\d-\d\d-\d\dT\d\d:\d\dZ)'", lines[10])]
    result['BTC 1Д'] = [t+' 00:00' for t in re.findall(r"'(\d\d-\d\d)'", lines[12])]
    require(list(map(len, result.values())) == [9,8,8,8,8,8,8,5,9], "Состав адресов")
    require(all(len(ts) == len(set(ts)) for ts in result.values()), "Повтор UTC в окне")
    return result


def parse(log, targets):
    records = log.splitlines()
    require(len(records) == 70, "Ожидались 7 заголовков и 63 строки")
    blocks = {}
    for i in range(0, len(records), 10):
        name, total, _, _ = records[i].rsplit(' ', 3)
        total = int(total)
        require(name not in blocks and records[i].endswith(' из 71'), records[i])
        hit, extra, events = set(), set(), {}
        for j, (label, want) in enumerate(targets.items(), 1):
            row = records[i+j]
            line = row.strip().split(' · ')
            require(line[0].startswith(label+': ') and line[-1].startswith('BOS '), row)
            good, count = map(int, line[0].removeprefix(label+': ').split(' из '))
            fields = dict(pair.split(' ', 1) for pair in line[1:-1])
            require(len(fields) == len(line)-2 and set(fields) <= {'нет','лишние'}, row)
            missing = fields['нет'].split(',') if 'нет' in fields else []
            surplus = fields['лишние'].split(',') if 'лишние' in fields else []
            require(set(missing) <= set(want) and not set(surplus) & set(want), row)
            require(good == count-len(set(missing)) and count == len(want), row)
            require(len(set(missing)) == len(missing) and len(set(surplus)) == len(surplus), row)
            hit.update((label, t) for t in want if t not in missing)
            extra.update((label, t) for t in surplus)
            time = r"\d{2}-\d{2} \d{2}:\d{2}"
            event = f"линия {time} событие {time}"
            require(re.fullmatch(f"BOS (?:нет|{event}(?:, {event})*)", line[-1]), row)
            events[label] = line[-1]
        require(len(hit) == total, name)
        blocks[name] = hit, extra, events
        print(name, "сосед", len(hit), "пропуск", 71-len(hit), "лишние", len(extra))
    return list(blocks.values()), records


def overlaps(points):
    """Только геометрия заявленной сетки, без предположения о фактическом массиве цен."""
    participants = set()
    for name, chart in points.items():
        period = chart["период"]
        step = timedelta(minutes=int(period[:-1]) * {"h": 60, "m": 1}[period[-1]])
        times = [datetime.fromisoformat(p[1].replace("Z","+00:00")) for p in chart["точки"]]
        for i, a in enumerate(times):
            for b in times[i+1:]:
                if b-a <= 2*step:
                    require(b-a == 2*step, "Смена схемы пересечений")
                    for start in ("рисунка", "января"):
                        if start == "января" and name == "02.4 рост":
                            continue
                        label = f"{name} {period}, счёт с {start}"
                        participants.update((label, t.strftime("%m-%d %H:%M")) for t in [a,b])
                    print(name, "общая середина", a+step)
    return participants


def events_19(raw):
    counts, unique = Counter(), {}
    for i, line in enumerate(raw.splitlines()[20:39], 21):
        heading, geometry, result = line.split(' | ')
        signature = (heading.split(' автор ')[0].split()[-1], geometry)
        pair = tuple(r == 'да' for r in result.split(' / '))
        require(len(pair) == 2 and unique.setdefault(signature, pair) == pair, line)
        counts[pair] += 1
        if not all(pair):
            print("branches.txt", i, line)
    print("Строки", counts, "различные события", Counter(unique.values()))


def main(hq, lesson):
    base = Path(lesson)/'tools/hq19/l1_4'
    raw = read(Path(hq)/'tools/hq19/recheck/variants.log',
               '0fb6ecc9523019ab36ce61a4db16dd93c48cb758de9ca25c82db1b7bd890716f')
    points = json.loads(read(base/'source/points.json',
                        '4538d56d8f6d9a2c5534ab2a973c88dc308296c3f1f186cc37de17e543b60373'))
    code = read(base/'source/variants.js',
                'e889ddabcd0afac1084909e1f0928764fe287a4f4d7ea9ea6417321186da8792')
    cases = read(base/'orig73/branches.txt',
                 'fb1ba2081ab7915bc86d889b5ea79958c2dfcfe2e23bf6dc1158eb4b12841cf6')
    demo = read(base/'lh8/lh.txt',
                'b09c9a54ee8d6be2f068d9360c85efc6aaff83371ca0fa7d1686b758b88dcbc9')
    targets = addresses(points, code)
    blocks, rows = parse(raw, targets)
    require(blocks[3] == blocks[4] == blocks[5] and rows[31:40] == rows[41:50] == rows[51:60],
            "Проверить случаи 0,4–0,6")
    universe = {(label,t) for label, ts in targets.items() for t in ts}
    print("Пропуски при 0,4–0,6", sorted(universe-blocks[3][0]))
    print("Лишние при 0,4–0,6", sorted(blocks[3][1]))
    for a,b in [(0,2),(2,3),(0,3),(2,6)]:
        x,y = blocks[a], blocks[b]
        print("Строки", 1+10*a, "→", 1+10*b, "добавлены", sorted(y[0]-x[0]),
              "потеряны", sorted(x[0]-y[0]), "BOS меняется", [key for key in x[2] if x[2][key]!=y[2][key]])
    added = blocks[3][0] - blocks[0][0]
    require(len(added) == 12 and added == overlaps(points) and not blocks[0][0]-blocks[3][0],
            "Изменился состав прибавки или пересечений")
    require(blocks[2][0] == blocks[6][0] and blocks[2][2] == blocks[6][2], "Сопоставить 0,7 с №1376")
    print("Дополнительно у 0,7", sorted(blocks[6][1]-blocks[2][1]))
    print("Исчезло у 0,7", sorted(blocks[2][1]-blocks[6][1]))
    events_19(cases)
    for line in demo.splitlines()[6:9]:
        print(line.split(' | ')[0], line.split(' | ')[-1])


if __name__ == '__main__':
    main(*sys.argv[1:])

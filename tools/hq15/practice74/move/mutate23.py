"""Подмены ученика 02.3: ловит ли их закрытая серия и широкая сверка. Файлы ответов не меняет.

python3 -B mutate23.py ПАПКА_ЦЕН ИМЯ_СЕРИИ
"""
import json, sys, types
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'practice73'))
import movekey, key
from survey import load

SRC = (HERE / 'mover.py').read_text()
MUT = {
    'порог 20 -> 25': ("100 * part <= 20 * whole", "100 * part <= 25 * whole"),
    'порог 45 -> 50': ("100 * part < 45 * whole", "100 * part < 50 * whole"),
    'откаты не сбрасываются на сломе': ("        self.legs, self.base_one = [], had and one", "        self.base_one = had and one"),
    'началом хода взят край того же отката': ("self.legs.append(dict(begin=begin,", "self.legs.append(dict(begin=self.base,"),
    'боковик после 20 тихих свечей': ("len(self.bars) - 1 - last['at'] < 30", "len(self.bars) - 1 - last['at'] < 20"),
    'боковику хватает трёх заходов': ("len(seq) >= 4", "len(seq) >= 3"),
    'касание считается от половины диапазона': ("up = 3 * (", "up = 2 * ("),
}


def module(src):
    m = types.ModuleType('mutant')
    exec(compile(src, 'mutant', 'exec'), m.__dict__)
    return m


def series(m, folder, name):
    tasks = [json.loads(l) for l in (HERE / name / 'tasks.jsonl').read_text(encoding='utf-8').splitlines()]
    want = {r['id']: r['ответ'] for r in map(json.loads, (HERE / name / 'expected.jsonl').read_text(encoding='utf-8').splitlines())}
    good = 0
    for t in tasks:
        rows = [r for r in load(folder / t['файл'])[0] if r[0] >= t['с']][:t['длина']]
        good += m.solve(rows) == want[t['id']]
    return good, len(tasks)


def wide(m, folder, step=24):
    good = total = 0
    for path in sorted(folder.glob('*-15m-2026-08.zip')):
        rows = load(path)[0]
        for end in range(159, len(rows), step):
            w = rows[end - 159:end + 1]
            try:
                st = movekey.state(w, movekey.READINGS[0], 0, True)
            except ValueError:
                continue
            if st[0] == 'без оценки':
                continue
            want = {'ждать': st[1]} if st[0] == 'ждать' else {'тип': 'боковик', 'межі': list(st[1])} if st[0] == 'боковик' else \
                {'опори': dict(zip(('початок', 'кінець', 'відкат'), map(list, st[1]))), 'тип': st[2]}
            total += 1
            good += m.solve(w) == want
    return good, total


if __name__ == '__main__':
    folder, name = Path(sys.argv[1]), sys.argv[2]
    print('без подмены: серия %d из %d, широкая %d из %d' % (series(module(SRC), folder, name) + wide(module(SRC), folder)))
    for label, (a, b) in MUT.items():
        assert SRC.count(a) == 1, label
        m = module(SRC.replace(a, b))
        print(f'{label}: серия %d из %d, широкая %d из %d' % (series(m, folder, name) + wide(m, folder)))

"""Г72. Сопряжение g70_gate.py с paired71.py и join71.py из hq17. Только искусственные записи, ученика и ключей нет.

python3 -B g72_couple.py      модули берутся из закреплённого коммита через git во временную папку
"""
import json, subprocess, sys, tempfile
from hashlib import sha256
from pathlib import Path
import g70_gate as gate

COMMIT = '6eaf8ad7ac08539abc18c76a06538fd03212421c'
SERIES = json.loads((gate.HERE / 'series-g70.json').read_text(encoding='utf-8'))


def pack(x):
    data = json.dumps(x).encode()
    return data, sha256(data).hexdigest()


def build(sample, send, plan, item, seal_first):
    cases, log, seals = [], {}, dict(session='fixture', locked={})
    for code in gate.CODES:
        k = int(code.split('.')[0])
        for i in range(100):
            uid = f'{code}-{i:03}'
            if k in (9, 10, 12):
                c, r, _ = item(k)
                if k == 10:
                    seals['locked'][uid] = seal_first('fixture', uid, c['before'], r['first']['first'])
            else:
                c = sample(len(cases), k)
                r = dict(first=send(c)['marks'][0], extra=[])
            c.update(id=uid, symbol='T' + uid, family=uid)
            r.update(id=uid)
            cases.append(c)
            log[uid] = r
    p = plan(*cases)
    p['source_checked'] = True
    return p, log, seals


def main(make, assess):
    kinds = SERIES['линии_для_5']

    def run(change=None, after=None, lines=None):
        p, log, seals = make()
        if change:
            change(p, log, seals)
        packs = [pack(p), pack(list(log.values())), pack(seals)]
        s = gate.filled(SERIES, *(d for _, d in packs))
        s['виды_линий_по_заданиям'] = {f'{c}-{i:03}': kinds[i % 2] for c in ('5.1', '5.2') for i in range(100)}
        if lines:
            lines(s['виды_линий_по_заданиям'])
        if after:                                        # изменение после закрепления отпечатков
            after(p, log, seals)
            packs = [pack(p), pack(list(log.values())), pack(seals)]
        return gate.judge(s, *(b for b, _ in packs), assess)

    def price(*ids):
        return lambda p, log, seals: [log[i]['first'].update(price='111') for i in ids]

    def depth(p, log, seals):
        for i in ('9-000', '9-001'):
            log[i]['first']['part'] = 3

    def later(p, log, seals):
        for i in ('10-000', '10-001'):
            log[i]['first']['later']['price'] = '111'

    def period(p, log, seals):
        for i in ('12-000', '12-001'):
            del log[i]['first']['periods']['1h']

    def early(p, log, seals):                            # первый срез переписан после второго
        log['10-000']['first']['first'] = dict(tf='15m', label='NONE')

    def second(p, log, seals):                           # верный ответ только вторым
        for i in ('6-000', '6-001'):
            right = dict(log[i]['first'])
            log[i].update(first=dict(right, price='111'), extra=[right])

    def lost(p, log, seals):
        del log['7-000']

    n = 0
    for change, want in ((None, []), (price('6-000'), []), (price('6-000', '6-001'), ['вопрос 6: ниже 99%']),
                         (price('5.1-000', '5.1-001'), ['вопрос 5.1: ниже 99%']), (second, ['вопрос 6: ниже 99%']),
                         (depth, ['вопрос 9: ниже 99%']), (later, ['вопрос 10: ниже 99%']), (period, ['вопрос 12: ниже 99%']),
                         (early, ['подсчёт остановлен: first response changed or absent receipt']),
                         (lost, ['подсчёт остановлен: неполный журнал, пропуск должен быть явным'])):
        got = run(change)
        assert got == want, (want, got)
        n += 1
    assert run(after=price('6-000')) == ['подсчёт остановлен: digest']
    # вид линии: нет записи, чужой вид, только один вид
    for lines in (lambda t: t.pop('5.1-000'), lambda t: t.update({'5.2-000': 'линия тренда'}),
                  lambda t: t.update({k: kinds[0] for k in t if k.startswith('5.1')})):
        assert run(lines=lines)
        n += 1

    def outside(p, log, seals):                          # откат взят из предыстории
        for i in ('9-000', '9-001'):
            log[i]['first']['pullback']['open'] = '2026-12-01T02:30:00Z'
    assert run(outside) == ['вопрос 9: ниже 99%']
    n += 1
    # готовая сводка с подделанными числами
    p, log, seals = make()
    (pr, ps), (lr, ls), (sr, ss) = pack(p), pack(list(log.values())), pack(seals)
    s, good = gate.filled(SERIES, ps, ls, ss), json.loads(json.dumps(assess(pr, ps, lr, ls, sr, ss)))
    assert gate.result_faults(s, pr, good) == []
    m = 0
    for path, v in ((('by_skill', '6', 'extra'), -2), (('by_skill', '6', 'correct'), 99.5), (('total', 'unchecked'), False),
                    (('incomplete',), 'false'), (('adapter',), None), (('by_skill', '6', 'correct'), 99)):
        r = json.loads(json.dumps(good))
        x = r
        for q in path[:-1]:
            x = x[q]
        x[path[-1]] = v
        assert gate.result_faults(s, pr, r), path
        m += 1
    print(f'сопряжение OK: 1300 искусственных записей, исходов {n + 1}, подделок сводки отклонено {m}')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        for name in ('check', 'decisions', 'first69', 'paired71', 'join71', 'test_check', 'test_first69', 'test_paired71'):
            (Path(tmp) / (name + '.py')).write_bytes(subprocess.run(
                ['git', '-C', str(gate.HERE), 'show', f'{COMMIT}:tools/bos17/round63/criteria/{name}.py'],
                check=True, capture_output=True).stdout)
        print('join71:', subprocess.run([sys.executable, '-B', 'join71.py', str(gate.HERE)], cwd=tmp, check=True,
                                        capture_output=True, text=True).stdout.strip())
        sys.path.insert(0, tmp)
        from paired71 import assess, seal_first
        from test_check import plan, sample, send
        from test_paired71 import item
        main(lambda: build(sample, send, plan, item, seal_first), assess)

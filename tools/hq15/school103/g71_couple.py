"""Г71. Сопряжение g70_gate.py с first69.py из hq17. Только искусственные задания, ученика и ключей здесь нет.

python3 -B g71_couple.py      модули берутся из закреплённого коммита через git во временную папку
"""
import json, subprocess, sys, tempfile
from hashlib import sha256
from pathlib import Path
import g70_gate as gate

COMMIT = 'b0b69b9254c1d041c3df9e07752dd74e5e2b71c8'
SERIES = json.loads((gate.HERE / 'series-g70.json').read_text(encoding='utf-8'))


def pack(x):
    data = json.dumps(x).encode()
    return data, sha256(data).hexdigest()


def main(review, check, sample, plan):
    def cases():
        out = []
        for i in range(100 * len(gate.CODES)):
            code = gate.CODES[i // 100]
            out.append(sample(i, int(code.split('.')[0])) | {'id': f'{code}-{i % 100:03}'})
        return out

    def run(change=None, series=None):
        cs = cases()
        right = cs[0]['reviews'][0]['expected']
        wrong = dict(right, price='114')
        log = {c['id']: dict(id=c['id'], first=right, extra=[]) for c in cs}
        if change:
            change(cs, log, right, wrong)
        p = plan(*cs)
        p['source_checked'] = True
        pr, ps = pack(p)
        lr, ls = pack(list(log.values()))
        r = json.loads(json.dumps(review(pr, ps, lr, ls)))
        s = gate.filled(SERIES, ps, series or ls)
        return gate.series_faults(s) + gate.result_faults(s, pr, r), p, log

    def bad(*ids):
        return lambda cs, log, right, wrong: [log[i].update(first=wrong) for i in ids]

    def late(cs, log, right, wrong):                    # верный ответ только вторым
        for i in ('6-000', '6-001'):
            log[i].update(first=wrong, extra=[right])

    def disputed(cs, log, right, wrong):
        for r in cs[600]['reviews']:
            r.pop('expected')
            r['state'] = 'disputed'

    assert run()[0] == []
    assert run(bad('6-000'))[0] == []                    # 99 из 100
    assert run(bad('6-000', '6-001'))[0] == ['вопрос 6: ниже 99%']
    assert run(late)[0] == ['вопрос 6: ниже 99%']
    # признаки навыка 5 не прикрывают друг друга: навык 198/200 = 99%, вопрос 5.1 98/100
    assert run(bad('5.1-000', '5.1-001'))[0] == ['вопрос 5.1: ниже 99%']
    assert run(disputed)[0] == ['вопрос 6: однозначных 99'], run(disputed)[0]
    assert run(series='d' * 64)[0] == ['журнал ответов не тот, что закреплён до ключа']
    _, p, log = run()
    old = check(p, [dict(id=k, marks=[v['first']]) for k, v in log.items()])
    s = gate.filled(SERIES)
    assert gate.result_faults(s, b'', old) == ['результат не от подсчёта первых ответов']

    # чего нынешний подсчёт принять не может
    def refused(edit):
        try:
            run(edit)
        except ValueError as e:
            return str(e)
        return None

    def pair(cs, log, right, wrong):                     # два среза одного эпизода для вопроса 10
        cs[1001]['family'] = cs[1000]['family']

    def periods(cs, log, right, wrong):                  # в вопросе 12 ожидается ещё и другой период
        for r in cs[1200]['reviews']:
            r['expected'] = dict(r['expected'], tf='1h')

    assert refused(pair) == 'повтор задания или семейства', refused(pair)
    assert refused(periods) == 'период эталона', refused(periods)
    print('сопряжение OK: 1300 искусственных заданий, 8 исходов как ожидалось; '
          'не поддержаны: два среза одного эпизода (10), несколько периодов в одном ответе (12)')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        for name in ('check', 'decisions', 'first69', 'test_check'):
            (Path(tmp) / (name + '.py')).write_bytes(subprocess.run(
                ['git', '-C', str(gate.HERE), 'show', f'{COMMIT}:tools/bos17/round63/criteria/{name}.py'],
                check=True, capture_output=True).stdout)
        sys.path.insert(0, tmp)
        from check import check
        from first69 import review
        from test_check import plan, sample
        main(review, check, sample, plan)

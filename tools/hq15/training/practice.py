"""Reproducible open exercise. The evaluator owns all expected labels."""
from collections import Counter
from hashlib import sha256
from itertools import groupby
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import random
import shutil
import subprocess
import sys

if __package__:
    from .learner import fit
    from .reference import paired_l1
else:
    from learner import fit
    from reference import paired_l1

HERE = Path(__file__).resolve().parent
PIN = {'reference/enot.py': 'd40bac78ed5a66e66ba0352f2314ec1e180bbfa6aaa3f5820998524d86674720',
       'reference/paired_l1.py': 'cd42b04cd38dba1ceffb50af8457e6ba9c4dfad803959e4f36517c1ccd18b4f8'}


def digest(data):
    return sha256(data).hexdigest()


def write(path, value):
    path.write_bytes((json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + '\n').encode())


def predict(inputs, rule):
    # No ID, key, group, ordering metadata or original length in the request.
    with TemporaryDirectory() as d:
        root = Path(d)
        (root / 'reference').mkdir()
        for name in ('learner.py', 'reference/enot.py'):
            shutil.copyfile(HERE / name, root / name)
        write(root / 'rule.json', rule)
        bootstrap = "import sys,runpy; sys.path.insert(0,'.'); runpy.run_path('learner.py',run_name='__main__')"
        completed = subprocess.run([sys.executable, '-I', '-S', '-B', '-c', bootstrap],
                                   cwd=d, input=inputs, capture_output=True, timeout=90)
        if completed.returncode:
            raise RuntimeError(completed.stderr.decode(errors='replace'))
        return [tuple(json.loads(line)) for line in completed.stdout.splitlines()]


def practice(out):
    inputs = {k: digest((HERE / k).read_bytes().replace(b'\r\n', b'\n')) for k in (*PIN, 'lesson.json', 'learner.py', 'practice.py')}
    if any(inputs[k] != v for k, v in PIN.items()):
        raise ValueError('unexpected dependency revision')
    rule, sizes = fit(json.loads((HERE / 'lesson.json').read_text(encoding='utf-8')))
    if not rule:
        raise ValueError('no unique rule')
    memory = dict(scope='L1-known-levels-clean-only', rule=rule, survivors=sizes,
                  lesson_sha256=inputs['lesson.json'], learner_sha256=inputs['learner.py'])
    out.mkdir(parents=True, exist_ok=True)
    write(out / 'memory.json', memory)
    trained_rule = json.loads((out / 'memory.json').read_text(encoding='utf-8'))['rule']
    cases = paired_l1.generate()
    check = paired_l1.report(cases)
    check.pop('student_ran')  # flag refers to generator-only report
    order = [(i, k) for i, (x, _) in enumerate(cases) for k in range(1, len(x['bars']) + 1)]
    random.Random(503).shuffle(order)
    payload = ''.join(json.dumps(paired_l1.visible(cases[i][0], k), sort_keys=True) + '\n'
                      for i, k in order).encode()
    report = dict(inputs=inputs, anonymous_stream_sha256=digest(payload), open_set=check)
    journal = [[str(i), str(len(x['bars'])), key] for i, (x, key) in enumerate(cases)]
    sample = {}
    for name, candidate in (('empty', None), ('two_body_control', ['close', 2, 1]), ('trained', trained_rule)):
        answers = predict(payload, candidate)
        if len(answers) != len(order):
            raise ValueError('incomplete run')
        history = dict(zip(order, answers))
        counts = Counter()
        matrix = Counter()
        for i, (x, expected) in enumerate(cases):
            n = len(x['bars'])
            # Compact lossless prefix journal, never used for training.
            groups = groupby(history[i, k] for k in range(1, n+1))
            journal[i].append(' '.join(f'{len(list(items))}*{label}/{bar}/{known}'
                                       for (label, bar, known), items in groups))
            early = False
            for k in range(1, n + 1):
                label, bar, known = history[i, k]
                goal = expected if k == n else 'WAIT'
                target = (goal, None, None) if goal == 'WAIT' else (goal, n, n)
                counts['prefix_exact'] += int((label, bar, known) == target)
                if k < n and label in ('CONF', 'BOS'):
                    early = True
            counts['early_sequences'] += int(early)
            counts['final_label_correct'] += int(label == expected)
            counts['final_exact_with_time'] += int((label, bar, known) == target)
            counts['final_abstain'] += int(label == 'UNKNOWN')
            counts['false_events'] += int(expected == 'WAIT' and label in ('CONF', 'BOS'))
            matrix[expected + '→' + label] += 1
            if name == 'trained' and expected not in sample:
                sample[expected] = dict(context={k:v for k,v in x.items() if k!='bars'},
                                        last_three=x['bars'][-3:],
                                        answers=[[k, *history[i, k]] for k in range(n-2, n+1)])
        report[name] = dict(counts, matrix=dict(matrix),
                            responses_sha256=digest(json.dumps(answers).encode()))
    rows = [['index', 'length', 'expected', 'empty', 'two_body_control', 'trained']] + journal
    tsv = ''.join('\t'.join(row) + '\n' for row in rows).encode()
    (out / 'journal.tsv').write_bytes(tsv)
    report['journal_sha256'] = digest(tsv)
    report['examples'] = sample
    write(out / 'run.json', report)
    return report


if __name__ == '__main__':
    runs = practice(HERE / 'practice_copy')
    for case in ('empty', 'two_body_control', 'trained'):
        print(case, runs[case])

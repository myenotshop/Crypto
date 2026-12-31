"""Inspect existing practice outputs. Does not execute student, key or generator."""
import json
import sys
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
from hashlib import sha256
from source73_103ya29 import need, month, possible, counter

SETS = (
    (221, "3e2223e9a5d21c06efdc5ca80836a4b1adbc6a7d3c1a3cd40404ad8d055aec1a",
     "1816c08e25b6eb479cc15bfe911a229863e9c196a39577b95a16cb0f52821f96"),
    (187, "c35605f978331827c144c56aa7bbd0f8e19fff12b90c61acaf0ee0bef241d090",
     "b013d86b6a8f62d715f5351709470183ca3f0ea8456842d4ebe59c22d0267f61")
)


def lines(path, digest=None):
    data = path.read_bytes()
    if digest:
        need(sha256(data).hexdigest() == digest, path.name)
    return [json.loads(l) for l in data.splitlines()]


def words(folder, mine):
    own = [row.split('\t') for row in mine.read_text(encoding='utf8').splitlines()[1:]]
    peer = lines(folder/'w-key.jsonl')
    first = lines(folder/'w-first.jsonl')
    need(len(own) == len(first) == len(peer) == 40, 'words')
    diff = [i for i, (a,b) in enumerate(zip(own,peer),1) if [int(a[1]),a[2]] != b]
    print('40 first', sum(a==b for a,b in zip(first,peer)), 'teacher differences', diff)
    print('absent', sorted(set(range(1,20))-{n for n,_ in peer}))
    speech = (folder/'natural.tsv').read_text(encoding='utf8').splitlines()
    key = (folder/'natural-key.tsv').read_text(encoding='utf8').splitlines()
    actual = lines(folder/'w-natural-first.jsonl')
    need(len(speech) == len(key) == len(actual) == 30, 'speech')
    counts = Counter()
    for row, expected, (n,reason) in zip(speech,key,actual):
        address, target = expected.split('\t')
        need(row.split('\t')[0] == address, address)
        if target == '-':
            counts['skipped'] += 1
            continue
        counts['total'] += 1
        counts['term'] += int(target.split()[0]) == n
        counts['both'] += target == f'{n} {reason}'
        if target == '0 згадка':
            counts['mention_as_claim' if n else 'mention_wrong_reason'] += 1
    print('speech', dict(counts))
    source = (folder/'natural2.tsv').read_text(encoding='utf8').splitlines()
    targets = (folder/'natural2-key.tsv').read_text(encoding='utf8').splitlines()
    outputs = lines(folder/'natural2-first.jsonl')
    need(len(source)==len(targets)==len(outputs)==30,'second count')
    tally = Counter()
    for row,key,record in zip(source,targets,outputs):
        addr, target = key.split('\t')
        need(addr==row.split('\t')[0],addr)
        if target == '-':
            tally['skipped'] += 1
        else:
            tally['total'] += 1
            tally['term'] += record[0] == int(target.split()[0])
            tally['both'] += ' '.join(map(str,record)) == target
    print('speech 2',dict(tally))


def canon(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, allow_nan=False)


def proof(q, rows, e, identifier):
    checks = []
    bytime = {r[0]: r for r in rows}
    if q in ('2','3','4','5.1','8'):
        origin = e.get('от', e.get('свеча'))
        need(e['цена'] in bytime[origin][2:4], (identifier, 'edge'))
        checks.append('edge')
    if q in ('3','4'):
        need(e['известно'] == rows[-1][0] and e['свеча'] <= e['известно'], identifier)
        checks.append('bar-id')
        if q == '3':
            side = {'HH':1,'LL':-1}[e['роль']]
            need(e['цена'] == bytime[e['свеча']][2 if side==1 else 3], identifier)
            need(all(side*(x[4]-x[1])<0 for x in rows[-3:]) and
                 all(side*(x[4]-y[4])>0 for x,y in zip(rows[-3:-1],rows[-2:])), identifier)
            checks.append('closes+edges' if counter(rows,side) else 'closes-only')
    if q == '8':
        need(e['от'] <= e['с'] in bytime, identifier)
    if q in ('5.2','6','7','10'):
        active = e[1] if q=='10' else e
        if 'уровень' in active and active['уровень'] is not None:
            level = active['уровень']
            if q != '10':
                need(active['свеча'] == rows[-1][0], identifier)
            ok = any(rows[j][2 if d==1 else 3] == level for d in (1,-1)
                     for j in possible(rows,d))
            if not ok:
                checks.append('review-third')
                return checks
            checks.append('possible-third')
    if q == '9':
        (ta,a),(tb,b),(td,d) = (e[k] for k in ('начало','конец','откат'))
        need(ta < tb < td and td >= rows[-21][0], (identifier,'order'))
        i,j = (3,2) if a<b else (2,3)
        need(bytime[ta][i] == a and bytime[tb][j] == b and bytime[td][i] == d,
             (identifier,'price'))
        need(Fraction(*e['доля']) == Fraction(b-d,b-a), (identifier,'depth'))
        bound = min if a<b else max
        checks.append('full-window' if d == bound(r[i] for r in rows[-21:]) else 'only-after-end')
        need(d == bound(r[i] for r in rows[-21:] if r[0] > tb), (identifier,'pullback'))
    return checks


def series(root, spec, history):
    n, dt, de = spec
    tasks = lines(root/'tasks.jsonl',dt)
    expected = lines(root/'expected.jsonl',de)
    actual = lines(root/'first.jsonl', {
        221: '5224ddaed17d49351e87032fd71d9d3909a89d0431fafa9b234426682cac686e',
        187: '4ef7933250662e5ba5d44299ac5f6c2919ffb2f087d545efac76e06c498c62bf'
    }[n])
    need(len(tasks)==len(expected)==n and len(set(t['id'] for t in tasks))==n, 'size')
    need(len(actual)==n, 'attempts')
    count, tests, errors = Counter(), Counter(), []
    for index,(t,k) in enumerate(zip(tasks,expected)):
        identifier, q = t['id'], t['вопрос']
        need(identifier == k['id'],identifier)
        name, start = t['файл'], t['с']
        allbars = month(root/'raw',name)
        pos = (start-allbars[0][0])//900
        rows = allbars[pos:pos+t['срез']+1]
        need(len(rows)==t['срез']+1 and start==rows[0][0], identifier)
        end = rows[-1][0]+900
        prior = history[name.split('-')[0]]
        need(all(end<=a or start>=b for a,b in prior), identifier)
        prior.append((start,end))
        e = k['ответ']
        count[q]+=1
        labels = proof(q, rows, e, identifier)
        tests.update(labels)
        if set(labels) & {'only-after-end','review-third','closes-only'}:
            print(identifier, labels)
        if q in ('1','11'):
            tests['short' if len(rows)==16 else 'long'] += 1
            tests['by_size'] += (len(rows)==16) == ('ждать' in e)
        r = actual[index]
        need(r['id']==identifier,identifier)
        if q=='10':
            stamp = sha256(canon([identifier,r['ответ'][0]]).encode()).hexdigest()
            need(stamp==r['первый_закреплён'],identifier)
            tests['stamp']+=1
        if canon(r['ответ']) != canon(e):
            errors.append(identifier)
    print(n,dict(count),dict(tests),'mismatch',errors)


if __name__ == '__main__':
    a,b = map(Path,sys.argv[1:])
    words(a,Path(__file__).with_name('words-103ya29.tsv'))
    history = defaultdict(list)
    for path,spec in zip((a,b),SETS):
        series(path,spec,history)
    print('symbols',len(history))

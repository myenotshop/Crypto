"""Только контроль покрытия источников и адресов Л1. Ничего не извлекает и не отправляет."""
from collections import Counter
from pathlib import Path
from hashlib import sha256
from sys import argv
from hearing_103ya10 import check, merge, table

HERE = Path(__file__).resolve().parent
LAST = 109763243  # исключённая граница, отсчёты 00, 16 кГц
SHA = {'windows.tsv':'be21b824b58de8dbb744a9b7bed0f874950a536988f821211d0cb324191e7f53',
       'corrections.tsv':'d3c010be2e0bf0560b64de03142ffaad4f797010c315f0d7644012a1586482a5'}


def personal(root, name):
    txt = (root / 'tools/hq15/speech68' / name).read_text(encoding='utf-8')
    check(sha256(txt.encode()).hexdigest() == SHA[name], name)
    return [l.split('\t') for l in txt.splitlines()[1:]]


def span(a, b):
    return 16*int(a), 16*int(b)


def duration(windows):
    return sum(b-a for a, b in windows)


def status(interval, windows):
    a, b = interval
    check(0 <= a < b <= LAST, 'source bounds')
    n = sum(max(0, min(b, y)-max(a, x)) for x, y in windows)
    return 'полно' if n == b-a else 'часть' if n else 'вне'


def audit(root):
    for name, digest in [('lesson','047a2441c9cfdcf1b4737f9cbc2ee470b667c81d3190400272ff3236fa59df21'),
                         ('focus-103ya10','b116fc74d9ca616a01a07c6f62782a4874c4efdf72a75620bea7830195b3f3dd'),
                         ('source-r2-103ya12','194530a7daa502fb580a0ba35ea9152f670851e6524ba9d40c0d3a29799853d1')]:
        txt = (HERE / (name+'.tsv')).read_text(encoding='utf-8')
        check(sha256(txt.encode()).hexdigest() == digest, name)
    lesson = table('lesson')
    cue = {int(r[0]):span(*r[1:3]) for r in lesson}
    check(len(cue) == len(lesson) == 2324, 'SRT')
    cuts = personal(root, 'windows.tsv')
    fixes = personal(root, 'corrections.tsv')
    g67 = table('source-r2-103ya12')
    check(len(cuts) == 53 and len(fixes) == 98 and len(g67) == 23, 'scope')
    check([r[0] for r in fixes] == [f'R{i:03}' for i in range(1,99)], 'id')
    groups = {key:merge([span(*r[4:6]) for r in cuts if r[0] in key])
              for key in ('А','Б','В','АБ','АБВ')}
    previous = merge([span(*r[6:8]) for r in table('focus-103ya10')] +
                     [span(a,b) for a,b in [(502460,575820),(2284340,2360840),
                                            (5319810,5388890),(5493220,5587930)]])
    check(len(previous) == 20 and duration(previous) == 1520250*16, 'G67')
    groups['20'] = previous
    groups['вместе'] = merge(previous + groups['АБВ'])
    rows = []
    for r in fixes:
        key, kind, n = r[0], r[1], int(r[2])
        window = span(*r[3:5])
        check(window == ((cue[n][1],cue[n+1][0]) if kind=='вставка' else cue[n]), key)
        rows.append((key,n,n,window))
    for i, r in enumerate(g67,1):
        lo, hi = map(int,r[:2])
        check(span(*r[2:4]) == (cue[lo][0],cue[hi][1]), 'G67 cue')
        rows.append((f'Г67.{i:02}',lo,hi,span(*r[2:4])))
    check(all(status(r[-1],previous)=='полно' for r in rows[98:]), 'G67 coverage')
    rows.extend([('проба.1',1,3,span(0,9200)),
                 ('проба.2',1084,1088,span(3425000,3435000)),
                 ('проба.3',2322,2324,(6850000*16,LAST)),
                 ('край.1',1,1,(0,cue[1][0])), ('край.2',2324,2324,(cue[2324][1], LAST)),
                 ('повтор.475',475,476,span(1381500,1386000)),
                 ('повтор.633',633,634,span(2090020,2094650)),
                 ('ответ.1585',1585,1586,span(4761740,4763380)),
                 ('число.2308',2308,2309,span(6811150,6817760)),
                 ('вопрос.623',623,624,span(2058800,2061580)),
                 ('исправление.1800',1800,1801,span(5432610,5444010))])
    # У незакрытых адресов оставить соседние титры. Это адреса обзора, не метки слов.
    additions = []
    for key,lo,hi,(a,b) in rows:
        if status((a,b),groups['вместе'])!='полно':
            first = max(1,lo-1)
            last = min(2324,hi+1)
            additions.append((min(a,cue[first][0]),max(b,cue[last][1])))
    # Не разрезать короткую паузу, когда два фрагмента почти соприкасаются.
    blocks = []
    for a, b in merge(groups['вместе'] + additions):
        if blocks and a - blocks[-1][1] <= 8000:
            blocks[-1] = (blocks[-1][0], b)
        else:
            blocks.append((a, b))
    groups['с_дополнениями'] = blocks
    result = ['\t'.join(['адрес','от_отсчёта','до_искл','от_№','до_№',*groups])]
    for key,lo,hi,(a,b) in rows:
        values = [status((a,b), windows) for windows in groups.values()]
        check(values[-1]=='полно','missing '+key)
        result.append('\t'.join(map(str,[key,a,b,lo,hi,*values])))
    for name, windows in groups.items():
        print(name, len(windows), duration(windows)/16000, 'с',
              *[dict(Counter(status(r[-1],windows) for r in part))
                for part in (rows[:98],rows[98:121],rows[121:])])
    print('добавления с соседями',len(merge(additions)), duration(merge(additions))/16000)
    blocks = groups['с_дополнениями']
    check(blocks[0][0] == 0 and blocks[-1][1] == LAST, 'края')
    check(all(a < b < c < d for (a,b),(c,d) in zip(blocks,blocks[1:])), 'окна')
    check(all(status(w,blocks)=='полно' for w in previous + groups['АБВ']), 'история')
    times = ['номер\tот_отсчёта\tдо_искл\tчастота_Гц']
    times.extend(f'{i}\t{x}\t{y}\t16000' for i,(x,y) in enumerate(blocks,1))
    return '\n'.join(result)+'\n', '\n'.join(times)+'\n'


if __name__ == '__main__':
    result, times = audit(Path(argv[1]))
    check(times == (HERE/'windows-103ya16.tsv').read_text(encoding='utf-8'), 'windows')
    check(result == (HERE/'coverage-103ya16.tsv').read_text(encoding='utf-8'), 'table')
    print('OK')

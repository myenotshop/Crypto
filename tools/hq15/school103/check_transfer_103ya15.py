"""Сверка готовых материалов Г68 и решений 103Я15. Чтение локальной копии без записи."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
DIGEST = {
    "speech68/corrections.tsv": "d3c010be2e0bf0560b64de03142ffaad4f797010c315f0d7644012a1586482a5",
    "speech68/map.tsv": "05cb79f94984dc7f945d9b77d0b4f2c8de304bf4fc639527eab10f3c4edb2acf",
    "speech68/L1-work.srt": "1a38163eb0522a5145cebaf0302b0af6c31cfd329d4a34db44c5cc00222448f7",
    "speech68/L1-work.txt": "e8345111e91a3476d029dea4146542c7d43dbfc96c3095e395076b6b68511c72",
    "school103/lesson.tsv": "047a2441c9cfdcf1b4737f9cbc2ee470b667c81d3190400272ff3236fa59df21",
    "school103/g68-links.tsv": "14c25035c7ad7055a4738d734e0d18ffe65d19c273176d49a30f0368b824a0d8"
}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def table(s):
    return [line.split('\t') for line in s.splitlines()[1:]]


def ms(s):
    h, m, sec, milli = map(int, re.split(':|,', s))
    return ((h * 60 + m) * 60 + sec) * 1000 + milli


def check(files, review):
    data = table(files['speech68/corrections.tsv'])
    mapping = table(files['speech68/map.tsv'])
    cue = table(files['school103/lesson.tsv'])
    extra = table(files['school103/g68-links.tsv'])
    sub = files['speech68/L1-work.srt'].strip().split('\n\n')
    txt = files['speech68/L1-work.txt'].splitlines()[2:]
    require(len(sub) == len(txt) == len(mapping) == 2338 and len(cue) == 2324, 'объём')
    require([r[0] for r in data] == [f'R{i:03}' for i in range(1, 99)], 'журнал')
    by_id = {r[0]: r for r in data}
    prior = [r for r in data if r[7] not in {'кандидат по тексту', 'по образцу'}]
    decisions = table(review)
    require(len(decisions) == len(prior) == 79, 'состав сверки')
    for d, r in zip(decisions, prior):
        require(len(d) == 6 and d[:3] == [r[0], r[2], r[7]] and d[5].strip(), 'привязка')
        addr = r[12].split(';')[0]
        path = addr[5:] if addr.startswith('hq17:') else 'tools/hq15/' + addr
        require(re.fullmatch(r'https://github\.com/myenotshop/Crypto/blob/[a-f0-9]{40}/'
                             + re.escape(path) + r'#L[1-9][0-9]*', d[4]), 'адрес основания')
    seen, punct, links, inserted = [], [], [], []
    expected = 0
    for i, (m, block, line) in enumerate(zip(mapping, sub, txt), 1):
        num, when, words = block.split('\n')
        lo, hi = when.split(' --> ')
        require(num == m[0] == str(i) and [str(ms(lo)), str(ms(hi))] == m[2:4], 'время')
        is_gap = m[1].startswith('после ')
        n = int(m[1].split()[-1])
        if not is_gap:
            expected += 1
        require(n == expected and cue[n-1][0] == str(n), 'порядок')
        clocks = [cue[n-1][2], cue[n][1]] if is_gap else cue[n-1][1:3]
        require(m[2:4] == clocks, 'исходное время')
        src = ('после ' if is_gap else '') + f'№{n}'
        require(line == f'[{lo[:8]} · {src}] {words}', 'текст и SRT')
        if m[4] == '-':
            require(not is_gap, 'вставка без основания')
            continue
        for key in m[4].split(','):
            r = by_id[key]
            require(r[2:5] == [str(n), *clocks] and (r[1] == 'вставка') == is_gap, 'тип и адрес')
            first = 'Людочка' if r in prior else 'нет'
            require(r[9:11] == [first, 'нет'], 'независимая проверка')
            if r[6] not in {'—', '[удалить]'}:
                require(r[6] in words, 'утрачено чтение')
            seen.append(key)
            if re.search(r'[?.]\?›|\?›\?', words):
                punct.append(key)
            old = set(','.join(cue[n-1][4:7]).split(',')) - {'-'}
            require(old == set(r[11].split(',')) - {'-'}, 'связи основы')
            add = sorted(int(x[1]) for x in extra if x[0] == 'SRT'
                         and int(x[2]) <= n <= int(x[3]) and x[1] not in old)
            if add:
                (inserted if is_gap else links).append((key, add))
    require(expected == 2324 and sorted(seen) == sorted(by_id), 'полнота')
    require(punct == ['R019','R020','R021','R045'], 'пунктуация')
    require(links == [('R064',[64,69]), ('R065',[63])] and inserted == [('R016',[32])], 'Г68')
    counts = Counter(d[3] for d in decisions)
    require(counts == {'Сходится':47,'Правка':16,'Уточнить':5,'Спорно':11}, 'решения')
    return counts, punct, links, inserted


if __name__ == '__main__':
    root = Path(sys.argv[1]) / 'tools/hq15'
    files = {p:(root / p).read_text(encoding='utf-8') for p in DIGEST}
    for p, s in files.items():
        require(sha256(s.encode()).hexdigest() == DIGEST[p], 'другая версия ' + p)
    review = (HERE / 'transfer-103ya15.tsv').read_text(encoding='utf-8')
    print(check(files, review))
    for key, old, new, error in [
        ('speech68/map.tsv','\tR075\n','\t-\n','полнота'),
        ('speech68/corrections.tsv','Людочка\tнет','Людочка\tда','независимая проверка'),
        ('speech68/L1-work.txt','‹трейдингу›','другое','текст и SRT'),
        ('speech68/L1-work.srt','00:00:00,470','00:00:00,471','время'),
        ('school103/g68-links.tsv','SRT\t63\t1695','SRT\t62\t1695','Г68'),
        ('review','R001\t','R002\t','привязка')
    ]:
        edited = files.copy()
        edited['review'] = review
        require(old in edited[key], 'нет подмены')
        edited[key] = edited[key].replace(old, new, 1)
        try:
            check(edited, edited['review'])
        except ValueError as exc:
            require(str(exc) == error, str(exc))
        else:
            raise ValueError('подмена пропущена')
    print('OK · 6/6 подмен отклонено')

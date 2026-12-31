"""Открытая настройка и сравнение трёх бесплатных локальных способов на разобранных фразах. Третью серию не читает."""
import json, re, sys, warnings
from collections import Counter
from pathlib import Path
warnings.filterwarnings('ignore')
H = Path(__file__).resolve().parent
P = H.parents[1] / 'practice73' / 'words'
sys.path[:0] = [str(H), str(P)]
import reader, reader74


def data():
    out = []
    for t, k in zip((P / 'phrases.txt').read_text().splitlines(), (P / 'key.jsonl').read_text().splitlines()):
        a, b = json.loads(k)
        out.append(('фразы', t, a, b))
    for n in ('natural', 'natural2'):
        for t, k in zip((P / f'{n}.tsv').read_text().splitlines(), (P / f'{n}-key.tsv').read_text().splitlines()):
            k = k.split('\t')[1]
            if k != '-':
                out.append((n, t.split('\t')[1], int(k.split(' ', 1)[0]), k.split(' ', 1)[1]))
    return out


def learned(train, tests):
    """Обучаемый вариант: логистическая регрессия на начальных формах, вид ответа и термин отдельно."""
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    def lem(t):
        s = reader74.clean(t)
        w = [reader74.lemma(x)[0] for x in re.findall(r"[\w']+", s)] + (['ЗНАКПИТАННЯ'] if '?' in s else [])
        return ' '.join(w + [f'ТЕРМІН{n}' for _, n, _ in reader74.names(s)])
    X = [lem(t) for _, t, _, _ in train]
    out = [lem(t) for t in tests]
    res = []
    for col in (2, 3):
        m = make_pipeline(TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, token_pattern=r'\S+'), LogisticRegression(C=20, class_weight='balanced', max_iter=2000))
        m.fit(X, [str(r[col]) for r in train])
        res.append(m.predict(out))
    return [(int(a) if b == 'так' else 0, b) for a, b in zip(*res)]


if __name__ == '__main__':
    D = data()
    loo = [learned(D[:i] + D[i + 1:], [D[i][1]])[0] for i in range(len(D))]
    score = {'правила 73': Counter(), 'правила 74': Counter(), 'обучаемый, по одному вне обучения': Counter()}
    for (src, t, a, b), l in zip(D, loo):
        r = reader74.read(t)
        for name, got in (('правила 73', tuple(reader.read(t))), ('правила 74', (r['термін'], r['причина'])), ('обучаемый, по одному вне обучения', l)):
            score[name][src, 'термин'] += got[0] == a
            score[name][src, 'с причиной'] += tuple(got) == (a, b)
        if '-v' in sys.argv and (r['термін'], r['причина']) != (a, b):
            print(src, (a, b), (r['термін'], r['причина'], r['вид'], r['фрагмент']), t[:130])
    n = Counter(d[0] for d in D)
    for k, c in score.items():
        print(k, {f'{a}: {b}': f'{v} из {n[a]}' for (a, b), v in sorted(c.items())})

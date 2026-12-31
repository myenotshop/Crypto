"""python3 exam_recount.py ОТЧЁТ.json — второй счёт итоговой проверки, без кода Енота. Файл: {"protocol": тело протокола, "report": отчёт}."""
import json
import sys

SIZES = (.005, .01, .02, .05, .1, .2)


def clip(r):
    return min(3, max(-3, r))


def worth(trades, side, m):
    worst = m + 3 if side < 0 else 3 - m
    total = 0
    for s in SIZES:
        free, held = 1 / 6, {}
        moments = sorted({x['opened'] for x in trades} | {x['closed'] for x in trades if x['r'] is not None})
        opened, closed = {}, {}
        for x in trades:
            opened.setdefault(x['opened'], []).append(x)
            if x['r'] is not None:
                closed.setdefault(x['closed'], []).append(x)
        for t in moments:
            new = opened.get(t, [])
            if new:
                a = min(s, 1 / (len(new) * worst)) * free
                for x in new:
                    held[x['id']] = a
                free = max(0, free - a * worst * len(new))
            for x in closed.get(t, []):
                free += held.pop(x['id']) * (worst + side * (m - clip(x['r'])))
        total += free
    return total


def answer(trades, mu, need):
    r = [x['r'] for x in trades if x['r'] is not None]
    up, below, loss = worth(trades, -1, 0), worth(trades, 1, mu), worth(trades, 1, 0)
    deep, high = any(x < -3 for x in r), any(x > 3 for x in r)
    yes = up >= need and sum(min(x, 3) for x in r) - 3 * (len(trades) - len(r)) > 0
    less, bad = below >= 20 and sum(r) < mu * len(r), loss >= 20 and sum(r) < 0
    if yes:
        word = 'unknown' if deep else 'less' if less else 'yes'
    elif high:
        word = 'unknown'
    else:
        word = 'loss' if bad else 'no' if less else 'unknown'
    return word, up, below, loss


def recount(p, rep):
    trades, near = rep['list'], lambda a, b: abs(a - b) <= 1e-9 * max(1, abs(a), abs(b))
    done = [x for x in trades if x['r'] is not None]
    wrong = []
    if len({x['id'] for x in trades}) != len(trades):
        wrong.append('повтор сделки')
    if p['need'] != 20 * p['attempt'] * (p['attempt'] + 1):
        wrong.append('порог не по числу попыток')
    if rep['trades'] != len(done) or rep['open'] != len(trades) - len(done):
        wrong.append('число сделок')
    if any(not p['start'] <= x['opened'] < p['end'] or x['r'] is not None and not x['opened'] < x['closed'] <= p['end'] for x in trades):
        wrong.append('сделка вне срока')
    if any(not near(x['gross'] - x['costs'] - x['funding'], x['r']) or x['costs'] <= 0 for x in done):
        wrong.append('расходы не сходятся')
    for key, field in (('net', 'r'), ('gross', 'gross'), ('costs', 'costs'), ('funding', 'funding')):
        if done and not near(sum(x[field] for x in done) / len(done), rep[key]):
            wrong.append('среднее ' + key)
    if rep['delisted'] != sum(x.get('why') == 'delisted' for x in trades) or any(x['r'] is not None and x['why'] == 'delisted' for x in trades):
        wrong.append('снятая монета')
    if trades and not near(rep['worst'], sum(-3 if x['r'] is None else x['r'] for x in trades) / len(trades)):
        wrong.append('среднее с открытыми')
    if not near(rep['upClosed'], worth(done, -1, 0)):
        wrong.append('итог без открытых')
    word, *worths = answer(trades, p['mu'], p['need'])
    if word != rep['answer'] or not all(near(a, rep[k]) for a, k in zip(worths, ('up', 'below', 'loss'))):
        wrong.append(f'ответ {word}, в отчёте {rep["answer"]}')
    more = (p['cfg']['fee'] + 2 * p['cfg']['slip']) / (p['cfg']['fee'] + p['cfg']['slip']) - 1
    hard = [x if x['r'] is None else {**x, 'r': x['r'] - x['costs'] * more} for x in trades]
    if answer(hard, p['mu'], p['need'])[0] != rep['hard']['answer']:
        wrong.append('двойное проскальзывание')
    return word, wrong


if __name__ == '__main__':
    with open(sys.argv[1], encoding='utf8') as f:
        word, wrong = recount(**{'p' if k == 'protocol' else 'rep': v for k, v in json.load(f).items()})
    print(word, '· сошлось' if not wrong else '· НЕ СОШЛОСЬ: ' + '; '.join(wrong))
    sys.exit(bool(wrong))

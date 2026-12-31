"""Отдельный пересчёт испытаний виртуального счёта. Код Енота не используется.

python3 recount.py журналы.jsonl     журналы пишет node trials.js ПАПКА журналы.jsonl

Деньги считаются только из записей: каждая сделка заново из цен, объёма и направления.
"""
import json
import sys


def check(run):
    start = 1000.0
    paid = top = money = start
    good = bad = worst = share = 0.0
    count = 0
    faults = []
    for e in run['events']:
        if e['type'] == 'refill':
            need = run['risk'] * start if run['pack'] == 'fixed' else 0
            # Точную границу 5 USDT проверяют тесты. Здесь грубая: со стопом до 100% цены хватает 5 / риск.
            if e['amount'] != start or money >= max(need, 5 / run['risk']):
                faults.append('лишнее пополнение')
            money, paid, top = money + start, paid + start, top + start
            if abs(e['deposited'] - paid) > 1e-6:
                faults.append('внесено')
            continue
        move = (e['price'] - e['entry']) * e['qty'] * e['d']
        cost = (e['price'] + e['entry']) * e['qty'] * 0.0007
        net = move - cost - (e['funding'] or 0)
        if e['qty'] * (abs(e['entry'] - e['stop']) + .0007 * (e['entry'] + e['stop'])) > run['risk'] * (start if run['pack'] == 'fixed' else money) * (1 + 1e-9):
            faults.append('риск выше заданного')
        if e['qty'] * e['entry'] > money * (10 if run['pack'] == 'fixed' else 1) * (1 + 1e-9):
            faults.append('позиция больше счёта')
        money += net
        count += 1
        if net > 0:
            good += net
        else:
            bad -= net
        if abs(e['net'] - net) > 1e-6 or abs(e['equity'] - money) > 1e-5:
            faults.append('сделка или остаток')
        top = max(top, money)
        worst, share = max(worst, top - money), max(share, (top - money) / top)
    mine = dict(deposited=paid, equity=money, earned=good, lost=bad, net=money - paid, trades=count, drop=worst, dropShare=share)
    faults += [k for k, v in mine.items() if abs(run[k] - v) > 1e-4]
    return faults


if __name__ == '__main__':
    runs = trades = wrong = 0
    with open(sys.argv[1], encoding='utf8') as f:
        for text in f:
            run = json.loads(text)
            faults = check(run)
            runs, trades = runs + 1, trades + run['trades']
            if faults:
                wrong += 1
                print(run['pack'], run['name'], run['tf'], run['width'], run['risk'], sorted(set(faults)))
    print(f'прогонов {runs}, сделок {trades}, с расхождением {wrong}')
    sys.exit(bool(wrong))

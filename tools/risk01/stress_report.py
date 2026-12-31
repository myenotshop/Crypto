"""Tables from stress.csv. Groups of settings, never a winner. Usage: python3 stress_report.py stress.csv"""
import csv
from statistics import mean, median
import sys

NAMES = dict(fair='Ровный', edge='С преимуществом', streaks='Серии убытков', gaps='Скачки',
             costly='Дорогой', crowd='Толпа', history='История')


def table(head, rows):
    print('| ' + ' | '.join(head) + ' |\n|' + '---|' * len(head))
    for r in rows:
        print('| ' + ' | '.join(str(x).replace('.', ',') for x in r) + ' |')
    print()


def pct(x):
    return f'{x / 100:.0f}%'.replace('-', '−')


def pick(rows, **want):
    return [r for r in rows if all(r[k] == v for k, v in want.items())]


if __name__ == '__main__':
    with open(sys.argv[1], newline='') as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for k in list(r)[7:]:
            r[k] = float(r[k])
    free = dict(total='none', day='none', drawdown='none')
    sizes = '0.5 1 2 5 10 25 none'.split()

    print('### Без лимитов: итог дорожки, середина и худшая\n')
    table(['Рынок', *(f'{s}%' if s != 'none' else 'на всё' for s in sizes)], [
        [NAMES[m]] + [f"{pct(median(r['net'] for r in x))} / {pct(min(r['net'] for r in x))}"
                      for s in sizes for x in [pick(rows, market=m, trade=s, **free)]] for m in NAMES])
    print('### Без лимитов: счетов с потерей 90% и больше, из них с долгом\n')
    table(['Рынок', *(f'{s}%' if s != 'none' else 'на всё' for s in sizes)], [
        [NAMES[m]] + [f"{sum(r['ruined'] for r in x):.0f} / {sum(r['debt'] for r in x):.0f}"
                      for s in sizes for x in [pick(rows, market=m, trade=s, **free)]] for m in NAMES])
    print('### Что добавляет один лимит: все рынки, риск на сделку 2% и 10%\n')
    for s in ('2', '10'):
        out = []
        for name, want in [('нет', free)] + [(f'просадка {x}%', dict(free, drawdown=x)) for x in ('50', '25', '10')] + [
                (f'день {x}%', dict(free, day=x)) for x in ('10', '5', '2')] + [
                (f'общий {x}%', dict(free, total=x)) for x in ('50', '15', '5')] + [
                ('всё строго', dict(total='5', day='2', drawdown='10'))]:
            x = pick(rows, trade=s, **want)
            out.append([name, f"{sum(r['trades'] for r in x):.0f}", f"{sum(r['refused'] for r in x):.0f}",
                        pct(mean(r['net'] for r in x)), pct(min(r['net'] for r in x)), pct(max(r['max_dd'] for r in x)),
                        *(f'{sum(r[k] for r in x):.0f}' for k in
                          ('halts', 'frozen', 'day_bans', 'liquidations', 'ruined', 'debt', 'accounts'))])
        print(f'Риск на сделку {s}%.\n')
        table('Лимит,Сделок,Отказов,Итог в среднем,Худшая дорожка,Просадка макс.,Остановок,Застыло,Запретов дня,'
              'Принуд. закрытий,Разорений,С долгом,Счетов'.split(','), out)
    print('### Насколько просадка ушла за лимит, в процентах счёта\n')
    out = []
    for m in NAMES:
        line = [NAMES[m]]
        for limit in ('10', '25', '50'):
            x = [r for r in pick(rows, market=m, drawdown=limit, total='none') if r['trades']]
            hit = [r['over'] for r in x if r['halts']]
            line.append(f'{pct(median(hit))} / {pct(max(hit))}' if hit else '—')
        out.append(line)
    table(['Рынок', 'лимит 10%, середина / худший', 'лимит 25%', 'лимит 50%'], out)
    dead = [r for r in rows if not r['trades']]
    print('Настроек, в которых ни одна сделка невозможна:', len({r['setting'] for r in dead}))
    print(sorted({tuple(r[k] for k in ('trade', 'total', 'day', 'drawdown')) for r in dead}))

"""Числа для отчёта: снимок STRK 24.12.2026 и искусственные продолжения этого снимка."""
import impact as m

X = m.load_example()
BIDS, ASKS = ([tuple(r) for r in X[s]] for s in ('bids', 'asks'))
U = 10 ** 6                                            # тики x единицы в 1 USDT
KW = dict(t0=0, deadline=60_000, latency=100, max_age=1000, taker_pct='0.04', maker_pct='0.04')
SIZES = 8649022, 500000


def moved(k):
    return [(p + k, q) for p, q in BIDS], [(p + k, q) for p, q in ASKS]


print('Глубина, тыс. USDT')
for name, rows in (('bids', BIDS), ('asks', ASKS)):
    print(name, *((x, round(float(m.depth(rows, x)[0]) / U / 1000, 1), m.depth(rows, x)[1]) for x in ('0.1', '0.3', '0.5')))
    print('  предел STRK при среднем отклонении 2, 5, 10, 20 б.п.', *((b, m.capacity(rows, b)[0] / 10) for b in (2, 5, 10, 20)))

print('\nПотеря к лучшей цене решения, USDT, без комиссии. TWAP: 5 частей, пауза 10 с')
for q in SIZES:
    for side, rows in (('sell', BIDS), ('buy', ASKS)):
        away = -1 if side == 'sell' else 1
        still = [(t, BIDS, ASKS) for t in range(0, 60_001, 1000)]
        def run(plan, frames=still, **k):
            r = m.simulate(frames, side, q, plan, pause=10_000, **KW, **k)
            assert r['open'] == 0
            return round(r['loss'] / U, 2)
        one = run('whole')
        print(q / 10, side, 'целиком', one, '| 5 сразу', run('burst'), '| TWAP: возврата нет', run('twap'),
              '| полный возврат', run('twap', refill='full'))
        for ticks in (5, 10, 20):                      # равномерный уход цены против нас за 40 с ожидания
            f = [(t, *moved(away * (t * ticks // 40_000))) for t in range(0, 60_001, 1000)]
            print('   против нас', ticks, 'тиков за 40 с, полный возврат:', run('twap', f, refill='full'))
        best = sum(m.loss(side, rows[0][0], m.walk(rows, x)) for x in m.split(q, 5))
        full = m.loss(side, rows[0][0], m.walk(rows, q))
        d = 2 * (full - best) / q
        print('   наибольшая экономия', round((full - best) / U, 2), 'USDT; безубыточный уход',
              round(d, 1), 'тика =', round(d / rows[0][0] * 100, 3), '%')

print('\nКарточка: лонг по рынку, цель от лучшей покупки')
for q in SIZES:
    for pct in (1, 3):
        c = m.card(BIDS, ASKS, True, q, BIDS[0][0] + round(BIDS[0][0] * pct / 100), '0.04')
        print(q / 10, f'+{pct}%', {k: round(float(v) / U, 2) for k, v in c.items()},
              'остаётся', round(float(c['net'] / c['gross'] * 100), 1), '%')

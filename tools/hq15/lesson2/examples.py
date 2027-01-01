"""python3 -B examples.py   Примеры самого лектора на настоящих свечах Binance. Нужна сеть, несколько секунд."""
import datetime as dt, io, sys, urllib.request, zipfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'screener/core'))
import history
when = lambda t: dt.datetime.fromtimestamp(t / 1000, dt.timezone.utc).strftime('%d.%m %H:%M')
bars = lambda s, tf, m: {when(r[0]): r for r in history.bars(f'monthly/klines/{s}/{tf}/{s}-{tf}-{m}.zip')}


def swing(rows, t, low):
    k = list(rows).index(t)
    a, b, c = [r[3 if low else 2] for r in list(rows.values())[k - 1:k + 2]]
    return b < min(a, c) if low else b > max(a, c)


def show(name, rows, times, low, want):
    p = [rows[t][3 if low else 2] for t in times]
    ok = all(swing(rows, t, low) for t in times) == want and all((x >= p[0]) if low else (x <= p[0]) for x in p)
    print('да ' if ok else 'НЕТ', name, *p, '· дальше всего от первой', f'{max(abs(x / p[0] - 1) for x in p) * 100:.2f}%')
    return ok


eth, btc, m15 = bars('ETHUSDT', '1h', '2025-12'), bars('BTCUSDT', '1d', '2025-12'), bars('BTCUSDT', '15m', '2025-02')
ok = [
    show('ETH 1 ч, EQL на кадре 01:06:00, все три свинги:', eth, ['24.12 14:00', '25.12 23:00', '26.12 15:00'], True, True),
    show('ETH 1 ч, EQH №1495–1504, все три свинги:', eth, ['26.12 02:00', '26.12 07:00', '26.12 13:00'], False, True),
    show('BTC день, №1257–1281, равны, но первый не свинг:', btc, ['13.12 00:00', '22.12 00:00'], False, False),
    show('BTC 15 м, рисунок 03.6·4, полка перед зоной:', m15, ['05.02 14:30', '06.02 11:45'], False, True)]
hours = (eth['26.12 15:00'][0] - eth['24.12 14:00'][0]) / 3600000
ok += [hours == 49, eth['24.12 14:00'][3] < eth['23.12 14:00'][3]]
print('да ' if ok[-2] else 'НЕТ', f'«2 дні і 1 годину» №1511–1512: {hours:.0f} ч')
print('да ' if ok[-1] else 'НЕТ', 'сплошная линия 2899 на кадре снята минимумом 24.12:', eth['23.12 14:00'][3], '→', eth['24.12 14:00'][3])
opens = [eth[t][1] for t in ('28.12 00:00', '22.12 00:00', '01.12 00:00')]
ok.append([round(x) for x in opens] == [2948, 3001, 2990])
print('да ' if ok[-1] else 'НЕТ', 'открытия дня, недели, месяца на кадре — по UTC:', *opens, '· полночь Киева дала бы', eth['27.12 22:00'][1])
z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen('https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1w/BTCUSDT-1w-2025-10.zip', timeout=60).read()))
low = float(z.read(z.namelist()[0]).decode().splitlines()[0].split(',')[3])
ok.append(low == 102000)
print('да ' if ok[-1] else 'НЕТ', 'низ недельного сопротивления «рівно 102» №2755: минимум недели 06.10.2025 на споте', low)
sys.exit(not all(ok))

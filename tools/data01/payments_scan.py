"""python3 payments_scan.py 2026-06 — все монеты архива за месяц: где не хватает ставок. Нужна сеть, меньше минуты."""
import concurrent.futures as futures
import datetime as dt
import re
import sys
import urllib.parse
from collections import Counter

import candles as C

ROOT = 'data/futures/um/monthly/fundingRate/'


def symbols():
    out, mark = [], ''
    while True:
        page = C.read(C.INDEX + '?' + urllib.parse.urlencode({'prefix': ROOT, 'delimiter': '/', 'marker': mark})).decode()
        out += re.findall(rf'<Prefix>{ROOT}([A-Z0-9]+USDT)/</Prefix>', page)
        more = re.search('<NextMarker>(.*?)</NextMarker>', page)
        if not more:
            return out
        mark = more[1]


def main(month):
    C.span(month, month)
    start, end = C.edge(month)

    def one(symbol):
        try:
            raw = C.rates(symbol, month)
        except C.Refused as e:
            if e.code == 'file':
                return 'нет файла за месяц', None, symbol
            raise
        # Начало месяца здесь не судим: монета могла выйти на биржу позже, листинг не сверялся.
        first = start if not raw else (raw[0][0] + C.HOUR // 2) // C.HOUR * C.HOUR
        try:
            C.payments(raw, first, end)
            return 'полно', raw[0][1], symbol
        except C.Refused as e:
            return f'{e.code} {dt.datetime.fromtimestamp(e.at / 1000, dt.timezone.utc):%d.%m %H:%M} UTC', raw[0][1], symbol

    with futures.ThreadPoolExecutor(24) as pool:
        found = list(pool.map(one, symbols()))
    for (what, hours), n in Counter(f[:2] for f in found).most_common():
        print(n, what, '' if hours is None else f'шаг {hours} ч', *[f[2] for f in found if f[:2] == (what, hours)][:4])


if __name__ == '__main__':
    main(sys.argv[1])

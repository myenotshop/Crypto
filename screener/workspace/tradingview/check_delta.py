"""Check archival taker-side quote delta without downloading or changing any data."""
import csv
from decimal import Decimal
from hashlib import sha256
from io import TextIOWrapper
from pathlib import Path
import sys
from zipfile import ZipFile


def bars(folder, pair, minutes):
    file = folder / f'{pair}USDT-{minutes}m-2025-05.zip'
    if sha256(file.read_bytes()).hexdigest() != Path(str(file)+'.CHECKSUM').read_text().split()[0]:
        raise ValueError(file)
    with ZipFile(file) as z, z.open(file.stem+'.csv') as raw:
        for i, row in enumerate(csv.DictReader(TextIOWrapper(raw, encoding='utf8'))):
            t = int(row['open_time'])
            q = Decimal(row['quote_volume'])
            buy = Decimal(row['taker_buy_quote_volume'])
            if t != 1746057600000+i*60000*minutes or not (0 <= buy <= q):
                raise ValueError((file, t))
            yield 2*buy-q


def main(folder):
    for pair in 'BTC ETH SOL XRP DOGE LINK'.split():
        one = list(bars(folder, pair, 1))
        five = list(bars(folder, pair, 5))
        if len(one) != 44640 or len(five) != 8928:
            raise ValueError(pair)
        errors = [abs(sum(one[i*5:i*5+5])-value) for i, value in enumerate(five)]
        print(pair, 'minutes', len(one), '5m', len(five), 'mismatches',
              sum(d != 0 for d in errors), 'max_abs_USDT', max(errors))


if __name__ == '__main__':
    main(Path(sys.argv[1]))

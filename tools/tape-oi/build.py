"""Минуты ленты ETHUSDT и OI ETHUSDT/BTCUSDT за сутки UTC из дневных архивов Binance USDⓈ-M (data.binance.vision).

python build.py ПАПКА_С_ZIP ПАПКА_ВЫХОДА [ГГГГ-ММ-ДД]

В ПАПКЕ_С_ZIP рядом с каждым ZIP нужен его .CHECKSUM. Сети и пакетов не требует. Расчёт в целых числах, без округления.
eth-tape-1m.csv: t — начало минуты, мс UTC, сделки с transact_time в [t, t+60000); volume — ETH; quote — USDT;
takerBuyQuote — USDT, is_buyer_maker=false; aggs — строк aggTrades. Дельта = 2*takerBuyQuote - quote. Минуты без сделок не пишутся.
*-oi-5m.csv: t — метка create_time, мс UTC; oi — sum_open_interest в монетах. Строки отсортированы: в исходном файле порядок не по времени.
Время публикации OI в архиве отсутствует, метка его не заменяет.
"""
import csv, datetime as dt, hashlib, io, json, pathlib, sys, zipfile

def fixed(s, n):
    """Десятичная строка → целое ×10^n; лишний ненулевой знак — ошибка, а не округление."""
    a, _, b = s.partition('.')
    if not a.isdigit() or b.strip('0123456789') or b[n:].strip('0'): raise ValueError(f'неожиданное число: {s}')
    return int(a + b[:n].ljust(n, '0'))

def show(v, n): return f'{v // 10**n}.{v % 10**n:0{n}d}'

def source(folder, name):
    raw = (folder / name).read_bytes(); h = hashlib.sha256(raw).hexdigest()
    if (folder / (name + '.CHECKSUM')).read_text().split() != [h, name]: raise ValueError(f'контрольная сумма не сошлась: {name}')
    z = zipfile.ZipFile(io.BytesIO(raw)); return h, csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]), 'utf-8', newline=''))

def tape(rows, start):
    out, last = {}, None
    for r in rows:
        t, a = int(r['transact_time']), int(r['agg_trade_id'])
        if not start <= t < start + 86_400_000: raise ValueError(f'сделка вне суток: {a}')
        if last is not None and a != last + 1: raise ValueError(f'разрыв номеров: {last} → {a}')
        last = a; v = fixed(r['quantity'], 3); q = fixed(r['price'], 2) * v
        m = out.setdefault(t - t % 60_000, [0, 0, 0, 0]); m[0] += v; m[1] += q; m[3] += 1
        maker = r['is_buyer_maker'].lower()
        if maker == 'false': m[2] += q
        elif maker != 'true': raise ValueError(f'is_buyer_maker: {maker}')
    return [f'{t},{show(m[0], 3)},{show(m[1], 5)},{show(m[2], 5)},{m[3]}' for t, m in sorted(out.items())]

def interest(rows, start, symbol):
    out = {}
    for r in rows:
        t = int(dt.datetime.fromisoformat(r['create_time']).replace(tzinfo=dt.timezone.utc).timestamp()) * 1000
        if r['symbol'] != symbol or t in out or not start <= t < start + 86_400_000: raise ValueError(f'лишняя запись OI: {r["create_time"]}')
        out[t] = show(fixed(r['sum_open_interest'], 3), 3)
    return [f'{t},{v}' for t, v in sorted(out.items())]

def main(src, dst, day='2025-05-18'):
    src, dst = pathlib.Path(src), pathlib.Path(dst); dst.mkdir(parents=True, exist_ok=True)
    start = int(dt.datetime.fromisoformat(day).replace(tzinfo=dt.timezone.utc).timestamp()) * 1000
    info = {'schema': 'hq.tape-oi.v1', 'day': day, 'market': 'Binance USDS-M', 'publishedAt': None, 'sources': {}, 'files': {}}
    def put(name, head, zname, make):
        h, rows = source(src, zname); lines = make(rows); data = '\n'.join([head] + lines).encode() + b'\n'
        (dst / name).write_bytes(data); info['sources'][zname] = h; info['files'][name] = {'rows': len(lines), 'sha256': hashlib.sha256(data).hexdigest()}
    put('eth-tape-1m.csv', 't,volume,quote,takerBuyQuote,aggs', f'ETHUSDT-aggTrades-{day}.zip', lambda r: tape(r, start))
    for s in ('ETHUSDT', 'BTCUSDT'): put(f'{s[:3].lower()}-oi-5m.csv', 't,oi', f'{s}-metrics-{day}.zip', lambda r: interest(r, start, s))
    text = json.dumps(info, ensure_ascii=False, indent=1) + '\n'; (dst / 'manifest.json').write_bytes(text.encode()); print(text)

if __name__ == '__main__': main(*sys.argv[1:])

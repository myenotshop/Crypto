"""Загрузка пилота из публичного архива Binance. python fetch.py ПАПКА [предел МБ, по умолчанию 200]
Повторный запуск продолжает с места остановки. Даты с 01.07.2026 запрещены."""
import concurrent.futures as cf, csv, hashlib, http.client, pathlib, re, sys, threading, time, urllib.parse, urllib.request
import sel

HOST, LIST = 'data.binance.vision', 'https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?delimiter=/&prefix='
BASE = 'data/futures/um/'
local, lock, stats = threading.local(), threading.Lock(), {'bytes': 0, 'files': 0, 'absent': 0}

def guard(name):
    for y, m in re.findall(r'-(\d{4})-(\d{2})', name):
        if f'{y}-{m}-01' >= sel.RESERVE: raise SystemExit('Закрытый период: ' + name)

def address(path): return '/' + urllib.parse.quote(path)      # тикеры бывают с иероглифами

def get(path):
    for k in range(5):
        try:
            c = getattr(local, 'c', None) or http.client.HTTPSConnection(HOST, timeout=30); local.c = c
            c.request('GET', address(path)); r = c.getresponse(); b = r.read()
            if r.status == 200: return b
            if r.status == 404: return None
            raise OSError(r.status)
        except (OSError, http.client.HTTPException):
            local.c = None; time.sleep(1 + k)
    raise SystemExit('Архив не отвечает: ' + path)

def load(out, limit, path):
    """Файл + контрольная сумма. Нет в архиве → пустая отметка .absent, чтобы отличать от незагруженного."""
    guard(path); f = out / path.split('/')[-1]; no = f.with_suffix('.absent')
    if f.exists(): return True
    if no.exists(): return False
    if stats['bytes'] > limit: raise SystemExit('Достигнут предел загрузки')
    b = get(path)
    if b is None:
        no.touch()
        with lock: stats['absent'] += 1
        return False
    s = get(path + '.CHECKSUM')
    if s is None or s.split()[0].decode() != hashlib.sha256(b).hexdigest(): raise SystemExit('Не сошлась контрольная сумма: ' + path)
    t = f.with_suffix('.part'); t.write_bytes(b); t.replace(f)
    with lock: stats['bytes'] += len(b); stats['files'] += 1
    return True

def symbols():
    mk, out = '', []
    while True:
        x = urllib.request.urlopen(LIST + BASE + 'monthly/klines/' + ('&marker=' + urllib.parse.quote(mk) if mk else ''), timeout=30).read().decode()
        out += re.findall(r'klines/([^/<]+)/</Prefix>', x); mk = (re.findall(r'<NextMarker>([^<]+)', x) or [''])[0]
        if not mk: return sorted({s for s in out if s.endswith('USDT')})

def main():
    out = pathlib.Path(sys.argv[1]); limit = float(sys.argv[2] if len(sys.argv) > 2 else 200) * 1e6
    out.mkdir(parents=True, exist_ok=True); cls = sel.classes(); t = time.time()
    lst = out / 'symbols.txt'
    if not lst.exists(): lst.write_text('\n'.join(symbols()), 'utf8')
    syms = [s for s in lst.read_text('utf8').split('\n') if cls.get(s) != 'TRADIFI_PERPETUAL']
    months = sorted({d[:7] for d in sel.DAYS})
    with cf.ThreadPoolExecutor(40) as ex:
        list(ex.map(lambda a: load(out, limit, f'{BASE}monthly/klines/{a[0]}/1d/{a[0]}-1d-{a[1]}.zip'), [(s, m) for s in syms for m in months]))
        print(f'дневные: {time.time() - t:.0f} с', stats, flush=True)
        plan, listed = [], []
        for s in syms:
            day = {}
            for m in months:
                f = out / f'{s}-1d-{m}.zip'
                if f.exists(): day.update({r[0]: float(r[5]) for r in sel.read_zip(f.read_bytes())})
            for d in sel.DAYS:
                a, b = day.get(sel.ms(sel.prev_day(d))), day.get(sel.ms(d))
                if a is None or b is None: continue
                need = a + b >= sel.MIN24; listed.append((d, s, cls.get(s, 'неизвестен'), int(need)))
                if need: plan += [(s, sel.prev_day(d)), (s, d)]
        list(ex.map(lambda a: load(out, limit, f'{BASE}daily/klines/{a[0]}/5m/{a[0]}-5m-{a[1]}.zip'), plan))
    with open(out / 'listed.csv', 'w', encoding='utf8', newline='') as h:
        w = csv.writer(h, delimiter=';'); w.writerow(['day', 'symbol', 'contract', 'loaded']); w.writerows(sorted(listed))
    print(f'готово: {time.time() - t:.0f} с', stats, 'пар день-монета', len(listed), 'загружено 5m', len(plan))

if __name__ == '__main__': main()

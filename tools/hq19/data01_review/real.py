"""python3 real.py СТАРЫЙ_core НОВЫЙ_core — один и тот же архив через два загрузчика. Печатает только отличия и счётчики, цен не печатает. Июль–декабрь 2026 закрыт самим загрузчиком."""
import concurrent.futures as cf, importlib.util, sys, threading, time
def mod(d, n):
    s = importlib.util.spec_from_file_location(n, d + '/candles.py'); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
A, B = mod(sys.argv[1], 'old'), mod(sys.argv[2], 'new'); kept, lock, net = {}, threading.Lock(), A.read
def read(url):
    with lock: one = kept.setdefault(url, [threading.Lock(), None])
    with one[0]:
        if one[1] is None:
            try: one[1] = (net(url), None)
            except A.Refused as e: one[1] = (None, (e.code, e.at))
    if one[1][1]: raise (sys._getframe(1).f_globals['Refused'])(*one[1][1])
    return one[1][0]
A.read = B.read = read
JOBS = [(s, '2024-01', '2026-05') for s in 'ATAUSDT COSUSDT ENAUSDT MATICUSDT RNDRUSDT'.split()] + [(s, '2025-01', '2026-06') for s in
        'EOSUSDT BOBUSDT 1000000BOBUSDT SXPUSDT BDXNUSDT AERGOUSDT FXSUSDT OMNIUSDT OMUSDT BNXUSDT SUSDT AUSDT FORMUSDT NOMUSDT KAIAUSDT MKRUSDT SKYUSDT'.split()] + [('LUNAUSDT', '2022-01', '2022-05')]
spent = [0, 0]
def run(m, k, job):
    with cf.ThreadPoolExecutor(8) as p:
        t = time.thread_time()
        try: return m.load(job[0], '15m', *job[1:], p)
        except m.Refused as e: return (e.code, e.at)
def one(job):
    a, b = run(A, 0, job), run(B, 1, job)
    if isinstance(a, tuple) or isinstance(b, tuple): return job, 'отказ', a if isinstance(a, tuple) else 'принят', b if isinstance(b, tuple) else 'принят', a == b, 0
    small = sum(0 < r[5] < .5 for r in b['rows']); c = dict(b['check']); copies = c.pop('m1_copies_removed', None)
    same = a['funding'] == b['funding'] and a['check'] == c and [r[:5] + [round(r[5])] for r in b['rows']] == a['rows']
    return job, 'принят', len(b['rows']), ('снята' if c['ended'] else '') + (' вышла' if c['listed'] else ''), same, small, copies
bad = 0
with cf.ThreadPoolExecutor(3) as p:
    for r in p.map(one, JOBS): print(*r); bad += not r[4]
print('разошлось', bad, 'из', len(JOBS))

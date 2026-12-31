"""Ищет в репозитории следы открытых рыночных окон: монета и дата в одном файле.
Читает main и все скачанные рабочие ветки (refs/br/*). Результат — список кандидатов, решает человек."""
import collections, datetime as dt, json, re, subprocess, sys

SKIP = re.compile(r'^(курс-|учебная-база/|чаты/|tools/eval0|tools/data01/)|EVAL0[12]|аудит-методики|enot-registry')
EXT = ('.csv', '.json', '.jsonl', '.ndjson', '.md', '.py', '.js', '.cjs', '.mjs', '.html', '.tsv', '.txt')
SYM = re.compile(r'(?<![A-Z0-9])([A-Z0-9]{2,15})/?USDT?(?![A-Z0-9])')
MS = re.compile(r'(?<!\d)(1[4-7]\d{11})(?!\d)')
SEC = re.compile(r'(?<!\d)(1[4-7]\d{8})(?!\d)')
ISO = re.compile(r'(?<!\d)(20[12]\d)-?([01]\d)-?([0-3]\d)(?=[T\s"_,.]|$)')
MON = re.compile(r'(?<!\d)(20[12]\d)-([01]\d)(?![-\d])')
RU = re.compile(r'(?<!\d)([0-3]?\d)\.([01]\d)\.(20[12]\d)')

def git(*a):
    return subprocess.run(('git', '-c', 'core.quotepath=false') + a, capture_output=True).stdout

def day(y, m, d):
    try: return dt.date(int(y), int(m), int(d)).isoformat()
    except ValueError: return None

def dates(t):
    out = collections.Counter()
    for x in MS.findall(t): out[dt.datetime.fromtimestamp(int(x) / 1000, dt.timezone.utc).date().isoformat()] += 1
    for x in SEC.findall(t): out[dt.datetime.fromtimestamp(int(x), dt.timezone.utc).date().isoformat()] += 1
    for x in ISO.findall(t): out[day(*x)] += 1
    for y, m in MON.findall(t): out[day(y, m, 1)] += 1
    for d, m, y in RU.findall(t): out[day(y, m, d)] += 1
    out.pop(None, None)
    return out

def main():
    blobs = {}
    for r in ['origin/main'] + git('for-each-ref', '--format=%(refname)', 'refs/br').decode().split():
        for l in git('ls-tree', '-r', '-l', '-z', r).decode().split('\0'):
            if not l: continue
            meta, p = l.split('\t', 1); _, kind, b, size = meta.split()
            if kind == 'blob' and p.endswith(EXT) and not SKIP.search(p) and int(size) < 2e7:
                blobs.setdefault(b, (p, r.replace('refs/br/', '')))
    rows = []
    for b, (p, r) in blobs.items():
        t = git('cat-file', 'blob', b).decode('utf8', 'replace')
        s, d = collections.Counter(SYM.findall(t)), dates(t)
        if d and s:
            k = sorted(d); rows.append(dict(path=p, ref=r, first=k[0], last=k[-1], days=len(k), months=sorted({x[:7] for x in k}), symbols=[x for x, _ in s.most_common(40)], nsym=len(s)))
    json.dump(rows, open(sys.argv[1], 'w'), ensure_ascii=False)
    print(len(blobs), 'файлов,', len(rows), 'с монетой и датой')

if __name__ == '__main__': main()

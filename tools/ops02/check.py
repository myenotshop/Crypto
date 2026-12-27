"""OPS02 read-only pilot. python -I -B check.py [root of the pinned checkout]"""
import hashlib
import json
import re
import statistics
import sys
import time
from pathlib import Path
from urllib.parse import quote, unquote

HERE = Path(__file__).resolve().parent
STAMP = re.compile(r"(\d{2}):([0-5]\d):([0-5]\d),(\d{3})")
TXT_TIME = re.compile(r"\([\d:]+ - [\d:]+\)")
URL = re.compile(r"https://github\.com/myenotshop/Crypto/blob/[0-9a-f]{40}/(?:%[0-9A-F]{2}|[A-Za-z0-9_./~-])+(?:#L\d+(?:-L\d+)?)?")

def require(ok, problem):
    if not ok:
        raise ValueError(problem)

def blob(b):
    return hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()

def stamp(s):
    m = STAMP.fullmatch(s)
    require(m, "bad time")
    h, mm, ss, ms = map(int, m.groups())
    return ((60*h+mm)*60+ss)*1000+ms

def parse(raw):
    out = []
    for i, block in enumerate(raw.decode().rstrip('\n').split('\n\n'), 1):
        lines = block.split('\n')
        require(len(lines)==3 and lines[0]==str(i) and lines[2], "unsupported SRT or missing ID")
        a,b = map(stamp, lines[1].split(" --> "))
        require(0 <= a < b and (not out or a >= out[-1][0]), "bad order")
        out.append((a,b,lines[2]))
    return out

def gaps(intervals, end=None):
    """Complement of union in [0,end). Unknown end leaves an explicit open tail."""
    cursor, res = 0,[]
    for a,b in sorted(intervals):
        require(0 <= a < b and (end is None or b <= end), "invalid interval")
        if a > cursor:
            res.append((cursor,a))
        cursor = max(b,cursor)
    if end is None or cursor < end:
        res.append((cursor,end))
    return res

def synthetic():
    # Each tick represents one 40 ms frame and an aligned block of PCM.
    # Independent ground truth for the test only. No content classifier.
    spans = [(5,18),(18,25),(30,36),(30,42),(47,54),(55,63)]
    events = {0:'head',9:'correction',25:'cursor',29:'level',
              31:'overlap',43:'quiet audio',54:'single frame',65:'tail'}
    end = 68
    holes = gaps(spans,end)
    require(holes==[(0,5),(25,30),(42,47),(54,55),(63,68)],"lost gap")
    require(gaps(spans)[-1]==(63,None), "unknown tail")
    frames = [bytes([i])*16 for i in range(end)]
    pcm = [bytes([i])*1920 for i in range(end)]
    covered = {i for a,b in spans for i in range(a,b)}
    all_ticks = covered | {i for a,b in holes for i in range(a,b)}
    require(all_ticks == set(range(end)), "not a partition")
    require(len(covered)+sum(b-a for a,b in holes)==end,"overlap")
    for stream in [frames, pcm]:
        require(b"".join(stream[i] for i in sorted(all_ticks))==b"".join(stream),"reassembly")
    # Frame selection vs complete timeline. Hits mean included, not understood.
    print("Synthetic: tick count, events included, missed, event-free ticks")
    for name, ticks in [("captions",covered),("timeline",all_ticks)]:
        print(name,len(ticks),len(ticks & events.keys()),len(events.keys()-ticks),
              len(ticks-events.keys()))
    # Separate check of the gap flag, including a 1-frame gap, against a direct oracle.
    flagged = {i for a,b in holes for i in range(a,b)}
    oracle = set(range(end))-covered
    require(flagged==oracle, "gap flag error")
    print("gap FP/FN",len(flagged-oracle),len(oracle-flagged))

def restore(rows, packed):
    joined = ' '.join(t for a,b,t in rows)
    out = []
    for line in packed.split('\n'):
        if line.startswith('@'):
            a,b = map(int,line[1:].split(':'))
            require(0<=a<b<=len(joined),"bad pointer")
            out.append(joined[a:b])
        else:
            require(line.startswith('='),"bad literal")
            out.append(line[1:])
    return '\n'.join(out).encode()

def pack(rows, txt):
    """Keep every time marker, exception, space and unmatched line literally.
    Only exact full line matches at the aligned position can use a pointer.
    Missing or changed words stop further substitution. Never rewrite SRT.
    """
    joined = ' '.join(t for a,b,t in rows)
    positions = [i for i,c in enumerate(joined) if not c.isspace()]
    letters = ''.join(joined[i] for i in positions)
    ptr = refs = 0
    lines = []
    enabled = True
    for line in txt.decode().split('\n'):
        item = '='+line
        if enabled and line.strip() and not TXT_TIME.fullmatch(line):
            key = ''.join(line.split())
            if not letters.startswith(key,ptr):
                enabled = False
            else:
                a = positions[ptr]
                b = positions[ptr+len(key)-1]+1
                if joined[a:b]==line and len(line)>len(f"@{a}:{b}"):
                    item = f"@{a}:{b}"
                    refs += 1
                ptr += len(key)
        lines.append(item)
    data = '\n'.join(lines)
    require(restore(rows,data)==txt,"TXT mismatch")
    if len(data.encode()) >= len(txt):
        return None,0
    return data,refs

def compact_links(md):
    """Only recode Cyrillic path characters in canonical GitHub links."""
    def convert(m):
        url = m[0]
        short = re.sub(r'(?:%D[01]%[89AB][0-9A-F])+',lambda x:unquote(x[0]),url)
        require(quote(short,safe=':/#%~')==url, 'URL not reversible')
        return short
    return URL.sub(convert,md)

def counterexamples():
    trial = [(0,100,"Це не вхід. Тест рівня."),(101,102,"Це не вхід. Тест рівня.")]
    row = trial[0][-1]
    for exception in [row.replace('не ',''),row.replace('Тест','Тест  '),
                      row.replace('вхід','вихід'), '@1:2','(1:00 - 1:01)','']:
        raw = (row+'\n'+exception+'\n').encode()
        p,n = pack(trial,raw)
        require(n==1 and p.split('\n')[1]=='='+exception and restore(trial,p)==raw,"exception")
    for bad in [b"1\n00:00:00,000 --> 00:00:00,000\nA", b"2\n00:00:00,000 --> 00:00:00,040\nA"]:
        try:
            parse(bad)
        except ValueError:
            continue
        raise ValueError("accepted invalid source")
    require(gaps([(0,5),(2,3),(5,6)],6)==[], "nested intervals")

def verify_export(rows, path):
    # A separate sweep counts simultaneous cues instead of merging intervals.
    changes = {}
    for a,b,_ in rows:
        changes[a] = changes.get(a,0)+1
        changes[b] = changes.get(b,0)-1
    level = last = 0
    expected = []
    for ms in sorted(changes):
        if level==0 and last<ms:
            expected.append([str(last),str(ms),str(ms-last),"unreviewed"])
        level += changes[ms]
        last = ms
    expected.append([str(last), "?", "?", "unknown_tail"])
    result = [l.split(chr(9)) for l in path.read_text(encoding="utf8").splitlines()[1:]]
    require(expected==result,"wrong gap file")

def benchmark(root, export=None):
    def read(pair, local):
        name, expected = pair
        raw = (root/name if root else HERE/local).read_bytes()
        require(blob(raw)==expected, "source changed: "+name)
        return raw
    items = json.loads((HERE/'sources.json').read_text(encoding='utf8'))
    notes = json.loads((HERE/'notes.json').read_text(encoding='utf8'))
    pairs = [(read(s,f'input/{i}.srt'),read(t,f'input/{i}.txt'))
             for i,(s,t) in enumerate(items,1)]
    if export is not None:
        # Export is opt-in and exclusive. No source or old export is overwritten.
        export.mkdir(exist_ok=False)
        for i,(s,t) in enumerate(pairs,1):
            rows = parse(s)
            holes = gaps([(a,b) for a,b,_ in rows])
            packed,refs = pack(rows,t)
            if packed is not None:
                target = export/f"{i}.map"
                target.write_bytes(packed.encode())
                require(restore(rows,target.read_bytes().decode())==t,"disk replay")
            else:
                (export/f"{i}.txt").write_bytes(t)
            with (export/f"{i}.tsv").open("x",encoding="utf8") as out:
                print("after_max_end_ms", "next_start_ms", "duration_ms", "status", sep="\t", file=out)
                for a,b in holes:
                    print(a, b if b is not None else "?", b-a if b is not None else "?",
                          "unreviewed" if b is not None else "unknown_tail", sep="\t", file=out)
            verify_export(rows,export/f"{i}.tsv")
        return
    docs = [read(v,f'notes/{i}.md').decode() for i,v in enumerate(notes)]
    def measure():
        totals = []
        for s,t in pairs:
            rows = parse(s)
            holes = gaps([(a,b) for a,b,_ in rows])
            known = holes[:-1]
            packed,n = pack(rows,t)
            data = t if packed is None else packed.encode()
            totals.append([len(rows),len(known),sum(b-a for a,b in known),
                           len(s)+len(t),len(s)+len(data),n,len(s.decode())+len(t.decode()),
                           len(s.decode())+len(data.decode())])
        links = [compact_links(doc) for doc in docs]
        return (list(map(sum,zip(*totals))),list(map(len,[docs,links])),
                [sum(len(x.encode()) for x in v) for v in (docs,links)],
                [sum(len(x) for x in v) for v in (docs,links)],
                sum(compact_links(m[0])!=m[0] for doc in docs for m in URL.finditer(doc)),
                [r[:3] for r in totals])
    times = []
    for _ in range(5):
        start = time.perf_counter()
        result = measure()
        times.append(time.perf_counter()-start)
    require(result[0][:3]==[17636,10436,10599974], "unexpected timeline")
    print('cues, gaps, gap ms, bytes before/after, references, characters before/after',result[0])
    print('notes, bytes, characters, recoded links',result[1:5])
    print('per source',result[5])
    print('seconds, median of five without disk I/O',round(statistics.median(times),4))

if __name__=='__main__':
    synthetic()
    counterexamples()
    if len(sys.argv)>1 and sys.argv[1]=='--synthetic':
        sys.exit(0)
    if len(sys.argv) not in (1,2,4) or (len(sys.argv)==4 and sys.argv[2]!="--export"):
        sys.exit("check.py [root [--export NEW_DIR]] or check.py --synthetic")
    benchmark(Path(sys.argv[1]) if len(sys.argv)>1 else None,
              Path(sys.argv[3]) if len(sys.argv)==4 else None)

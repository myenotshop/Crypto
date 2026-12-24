import sys,shutil,subprocess,tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
src=Path(sys.argv[1]); base=(src/'level.py').read_text(encoding='utf-8')
M=[('b.c > z.hi and T','b.c >= z.hi and T'),('T <= z.active_at + ZONE_LIFE','T < z.active_at + ZONE_LIFE'),
('T >= event + EVENT_WINDOW','T > event + EVENT_WINDOW'),('q.t - z.p_open >= PAIR_MIN','q.t - z.p_open > PAIR_MIN'),
('q.t - z.p_open <= PAIR_MAX','q.t - z.p_open < PAIR_MAX'),('pending = [z for z in pending if b.c <= z.hi]','pass'),
('q.h > m15[x].h for','q.h >= m15[x].h for'),('for x in (j - 4, j - 3, j - 1, j)','for x in (j - 3, j - 1)'),
('            continue\n        pending = [z for z in pending if q.t','        pending = [z for z in pending if q.t'),
('if any(z.lo <= y.hi and y.lo <= z.hi for y in active)','if False'),('sorted(pairs, key=lambda z: z.p_open)','sorted(pairs, key=lambda z: -z.p_open)'),
('sorted(broken, key=lambda z: z.p_open)','sorted(broken, key=lambda z: -z.p_open)'),
('range(k + 1, k + RETEST_BARS + 1)','range(k + 1, k + RETEST_BARS)'),('range(k + 1, k + RETEST_BARS + 1)','range(k, k + RETEST_BARS + 1)'),
('if b.c < lo:','if b.c <= lo:'),('b.l <= hi and b.h >= lo and b.c > hi','b.l < hi and b.h >= lo and b.c > hi'),
('b.l <= hi and b.h >= lo and b.c > hi','b.c > hi'),('if e <= stop:','if e < stop:'),('if b.o <= stop:','if False:'),
("return 'цель', target\n    s, g","return 'цель', b.o\n    s, g"),('b.l <= stop, b.h >= target','b.l < stop, b.h >= target'),
('HOLD_BARS - 1]','HOLD_BARS - 2]'),('for b in m5[i:i + HOLD_BARS]:','for b in m5[i + 1:i + HOLD_BARS]:'),
('if dist' if 'if dist' in base else 'dist <= best[0]','dist < best[0]'),('T < events[i] + EVENT_WINDOW','T <= events[i] + EVENT_WINDOW'),
('bisect_left(events, T + 1) - 1','bisect_left(events, T + 1)'),('range(day - CONTROL_DAYS, day)','range(day - CONTROL_DAYS - 1, day)'),
('range(day - CONTROL_DAYS, day)','range(day - CONTROL_DAYS + 1, day)'),('or T in any_break','')
,("(abs(e) + abs(tr.exit))","(2 * abs(e))"),('val * (n - 1) + x','val * n + x')]
def go(m):
    a,b=m; assert a in base,a
    d=Path(tempfile.mkdtemp(dir=sys.argv[2])); 
    for f in ('run.py','test_level.py'): shutil.copy(src/f,d)
    shutil.copytree(src/'sample',d/'sample'); (d/'level.py').write_text(base.replace(a,b,1),encoding='utf-8')
    r=subprocess.run([sys.executable,'-B','-X','utf8','test_level.py'],cwd=d,capture_output=True,timeout=60).returncode
    shutil.rmtree(d); return r!=0,m
with ThreadPoolExecutor(4) as ex: R=list(ex.map(go,M))
print('поймано',sum(r[0] for r in R),'из',len(R)); [print('НЕ поймано:',r[1]) for r in R if not r[0]]

import pathlib,shutil,subprocess,sys,tempfile,concurrent.futures as cf
src=pathlib.Path(sys.argv[1]); M=[("high and b.h > max(a.h, c.h)","high and b.h >= max(a.h, c.h)"),("range(len(h1) - 2, 0, -1)","range(len(h1) - 1, 0, -1)" if 0 else "range(len(h1) - 3, 0, -1)"),("self.pivot(before, False)","self.pivot(self.h1, False)"),
("hit = h.l <= z.high","hit = h.l < z.high"),("self.zones[-1] ","self.zones[0] "),("if h.l > q.high]","if h.l > q.high or q is not z]"),("h.l < lo and h.c > lo","h.l < lo and h.c >= lo"),("h.l < lo and h.c > lo","h.l <= lo and h.c > lo"),
("if h.c <= x['level']","if h.c < x['level']"),("CHOCH_BARS, RETEST_BARS = 12, 16","CHOCH_BARS, RETEST_BARS = 13, 16"),("CHOCH_BARS, RETEST_BARS = 12, 16","CHOCH_BARS, RETEST_BARS = 12, 15"),("if b.t >= x['sweep_end']]","if b.end >= x['sweep_end']]"),
("if w[i - 2].h < w[i].l:","if w[i - 2].h <= w[i].l:"),("b.l <= w[i].l for b in w[i + 1:]","b.l < w[i].l for b in w[i + 1:]"),("for b in w[i + 1:])","for b in w[i + 1:-1])"),("for b in w[i + 1:])","for b in w[i:])"),
("'fvg_touched_before_choch'\n","'fvg_touched_before_choch'\n"+"") ,("if m.l > z.high: return","if m.l >= z.high: return"),("m.c > z.high else","m.c >= z.high else"),("h1.c < x['low']","h1.c <= x['low']"),("h4.c < x['zone'].low else None","h4.c < 0 and False else None"),
("self.h4[0].h < h4.l","self.h4[0].h <= h4.l"),("if h4 and h4.c < z.low: return no('h4_close_beyond_zone')","if False: return no('')"),("if m.h < z.low: return 'reject', 'retest_jumped'","pass"),("-b.o, -b.l, -b.h, -b.c","-b.o, -b.h, -b.l, -b.c")]
M=[m for m in M if m[0]!=m[1]]
def run(m):
    a,b=m; d=pathlib.Path(tempfile.mkdtemp(dir=sys.argv[2])); [shutil.copy(p,d) for p in src.iterdir() if p.is_file()]
    f=d/'detector.py'; t=f.read_text('utf8'); assert t.count(a)==1,(a,t.count(a)); f.write_text(t.replace(a,b),'utf8')
    r=subprocess.run([sys.executable,'-B','-X','utf8','-m','unittest','-q','-f','test_a1.Examples','test_a1.Random.test_near_example'],cwd=d,capture_output=True); shutil.rmtree(d); return r.returncode!=0,m
R=list(cf.ThreadPoolExecutor(5).map(run,M)); print('поймано',sum(x for x,_ in R),'из',len(R)); [print('НЕ поймано',m) for x,m in R if not x]

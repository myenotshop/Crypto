# намеренные ошибки: тесты обязаны каждую поймать
import pathlib,shutil,subprocess,sys,tempfile
src=pathlib.Path(sys.argv[1]); M=[('sel.py',"w = bars[max(0, i - 13):i]","w = bars[max(0, i - 12):i + 1]"),('sel.py',"t24 < MIN24","t24 <= MIN24"),('sel.py',"p[max(0, i - N)]","p[max(0, i - N + 1)]"),('sel.py',"D(repr(h)) - D(repr(l)) < D(repr(o)) * RANGE / 100","(h - l) / o * 100 < RANGE"),
('sel.py',"o = w[0][0]\n    return","o = w[0][3]*1.001\n    return"),('coverage.py',"range(i - H + 1, i + 1)): continue","range(i - H + 1, i + 72)): continue"),('coverage.py',"range(i - H + 1, i + 1)): continue","range(i, i + 1)): continue"),('coverage.py',"i >= out[-1] + H","i > out[-1]"),('coverage.py',"dv <= .25","dv <= 9"),('coverage.py',"dt <= math.log(3)","dt <= 9"),
('fetch.py',">= sel.RESERVE","> '2027'"),('live_check.py',"i = (r['T'] - t0) // sel.STEP","i = (r['T'] - t0) // sel.STEP + 1")]
def run(m):
    f,a,b=m; d=pathlib.Path(tempfile.mkdtemp(dir=sys.argv[2])); 
    for p in src.glob('*'): 
        if p.is_file(): shutil.copy(p,d)
    t=(d/f).read_text('utf8'); assert t.count(a)==1,(f,a,t.count(a)); (d/f).write_text(t.replace(a,b),'utf8')
    r=subprocess.run([sys.executable,'-B','-X','utf8','-m','unittest','-q','test_sel'],cwd=d,capture_output=True); shutil.rmtree(d); return r.returncode!=0,m
import concurrent.futures as cf
R=list(cf.ThreadPoolExecutor(4).map(run,M)); print('поймано',sum(x for x,_ in R),'из',len(R)); [print('НЕ поймано',m) for x,m in R if not x]

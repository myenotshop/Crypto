import sys, pathlib, shutil, subprocess, concurrent.futures as cf
wt, S = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
M = [
 ('scr-live.js', "if (info.indexOf(this.btc) < 0) throw", "if (false) throw"),
 ('scr-live.js', "if (SCR.minuteProblems(k).length) c.delete(t)", "if (false) c.delete(t)"),
 ('scr-live.js', "if (!syms.some((s) => SCR.dec(vol.get(s)))) throw", "if (false) throw"),
 ('scr-live.js', "if (!v || v.p < 0n)", "if (!v)"),
 ('scr-live.js', "if (res.all.length && res.all.every(", "if (false && res.all.every("),
 ('scr-live.js', "|| this.listed.has(b.symbol)) return false", ") return false"),
 ('scr-live.js', "return !!a && SCR.cmp(a, maxAge) <= 0;", "return false;"),
 ('scr-core.js', "if (!snap.active.length && !snap.hidden.length) return", "if (false) return"),
 ('scr-core.js', "row.status === 'gap' || ", ""),
 ('scr-core.js', "row.status === 'invalid' || ", ""),
 ('scr-core.js', " || row.status === 'no_ticker') return", ") return"),
 ('scr-core.js', "row.status === 'stale' && row.src && row.src.quoteTimeBad", "row.status === 'stale'"),
 ('scr-core.js', "row.status === 'stale' && row.src && row.src.quoteTimeBad", "false"),
 ('scr-core.js', "delete x.noData;", ""),
 ('scr-core.js', "since: nd ? nd.since : at", "since: at"),
 ('scr-core.js', "unlisted: snap.unlisted || [],", ""),
]
def one(i):
    f, a, b = M[i]; d = S/'mj'/str(i); shutil.rmtree(d, ignore_errors=True); shutil.copytree(wt/'screener', d/'s')
    t = (d/'s'/f).read_text(encoding='utf-8'); assert t.count(a) == 1, (a, t.count(a))
    (d/'s'/f).write_text(t.replace(a, b), encoding='utf-8')
    r = subprocess.run([sys.executable, '-B', '-X', 'utf8', S/'jstest.py', d/'s', wt/'проект', d/'w'], capture_output=True, text=True, encoding='utf-8')
    return i, r.stdout.splitlines()[0] if r.stdout else r.stderr[-200:]
with cf.ThreadPoolExecutor(4) as ex: res = list(ex.map(one, range(len(M))))
bad = [(M[i][1], s) for i, s in res if s.startswith('234 из 234')]
print('поймано', len(M)-len(bad), 'из', len(M)); [print('ПРОПУЩЕНО', b) for b in bad]; print({s for _, s in res})

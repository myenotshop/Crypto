"""Independent growth observation for T. Temporary SQLite, fake 200, no network.
Timing is observational, not an SLA; no production GC/compaction proposed.
"""
from pathlib import Path
import sqlite3
import statistics
import tempfile
import time
from transport_authority1254 import Authority, Observation, Denied, provision_synthetic

def pct95(v):
    return sorted(v)[max(0, (len(v)*95+99)//100-1)]

def main():
    with tempfile.TemporaryDirectory(prefix="enot-T-growth-") as tmp:
        d=provision_synthetic(Path(tmp)/"gate")
        a=Authority(d)
        n=0
        for batch in (50,100,200,350):
            elapsed=[]
            for i in range(batch):
                t=time.perf_counter_ns()
                r=a.run_synthetic(lambda: Observation(200))
                elapsed.append((time.perf_counter_ns()-t)/1e6)
                assert r.status==200
            n+=batch
            info=a.inspect()
            assert info.seq==2*n and info.kind=="ready"
            with sqlite3.connect(d/"gate.sqlite") as db:
                rows=db.execute("SELECT COUNT(*) FROM events").fetchone()[0]
            assert rows==1+2*n
            print(f"n={n}, rows={rows}, bytes={(d/'gate.sqlite').stat().st_size}, "
                  f"batch_ms_p50={statistics.median(elapsed):.3f}, "
                  f"batch_ms_p95={pct95(elapsed):.3f}, max={max(elapsed):.3f}",flush=True)
        # Different state objects; inspection cannot turn hold/unknown into a grant.
        a.run_synthetic(lambda: Observation(503,"40"))
        frozen=a.inspect(); other=Authority(d)
        assert other.inspect()==frozen
        hits=[]
        try:
            other.run_synthetic(lambda:(hits.append(1),Observation(200))[1])
        except Denied as e:
            assert e.reason=="hold" and e.remaining_ms==40000
        else:
            raise AssertionError("unexpected grant")
        assert not hits and other.inspect()==frozen
        print("PASS read-only inspect / hold does not dispatch or mutate")
        # Truncated valid prefix is a real valid older snapshot, not a broken chain;
        # a fresh authority has no independent trusted head. Explicit witness only.
        with sqlite3.connect(d/"gate.sqlite") as db:
            db.execute("DELETE FROM events WHERE seq>?",(2*n,))
        try:
            a.run_synthetic(lambda:Observation(200))
        except Denied as e:
            assert e.reason=="authority-rollback-or-replacement"
        else:
            raise AssertionError("live rollback not detected")
        b=Authority(d)
        assert b.run_synthetic(lambda:Observation(200)).status==200
        print("LIMITATION valid chain prefix rollback fresh authority allows; live detects. No compaction or reset.")
if __name__=="__main__":
    main()

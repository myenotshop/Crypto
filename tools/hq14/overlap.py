"""Timing thresholds from archived stages, NOT a launch or a measured speedup."""
from checkpoint import HERE,require
import json
def estimates():
    baseline=json.loads((HERE/'cache_result.json').read_bytes())
    review=json.loads((HERE/'review.json').read_bytes())
    first=review['active_attempts'][0]['utc']
    entries=[json.loads(p.read_bytes()) for p in (HERE.parents[1]/'отчёты/замеры-редактора').glob('L1-*.json')]
    raw,=[entry for entry in entries if entry['started_utc']==first]
    stages=dict(raw['stages'])
    start=stages['Разбор урока']
    pack=stages['Сборка архива']
    verified=stages['Материалы готовы']
    check=start-verified
    work=verified-pack
    tail=json.loads((HERE/'capacity.json').read_bytes())['tail_s']
    require(abs(tail-65.384)<0.001,'different run')
    target=review['target_s']
    cases=[]
    for lanes in (2,4,6,8):
        read=max(float(s['proxy_review_s'][str(lanes)]) for s in baseline['readers'].values())
        # First all source checks, then the same pre-flight. Both results withheld until verification.
        for extra in (0,.02,.05,.10):
            elapsed=pack+check+max(read*(1+extra),work)+tail
            cases.append(dict(per_side=lanes,review_slowdown_pct=round(100*extra),
                forecast_seconds=round(elapsed,3),margin_s=round(target-elapsed,3),
                factor=round(review['metrics']['elapsed_seconds']/elapsed,3)))
    return dict(simulation=True,release=False,archive_window_s=round(work,3),preflight_s=round(check,3),
        extra_verification_budget_included=False,quota_wait_s=None,cases=cases)

if __name__=='__main__':print(json.dumps(estimates(),indent=2))

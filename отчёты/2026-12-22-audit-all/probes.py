"""Isolated browser checks. python probes.py /path/to/screener/workspace/test_activity.py /path/to/SmartMoney_TV.html
Uses the existing mock up to the first successful observation. Run in an empty temporary folder.
"""
from pathlib import Path
import sys, subprocess, tempfile
src=Path(sys.argv[1]).read_text('utf8')
key='    # Two simultaneous tabs share an origin.'
assert src.count(key)==1
src=src.split(key)[0]+"""
    from copy import deepcopy
    journal=stored(p)
    # After one day of no polling the market has another independent spike.
    scan('ok',86400000)
    current=stored(p)
    print('DAY_GAP',len(current['ideas']),current['ideas'][0]['seenCount'],current['ideas'][0]['blocksSeen'],p.inner_text('#episodes'))
    # Try a semantically inconsistent backup in a new isolated profile.
    bad=deepcopy(journal)
    x=bad['ideas'][0]
    x['metrics']['q5']=-100
    x['blocksSeen']=[x['T']+86400000]
    copy=Path(tmp)/'copy.json'
    copy.write_text(json.dumps(dict(format=journal['version'],journal=bad,exported=clock)))
    a=page();market(a)
    a.set_input_files('#file',copy);a.wait_for_selector('#notice:visible')
    print('INVALID',a.inner_text('#notice'),stored(a)==bad,a.inner_text('#episodes'))
    # Open historical journal when the live request is unavailable.
    p.context.set_offline(True)
    p.unroute('https://fapi.binance.com/**')
    p.reload()
    p.wait_for_selector('#status.fail')
    p.click('#journal')
    print('OFFLINE_EXISTING',p.locator('.event').count(),not p.is_disabled('#backup'))
    b.close()
"""
with tempfile.TemporaryDirectory() as d:
    script=Path(d)/'probe.py'
    script.write_text(src, encoding='utf8')
    subprocess.run([sys.executable,script,Path(sys.argv[2]).resolve()],cwd=d,check=True)

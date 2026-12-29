"""Offline checks for shared admission, cached in-flight replies and audit counts."""
import io,json,threading,time,tempfile
from contextlib import ExitStack,redirect_stdout
from pathlib import Path
from unittest.mock import patch
import budget,readers as r,quick
from paired_test import input_data

def parallel(folder,bad):
    p=folder/'test'
    p.mkdir()
    meta,blocks=input_data(p)
    limit=r.Limit()
    start=threading.Barrier(8,timeout=10)
    def request(side,exe,prompt,images,tmp):
        fmt,data=map(json.loads,prompt.splitlines()[-2:])
        assert 'detail' in fmt
        start.wait()
        if side==bad and fmt['first']==blocks[0]['first']:
            raise TimeoutError('synthetic')
        assert limit.pair.stop.wait(10)
        fmt.update(observations='Наблюдение',rules='Условие',gaps='Проверка',
                   links=[[data['lines'][0][0],data['shots'][0][0]]],detail=[fmt['first']])
        return fmt
    with ExitStack() as st:
        for key,value in dict(plan=lambda *a:blocks[:8],lanes=lambda *a:4,
                check=lambda s:'stub',probe=lambda *a:None,request=request).items():
            st.enter_context(patch.object(r,key,value))
        st.enter_context(patch.object(r.SheetPool,'materialize',lambda *a:[]))
        st.enter_context(redirect_stdout(io.StringIO()))
        answers=r.review(p,meta,limit)
    assert not any(a['ok'] for a in answers.values())
    assert limit.used==10==limit.pair.first['admitted']
    assert limit.pair.first['side']==r.NAMES[bad] and limit.pair.first['code']=='timeout'
    assert len(list(folder.rglob('part-*.json')))==7
    assert all(set(v)=={'board','probe'} and v['board']['calls']==4 for v in limit.pair.stats.values())
    assert not list(folder.rglob('zoom-*.json'))
    print('OK shared stop',bad,'admitted',limit.used,'cache 7, no extra zoom')

def waiting():
    limit=r.Limit()
    limit.gate=budget.Allowance(1,live=True)
    limit.pair=r.Pair(limit.gate)
    limit.take('A',cancel=limit.pair.stop)
    released=threading.Event()
    def take():
        try:limit.take('A',cancel=limit.pair.stop)
        except r.IntakeError:released.set()
    t=threading.Thread(target=take,daemon=True)
    t.start()
    until=time.monotonic()+5
    while not limit.gate.snapshot()[2] and time.monotonic()<until:time.sleep(.005)
    assert limit.gate.snapshot()[2]
    limit.pair.abort('B',TimeoutError())
    t.join(5)
    assert released.is_set() and not t.is_alive() and limit.used==1 and limit.pair.pause_seconds>0
    print('OK budget waiter released')

def coverage(folder):
    def answer(pairs):
        return dict(ok=False,progress=dict(links=sum(pairs.values(),[]),by_part=pairs))
    e=dict(answers={'Codex':answer({1:[(1,1),(2,2)],2:[(3,3)]}),'Claude Code':answer({1:[(1,1),(2,4)]})})
    meta=dict(picks=[dict(i=i,t=i) for i in range(1,5)],
              cues=[dict(number=i,start_ms=1000*i,stamp='t',text='x') for i in range(1,5)])
    quick.compare_links(e,meta,folder)
    a=e['audit']
    assert (a['shared_parts'],a['common'],a['only_in_shared_parts'],a['without_peer'],a['unlinked'])==(1,1,2,1,1)
    e['answers'].pop('Codex')
    quick.compare_links(e,meta,folder)
    assert e['audit']['without_peer']==2 and not e['audit']['common']
    good={'ok':True}
    assert not quick.complete_pair({}) and not quick.complete_pair({'Codex':good})
    assert quick.complete_pair({'Codex':good,'Claude Code':good})
    print('OK shared comparison')

def process_boundary(folder):
    import sys,subprocess
    pair=r.Limit().pair
    token=r.active_pair.set(pair)
    try:
        cmd=[sys.executable,'-I','-c','import sys;sys.stdout.buffer.write(sys.stdin.buffer.read())']
        assert r.run_client('A',cmd,b'ok',folder).stdout==b'ok'
        try:r.run_client('B',[sys.executable,'-I','-c','import time;time.sleep(3)'],b'',folder,.1)
        except subprocess.TimeoutExpired:pass
        else:raise AssertionError('timeout expected')
        pair.abort('A',TimeoutError())
        with patch.object(subprocess,'Popen',side_effect=AssertionError('started after stop')):
            try:r.run_client('B',cmd,b'',folder)
            except r.PairStopped:pass
            else:raise AssertionError('stop expected')
        assert pair.first['started_processes']==sum(pair.launched.values())==2
    finally:r.active_pair.reset(token)
    print('OK client boundary, timeout and process counter')

if __name__=='__main__':
    for side in ('A','B'):
        with tempfile.TemporaryDirectory() as tmp:
            parallel(Path(tmp),side)
            coverage(Path(tmp))
            process_boundary(Path(tmp))
    waiting()

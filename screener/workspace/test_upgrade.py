"""Run: python test_upgrade.py old.html new.html. Use only trusted local builds.
Use the same deterministic clock/REST fixture as test_activity.py, in a blank profile.
"""
import sys
from pathlib import Path
import tempfile
import subprocess

def main(old, new):
    fixture=Path(__file__).with_name('test_activity.py').read_text('utf8')
    marker='    p=page()'
    if fixture.count(marker)!=1:
        raise RuntimeError('Recheck current integration fixture')
    script=fixture.split(marker)[0]+"""
    clock+=40000
    p=page()
    p.click('#market');p.wait_for_selector('#status.ok');p.click('#journal')
    p.click('#scan');p.wait_for_selector('.event')
    with p.expect_download() as dl:
        p.click('#backup')
    old=Path(tmp)/'old.json';dl.value.save_as(old)
    orig=json.loads(old.read_text())['journal']
    assert len(orig['ideas'])==1
    has_frames='frame' in orig['ideas'][0]
    old_key=p.evaluate('Workspace.journal') if has_frames else 'sm.workspace.journal.1'
    assert p.evaluate('k=>JSON.parse(localStorage.getItem(k))',old_key)==orig
    v=p.context.new_page()
    v.set_default_timeout(5000)
    v.route('https://fapi.binance.com/**',mock)
    v.add_init_script(f"Date.now=()=>Number(sessionStorage.now)||{clock}")
    v.goto(Path(sys.argv[2]).resolve().as_uri())
    v.click('#market');v.wait_for_selector('#status.ok');v.click('#journal')
    assert v.evaluate('localStorage.getItem(Workspace.journal)') is None
    v.set_input_files('#file',old);v.wait_for_selector('.event')
    assert v.evaluate('JSON.parse(localStorage.getItem(Workspace.journal))')==orig
    if has_frames:
        assert 'Снимок · 65 минут' in v.inner_text('#episodes')
        assert v.evaluate('Workspace.journal')!=old_key
        assert len(orig['ideas'][0]['frame']['btc'])==65
        v.click('#aShow');v.click('#aStart');v.click('#aStep');v.click('#aBack')
        assert v.evaluate('JSON.parse(localStorage.getItem(Workspace.journal))')==orig
    else:
        assert 'Без снимка' in v.inner_text('#episodes')
    v.wait_for_selector('#scan:enabled')
    clock+=86400000
    v.evaluate('(t)=>sessionStorage.now=t',clock)
    v.click('#scan');v.wait_for_selector('#scan:enabled')
    ideas=v.evaluate('JSON.parse(localStorage.getItem(Workspace.journal))')['ideas']
    assert len(ideas)==2 and ideas[0]['closeReason']=='interrupted' and ideas[1]['frame']
    assert p.evaluate('k=>JSON.parse(localStorage.getItem(k))',old_key)==orig
    print('Legacy HTML export / Stage1 restore / 24h gap / legacy state unchanged OK')
    b.close()
"""
    with tempfile.TemporaryDirectory() as folder:
        test=Path(folder)/'transfer.py'
        test.write_text(script,encoding='utf8')
        subprocess.run([sys.executable,test,old,new],cwd=folder,check=True)

if __name__=='__main__':
    main(*(Path(s).resolve(strict=True) for s in sys.argv[1:]))

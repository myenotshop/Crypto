"""Smoke-check only the packaged source tree in an empty temporary profile."""
from pathlib import Path
import sys
import runpy
root=Path.cwd()
sys.path.insert(0,str(root/'tools'/'enot-eval'))
import case_desktop as app
from unittest.mock import patch
with patch.object(app,'main') as mocked:
    runpy.run_path(str(root/'Разведчик.pyw'),run_name='__main__')
    mocked.assert_called_once()
store=app.Episodes(root/'Профиль')
step=sys.argv[1]
if step=='new':
    assert not store.names()
    name=store.new()
    assert store.names()==[name]
    pin,r,b,report=store.read(name)
    assert not r and not report
    cards,_,_=app.content(b,report)
    assert 'Цель 80' in cards[0][-1] and 'Цель 90' in cards[1][-1]
    (store.sessions/'desktop.ini').write_text('extra index file')
    (store.receipts/'desktop.ini').write_text('extra index file')
    assert store.names()==[name]
    (root/'first').write_text(name+' '+pin)
elif step=='reopen':
    name,pin=(root/'first').read_text().split()
    assert store.read(name)[:2]==(pin,None)
    store.reveal(name)
elif step=='result':
    name,pin=(root/'first').read_text().split()
    a,r,b,report=store.read(name)
    assert a==pin and r
    assert [v['net'] for v in (report['single_case']['values'][k] for k in ('local','A','B'))]==[6,-7,0]
    folder, anchors = store.paths(name)
    snapshot = (app.inventory(folder), app.inventory(anchors), app.inventory(store.disclosures))
    with patch.object(app.case, 'reveal', side_effect=AssertionError('future reopened')):
        try:
            store.reveal(name)
        except ValueError as error:
            assert str(error) == 'Already revealed', str(error)
        else:
            raise AssertionError('repeated disclosure accepted')
    assert (app.inventory(folder), app.inventory(anchors), app.inventory(store.disclosures)) == snapshot
    other=store.new()
    assert other!=name and store.read(other)[1] is None
    (root/'other').write_text(other)
    (store.paths(name)[0]/'outcome'/'screen'/'after.html').write_text('broken')
elif step=='failure':
    name,pin=(root/'first').read_text().split()
    try:
        store.read(name)
    except ValueError:
        pass
    else:
        raise AssertionError('damaged result accepted')
    other,=set(store.names())-{name}
    assert store.read(other)[1] is None
elif step=='loss':
    # Only operate on the disposable smoke-test profile.
    name=(root/'other').read_text()
    store.reveal(name)
    assert store.read(name)[1]
    control=store.new()
    (root/'control').write_text(control)
    folder,anchors=store.paths(name)
    # Simulate loss without deleting anything.
    (folder/'outcome').rename(root/'saved-stage')
    (anchors/'outcome').rename(root/'saved-receipt')
elif step=='restart':
    name=(root/'other').read_text()
    control=(root/'control').read_text()
    assert name in store.names()
    snapshot=app.inventory(root/'Профиль')
    for action in (store.read,store.reveal):
        with patch.object(app.case,'reveal',side_effect=AssertionError('future reopened')):
            try:
                action(name)
            except app.IncompleteSave:
                pass
            else:
                raise AssertionError('double loss silently accepted')
    assert app.inventory(root/'Профиль')==snapshot
    assert store.read(control)[1] is None
    store.reveal(control)
    assert store.read(control)[1]
elif step=='catalog':
    import json, subprocess
    # Starting the app must not load the manual tool.
    assert not {'history_catalog','catalog_launch','history_page','history_report','history_cost_report','history_money','history_cost_dialog','episode_view'} & set(sys.modules)
    profile=root/'Профиль'
    snapshot=app.inventory(profile)
    for args in ([],[str(profile)],[str(profile),'--closed']):
        run=subprocess.run([sys.executable,'-I','-B','-X','utf8',str(root/'history_catalog.py'),*args],
                           capture_output=True,encoding='utf-8')
        assert run.returncode==2 and json.loads(run.stdout)['episodes']==[], run.stderr
    # Exercise the actual CLI with a non-UTF8 pipe prior to the catalog's
    # initialization; -I avoids relying on PYTHONIOENCODING or local modules.
    bootstrap = ("import sys,runpy; script,*args=sys.argv[1:]; "
                 "sys.stdout.reconfigure(encoding='cp1252',errors='strict'); "
                 "sys.argv=[script,*args]; runpy.run_path(script,run_name='__main__')")
    run=subprocess.run([sys.executable,'-I','-B','-c',bootstrap,
                        str(root/'history_catalog.py'),str(profile)],capture_output=True)
    assert run.returncode==2 and json.loads(run.stdout.decode('utf-8'))['episodes']==[], run.stderr
    assert app.inventory(profile)==snapshot
    # The shipped catalog must recognize the engine shipped beside it.
    sys.path.insert(0,str(root))
    import history_catalog as c
    known=[sha for sha in c.TRUSTED if c.load_kit(f'{sha}={root}')[1]]
    assert known, 'catalog does not know this engine'
    # One-command launcher: refuse by default, otherwise answer as the catalog does.
    def call(script,*args):
        return subprocess.run([sys.executable,'-I','-B',str(script),*args],capture_output=True)
    launcher, spec = root/'catalog_launch.py', f'{known[-1]}={root}'
    for args in ([],['--closed'],[str(profile)],[str(profile),spec],['--closed',str(profile)],
                 [str(profile),spec,'--closed']):
        run=call(launcher,*args)
        assert run.returncode==2 and json.loads(run.stdout.decode('utf-8'))['episodes']==[], (args,run.stderr)
    plain=call(root/'history_catalog.py','--closed',str(profile),spec)
    run=call(launcher,'--closed',str(profile),spec)
    assert (run.returncode,run.stdout)==(plain.returncode,plain.stdout)==(0,plain.stdout), run.stderr
    answer=json.loads(run.stdout.decode('utf-8'))
    assert any(row['fit'] for row in answer['episodes'])
    # The profile holds damaged and half-lost records plus two desktop.ini files.
    counted=answer['accounting']
    assert counted['status']=='учёт под вопросом' and counted['episodes']==len(answer['episodes'])
    assert [counted['sections'][x]['system'] for x in ('sessions','receipts')]==[1,1]
    assert not counted['other_in_root'] and not any(x['other'] for x in counted['sections'].values())
    assert sum(counted['verification'].values())==len(answer['episodes'])
    assert counted['verification']['unconfirmed']>0 and counted['verification']['plan']+counted['verification']['result']>0
    # A changed kit must be refused before its catalog runs (disposable copy).
    import shutil, tempfile
    with tempfile.TemporaryDirectory() as tmp:
        bad=Path(tmp)/'kit'
        shutil.copytree(root,bad,ignore=shutil.ignore_patterns('Профиль'))
        marker=Path(tmp)/'executed'
        (bad/'history_catalog.py').write_text(f'open({str(marker)!r},"w").close()\n',encoding='utf-8')
        run=call(bad/'catalog_launch.py','--closed',str(profile),spec)
        assert run.returncode==2 and not marker.exists(), 'unverified catalog executed'
        assert json.loads(run.stdout.decode('utf-8'))['precondition']=='kit_not_verified'
    # The report command writes one new file outside the profile and the kit, or nothing.
    for script, money in (('history_page.py',False),('history_cost_report.py',True)):
        with tempfile.TemporaryDirectory() as tmp:
            page=Path(tmp)/'report.html'
            run=call(root/script,'--out',str(page),'--closed',str(profile),spec)
            assert run.returncode==0, run.stderr
            html=page.read_text(encoding='utf-8')
            assert html.endswith('</html>\n') and ('После комиссий' in html)==money, script
            assert [x.name for x in Path(tmp).iterdir()]==[page.name]
        run=call(root/script,'--out',str(profile/'report.html'),'--closed',str(profile),spec)
        assert run.returncode==2, run.stderr
    # The window's controller, without Tk: the same command from chosen folders.
    import history_cost_dialog as d
    release=d.Release(root)
    with tempfile.TemporaryDirectory() as tmp:
        page=Path(tmp).resolve()/'report.html'
        class Ask:
            folders=[str(profile),str(root)]
            def folder(self,title): return self.folders.pop(0)
            def new_file(self,title=''): return str(page)
            def confirm(self,text): return True
        c=d.Controller(release,Ask())
        c.choose_profile(); c.add_kit(known[-1]); c.choose_out()
        assert c.begin() is None and not page.exists(), 'started without attestation'
        c.attest(True)
        c.finish(c.work(c.begin()))
        assert c.status.startswith('Отчёт создан.') and page.is_file(), c.status
        # Second tab: the saved plan of one record that this build confirmed.
        assert c.listed, c.view
        c.pick(next(r['id'] for r in answer['episodes'] if r['fit'] and r['record']=='целая'))
        page=page.with_name('plan.html')
        assert c.begin_view('plan') is None and not page.exists(), 'viewed without attestation'
        c.attest(True)
        c.finish_view(c.work_view(c.begin_view('plan')))
        assert c.view.startswith('Экран плана создан.') and page.is_file(), c.view
    assert app.inventory(profile)==snapshot
else:
    raise ValueError(step)
print(step,'OK')

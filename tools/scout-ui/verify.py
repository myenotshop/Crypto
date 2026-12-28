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
else:
    raise ValueError(step)
print(step,'OK')

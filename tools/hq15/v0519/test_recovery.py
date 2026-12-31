from pathlib import Path
import runpy,sys,json,threading,tempfile,os,zipfile,sqlite3
from unittest.mock import patch
from jsonschema import Draft202012Validator
with tempfile.TemporaryDirectory() as td:
    root=Path(td)
    os.environ['LOCALAPPDATA']=td
    with zipfile.ZipFile(sys.argv[1]) as z:z.extractall(root)
    s=runpy.run_path(str(root/'Енот.pyw'))['service']
    p=s.unpack_plan()
    assert s.PLAN_SHA=='639ca09c309b55567c63f51bdd157f25c551f63e05a263216096047e399ea934'
    for side in 'ABC':Draft202012Validator.check_schema(s.response_format(side))
    t=p['tasks'][35]
    subset=dict(p,tasks=[q for q in p['tasks'] if q['critical']][:10])
    assert t==subset['tasks'][0]
    core=t['core']
    base=dict(facts='факт',rules='правила',exceptions='нет',gaps='нет')
    def fix(links):return s.inspect_value(s.normalize(dict(base,links=links),'B'),t)
    links=[[i,None] for i in core]
    expected=dict(base,links=links)
    assert fix({str(i):None for i in reversed(core)})==fix([dict(cue=str(i),frame=None) for i in core])==expected
    for bad in (links[1:],links+[links[-1]],links[:-1]+[[core[-1],-2]],links[:-1]+[[True,None]]):
        try:fix(bad);raise AssertionError()
        except s.Review:pass
    for bad in ('[] {}','{"a":0,"a":1}','ответ оборван', '{"a":1} {}'):
        try:s.decode_answer(bad);raise AssertionError()
        except s.Review:pass
    calls=[]
    def fake(side,exe,prompt,images,tmp):
        data=json.loads(prompt.splitlines()[-1]);calls.append(side)
        if side=='C':
            x=dict(episodes=[dict(id=e['id'],status='open',skills=[],lesson='1',conflict='2',check='3') for e in data['materials']])
        else:
            assert data['core']!=core
            x=dict(base,links=[[i,None] for i in data['core']])
        return json.dumps(x),'fake'
    def previous(raw,k,text):
        fp=s.sha(s.encoded([s.PLAN_SHA,k,s.sha(s.prompt_for(t).encode()),[]]))
        s.save(raw,dict(input=fp,model='fixture',answer=text,seconds=1,end=s.stamp()))
    noop=lambda *a:None
    for broken in (False,True):
        work=root/str(broken);work.mkdir()
        previous(work/'A036.reply','A036',json.dumps(expected))
        b=work/'B036.reply'
        previous(b,'B036','```json\n'+json.dumps(dict(base,links={str(i):None for i in core[int(broken):]}))+'\n```')
        before=b.read_bytes()
        assert bool(s.review_status(work,p)['issues'])==broken
        def go():return s.study(subset,{},'ff',work,dict(A='test',B='test'),threading.Event(),noop,noop,noop)
        with patch.object(s,'invoke',fake),patch.object(s,'boards',lambda *args:[]):
            calls.clear();first=go()
            assert len(calls)==20-int(broken) and len(first)==(5 if broken else 10)
            calls.clear();assert go()==first and not calls
            assert (work/'C001.json').exists()!=broken and (work/'C002.json').exists()
            assert s.review_status(work,p)['done']==(20 if broken else 22)
            assert before==b.read_bytes()
    print('B036 legacy resumption, rejected answer, second group, no reissue OK')
    old=root/'v4.2';old.mkdir();new=root/'v4.3';new.mkdir()
    with sqlite3.connect(old/'ideas.sqlite') as db:
        db.execute('CREATE TABLE ideas(id INTEGER PRIMARY KEY,fingerprint TEXT UNIQUE,data TEXT,status TEXT,result TEXT)')
        db.execute('INSERT INTO ideas VALUES(1,"abc",?,"wait","")',(json.dumps(dict(text='Пример',links=[],files=[],at='0')),))
    h=s.Hub(new)
    assert h.state()['rows'][0]['status']=='uncertain'
    assert db.execute('SELECT status FROM ideas').fetchone()[0]=='wait'
    db.close()
    print('4.2 migration, no automatic duplicate OK')

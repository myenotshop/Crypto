import contextlib, io, json, sqlite3, tempfile, unittest, os
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace as NS
import paper as p, remote as r, build

M=p.M
T=1700000040000
A='AAAUSDT'
def series(sign):
    return ([100]*79+[100+sign*i*.15 for i in range(16)],[30000]*95)
def quote(t):
    return dict(time=t,bidPrice='99.99',askPrice='100.01')
def record(db,n=0,sign=1,s=A,price=None):
    t=T+n*M
    a=series(sign)
    if price is not None:
        a[0][-1]=price
    return p.record(db,t,t+4000,500,[s],{s:a},{s:quote(t)})

class Test(unittest.TestCase):
    def setUp(self):
        self.d=tempfile.TemporaryDirectory()
        self.addCleanup(self.d.cleanup)
        self.base=Path(self.d.name)
        old=Path.cwd()
        os.chdir(self.base)
        self.addCleanup(os.chdir,old)
        self.db=p.connect()
        self.addCleanup(self.db.close)
    def test_cycle(self):
        self.assertEqual(record(self.db),'plan')
        self.assertEqual(record(self.db),'duplicate')
        self.assertEqual(record(self.db,2,price=100),'hold')
        db=p.connect()
        self.addCleanup(db.close)
        self.assertEqual(record(db,5,s='BTCUSDT'),'hold')
        record(db,6)
        row=db.execute('select * from trades order by t').fetchone()
        self.assertEqual(row[3],'closed')
        self.assertEqual(row[4],100)
        self.assertAlmostEqual(row[5],102.1)
        self.assertAlmostEqual(row[6],2.1-.07*2.021)
        self.assertEqual(db.execute("select book from fills where kind='exit'").fetchone()[0],'null')
        self.assertEqual(db.execute('pragma integrity_check').fetchone(),('ok',))
    def test_short(self):
        record(self.db,sign=-1)
        record(self.db,2,price=100)
        record(self.db,5,price=99)
        self.assertAlmostEqual(self.db.execute('select net from trades order by t').fetchone()[0],.8607)
    def test_gap(self):
        record(self.db)
        record(self.db,97)
        self.assertEqual(self.db.execute('select status,net from trades order by t').fetchone(),('gap',None))
    def test_bad_inputs(self):
        self.assertIsNone(p.motion(*series(0)))
        self.assertIsNone(p.quote(quote(T),T+5001))
        self.assertIsNone(p.quote(quote(T),T-1))
        self.assertEqual(record(self.db,s='BTCUSDT'),'skip')
        self.assertEqual(record(self.db,1,s='ABC/USDT'),'skip')
    def test_stale(self):
        self.assertEqual(p.record(self.db,T,T+M,1,[A],{A:series(1)},{A:quote(T+M)}),'stale')
        self.assertIsNone(p.pending(self.db))
    def test_partial(self):
        self.assertEqual(p.record(self.db,T,T+100,2,[A,'BBBUSDT'],{A:series(1)},{A:quote(T)}),'partial')
    def test_tie(self):
        names=['BBBUSDT',A]
        p.record(self.db,T,T+100,2,names,{s:series(1) for s in names},{s:quote(T) for s in names})
        self.assertEqual(p.pending(self.db)[1],A)
        self.assertEqual(json.loads(self.db.execute('select details from scans').fetchone()[0])['rank'],sorted(names))
    def test_atomic(self):
        record(self.db)
        self.db.execute("CREATE TRIGGER fail BEFORE INSERT ON scans BEGIN SELECT RAISE(ABORT,'crash'); END;")
        with self.assertRaises(sqlite3.IntegrityError):
            record(self.db,5)
        self.assertEqual(p.pending(self.db),(T,A,1,None))
        self.assertEqual(self.db.execute('select count(*) from fills').fetchone()[0],0)
    def test_empty_book(self):
        self.assertEqual(p.record(self.db,T,T+100,1,[A],{A:series(1)},{}),'skip')
    def test_duplicate(self):
        record(self.db)
        with self.assertRaises(sqlite3.IntegrityError):
            with self.db:
                self.db.execute("insert into scans values(?,?,'plan','{}')",(T+M,T+M))
                self.db.execute("insert into trades(t,symbol,side,status,planned_at) values(?,?,-1,'planned',?)",(T+M,A,T+M))
    def test_missing_bar(self):
        rows=[[t,0,0,0,1,0,t+M-1,22222] for t in range(T-95*M,T,M)]
        self.assertEqual(len(p.series(rows,T)[0]),95)
        rows[4][0]+=1
        with self.assertRaises(ValueError):
            p.series(rows,T)
    def test_no_trade_api(self):
        with self.assertRaises(p.Stop):
            p.public('order')
    def test_exhausted(self):
        with patch.object(p.shutil,'disk_usage',return_value=NS(free=p.GIB)),patch.object(p.sys,'argv',['paper.py']),patch.object(p,'tick') as tick:
            with self.assertRaises(SystemExit):
                p.main()
            self.assertTrue(Path('PAUSED').exists())
            tick.assert_not_called()
    def test_late_plan(self):
        self.assertEqual(p.record(self.db,T,T+3000,1,[A],{A:series(1)},{A:quote(T)},lambda:T+M),'stale')
        self.assertIsNone(p.pending(self.db))
    def test_actual_times(self):
        record(self.db)
        record(self.db,2)
        record(self.db,5)
        self.assertEqual(self.db.execute('SELECT planned_at,entry_at,exit_at,finished_at FROM trades WHERE t=?',(T,)).fetchone(),
                         tuple(T+M*n+4000 for n in (0,2,5,5)))
        x=json.loads(self.db.execute('SELECT details FROM scans WHERE t=?',(T,)).fetchone()[0])
        self.assertEqual(x['ties'],[A])
        self.assertGreater(x['delta5'],0)
    def test_clock(self):
        with self.assertRaises(ValueError):
            p.tick(self.db,lambda endpoint:{'serverTime':T},lambda:T+6000)
    def test_status(self):
        record(self.db)
        out=io.StringIO()
        with contextlib.redirect_stdout(out):
            p.report()
        self.assertEqual(json.loads(out.getvalue()[7:])['counts'],{'planned':1})
    def test_hold_status(self):
        import window
        x=dict(last=[T,T+1,'hold'],checked=4,total=22,counts={},rows=[])
        data=dict(latest=x,timer=True,enabled=True,result='success',now=T+12,flow=True)
        for n in [0,4,18,21]:
            x['checked']=n
            self.assertNotIn('работает 24/7',window.describe(data))
        x['checked']=22
        self.assertIn('работает 24/7',window.describe(data))
        x['last'][1]=T+60000
        data['now']=T+62000
        self.assertNotIn('работает 24/7',window.describe(data))
    def test_filtered_journal(self):
        lines=['ENOT24 {"total":22}']+['trace']*80
        def fake(*argv,**kwargs):
            if argv[0]=='journalctl':
                self.assertIn('--grep=^ENOT24 ',argv)
                selected=[l for l in lines if l.startswith('ENOT24 ')]
                return NS(stdout=selected[-1],returncode=0)
            return NS(stdout='exit-code',returncode=0)
        with patch.object(r,'run',fake):
            status=r.info()
            self.assertEqual(status['latest']['total'],22)
            self.assertEqual(status['result'],'exit-code')
    def test_no_recent_line(self):
        with patch.object(r,'run',return_value=NS(stdout='',returncode=1)):
            self.assertIsNone(r.info()['latest'])
    def test_launcher(self):
        ns={'__name__':'test'}
        exec(build.build(),ns)
        compile(ns['payload']('start'),'ssh','exec')
        self.assertNotIn('PRIVATE KEY',ns['payload']('start').decode())
        self.assertIn('работает',ns['describe'](dict(latest=dict(last=[T,T+1,'plan'],checked=1,total=1,counts={},rows=[]),timer=True,enabled=True,result='success',now=T+100,flow=True)))
        with self.assertRaises(ValueError):
            ns['payload']('reset')

class Deploy(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        top=Path(d.name)
        self.calls=[]
        self.timer=False
        self.fail=False
        def fake(*args,**kw):
            self.calls.append(args)
            if args[0]=='systemd-analyze' and self.fail:
                raise RuntimeError('unit')
            if args[1]=='enable':
                self.timer=True
            if args[1]=='disable':
                self.timer=False
            return NS(stdout='not-found',returncode=0)
        self.state=lambda:dict(timer=self.timer,enabled=self.timer,flow=True,latest=dict(last=[int(r.time.time()//60)*60000,int(r.time.time()*1000),'skip']))
        ns={'__name__':'test'}
        exec(build.build(),ns)
        self.files=ns['BUNDLE']
        fakepath=top/'fake'
        (fakepath/'opt/enot-flow').mkdir(parents=True)
        (fakepath/'var/lib/enot-flow').mkdir(parents=True)
        (fakepath/'var/lib/enot-flow/flow.sqlite').touch()
        (fakepath/'usr/bin').mkdir(parents=True)
        (fakepath/'usr/bin/python3').touch()
        for ctx in [patch.object(r,'APP',top/'enot-paper'),patch.object(r,'UNIT',top),
            patch.object(r,'Path',lambda name:fakepath/name.lstrip('/')),patch.object(r,'run',fake),
            patch.object(r,'info',side_effect=lambda:self.state()),patch.object(r,'active',side_effect=lambda n:n==r.FLOW or self.timer),
            patch.object(r.shutil,'disk_usage',return_value=NS(free=20*p.GIB)),
            patch.object(r.shutil,'which',return_value='test'),patch.object(r.time,'sleep'),
            patch.object(r.os,'geteuid',return_value=0),patch.object(r.pwd,'getpwnam',side_effect=KeyError)]:
            ctx.start()
            self.addCleanup(ctx.stop)
    def test_start_stop(self):
        self.assertTrue(r.install(self.files,'start')['timer'])
        with patch.object(r,'owned',return_value=True):
            self.assertTrue(r.install(self.files,'start')['timer'])
            self.assertFalse(r.install(self.files,'stop')['timer'])
        self.assertFalse(any(r.FLOW in c for c in self.calls))
        self.assertTrue((r.APP/'paper.py').exists())
    def test_wait_journal(self):
        ok=self.state()
        states=iter([dict(latest=None),ok,dict(ok,timer=True,enabled=True)])
        self.state=lambda:next(states)
        self.assertTrue(r.install(self.files,'start')['enabled'])
    def test_rollback(self):
        self.fail=True
        with self.assertRaises(RuntimeError):
            r.install(self.files,'start')
        self.assertFalse(r.APP.exists())
        self.assertFalse((r.UNIT/r.JOB).exists())
        self.assertFalse(self.timer)
    def test_rollback_late(self):
        self.state=lambda:dict(latest=None,flow=True)
        with self.assertRaises(RuntimeError):
            r.install(self.files,'start')
        self.assertFalse(r.APP.exists())
        self.assertFalse(self.timer)
    def test_collision(self):
        r.APP.mkdir()
        (r.APP/'paper.py').write_text('different')
        with self.assertRaises(RuntimeError):
            r.install(self.files,'start')
        self.assertEqual((r.APP/'paper.py').read_text(),'different')
    def test_no_space(self):
        with patch.object(r.shutil,'disk_usage',return_value=NS(free=p.GIB)),self.assertRaises(RuntimeError):
            r.install(self.files,'start')
        self.assertFalse(r.APP.exists())

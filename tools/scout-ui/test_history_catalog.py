"""Isolated catalog checks using explicitly provided verified kit directories.

python3 -B test_history_catalog.py OLD_KIT NEW_KIT
"""
import json, os, subprocess, sys, tempfile, unittest
from pathlib import Path
import history_catalog as c

OLD='1c77623a80fd95cccd00ab8ef4e0e7ec901e5157'
NEW='8e65772b36f8008a801cc556d2917a1040e536ba'
SAME='4aee75359d90ca00f182d3037f091897ee05bd15'
OLD_PATH, NEW_PATH = map(lambda s: Path(s).resolve(), sys.argv[1:3])
sys.argv[:] = sys.argv[:1]

MAKE = r'''
import json,sys
from unittest.mock import patch
from pathlib import Path
code, home, op = sys.argv[1:]
sys.path.insert(0, code + '/tools/enot-eval')
import case_desktop as d
s=d.Episodes(home)
def legacy(n):
    p=s.paths(n)[1]/'plan'
    p.write_bytes(d.as_bytes(json.loads(p.read_bytes())[:3]))
if op in ('quote','quote-bad','selection'):
    if op.startswith('quote'):
        obs=d.case.fx.obs
        def f(value, at, *a, **kw):
            return obs(value+(1 if value==60 else -1) if at==d.case.T+1100 else value,at,*a,**kw)
        cm=patch.object(d.case.fx,'obs',f)
    else:
        trade=d.case.trade
        def f(*a,**kw):
            row=trade(*a,**kw)
            if row['symbol']==d.case.C and row['seq']==1:
                row['price']+=52
            return row
        cm=patch.object(d.case,'trade',f)
    with cm:
        try:
            s.new()
        except (d.QuoteMismatch,d.SelectionRefused) as err:
            n=err.name
        else:
            raise AssertionError('expected typed refusal')
    if op=='quote-bad':
        p=s.paths(n)[1]/d.REFUSAL
        p.write_bytes(p.read_bytes()+b' ')
else:
    n=s.new()
    if op.startswith('legacy'):
        legacy(n)
    if op in ('result','legacy-result','legacy-unprotected'):
        s.reveal(n)
    elif op=='conflict':
        world=d.case._world('demo')
        rows=world['messages'][d.case.A]
        rows.append(dict(rows[-2],price=69,received_ms=d.case.Q+4999))
        with patch.object(d.case,'_world',return_value=world):
            try: s.reveal(n)
            except d.TapeConflict: pass
            else: raise AssertionError('expected conflict')
    if op=='legacy-unprotected':
        # The exact historical 3-field format had neither start nor claim.
        # Reconstruct this format only in the disposable test profile.
        import shutil
        p=s.paths(n)[1]/'outcome'
        p.write_bytes(d.as_bytes(json.loads(p.read_bytes())[:3]))
        marker=s.paths(n)[1]/'legacy-started'
        if marker.exists(): marker.unlink()
        shutil.rmtree(s.disclosures/n)
    if op=='legacy-broken':
        pin=s.read(n)[0]
        d._publish_receipt(s.paths(n)[1]/'legacy-started',d.as_bytes([n,pin]))
    if op=='legacy-damaged':
        p=s.paths(n)[1]/'plan'
        p.write_bytes(p.read_bytes()+b' ')
print(n)
'''

class Catalog(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.root=Path(cls.tmp.name)
        cls.home=cls.root/'профиль с пробелом'
        cls.labels={}
        # Never execute from a caller-supplied directory. Pin trusted bytes,
        # then materialize only these modules in an isolated directory.
        cls.kit_paths={}
        for revision, source in ((OLD,OLD_PATH),(NEW,NEW_PATH)):
            _, data=c.load_kit(f'{revision}={source}')
            if not data:
                raise ValueError('Unverified test kit')
            dest=cls.root/revision
            for name,raw in data.items():
                file=dest/name
                file.parent.mkdir(parents=True,exist_ok=True)
                file.write_bytes(raw)
            cls.kit_paths[revision]=dest
        for kit, path, ops in (
            (OLD,cls.kit_paths[OLD],('plan','result','legacy-plan','legacy-unprotected','legacy-damaged')),
            (NEW,cls.kit_paths[NEW],('plan','result','legacy-plan','legacy-result','legacy-unprotected','legacy-broken',
                          'legacy-damaged','quote','quote-bad','selection','conflict'))):
            for op in ops:
                r=subprocess.run([sys.executable,'-I','-B','-c',MAKE,str(path),str(cls.home),op],
                                 capture_output=True,text=True,check=True)
                cls.labels[r.stdout.strip()]=(kit,op)
        cls.initial=c.tree(cls.home,True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def read(self,*spec,home=None,env=None):
        r=subprocess.run([sys.executable,'-I','-B',str(Path(c.__file__).resolve()),'--closed',str(home or self.home),*spec],
                         capture_output=True,text=True,env=env)
        self.assertIn(r.returncode,(0,2),r.stderr)
        return r.returncode,json.loads(r.stdout)

    def assert_unchanged(self):
        self.assertEqual(c.tree(self.home,True),self.initial)

    def test_legacy_and_refusals(self):
        rc,o=self.read(f'{OLD}={OLD_PATH}',f'{NEW}={NEW_PATH}')
        self.assertEqual(rc,0)
        self.assertTrue(o['unchanged'])
        self.assertEqual(len(o['episodes']),16)
        counts=o['accounting']['verification']
        self.assertEqual(counts, dict(plan=4, result=5, refusal=3, ambiguous=0, unconfirmed=4))
        self.assertEqual(sum(counts.values()), len(o['episodes']))
        for e in o['episodes']:
            kit,op=self.labels[e['id']]
            with self.subTest(kit=kit[:4],op=op):
                bad=op in ('legacy-damaged','legacy-broken','quote-bad')
                self.assertEqual(e['fit'],None if bad else kit,e)
                if op in ('quote','selection','conflict'):
                    self.assertEqual(e['record'],'проверенный отказ',e)
                elif op=='legacy-broken':
                    self.assertEqual(e['record'],'неполная',e)
                elif op=='legacy-damaged':
                    self.assertEqual(e['record'],'повреждённая',e)
                elif op=='quote-bad':
                    self.assertEqual(e['record'],'неизвестно',e)
                self.assertTrue(all(k['raw']['future']==k['raw']['writes']==0 for k in e['kits']),e)
        self.assert_unchanged()

    def test_alias_root_and_temp_inside_refused(self):
        alias=self.root/'alias'
        try:
            alias.symlink_to(self.home,target_is_directory=True)
        except OSError:
            self.skipTest('no symlink support')
        rc,o=self.read(f'{NEW}={NEW_PATH}',home=alias)
        self.assertEqual(rc,2)
        self.assertEqual(o['episodes'],[])
        env=dict(os.environ,TMPDIR=str(self.home))
        rc,o=self.read(f'{NEW}={NEW_PATH}',env=env)
        self.assertEqual(rc,2)
        self.assertEqual(o['episodes'],[])
        self.assert_unchanged()

    def test_duplicates_and_same_engine_distinct_commits(self):
        rc,o=self.read(f'{NEW}={NEW_PATH}',f'{NEW}={NEW_PATH}')
        self.assertEqual(rc,0)
        self.assertTrue(any(e['fit']==NEW for e in o['episodes']))
        self.assertTrue(all(len(e['kits'])==1 for e in o['episodes']))
        rc,o=self.read(f'{NEW}={NEW_PATH}',f'{SAME}={NEW_PATH}')
        self.assertEqual(rc,0)
        self.assertTrue(all(e['fit'] is None for e in o['episodes']))
        self.assertTrue(any('несколько' in e['why'] for e in o['episodes']))
        self.assert_unchanged()

    def test_tampered_kit_never_executed(self):
        import shutil
        bad=self.root/'bad-kit'
        shutil.copytree(self.kit_paths[NEW],bad)
        marker=self.root/'would-execute'
        p=bad/'tools/enot-eval/costs.py'
        p.write_bytes(p.read_bytes()+f'\nopen({str(marker)!r}, "w")\n'.encode())
        rc,o=self.read(f'{NEW}={bad}')
        self.assertEqual(rc,0)
        self.assertFalse(marker.exists())
        self.assertTrue(all(e['fit'] is None and e['kits'][0]['state']=='комплект не опознан'
                            for e in o['episodes']))
        self.assert_unchanged()

    def test_no_kit_no_fit(self):
        rc,o=self.read()
        self.assertEqual(rc,0)
        self.assertTrue(all(e['fit'] is None for e in o['episodes']))
        self.assert_unchanged()

if __name__=='__main__':
    unittest.main(verbosity=2)

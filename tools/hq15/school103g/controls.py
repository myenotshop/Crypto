"""Regression checks on copies. Anchors to approved inputs also protect against stale rebuilds."""
from compose import *
import tempfile,shutil,subprocess
with tempfile.TemporaryDirectory() as d:
    td=Path(d)
    for p in root.parent.glob('school*'):
        if p!=root:(td/p.name).symlink_to(p,target_is_directory=True)
    this=td/root.name
    shutil.copytree(root,this)
    def run(name):
        return subprocess.run([sys.executable,'-BO',name],cwd=this,text=True,capture_output=True)
    for prog in ('compose.py','verify.py','examples.py','bridges.py'):check(run(prog).returncode==0,prog)
    for prog,f,x,y in [
        ('compose.py','roles.txt','Н10,21','О10,21'),
        ('compose.py','roles.txt','67 У47,69','67 У47,48,69'),
        ('compose.py','roles.txt','У16,47,67','У16,67'),
        ('compose.py','changes.txt','минимум три','минимум две'),
        ('verify.py','guide.md','Н [10](guide.md#r10)','О [10](guide.md#r10)'),
        ('verify.py','edges.tsv','навигация\t0','навигация\t1'),
        ('verify.py','impact.tsv','2\t7\t-\t1\t88','2\t8\t-\t1\t88'),
        ('compose.py','before.txt','89|26,27','88|26,27'),
        ('compose.py','before.txt','1|10,21|','1|10,90|'),
        ('compose.py','before.txt','1|10,21|','1|1,10|'),
        ('compose.py','before.txt','1631-1640,1648','1640-1631,1648'),
        ('compose.py','before.txt','выход тенью','выход телом'),
        ('compose.py','fixes.txt','отсутствие закрепления','наличие закрепления'),
        ('compose.py','timing.txt','До подтверждения','После подтверждения'),
        ('compose.py','extra.txt','1746-1753','1746-1749'),
        ('verify.py','guide.md','[10](guide.md#r10)','[11](guide.md#r11)'),
        ('verify.py','timing.md','#r22)','#r21)'),
        ('verify.py','speech.tsv','470\t5690','471\t5690'),
        ('verify.py','links.tsv','10,21\t','10,22\t'),
        ('examples.py','examples.txt','290072,290073','290073,290072'),
        ('examples.py','examples.txt','385000','385001'),
        ('delta.py','bridges.txt','Роль HL или LH назначают','Роль HH или LL назначают'),
        ('delta.py','guide.md','Требуется больше одного','Требуется один'),
        ('delta.py','timing.md','271385','271384'),
        ('bridges.py','bridges.txt','11|26,27','12|26,27'),
        ('bridges.py','bridges.txt','не следует','следует')]:
        file=this/f
        v=file.read_text()
        check(x in v,x)
        file.write_text(v.replace(x,y,1))
        p=run(prog)
        check(p.returncode and any(s in p.stderr for s in ('ValueError','KeyError')),'accepted '+f)
        print('rejected',f,p.stderr.splitlines()[-1])
        file.write_text(v)
    for prog in ('compose.py','verify.py','examples.py','bridges.py'):check(run(prog).returncode==0,prog)
    print('restored')

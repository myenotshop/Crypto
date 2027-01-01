from accept import approve,local_resolver
import subprocess as sp,tempfile,unittest
from pathlib import Path

class Acceptance(unittest.TestCase):
    def test_fork(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            def git(*a,stdin=''):
                return sp.check_output(['git','-C',t,'-c','user.name=Test','-c','user.email=local@example.invalid',*a],text=True,input=stdin).strip()
            git('init','-q','--bare','--object-format=sha1')
            tree=git('mktree')
            def commit(msg,parent=None):
                return git('commit-tree',tree,*(['-p',parent] if parent else []),'-m',msg)
            base=commit('checkpoint')
            older='claude/lesson3'
            newer='claude/lesson4'
            old=commit('unwanted',base)
            new=commit('intended',base)
            for name,version in [(older,old),(newer,new)]:git('update-ref','refs/heads/'+name,version)
            slot=dict(role='Л1',branch=newer,epoch=4,step='Б3',base=base)
            order=dict(slot,old_branch=older,session='new',old_session='old',retired=True,state='active')
            msg=dict(slot,commit=new)
            resolver=local_resolver(root)
            def success():self.assertEqual(approve(order,'new',msg,resolver),new)
            def deny(sender='new',job=order,proposal=msg):self.assertRaises(ValueError,approve,job,sender,proposal,resolver)
            success()
            deny('old')
            for changed in [dict(branch=older),dict(epoch=3),dict(role='Данные'),dict(base=old),dict(commit=old),dict(commit='0'*40),dict(commit='a'*40)]:
                deny(proposal={**msg,**changed})
            deny(job=dict(order,state='paused'))
            deny(job=dict(order,retired=False))
            git('update-ref','refs/heads/'+older,commit('late',old))
            success()
            git('update-ref','refs/heads/'+newer,commit('unexpected',new))
            deny()
            other=commit('different-root')
            git('update-ref','refs/heads/'+newer,other)
            deny(proposal=dict(msg,commit=other))
if __name__=='__main__':unittest.main(verbosity=2)

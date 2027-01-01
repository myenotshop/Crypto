"""Independent review of a proposal, never a git push. Invoke from the coordinator.
A trusted external order contains the generation, session ID, unique branch and base.
Sender identity must come from the observed platform session, NOT from message text.
"""
import re,subprocess as sp
from pathlib import Path
from broker import check
def oid(x):
    return isinstance(x,str) and bool(re.fullmatch('[0-9a-f]{40}',x)) and x!='0'*40
def approve(order,observed,proposal,resolve):
    """resolve(ref,base) returns (exact_remote_head,fast_forward_from_base) via trusted Git transport."""
    check(order['state']=='active' and order['retired'] is True,'frozen or outgoing session not retired')
    check(bool(order['session']) and order['session']!=order['old_session'],'invalid owner')
    check(order['branch']!=order['old_branch'] and order['branch'] not in ('main','claude/enot-core'),'shared branch')
    check(observed==order['session'],'sender mismatch')
    check(all(proposal[k]==order[k] for k in ('role','epoch','branch','base','step')),'wrong assignment')
    check(oid(proposal['commit']) and oid(order['base']) and proposal['commit']!=order['base'],'empty result')
    head,forward=resolve(order['branch'],order['base'])
    check(head==proposal['commit'] and forward is True,'unverified git ancestry or branch moved')
    return proposal['commit']
def local_resolver(git_dir):
    """Use only a freshly fetched private checkout. No credentials, hooks or working tree required."""
    def resolve(branch,base):
        def git(*a):
            return sp.run(['git','--git-dir',str(Path(git_dir).resolve()),*a],stdout=sp.PIPE,stderr=sp.PIPE,text=True)
        if git('check-ref-format','refs/heads/'+branch).returncode:return None,False
        head=git('show-ref','--verify','--hash','refs/heads/'+branch).stdout.strip()
        return head,oid(head) and git('merge-base','--is-ancestor',base,head).returncode==0
    return resolve

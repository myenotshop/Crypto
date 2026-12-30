"""HYP03 closed gate for the registered negative control. No order interface."""
import hashlib,json
from gate import ROOT,require,dump,A,T,M
from freeze import freeze
from guard import check

PLANS='d995f0243eb044755f58d37c182f4329a692ebba6189bdc1c6ecb6ce20228fe6'

def registered():
    data=(ROOT/'plans.json').read_bytes()
    require(hashlib.sha256(data).hexdigest()==PLANS,'different frozen inputs')
    require(dump(freeze())+'\n'==data.decode(),'not reproduced')
    return data

def inspect(case,role,submitted,*,budget=100):
    # Select by registered ID and rule. Do not accept goalposts or future paths.
    data=json.loads(registered())
    if case not in data or role not in data[case]['plans']:
        return dict(allow=False,reason='unknown_plan')
    canonical=data[case]['plans'][role]
    if dump(canonical)!=dump(submitted):return dict(allow=False,reason='plan_mismatch')
    if not canonical['take']:return dict(allow=False,reason=canonical['why'])
    guard=check(symbol=A,price=canonical['price'],at=T,end=T+5*M,
                fee=7,budget=budget,free=15000,reserved=0)
    return dict(allow=False,reason='negative_control' if guard['fits'] else guard['reason'],guard=guard)

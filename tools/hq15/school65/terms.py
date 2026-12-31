"""Apply 02.1 terminology to GIVEN facts. Does not select market anchors."""
from decimal import Decimal
from pathlib import Path
import json,sys
memory=json.loads(Path(__file__).with_name('memory.json').read_bytes())
def price(x):
    if type(x) not in (str,int):raise ValueError('positive decimal as text or integer')
    p=Decimal(x)
    if not p.is_finite() or p<=0:raise ValueError('price')
    return p
def reply(n,why,**facts):return dict(term=n,reason=why,facts=facts)
def delta(a,b):
    a,b=price(a),price(b)
    return int(b>a)-int(b<a)
def classify(row):
    kind,*args=row
    if kind=='leg':
        context,a,b,bars=args
        if type(bars)!=int or bars<1 or context not in ('U','V','?'):raise ValueError(row)
        sign=delta(a,b)
        facts=dict(context=context,change=sign,start=a,end=b)
        if not sign:return reply(0,'no_single_direction',**facts)
        if context=='?':return reply(0,'trend_unknown',**facts)
        relation=sign*(1 if context=='U' else -1)
        return reply(memory['leg'+str(relation)],'with' if relation==1 else 'against',**facts)
    if kind=='pair':
        left,a,ta,right,b,tb=args
        if any(s not in ('H','L') for s in (left,right)) or any(t not in (1,3,5,15) for t in (ta,tb)):raise ValueError(row)
        facts=dict(first=[left,a,ta],second=[right,b,tb])
        if ta!=tb:return reply(0,'different_scale',**facts)
        if left!=right:return reply(0,'different_roles',**facts)
        sign=delta(a,b)
        if not sign:return reply(0,'equal',**facts)
        return reply(memory[left+str(sign)],'higher' if sign>0 else 'lower',**facts)
    if kind=='structure':
        whole,broken,update,near,manip=args
        if any(x not in ('Y','N','?') for x in args):raise ValueError(row)
        facts=dict(whole=whole,break_confirmed=broken,renewed=update,near_key=near,manipulative=manip)
        def result(n,why):return reply(n,why,**facts)
        if whole=='Y':return result(9,'whole_structure')
        if whole!='N':return result(0,'scope_unknown')
        if broken==update=='Y':return result(0,'conflicting_status')
        if broken=='Y':return result(14,'confirmed_break')
        if update=='Y':return result(16,'confirmed_renewal')
        if broken=='?':return result(0,'break_unresolved')
        if near!='Y':return result(0,'key_area_unknown' if near=='?' else 'outside_key_area')
        if manip!='Y':return result(0,'manipulation_unknown' if manip=='?' else 'manipulation_excluded')
        return result(15,'key_manipulation_without_break')
    if kind=='point':
        structural,side=args
        if structural not in ('Y','N','?') or side not in ('H','L','?'):raise ValueError(row)
        f=dict(structural=structural,side=side)
        if structural!='Y':return reply(0,'role_unknown' if structural=='?' else 'not_structural',**f)
        n,why={'?':(17,'structural_point'),'H':(18,'upper_point'),'L':(19,'lower_point')}[side]
        return reply(n,why,**f)
    raise ValueError('invalid question')
if __name__=='__main__':
    for line in sys.stdin:print(json.dumps(classify(json.loads(line)),separators=(',',':')))

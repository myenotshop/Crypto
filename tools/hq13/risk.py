"""RISK01. Integer minor units, standalone synthetic paths, no broker."""
from gate import A,T,M,ROOT,require,capital,fx,dump,sys
sys.path.insert(0,str(ROOT.parent/'plan30'))
from hand import Book
from decimal import Decimal

CASH=15000
ENTRY=10000

def batch(name,at,price,fee):
    # Synthetic quote and fixed OI, not an added predictor.
    obs=lambda v:fx.obs(v,at,0,0)
    row=dict(symbol=A,inputs=dict(price=obs(price),oi=obs(1)))
    snap=dict(id=name,mode='fixture',kind='snapshot',at_ms=at,candidates=[row])
    return capital.Batch(snap,at,1,1,fee)

def dd(equity):
    if None in equity:return None
    peak=loss=0
    for n in equity:
        peak=max(peak,n)
        loss=max(loss,peak-n)
    return loss

def _diagnostic(plan,path,fee,*,limit=100,quote=ENTRY,when=T+1,exit_ok=True):
    """Unprotected counterfactual only. Never use for admission."""
    require(type(fee) is int and fee in (0,7,14),'expense')
    require(len(path)==5,'path')
    def refused(why):
        return dict(action=why,filled=0,net=0,gross=0,fees=0,dd=0,equity=[CASH])
    if type(plan.get('take')) is not bool or (plan.get('why')=='eligible')!=plan['take']:
        return refused('plan_mismatch')
    if not plan['take']:return refused(plan['why'])
    if type(limit) is not int or limit<30+2*fee:return refused('risk')
    if plan['price']!=ENTRY or plan['stop']!=9970 or plan['t']!=T or plan['expiry']!=T+1:return refused('terms')
    if type(when) is not int or not plan['t']<when<=plan['expiry'] or type(quote) is not int or quote!=plan['price']:
        return refused('cancel')
    b=batch('sim:snap',when,quote,fee)
    key=('sim:snap',A)
    opening=capital.replay(CASH,[b],[],release_first=False)
    require(opening['open_keys']==[key] and opening['cash']==CASH-ENTRY-fee,'entry')
    eq=[CASH,CASH-fee]
    for i,p in enumerate(path,1):
        require(p is None or type(p) is int and p>0,'mark')
        eq.append(None if p is None else opening['cash']+p)
        due=i==5 or (p is not None and p<=plan['stop'])
        if p is None or (due and exit_ok is not True):
            return dict(action='missing_mark' if p is None else 'blocked_exit',filled=1,
                        net=None,gross=None,fees=fee,dd=None,equity=eq,cash=opening['cash'],
                        unresolved=True,allow_new=False)
        if due:
            sale=capital.Exit(key,T+i*M,p,fee)
            book=capital.replay(CASH,[b],[sale],release_first=False)
            eq.append(book['cash'])
            require(book['net']==p-ENTRY-2*fee and not book['open_keys'],'net')
            return dict(action='stop' if p<=plan['stop'] else 'time',filled=1,exit_minute=i,
                        gross=book['gross_closed'],fees=book['fees'],net=book['net'],
                        equity=eq,dd=dd(eq),cash=book['cash'])

def dual():
    a=batch('a:snap',T,10000,7)
    b=batch('b:snap',T+M,9990,7)
    x=capital.Exit(('a:snap',A),T+M,10000,7)
    y=capital.Exit(('b:snap',A),T+2*M,10010,7)
    def paths(at):
        orders=capital.compare(10011,[a,b],[capital.Exit(x.key,at,x.price,x.fee),y])
        return [dict(net=v['net'],cash=v['cash'],actions=[r['action'] for r in v['ledger']])
                for v in orders['runs']]
    first,tie,last=[paths(T+M+d) for d in (-1,0,1)]
    require(sorted(row['net'] for row in tie)==[-14,-8] and first[0]['net']==-8
            and last[0]['net']==-14,'sale clock')
    return dict(early=first,tied=tie,late=last)

def reserve():
    # Two reserved unit purchases, then one partial sale. Check independent cash/qty identities.
    free=initial=20100
    reserved=held=due=paid=0
    events=[]
    def log(event,mark=10000):
        require(min(free,reserved,held,due)>=0,'negative')
        require(free+reserved+held*100+due==initial-paid,'balance at '+event)
        events.append(dict(event=event,free=free,reserved=reserved,hundredths=held,
                           due=due,paid=paid,equity=free+reserved+due+held*mark//100))
    log('start')
    for i in (1,2):
        free-=10007;reserved+=10007;log('reserve'+str(i))
    require(free==86 and free<10007,'third reservation')
    free+=10007;reserved-=10007;log('second_cancel')
    reserved-=10007;held+=100;paid+=7;log('buy')
    b=Book()
    require(b.close('pc','p2',1,'r')=='closing','request')
    for i,n in enumerate([40,60],1):
        ident='x'+str(i)
        state=b.fill('p2',ident,str(Decimal(n)/100),order='r')
        require(state==('partial' if i==1 else 'zero_check'),'fill')
        before=len(b.log)
        b.fill('p2',ident,str(Decimal(n)/100),order='r')
        require(len(b.log)==before,'duplicate')
        charge=3 if i==1 else 4
        held-=n;due+=n*100-charge;paid+=charge
        require(b.pos['p2'].qty==Decimal(held)/100,'quantity')
        log('partial' if i==1 else 'zero')
        if i==1:log('dip',9900)
    require(free==10093 and due==9993,'premature credit')
    free+=due;due=0;log('settled')
    require(free==20086 and dd([v['equity'] for v in events])==70,'partial drawdown')
    return events

if __name__=='__main__':
    print(dump(dict(dual=dual(),partial=reserve())))

"""HYP02 decisions only. No paths in this module."""
import json
from gate import T,U,ROOT,K,CASES,stream,snapshot,digest,dump,require
from receipt import replay,probe

def decide(status,verdict,reason,price,at):
    # No ID, reconstruction, trade outcome, or portfolio data.
    simple=status in K.SIGNALS
    known=verdict!='UNKNOWN'
    repeat=verdict=='REPEAT'
    def proposal(take,why):
        return dict(take=take,why='eligible' if take else why,t=at,expiry=at+1,price=price,stop=9970)
    why='unknown_history' if not known else 'no_signal' if not simple else 'not_repeat'
    return dict(W=proposal(False,'observe'),B=proposal(simple,'no_signal'),
                P=proposal(simple and repeat,why),
                H=proposal(simple and repeat and reason=='up_after_break',
                           'no_upward_break' if repeat else why))

def freeze():
    probe()
    pinned=json.loads((ROOT/'snapshots.json').read_text())['inputs']
    result={}
    for g in range(2):
        for c in CASES:
            name=str(g)+'-'+c
            x=snapshot(replay(stream(c,g)).cut())
            require(digest(x)==digest(pinned[name]),'snapshot drift')
            require(x['price']*100==10000*U and x['at']==T,'unit conversion')
            r=x['radar']
            plans=decide(x['status'],r['verdict'],r['reason'],x['price']*100//U,T)
            result[name]=dict(proof=digest(x),plans=plans,common=r['verdict']!='UNKNOWN')
    return result
if __name__=='__main__':print(dump(freeze()))

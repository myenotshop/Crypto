"""Reconcile the rounded independent readback, keeping displayed precision."""
import json
from decimal import Decimal as D
from replay import BASE, check, enc
from review import EVIDENCE, pinned

# Claude Code, session_01NZvTjU6xqGXwprn3EnNuFD. Two responses for HQ13-RISK-EXEC.
# Rounded readback only. No input to selection, pricing or simulation.
EXPECTED = [
    dict(close='-14.080',open=('-14.019',401,412,912,'20.00'),
         late=('-13.299',784,856,85,'88.78'),touch=('-14.2557',421,451,853,'105.76'),
         stop=(220,52,94,'88.78'), hits=(330,103,131,96,153), hybrid='-14.270',
         book=[(1725,0,'8705.9121','2298.0110','20.8836','2025.4294',7),
               (1680,45,'8770.3585','2231.6551','20.2841','50.4332',7)]),
    dict(close='-13.421',open=('-13.410',413,418,863,'4.92'),
         late=('-13.990',879,714,101,'179.62'),touch=('-13.2937',427,449,818,'87.35'),
         stop=(165,46,74,'179.62'), hits=(240,77,89,74,124), hybrid='-13.303',
         book=[(1694,0,'8630.0893','2379.0735','21.6132','2832.5056',8),
               (1667,27,'8673.2632','2335.8996','21.2210','32.3561',7)])]

def compare():
    def load(name):
        return json.loads(pinned(BASE/name,EVIDENCE[name]))['periods']
    def same(x, ref):
        if type(ref) is str:
            check(D(str(x)).quantize(D(ref))==D(ref),'decimal mismatch '+str(x)+' vs '+ref)
        else:
            check(type(x) is int and x==ref,'count mismatch')
    count=0
    for period,account,ref in zip(load('results.json'),load('account.json'),EXPECTED,strict=True):
        groups=period['groups']
        same(groups['all']['close']['mean_net_bp'],ref['close'])
        same(account['touch_else_close']['mean_net_bp'],ref['hybrid'])
        count+=2
        for mode in ('open','late','touch'):
            for name,value in zip(('mean_net_bp','worse','better','same','max_worse_bp'),ref[mode],strict=True):
                same(groups['all'][mode][name],value)
                count+=1
        s=groups['stopped']
        h=groups['touched']['touch']
        for a,b in zip((s['late']['n'],s['open']['worse'],s['late']['worse'],s['late']['max_worse_bp'],
                        h['n'],h['worse'],h['better'],h['same'],account['touch_below_threshold']),
                       ref['stop']+ref['hits'],strict=True):
            same(a,b)
            count+=1
        for b,reference in zip(account['book'],ref['book'],strict=True):
            for key,v in zip(('entries','skipped','final','max_dd_units','max_dd_pct',
                              'min_available','max_concurrent'),reference,strict=True):
                same(b[key],v)
                count+=1
    return dict(matched_fields=count,precision='as displayed',entry_allowed=False)

if __name__=='__main__':
    print(enc(compare()),end='')


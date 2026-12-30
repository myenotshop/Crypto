"""Historical diagnostics only. A favourable sample is never permission to trade."""
from decimal import Decimal as D
from pathlib import Path
import json

def historical(x):
    net=x['gross']-x['fees']
    pct=net*100/x['initial']
    if abs(net-(x['final']-x['initial']))>D('0.000001') or abs(pct-x['change_pct'])>D('0.000001'):
        raise ValueError('inconsistent ledger')
    return dict(start=x['start'],trades=x['entries'],return_pct=str(round(pct,4)),
                drawdown_pct=str(round(x['max_drawdown_pct'],4)),net=str(round(net,2)),
                status='failed' if pct<0 else 'needs_independent_test')

def screen(base,candidate):
    """Pre-screen a matched historical window. Caller supplies verified net outcomes at account level."""
    for sample in [base,candidate]:
        if not sample or len({x['episode'] for x in sample})!=len(sample):raise ValueError('empty or duplicate')
        if any(any(type(x[k])!=int for k in ('risk','capital','gross','cost','drawdown')) or
               x['capital']<=0 or x['risk']<=0 or x['drawdown']<0 or x['cost']<0 for x in sample):raise ValueError('ledger')
    def basis(x):return sorted((p['episode'],p['capital'],p['risk']) for p in x)
    if basis(base)!=basis(candidate):return 'not_comparable'
    if len({p['capital'] for p in base})!=1:return 'not_comparable'
    def pnl(sample):return sum(p['gross']-p['cost'] for p in sample)
    if pnl(candidate)<=max(0,pnl(base)):return 'no_gain'
    if max(x['drawdown'] for x in candidate)>max(x['drawdown'] for x in base):return 'drawdown_worse'
    return 'independent_test_required'

if __name__=='__main__':
    samples=json.loads(Path(__file__).with_name('economics.json').read_bytes(),parse_float=D,parse_int=D)
    for sample in samples:print(historical(sample))
    base=[dict(episode=i,capital=10000,risk=200,gross=10,cost=8,drawdown=30) for i in range(10)]
    candidate=[dict(x,gross=11) for x in base]
    assert screen(base,candidate)=='independent_test_required'
    assert screen(base,candidate[:-1]+[dict(candidate[-1],gross=-90)])=='no_gain'
    assert screen(base,[dict(x,cost=12) for x in candidate])=='no_gain'
    assert screen(base,[dict(x,risk=400) for x in candidate])=='not_comparable'
    assert screen(base,[dict(x,drawdown=31) for x in candidate])=='drawdown_worse'
    assert screen(base,candidate[:-1])=='not_comparable'
    try:screen(base,candidate+candidate)
    except ValueError:pass
    else:raise AssertionError('duplicated')

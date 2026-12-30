"""Record rejections only. No route to rehearsal."""
from audit import audit
from gate import ROOT,json,dump,require
from admission import PLANS

def verdict():
    risk=audit()
    results=json.loads((ROOT/'results'/'result.json').read_bytes())
    register={}
    for name in 'BPH':
        reasons=['known_synthetic_only','no_independent_market_evidence']
        common=results['common_7']
        sample=common[name]
        if sample['gross']<=common['B']['gross']:reasons.append('no_added_gross')
        if sample['net']<=common['W']['net']:reasons.append('not_above_waiting')
        if results['down_7'][name]['net']<0<results['up_7'][name]['net']:
            reasons.append('depends_on_path')
        budgets=[r for key,r in risk['checks'].items() if key.endswith('/'+name)]
        require(budgets and all(not x['fits'] for x in budgets),'risk mismatch')
        reasons.append('no_acceptable_loss_bound')
        register[name]=dict(version='HQ13-AAD5-v1/'+name,status='rejected',reasons=reasons,
            proposed=len(budgets),eligible=0,net_common=sample['net'],net_all=results['all_7'][name]['net'])
    return dict(plans_sha256=PLANS,baseline='W',decision='observation_only',candidates=register,
                selected=None,rehearsal=False,real_money=False)

if __name__=='__main__':print(dump(verdict()))

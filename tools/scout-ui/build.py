"""Create a portable replay of verified case_screen exports (no live resources)."""
from pathlib import Path
import json,sys,shutil,tempfile
here=Path(__file__).parent.resolve()
sys.path.insert(0,str(here.parent/'enot-eval'))
import case_screen as c
from costs import require

def pack():
    with tempfile.TemporaryDirectory() as folder:
        root=Path(folder)/'snapshot'
        key=c.prepare(root)
        before,_=c.view(root,key)
        original=c.render(root,key)
        data={'id':key,'start':c.linked.INITIAL,'fee':c.linked.FEE,'limit':c.M.rule.reject_below,
              'timing':c._timing(before),'cases':[],'coins':[]}
        cand={x['symbol']:x['inputs'] for x in before['snapshot']['candidates']}
        for uid in c.PLAN.initial:
            q=before['row']['selection']['selected'][uid]
            coin={'name':uid,'turn':q['value'],'samples':[[t//1000,p] for t,seq,p,n in before['minutes'][uid]]}
            if uid in cand:
                ans=next(x for x in before['row']['answers'] if x['actor']=='local' and x['symbol']==uid)
                coin.update(oi=cand[uid]['oi']['value'],price=ans['trigger']['level'],cancel=ans['cancel']['level'],goal=ans['target']['level'])
            data['coins'].append(coin)
        require([x['name'] for x in data['coins']]==['TEST-A#1','TEST-B#1','TEST-C#1'],'Review labels')
        require([x['turn'] for x in data['coins']]==[230,287,98] and (data['start'],data['fee'],data['limit'])==(101,1,150),'Review example')
        require(c.D-c.T==1500 and [z.get('oi') for z in data['coins']]==[900,700,None]
                and [(z['price'],z['cancel'],z['goal']) for z in data['coins'][:2]]==[(60,40,80),(70,50,90)],'Check times and price labels')
        for variant in ('demo','reverse','gap','even','mid-gap'):
            p=root.parent/variant
            shutil.copytree(root,p)
            receipt=c.reveal(p,key,variant)
            target=c.export(p,key,receipt)
            c.export(p,key,receipt,target)
            require((target/'before.html').read_bytes()==original.encode(),'Original changed')
            prior,r=c.view(p,key,receipt)
            require(prior==before,'Changed prefix')
            lines=c._world(variant)['messages']
            paths=[[[m['received_ms']//1000-c.D//1000,m['price']] for m in lines[uid] if m['kind']=='trade'] for uid in [c.A,c.B]]
            result=[]
            for role in ('local','A','B'):
                v=r['single_case']['values'][role]
                flow=v['ledger']
                px=next((a['after']-a['before']+a['fee'] for a in flow if a['action']=='exit'),None)
                result.append(dict(net=v['net'],fees=v['fees'],dd=c._drawdown(v['valuation']['drawdown']),exit=px,
                                   cash=flow[-1]['after'] if flow else data['start']))
            data['cases'].append(dict(id=receipt,paths=paths,results=result))
        require([[v['net'] for v in z['results']] for z in data['cases']]==[[6,-7,0],[-9,10,0],[None,-7,0],[6,0,0],[6,-7,0]],'Review narrative')
        return data

if __name__=='__main__':
    out=Path(sys.argv[1])
    raw=json.dumps(pack(),ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    page=(here/'screen.html').read_text(encoding='utf-8').replace('__BUNDLE__',raw)
    out.write_text(page,encoding='utf-8')

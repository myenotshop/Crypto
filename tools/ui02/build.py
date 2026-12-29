"""UI02. Replay the pinned fixture only. No GUI prompts or network calls."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'source'/'tools'/'scout-ui'))
import training_start
import training_paper as paper
app=training_start.engine()
import capital
import case_screen as case
import linked
import trial
from costs import require


def encode(x):
    return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)


def decide(name,pin,before,risk_limit=22):
    row=before['row']
    snap=before['snapshot']
    d=row['decision_ms']
    selected=row['selection']['selected']
    require(row['snapshot']==snap['id'] and set(row['symbols'])==set(selected) and
            len(row['symbols'])==len(selected) and not before.get('origin_problem'),'snapshot')
    require(all(m['status']=='complete' and m['available_ms']<=snap['at_ms']<=d
                for m in selected.values()),'incomplete market')
    batch=capital.Batch(snap,d,5000,5000,linked.FEE)
    entries=capital.select(batch)
    require(not any(reason for reason,_,_ in entries.values()),'unavailable quote')
    book=capital.replay(linked.INITIAL,[batch],[],release_first=False)
    buys=[v for v in book['ledger'] if v['action']=='enter']
    require(len(buys)==1,'unsupported number of fills')
    key=buys[0]['key']
    sym=key[1]
    price=entries[key][1]
    original=json.loads(row['originals']['local']['response_json'])[sym]
    require(original['side']=='long' and original['trigger']['level']==price and
            original['expires_ms']>d and original['action']=='idea','unsupported plan')
    stop=original['cancel']['level']
    target=original['target']['level']
    risk=price-stop+2*linked.FEE
    require(type(risk_limit)==int and 0<stop<price<target and risk<=risk_limit,'risk unavailable')
    candidates={x['symbol']:x['inputs'] for x in snap['candidates']}
    observed=candidates[sym]['price']
    universe=[]
    for s in row['symbols']:
        item=selected[s]
        oi=candidates[s]['oi']['value'] if s in candidates else None
        reason='selected' if s==sym else ('capital' if oi is not None else 'filter')
        universe.append(dict(symbol=s,volume=item['value'],oi=oi,reason=reason))
    variant=paper.variants(before)['local']
    require(sym in variant['ideas'],'not an original idea')
    return dict(episode=name,pin=pin,source='fixture-m1-count-v1',symbol=sym,
                universe=universe,decision=d,at=snap['at_ms'],priceTime=observed['event_ms'],
                received=observed['available_ms'],verified=observed['verified_ms'],
                entry=price,stop=stop,target=target,risk=risk,limit=risk_limit,qty=1,
                expires=original['expires_ms'],initial=linked.INITIAL,fee=linked.FEE,
                first=[x[2] for x in before['minutes'][sym]],variant=variant['rows'],
                alternative=dict(check_seconds=20,max_drop=8))


def finish(plan,before,report):
    role=report['single_case']['values']['local']
    got=dict(state='fixed',choice='enter',variant='local',variant_rows=plan['variant'])
    result=paper.paper_result(got,before,report)
    require(result['kind']=='money' and result['symbol']==plan['symbol'],'unconfirmed outcome')
    ledger=role['ledger']
    buy,skip,sell=ledger
    require((buy['action'],skip['action'],sell['action'])==('enter','skip','exit')
            and buy['locked']==plan['entry'] and skip['reason']=='capital'
            and buy['key']==sell['key'] and buy['key'][1]==plan['symbol'],'changed execution')
    curve=role['valuation']
    marks=[dict(price=m['value'],seconds=(n['at_ms']-plan['decision'])//1000,
                known=m['proof_ms']) for n in curve['nodes'] for m in n['marks']
           if m['kind']=='trade']
    rule=plan['alternative']
    earlier=next((m for m in marks if m['seconds']==rule['check_seconds']),None)
    alt=None
    if earlier and plan['entry']-earlier['price']>=rule['max_drop']:
        alt=earlier['price']-plan['entry']-2*plan['fee']
    exit_price=sell['after']-sell['before']+sell['fee']
    require(plan['initial']+result['net']==sell['after']
            and exit_price-plan['entry']-result['fees']==result['net'],'balance')
    return dict(episode=plan['episode'],entries=ledger,marks=marks,exit=exit_price,
                cash=sell['after'],fees=result['fees'],net=result['net'],alternative=alt,
                dd=curve['drawdown']['exact'],other=report['single_case']['values']['A']['net'],
                counterfactual='synthetic_same_mark')


def run(root):
    root=Path(root)
    home=root/'journal'
    engine=app.Episodes(home)
    ids=engine.names()
    require(len(ids)<=1,'multiple episodes')
    fresh=not ids
    name=engine.new() if fresh else ids[0]
    pin,outcome,before,report=engine.read(name)
    plan=decide(name,pin,before)
    # No simulated personal choice. Receipt names the automated fixture only.
    stamp=root/'decision.json'
    if fresh:
        require(outcome is None,'premature outcome')
        trial.persist(stamp,encode(plan).encode())
    require(stamp.read_bytes()==encode(plan).encode(),'missing or changed original')
    if outcome is None:
        engine.reveal(name,expected_pin=pin)
    pin2,disclosure,again,report=app.Episodes(home).read(name)
    require(disclosure and pin2==pin and again==before,'replay diverged')
    result=finish(plan,again,report)
    with TemporaryDirectory() as tmp:
        probe=Path(tmp)/'missing'
        ref=case.prepare(probe)
        original,_=case.view(probe,ref)
        require(original['row']['answers']==before['row']['answers'],'control differs')
        disclosed=case.reveal(probe,ref,'gap')
        _,r=case.view(probe,ref,disclosed)
        check=r['single_case']['values']['local']
        require(check['state']=='missing_exit' and check['net'] is None,'unknown became zero')
        result['error']=check['state']
        result['control_net']=check['net']
    events=[dict(episode=name,seq=i,stage=v) for i,v in enumerate(
        ['roster','selection','plan','reserve','manage','settled','missing_quote_control'],1)]
    data=dict(plan=plan,result=result,events=events,disclosure=disclosure)
    receipt=root/'result.json'
    if not receipt.exists():
        trial.persist(receipt,encode(data).encode())
    require(receipt.read_bytes()==encode(data).encode(),'changed outcome')
    return data


def export(data,dest):
    template=(HERE/'screen.html').read_text()
    Path(dest).write_text(template.replace('/*EPISODE*/null',encode(data).replace('<',r'\u003c')))


if __name__=='__main__':
    if len(sys.argv)!=3:
        raise SystemExit('python3 build.py PROFILE OUTPUT.html')
    profile=Path(sys.argv[1])
    profile.mkdir(parents=True,exist_ok=True)
    data=run(profile)
    export(data,sys.argv[2])
    print(data['plan']['episode'],data['result']['net'])

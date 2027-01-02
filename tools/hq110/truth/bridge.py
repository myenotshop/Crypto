"""Turn verified, synthetic, delayed feedback into a replica for the research model only."""
import json,subprocess
from pathlib import Path
from truth import trace, fingerprint
HERE=Path(__file__).resolve().parent
def review(events, fields, data, readings, names):
    report=trace(fields,data,readings)
    blocked=set()
    observed={}
    emitted=[]
    used=set()
    if not names or len(set(names))!=len(names):raise ValueError('feature schema')
    last=-1
    for event in events:
        kind=event['kind']
        key=event['id']
        if type(event['at']) is not int or event['at']<=last:raise ValueError('order')
        last=event['at']
        if kind=='observe':
            if key in observed or event['split']!='learn':raise ValueError('repeated or held out')
            observed[key]=event
            emitted.append(event)
        elif kind=='feedback':
            if set(event)!={'id','kind','at','field'} or key not in observed or event['field'] in used:raise ValueError('binding')
            field=event['field']
            used.add(field)
            proof=report.get(field)
            value=fields.get(field,{})
            options=[fingerprint(['synthetic-v1',names,observed[key],last,y]) for y in (0,1)]
            if (not proof or proof['state']!='documented' or value.get('claim') not in options
                    or set(value.get('readers',('Л','С')))!={'Л','С'}):
                blocked.add(field)
                continue
            emitted.append(dict(kind=kind,id=key,at=last,source='reviewed',y=options.index(value['claim'])))
            del observed[key]
        else:raise ValueError('event')
    out=dict(blocked=sorted(blocked),pending=sorted(observed),receipt=None,execution=False,accepted=False)
    if not emitted or blocked or observed:return out
    # Only replay a complete, internally consistent research batch. No access to the original learner.
    packet=json.dumps(dict(names=names,events=emitted),allow_nan=False)
    result=subprocess.run(['node',str(HERE.parent/'learning'/'from-truth.cjs')],input=packet,
                          text=True,capture_output=True,check=True,timeout=10)
    out['receipt']=fingerprint([json.loads(result.stdout),sorted((k,report[k]['evidence']) for k in used)])
    return out
if __name__=='__main__':
    # Inventory alone conveys no verdict and cannot invoke the model.
    doc=json.loads((HERE/'open.json').read_text(encoding='utf8'))
    print(json.dumps({k:v['state'] for k,v in trace(doc['fields'],{}).items()},ensure_ascii=False))

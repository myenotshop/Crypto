"""Read one unmarked prefix up to the first continuation in a reversed direction."""
import json,sys
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path[:0]=[str(root),str(root.parent/'school53')]
from reverse import reverse
from chain import series,points,counter_check

def joined(rows,t):
    base=series(rows,t)
    out=dict(credit=False,trade=False,events=[],state='wait')
    if not base or not base.get('events'):
        return dict(out,reason=(base or {}).get('reason','no_confirmation'))
    if base.get('requires_review'):
        return dict(out,state='review',reason='insufficient_counterbars')
    events=base['events'][:]
    out.update(events=events,line=base['bos_line'],point=base['point'],trend=base['trend'],state='watch')
    if events[-1][0]!='BOS':return out
    seq,issues=points.AI.validate(points.AI.cut(rows,t,t),t,t)
    if issues:return dict(out,state='review',reason='missing_data')
    bars=[[row[k] for k in 'ohlc'] for row in seq]
    old=base['trend']
    s=1 if old=='UP' else -1
    field=1 if s==1 else 2
    start,stop=events[-2][1]-1,events[-1][1]
    peak=max(s*b[field] for b in bars[start:stop])
    anchors=[i for i in range(start,stop) if s*bars[i][field]==peak]
    out.update(state='review',line=None,point=None,trend=None,old_trend=old)
    if len(anchors)!=1 or not counter_check(old,bars[anchors[0]+1:stop])['compatible']:
        return dict(out,reason='unconfirmed_reverse_anchor')
    side='DOWN' if old=='UP' else 'UP'
    out.update(state='pending_reversal',line=s*peak,point=anchors[0]+1,known=stop)
    step=reverse(side,s*peak,bars[stop:])
    if step['at'] is None:
        if step['reason'] not in ('wait_for_confirmation','forming','wick'):out['state']='review'
        return dict(out,reason=step['reason'])
    at=stop+step['at']
    events.append(['CONF',at])
    return dict(out,state='first_reverse_confirmed',trend=side,point=stop+step['point'],
                known=at,line=step['line'],role='HL' if side=='UP' else 'LH',through=at)

if __name__=='__main__':
    for line in sys.stdin:print(json.dumps(joined(**json.loads(line)),sort_keys=True))

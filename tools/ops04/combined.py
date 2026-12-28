"""OPS04. Local review only. Nothing here authorizes sending or resuming an exchange."""
import json
import math
import re
import sys
from pathlib import Path

from handoff import Plan, reuse, worksheet
from prepare import Index, require
import receipt as sv


def candidate(plan, ask, head, data, rules):
    index=Index.build(data,plan.blob)
    worksheet(index,plan)
    c=sv.prepare(plan.current,ask,head,plan.previous_end,plan.end,plan.path,data,rules)
    require(sv.schema_ok(c),'schema')
    require((c['line_from'],c['line_to']) ==
            (index.cues[plan.previous_end].line,index.cues[plan.end-1].last),'parser mismatch')
    return c


def resolve(c, draft, fresh, flags, state):
    try:
        if state.get('paused') is not False:
            return 'PAUSED'
        verdict=reuse(draft,fresh,flags)
        if verdict!='REUSE_ARITHMETIC_ONLY':
            return verdict
        require(state['paused'] is False and sv.schema_ok(c),'pause or schema')
        data=state['sources'][fresh.path]
        require(c==candidate(fresh,c['prev_ask'],c['prev_ask_head'],data,state['rules']),'not same plan')
        # The original 90% cutoff was specific to the experiment. The current
        # policy is checked externally, never inferred from a percentage alone.
        q=state['quota']
        require(type(q['used']) in (int,float) and math.isfinite(q['used']) and
                0<=q['used']<1 and q.get('included_only') is True and
                q.get('live_policy_checked') is True and
                type(q['at']) is int and type(state['now']) is int and
                0<=state['now']-q['at']<=sv.QUOTA_AGE,'quota')
        require(state['rules'] and state.get('all_states_complete') is True,'unconfirmed evidence')
        require(state['observed_externally'] is True,'missing witness')
        for name,check in sv.CHECKS.items():
            if name!='quota' and check(c,state) is not True:
                return 'DISCARD_'+name.upper()
        a,b=sv._pair(c,state)
        require(all(p['same_repo'] is True and p['draft'] is False
                    and type(p['n']) is int and type(p['created']) is int
                    and re.fullmatch('[0-9a-f]{40}',p['head']) for p in (a,b)),'identity')
        require(a['title']=='ENOT-HM-ASK '+fresh.current and b['title']=='ENOT-HM-ACK '+fresh.current
                and b['ref'].startswith('claude/') and a['n']<b['n'],'pair')
        witness=state['observed'][c['digest']]
        require(type(witness) is int and a['created']<=witness<b['created']<=state['now'],'clock')
        require('enot-hm-ask-'+fresh.next_id not in state['branches'],'branch')
        for p in state['prs']:
            if p['title'].strip().startswith('ENOT-HM-ASK '):
                result=state['results'].get(p['title'].split()[-1],{})
                require(result.get('status')=='accepted','unfinished')
        return 'REUSE_ARITHMETIC_ONLY'
    except (LookupError,TypeError,ValueError,AttributeError,OverflowError):
        return 'FULL_RECHECK'


if __name__=='__main__':
    # Separate preparation and use. State includes no answers or free-text content.
    raw,meta=sys.argv[1:]
    item=json.loads(Path(meta).read_text(encoding='utf-8'))
    plan=Plan.read(item['plan'])
    data=Path(raw).read_bytes()
    if item['action']=='prepare':
        print(json.dumps(candidate(plan,item['ask'],item['head'],data,item['rules']),sort_keys=True))
    elif item['action']=='compare':
        state=item['state']
        fresh=Plan.read(item['fresh'])
        state['sources']={fresh.path:data}
        verdict=resolve(item['receipt'],plan,fresh,item['flags'],state)
        print(verdict)
        sys.exit(0 if verdict=='REUSE_ARITHMETIC_ONLY' else 2)
    else:
        sys.exit('unknown action')

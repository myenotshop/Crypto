"""OPS04. No network. A reusable private worksheet, never an ASK or permission to send."""
from dataclasses import dataclass
import json
from pathlib import Path
import re
import sys

from prepare import Index, render, require


@dataclass(frozen=True)
class Plan:
    current: str
    previous_end: int
    next_id: str
    source: str
    path: str
    blob: str
    end: int
    parts: tuple

    def __post_init__(self):
        m = re.fullmatch(r'(HM-V[1-9][0-9]*)-([1-9][0-9]*)',self.current)
        require(m and type(self.previous_end) is int and int(m[2])<=self.previous_end,'current range')
        require(type(self.end) is int and self.end>self.previous_end,'next range')
        require(self.next_id == f'{m[1]}-{self.previous_end+1}','not adjacent')
        require(re.fullmatch('[0-9a-f]{40}',self.source) and re.fullmatch('[0-9a-f]{40}',self.blob),'pin')
        require(type(self.parts) is tuple and all(type(x) is tuple for x in self.parts),'mutable parts')
        cursor=self.previous_end+1
        for a,b in self.parts:
            require(type(a) is int and type(b) is int and a==cursor and a<=b<=self.end,'gap or duplicate')
            cursor=b+1
        require(cursor==self.end+1,'missing tail')

    @classmethod
    def read(cls,item):
        return cls(**dict(item,parts=tuple(tuple(x) for x in item['parts'])))


def worksheet(index, plan):
    require(index.blob==plan.blob,'different source')
    return render(index,plan.source,plan.path,plan.previous_end+1,plan.end,plan.parts)


def reuse(draft, now, flags):
    """Decide whether to keep the local arithmetic. Flags require fresh external verification."""
    if flags.get('paused') is not False:
        return 'PAUSED'
    if draft != now:
        return 'DISCARD'
    if flags.get('prior_disclosed') is not False:
        return 'INDEPENDENCE_UNPROVEN'
    if flags.get('existing') is not False or flags.get('another_owner') is not False:
        return 'CHECK_EXISTING'
    if flags.get('current_final_read_back') is not True:
        return 'WAIT_FOR_FINAL'
    if flags.get('timing_permitted') is not True:
        return 'HOLD'
    if flags.get('fresh_refs') is not True or flags.get('source_checked') is not True:
        return 'RECHECK'
    return 'REUSE_ARITHMETIC_ONLY'


def overlap(rows):
    # Counterfactual only. Never credit review, publication or waiting on protected pauses.
    work=[r for r in rows if r['next']-r['start']<800]
    spans=[max(0,min(r['ack']-r['start'],r['next_first'][0]-r['final'][0])) for r in work]
    return dict(count=len(work),observed_s=sum(r['next']-r['start'] for r in work),
                hypothetical_upper_s=sum(spans),fixed_30s_s=sum(min(30,n) for n in spans))


if __name__=='__main__':
    args=sys.argv[1:]
    if args==['estimate']:
        rows=json.loads(Path(__file__).with_name('events.json').read_text())
        print(json.dumps(overlap(rows)))
    elif len(args)==3 and args[0]=='prepare':
        plan=Plan.read(json.loads(Path(args[2]).read_text(encoding='utf-8')))
        print(worksheet(Index.build(Path(args[1]).read_bytes(),plan.blob),plan))
    elif len(args)==3 and args[0]=='compare':
        draft,fresh=(json.loads(Path(p).read_text(encoding='utf-8')) for p in args[1:])
        verdict=reuse(Plan.read(draft),Plan.read(fresh['plan']),fresh['flags'])
        print(verdict)
        sys.exit(0 if verdict=='REUSE_ARITHMETIC_ONLY' else 2)
    else:
        sys.exit('estimate | prepare SOURCE PLAN.json | compare PLAN.json FRESH.json')

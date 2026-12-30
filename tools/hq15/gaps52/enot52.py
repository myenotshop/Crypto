"""Current educational entry point. No trusted inputs come from the reader or the user prompt."""
from pathlib import Path
import argparse, sys, json
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from gaps import Memory, sha, digest, wire
from lesson import load_inputs,refresh,summary,review,SRT
sys.path.insert(0,str(here.parent/'skill51'))
from stream51 import Reader
PHRASES=(1494,2166,2167)
class Practice:
    def __init__(self,memory,course):
        self.memory,self.course=memory,Path(course)
        if sha((here.parent/'skill51/stream51.py').read_bytes())!='14b15e03146de07d5208ae253252b22baaf74ac05418a6cad92b343074da490d':
            raise ValueError('review changed reader first')
        self.reader=Reader()
        self.version,self.view=refresh(memory,load_inputs(course))
        self.check=digest(self.view)
        self.cross_return=False
        self.used=False
    def step(self,bar):
        """Do not emit any author rule, restored speech, exam credit or trade decision."""
        if self.used:raise RuntimeError('one sequence per practice')
        current=self.reader.step(bar)
        if current['level'] is not None:
            s=1 if current['trend']=='вверх' else -1
            u=current['level']
            if current['close3_at'] is None and s*(bar[0]-u)>0 and s*(bar[3]-u)<=0:
                self.cross_return=True
        self.last=current
    def finish(self):
        self.used=True
        version,v=refresh(self.memory,load_inputs(self.course))
        if version!=self.version or digest(v)!=self.check or v['changed'] or v.get('policy_recheck'):
            return dict(state='source_review_required',exercise=None,author_rule=None,credit=False)
        reasons=[]
        prerequisite=[int(i) for i,mark in v['observations'].items()
                      if mark['state']!='review_on_file' and int(i) not in PHRASES]
        # A diagnostic window in this same DB can add a blocker, never a clearance.
        blockers=set(prerequisite)
        for (name,) in self.memory.db.execute(
                "SELECT DISTINCT scope FROM revisions WHERE lesson='L1' AND scope LIKE 'window-%'"):
            for key,item in self.memory.pending('L1',name).items():
                if int(key) not in v['coverage']:continue
                recorded=v['observations'].get(key,{})
                known={s['kind'] for s in recorded.get('signals',[])}
                kinds={s['kind'] for s in item.get('signals',[])}
                if (item['state']=='recheck' or not kinds or kinds-known
                        or item.get('original')!=recorded.get('original')):
                    blockers.add(int(key))
        prerequisite=sorted(blockers)
        if prerequisite:
            return dict(state='abstain',exercise=None,author_rule=None,credit=False,
                        unresolved_cues=prerequisite,reasons=['review_dependency'])
        if self.reader.invalid or not hasattr(self,'last'):reasons.append('invalid_input')
        elif self.last['trend']=='не определено':reasons.append('unknown_direction')
        elif self.last['close1_at']!=self.last['close3_at']:reasons.append('two_readings')
        if self.cross_return:reasons.append('return_through_level')
        # Keep both interpretations as raw practice only. Do not infer a common moment.
        result=dict(state='abstain' if reasons else 'practice_only',reasons=reasons,
            exercise=getattr(self,'last',None),author_rule=None,credit=False,
            evidence_version=version,unresolved_cues=[n for n in PHRASES if str(n) in v['observations']]
            if self.cross_return else [])
        if self.cross_return:
            result['exercise']=None
        return result

def main():
    p=argparse.ArgumentParser()
    p.add_argument('course',type=Path)
    p.add_argument('db',type=Path)
    p.add_argument('--bars',action='store_true',help='one JSON OHLC bar per line from stdin')
    p.add_argument('--window',nargs=2,type=int,metavar=('FIRST','LAST'))
    p.add_argument('--second-srt',type=Path,help='ASR comparison only, never a verified transcript')
    args=p.parse_args()
    if args.window and args.bars:p.error('choose one mode')
    if args.second_srt and not args.window:p.error('second SRT requires an explicit window')
    with Memory(args.db) as m:
        if args.window:
            start,end=args.window
            if not 1<=start<=end<=2324:p.error('invalid range')
            name=f'window-{start}-{end}'
            version,_=m.scan('L1',name,(args.course/SRT).read_bytes(),range(start,end+1),
                 other=args.second_srt.read_bytes() if args.second_srt else None)
            result=dict(version=version,items=m.pending('L1',name),training_permission=False)
        elif args.bars:
            practice=Practice(m,args.course)
            for line in sys.stdin:practice.step(json.loads(line))
            result=practice.finish()
        else:result=summary(*refresh(m,load_inputs(args.course)))
        print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()

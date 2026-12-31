"""Compare actual answers to a separate file. Never use in inference."""
import json,sys
from pathlib import Path
def score(first,key):
    y=json.loads(Path(key).read_bytes())
    answers=[json.loads(r)[0] for r in Path(first).read_text().splitlines()]
    if len(y)!=len(answers) or not y or any(type(x)!=int or not 0<=x<=19 for x in y+answers):
        raise ValueError('unscorable')
    return dict(total=len(y),correct=sum(a==b for a,b in zip(answers,y)),
          terms=sum(bool(a) for a in y),terms_correct=sum(b!=0 and a==b for a,b in zip(answers,y)),
          missing=sum(b==0 for b in y),abstain_correct=sum(a==b==0 for a,b in zip(answers,y)),
          errors=[dict(row=i,said=a,expected=b) for i,(a,b) in enumerate(zip(answers,y),1) if a!=b])
if __name__=='__main__':print(json.dumps(score(*sys.argv[1:]),indent=2))

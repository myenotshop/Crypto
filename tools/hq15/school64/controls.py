"""Open diagnostics only. These are not additional independent trials."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from teach import learn,examples
from answer import answer,rules
assert {k:set(v) for k,v in learn(examples).items()}==rules
for expected,text in examples:
    x=answer('['+text+']')
    assert x['term']==expected,(text,x)
    for _,extra in examples:
        assert answer(extra+' ['+text+']')==answer('['+text+'] '+extra)==x
        assert answer('['+text+'] '+extra)['object']==text
# Verify that training evidence determines the choice of features.
ablated=[]
for i,(k,s) in enumerate(examples):
    if k:continue
    try:
        reduced=learn(examples[:i]+examples[i+1:])
        if {n:set(v) for n,v in reduced.items()}!=rules:ablated.append(i+1)
    except ValueError:ablated.append(i+1)
print('Training rows',len(examples),'pairs',len(examples)**2,'sensitive to removal of rows',ablated)

"""Contrastive examples. Only the relation and point type are retained."""
import json
examples=[
 ('leg',1,99,100,7),('leg',-1,125,118,7),
 ('leg',-1,23,25,8),('leg',1,110,94,8),
 ('H',None,34,37,10),('L',None,7,11,11),
 ('H',None,29,28,12),('L',None,46,40,13)]
def train(rows):
    rules={}
    for subject,context,start,end,n in rows:
        sign=(end>start)-(end<start)
        if not sign or (context is not None and context not in (-1,1)):raise ValueError('unusable pair')
        feature=subject+str(sign*context if subject=='leg' else sign)
        if rules.setdefault(feature,n)!=n:raise ValueError('conflicting teaching')
    return rules
if __name__=='__main__':print(json.dumps(train(examples),sort_keys=True))

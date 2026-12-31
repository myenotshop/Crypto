"""Offline teaching baseline. Single prompt per call. No keys, symbol, answer bank order or metadata."""
import re,json,math,sys
from collections import Counter
from pathlib import Path

def features(sentence):
    s=sentence.casefold().replace('’',"'")
    grams=Counter()
    for w in re.findall('[а-яіїєґ]+',s):
        if len(w)<2:continue
        a='^'+w+'$'
        for length in (3,4):
            grams.update(a[j:j+length] for j in range(len(a)-length+1))
    return grams

def fit(bank):
    corpus=[(i,features(x)) for i,*xs in bank for x in xs]
    freq=Counter(g for _,d in corpus for g in d)
    def embed(d):
        z={g:(1+math.log(v))*(1+math.log((1+len(corpus))/(1+freq[g]))) for g,v in d.items()}
        norm=math.sqrt(sum(v*v for v in z.values()))
        return {g:v/norm for g,v in z.items()}
    weights=[(i,embed(d)) for i,d in corpus]
    def answer(query):
        f=embed(features(query))
        sims={}
        for i,w in weights:
            sims[i]=max(sims.get(i,0),sum(x*f.get(g,0) for g,x in w.items()))
        top,next_=sorted(sims,key=sims.get,reverse=True)[:2]
        # Retrieval thresholds are experimental, never source rules.
        label=top if sims[top]>=.20 and sims[top]-sims[next_]>=.05 else 0
        return [label,top,next_,round(sims[top],5),round(sims[next_],5)]
    return answer
if __name__=='__main__':
    reply=fit(json.loads(Path(__file__).with_name('memory.json').read_bytes()))
    for line in sys.stdin:print(json.dumps(reply(line.strip())))

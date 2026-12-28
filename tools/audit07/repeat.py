"""Повтор части строк на другой версии Python: python3.12 repeat.py PINS RESULTS CODE"""
import json,sys
from multiprocessing import Pool
sys.path.insert(0,sys.argv[3])
import lab07a as L
want=json.load(open(sys.argv[2]))
norm=lambda x: json.loads(json.dumps(x))
if __name__=='__main__':
    with Pool(4) as p:
        for c in (('weak',900,'errors','clean'),('weak',800,'errors','clean'),('fade',800,'errors','biased'),('recover',900,'late','clean'),('weak',900,'errors','dead')):
            t=norm(L.table(p.map(L.one,[(*c,s) for s in L.SEEDS],25),L.lab.CHANGE.get(c[0])))
            print(c, t==want['cells'][f'{c[0]}{c[1]}/{c[2]}/{c[3]}'])
        n=len(L.SEEDS); bs=p.map(L.broken,L.SEEDS,25); ts=p.map(L.twin,L.SEEDS,25)
        print('broken',norm({k:L.lab.wilson(sum(b[k] for b in bs),n) for k in bs[0]})==want['broken'])
        print('twins',all(want['twins'][k]['B'][0]==sum(t[k][2] for t in ts) and want['twins'][k]['A'][0]==sum(t[k][1] for t in ts) and want['twins'][k]['same_cards'][0]==sum(t[k][0] for t in ts) for k in ts[0]))

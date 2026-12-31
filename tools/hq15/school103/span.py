"""One wide view of the same historical example. No extrapolation across marks."""
import csv
import io
import json
import sys
from zipfile import ZipFile
import numpy as np
from PIL import Image
from gesture import check, digest, table

def inspect(a):
    r,g,b=a.transpose(2,0,1)
    d=(r<138)&(abs(g-r)<20)&(abs(b-r)<26)
    results=[]
    for i in range(34):
        x=round(767.4+15.625*i)
        # Both edges of the body. Exclude the horizontal levels.
        def score(j):
            both=d[301:799,j-5]&d[301:799,j+5]
            both[[1,109]]=False
            return int(both.sum())
        counts=[score(j) for j in range(x-1,x+2)]
        check(counts.count(max(counts))==1 and max(counts)>0,'body')
        j=x-1+int(np.argmax(counts))
        v,w=(int(a[y:y+3,j-1:j+2].min()) for y in (801,809))
        if i==12:
            check(j==955 and d[797,950:961].all() and d[798:812,j].all(),'central')
            check(not d[798:812,[j-1,j+1]].any(),'thickness')
            state='тень'
        else:
            check(max(v,w)>=230,'other')
            state='фон'
        results.append([i+1,j,max(counts),v,w,state])
    check(all(15<=r[1]-l[1]<=16 for l,r in zip(results,results[1:])),'grid')
    check([r[1] for r in results[-3:]]==[1252,1267,1283],'right')
    return results

def main(p0,pe):
    f=table('../school81/frames.tsv','bf686e063a958f0addd702490e731e05fa3d0eb438a2e7520bf0626053131763')
    check(['284689','4744817','E','1578'] in f,'index')
    with ZipFile(p0) as z, ZipFile(pe) as e:
        i,j=z.read('index.json'),e.read('index.json')
        check(digest(i)=='bd6f9f0461fc5de9aa96a215aa5764fd8485e8e1fbedaadff69cc3163adf99ca','00')
        check(digest(j)=='671b9772ceb2d588ae04abb287d956a439bbeedc27722893d32d4ad605554910','E')
        check(json.loads(j)['selected_ms']['284689']==4744817,'time')
        raw=e.read('frames/f00284689.png')
        check(digest(raw)==json.loads(i)['frame_hashes']['284689'],'PNG')
        with Image.open(io.BytesIO(raw)) as im:
            check(im.size==(2560,1376),'format')
            a=np.asarray(im.crop((0,0,1310,860)).convert('RGB'),dtype=np.int16)
    rows=inspect(a)
    for i,x,*_ in rows:
        sample=a.copy()
        if i==13:
            sample[801:812,x]=237
        else:
            sample[801:812,x]=70
        try: inspect(sample)
        except ValueError as err: check(str(err)==('central' if i==13 else 'other'),'control')
        else: raise RuntimeError('missed '+str(i))
    writer=csv.writer(sys.stdout,delimiter='\t',lineterminator='\n')
    writer.writerow('№ ось_x парные_края минимум_RGB_801–803 минимум_RGB_809–811 на_одном_из_срезов'.split())
    writer.writerows(rows)
    print('284689: 34 axes, 34 substitutions rejected',file=sys.stderr)

if __name__=='__main__':
    main(*sys.argv[1:])

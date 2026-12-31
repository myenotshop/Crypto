"""Reproduce a small, fixed set of pixel observations. No chart classifier."""
from verify import require,sha,fixed,Image,json,io,zipfile,sys,cue_at
def check(p,q):
    rows={int(k):(int(lo),int(hi)) for k,lo,hi,*_ in (s.split('\t')for s in fixed('../school84/addresses.tsv','bc8d2ae44904f4ec23c657dc4fdbab4311cf681d0e46c235d5619143962d075c')[1:])}
    targets=[273746,273768,273821,273929,273961,274010,274026,274155,274169,274192,274214,274247,274288,274376]
    hits=[1184,1172,1172,1184,1184,1208,None,1208,1220,1196,1208,1208,1279,1161]
    with zipfile.ZipFile(p) as z, zipfile.ZipFile(q) as e:
        indexes=[]
        for archive,digest in [(z,'bd6f9f0461fc5de9aa96a215aa5764fd8485e8e1fbedaadff69cc3163adf99ca'),(e,'671b9772ceb2d588ae04abb287d956a439bbeedc27722893d32d4ad605554910')]:
            data=archive.read('index.json')
            require(sha(data)==digest,'index')
            indexes.append(json.loads(data))
        times={}
        for record,key in zip(indexes,['selected','selected_ms']):
            for k,t in record[key].items():
                require(times.setdefault(int(k),t)==t,'time')
        require(sorted(n for n,t in times.items() if rows[1507][0]<=t<=times[274376])==targets,'coverage')
        print('PNG, ms, SRT, vertical x, L probes left to right (two for fifth body)')
        for n,x0 in zip(targets,hits):
            t=times[n]
            k=cue_at(rows,t)
            data=(z if str(n) in indexes[0]['selected'] else e).read(f'frames/f{n:08}.png')
            require(sha(data)==indexes[0]['frame_hashes'][str(n)],'PNG')
            g=Image.open(io.BytesIO(data)).convert('L')
            xs=[x for x in range(1110,1285) if sum(g.getpixel((x,y))<150 for y in range(906,1056))>30]
            require(xs==([] if x0 is None else [x0]),'crosshair')
            a,b,c,d,u,v,w=[g.getpixel(xy)for xy in [(1157,425),(1170,480),(1186,518),(1193,480),(1206,460),(1210,470),(1223,480)]]
            require(a<110 and 145<=b<=165 and 216<c<232,'left three')
            require((d>232 if k==1507 else 216<d<232),'fourth')
            if k<=1509:require(min(u,v,w)>232,'background')
            else:require(any(145<=p<=165 for p in (u,v))and 216<w<232,'last two')
            print(n,t,k,x0,a,b,c,d,u,v,w)
        require(cue_at(rows,times[274026])==1509 and cue_at(rows,times[274155])==1510 and cue_at(rows,times[274376])==1512,'alignment')
        print('time between bounding pictures, ms',times[274155]-times[274026])
if __name__=='__main__':check(*sys.argv[1:])

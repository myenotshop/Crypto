"""Independent listening. Merge half-open intervals and trace the G69 journal to blind observations."""
import csv, hashlib, sys
from pathlib import Path
N=109763243
def need(ok, err):
    if not ok: raise ValueError(err)
def rows(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.reader(f,delimiter='\t'))[1:]
def spans(data):
    merged=[]
    for a,b in sorted(data):
        need(0<=a<b<=N,'wrong interval')
        if not merged or a>merged[-1][1]:merged.append([a,b])
        else:merged[-1][1]=max(merged[-1][1],b)
    return merged
def within(a,b,m):return any(x<=a and b<=y for x,y in m)
def audit(root,project,complete):
    heard=[(int(a),int(b),k) for a,b,k in rows(root/'heard.tsv')]
    need(len(heard)==len({k for a,b,k in heard}),'duplicate ID')
    ids={k:(a,b) for a,b,k in heard}
    addressed=[(int(a),int(b),k) for name in ('windows','more') for k,a,b,hz in rows(root/(name+'.tsv')) if int(hz)==16000]
    need(len(addressed)==71,'expected 62+9')
    planned=spans((a,b) for a,b,k in addressed)
    compare=spans((int(t[1]),int(t[2])) for t in rows(project/'school103/windows-103ya17.tsv'))
    need(planned==compare,'blind vs G69 times')
    coverage=spans((a,b) for a,b,k in heard)
    holes=[(i[1],j[0]) for i,j in zip([[0,0]]+coverage,coverage+[[N,N]]) if j[0]>i[1]]
    total=sum(b-a for a,b in coverage)
    need(total+sum(b-a for a,b in holes)==N,'sample coverage')
    journal=rows(project/'speech68/corrections.tsv')
    need([row[0] for row in journal]==[f'R{i:03}' for i in range(1,119)],'revision')
    checked=0
    for row in journal:
        a,b=[int(v)*16 for v in row[3:5]]
        need(within(a,b,planned),row[0])
        if within(a,b,coverage):checked+=1
    addressed_ok=sum(ids.get(k)==(a,b) for a,b,k in addressed)
    print('planned',len(planned),sum(b-a for a,b in planned),'done',addressed_ok,'rows in heard times',checked)
    print('unique samples',total,'missing',N-total,'holes',len(holes))
    if complete: need(checked==118 and addressed_ok==71 and not holes,'incomplete')
    return addressed,journal
if __name__=='__main__':audit(Path(sys.argv[1]),Path(sys.argv[2]),'--complete' in sys.argv[3:])

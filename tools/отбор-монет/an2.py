import json,sys,statistics as st,math,datetime as dt
d=json.load(open(sys.argv[1],encoding='utf-8'));R=d['res'];at=d['at']*1000
b={r[0]:r for r in R['BTCUSDT']['k']}
def corr(x,y):
    mx,my=st.mean(x),st.mean(y);a=sum((p-mx)*(q-my) for p,q in zip(x,y));z=math.sqrt(sum((p-mx)**2 for p in x)*sum((q-my)**2 for q in y));return a/z if z else 0
def f(s):
    k=R[s]['k'][-25:-1]; v=sum(r[5] for r in k); h=st.mean((r[2]-r[3])/r[1]*100 for r in k)
    c=corr([r[4]/r[1]-1 for r in k],[b[r[0]][4]/b[r[0]][1]-1 for r in k if r[0] in b]) if all(r[0] in b for r in k) else 0
    kp=R[s]['k'][-49:-25]; vp=sum(r[5] for r in kp) or 1
    bi,a=R[s]['b'][0][0],R[s]['a'][0][0]; return v,h,c,v/vp,(a-bi)/a*100
print('первая/последняя свеча BTC',[dt.datetime.fromtimestamp(R['BTCUSDT']['k'][i][0]/1000).isoformat() for i in (0,-1)])
print('сверка объёма BTC: свечи',round(f('BTCUSDT')[0]/1e6),'млн; тикер',round(R['BTCUSDT']['v24']/1e6),'млн')
print('НОВЫЕ <180 дн:')
for s,x in sorted(R.items(),key=lambda t:-t[1]['on']):
    age=(at-x['on'])/864e5
    if age<180: v=f(s);print(' ',s,'возраст %.0f дн | оборот %.1f млн | часовой размах %.2f%% | корр %.2f | свечей %d'%(age,v[0]/1e6,v[1],v[2],len(x['k'])))
F={s:f(s) for s in R if len(R[s]['k'])>=49}
for vmin in (10e6,20e6,30e6):
    A=[s for s,v in F.items() if v[0]>=vmin]; B=[s for s in A if F[s][1]>=1.5]; C=[s for s in B if F[s][2]<=.8]; D=[s for s in C if F[s][4]<=.05]
    print('оборот>=%d млн: %d -> размах>=1.5%%: %d -> корр<=0.8: %d -> спред<=0.05%%: %d'%(vmin/1e6,len(A),len(B),len(C),len(D)))
    if vmin==20e6:
        for s in sorted(D,key=lambda s:-F[s][1]): print('   ',s,'об %.0f млн, размах %.2f, корр %.2f, рост об ×%.1f, спред %.3f'%(F[s][0]/1e6,F[s][1],F[s][2],F[s][3],F[s][4]))

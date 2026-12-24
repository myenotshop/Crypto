import pickle,statistics as st; from decimal import Decimal as D
s=pickle.load(open('spot-trades.pkl','rb'));f=pickle.load(open('fut-trades.pkl','rb'));a,b=s['delta'],f['delta']
g=lambda x,i,w:sum(x[i:i+w])
for w in(1,5,15,60): X=[g(a,i,w) for i in range(0,1440,w)];Y=[g(b,i,w) for i in range(0,1440,w)];print(w,'мин: знак дельты совпал',sum((x>0)==(y>0) for x,y in zip(X,Y)),'из',len(X),'| корреляция %.3f'%st.correlation(X,Y))
for n,i,w in(('16:30–17:30',990,60),('17:15–17:30',1035,15),('14:00–15:00',840,60)): print(n,'спот',D(g(a,i,w))/10**6,'фьючерс',D(g(b,i,w))/10**6)
print('оборот фьючерс/спот %.2f'%(sum(f['q'])/sum(s['q'])),'нулевых минут',sum(x==0 for x in s['q']),sum(x==0 for x in f['q']))

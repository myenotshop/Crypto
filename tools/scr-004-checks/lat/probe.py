import json,time,ssl,socket,base64,os,struct,hashlib,threading,statistics as st,http.client,urllib.request,platform,datetime as dt
now=lambda:time.time_ns()/1e6; H='fapi.binance.com'; W='fstream.binance.com'; PATH='/market/ws/ethusdt@aggTrade'; ctx=ssl.create_default_context()
u=lambda t:dt.datetime.fromtimestamp(t/1000,dt.timezone.utc).strftime('%H:%M:%S.%f')[:-3]
print('среда: Python',platform.python_version(),platform.system(),'| системный прокси:',bool(urllib.request.getproxies()),'| старт UTC',dt.datetime.now(dt.timezone.utc).strftime('%d.%m.%Y %H:%M:%S'))
def conn(): c=http.client.HTTPSConnection(H,timeout=8,context=ctx); c.connect(); return c
def req(c,p):
    a=now(); m=time.perf_counter(); c.request('GET',p,headers={'User-Agent':'latency-check'}); r=c.getresponse(); b=r.read(); d=(time.perf_counter()-m)*1000
    return r.status,b,a,a+d,d
off=[]; oi=[]; ws=dict(ev=[],err=None,open=None,close=None)
def times(c,n):
    for _ in range(n):
        s,b,a,e,d=req(c,'/fapi/v1/time')
        if s!=200: print('time HTTP',s,b[:120]); return False
        off.append((d,json.loads(b)['serverTime']-(a+e)/2)); time.sleep(.15)
    return True
def listen():
    try:
        s=ctx.wrap_socket(socket.create_connection((W,443),timeout=8),server_hostname=W); k=base64.b64encode(os.urandom(16)).decode()
        s.sendall(f'GET {PATH} HTTP/1.1\r\nHost: {W}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {k}\r\nSec-WebSocket-Version: 13\r\n\r\n'.encode()); buf=b''
        while b'\r\n\r\n' not in buf:
            x=s.recv(4096)
            if not x: raise OSError('закрыто до ответа')
            buf+=x
        head,buf=buf.split(b'\r\n\r\n',1)
        if b' 101 ' not in head.split(b'\r\n')[0]: raise OSError(head.split(b'\r\n')[0].decode())
        assert base64.b64encode(hashlib.sha1((k+'258EAFA5-E914-47DA-95CA-C5AB0DC85B11').encode()).digest()) in head
        ws['open']=t0=now(); s.settimeout(1); rt=t0
        while now()-t0<30000:
            while len(buf)>=2:
                op,n,h=buf[0]&15,buf[1]&127,2
                if n==126:
                    if len(buf)<4: break
                    n=struct.unpack('>H',buf[2:4])[0]; h=4
                elif n==127: raise OSError('слишком длинный кадр')
                if len(buf)<h+n: break
                p,buf=buf[h:h+n],buf[h+n:]
                if op==1: j=json.loads(p); ws['ev'].append((rt,j['E'],j['T'],j['a'],j['f'],j['l'],j['s'],j['e']))
                elif op==9: mk=os.urandom(4); s.sendall(bytes([0x8a,0x80|len(p)])+mk+bytes(v^mk[i%4] for i,v in enumerate(p)))
                elif op==8: raise OSError('сервер закрыл поток')
            try: x=s.recv(65536); rt=now()
            except (TimeoutError,socket.timeout): continue
            if not x: raise OSError('соединение закрыто')
            buf+=x
        ws['close']=now(); s.sendall(b'\x88\x80'+os.urandom(4)); s.close()
    except Exception as e: ws['err']=f'{type(e).__name__}: {e}'
try:
    c=conn(); ok=times(c,8)
except Exception as e: ok=False; print('REST:',type(e).__name__,e)
if ok:
    th=threading.Thread(target=listen); th.start(); t0=time.perf_counter()
    for i in range(4):
        time.sleep(max(0,t0+i*10-time.perf_counter()))
        try:
            s,b,a,e,d=req(c,'/fapi/v1/openInterest?symbol=ETHUSDT'); oi.append((s,json.loads(b) if s==200 else b[:120],a,e,d))
        except Exception as x: print('OI',type(x).__name__,x); c=conn()
    th.join(); n1=len(off)
    try: times(conn(),8)
    except Exception as x: print('time после:',type(x).__name__,x)
    f=lambda g:(lambda b:(round(b[1],1),round(b[0]/2,1)))(min(g)); R=[d for d,_ in off]; o=f(off)[0]
    print('/time запросов',len(off),'RTT мин/медиана/макс, мс',*(round(v,1) for v in(min(R),st.median(R),max(R))),'| смещение (сервер − ПК) по самому быстрому: до',f(off[:n1]),'после',f(off[n1:]) if off[n1:] else None,'(мс, ±RTT/2) | медиана всех',round(st.median(v for _,v in off),1))
    for s,j,a,e,d in oi: print('OI',s,j if s!=200 else (j['symbol'],j['openInterest'],'метка',u(j['time']),'получено по часам биржи',u(e+o),'возраст мс',round(e+o-j['time']),'RTT',round(d,1)))
    E=ws['ev']; print('WS ошибка:',ws['err'],'| событий',len(E))
    if E:
        q=lambda v,p:sorted(v)[max(0,-(-len(v)*p//100)-1)]; raw=[x[0]-x[1] for x in E]; L=[v+o for v in raw]; print('слушали с',round(((ws['close'] or now())-ws['open'])/1000,2),'| первое E',u(E[0][1]),'последнее',u(E[-1][1]))
        print('получение − E: без поправки медиана/p95',round(st.median(raw),1),round(q(raw,95),1),'| с поправкой мин/медиана/p95/макс',*(round(v,1) for v in(min(L),st.median(L),q(L,95),max(L))),'| E − T медиана/p95',st.median(x[1]-x[2] for x in E),q([x[1]-x[2] for x in E],95))
        g=[(a[3],b[3]) for a,b in zip(E,E[1:]) if b[3]!=a[3]+1]; print('разрывов a:',len(g),g[:3],'| повторов',len(E)-len({x[3] for x in E}),'| разрывов f/l:',sum(b[4]!=a[5]+1 for a,b in zip(E,E[1:])),'номеров пропущено',sum(b[4]-a[5]-1 for a,b in zip(E,E[1:])),'| E назад',sum(b[1]<a[1] for a,b in zip(E,E[1:])),'| макс. пауза мс',round(max((b[0]-a[0] for a,b in zip(E,E[1:])),default=0)),'| типы',{(x[6],x[7]) for x in E})

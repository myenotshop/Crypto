import http.client, tempfile, json, threading, unittest, pathlib, subprocess
import EnotStartup as x
class Check(unittest.TestCase):
 def setUp(self):
    self.tmp=tempfile.TemporaryDirectory()
    self.addCleanup(self.tmp.cleanup)
    self.folder=pathlib.Path(self.tmp.name)
    self.ref=self.folder/'previous.json'
    self.j=dict(v=1,engine='cd62582ebb12',since=10000000,tf='1h',symbol='BTCUSDT',events=[dict(type='enter',t=3)],state=dict(cursor=2345))
    self.raw=json.dumps(self.j).encode()
    self.ref.write_bytes(self.raw)
    self.cfg=dict(reference=str(self.ref),folder=str(self.folder),hash=x.digest(self.raw))
    self.s=x.build(self.cfg,0)
    self.port=self.s.server_port
    self.thread=threading.Thread(target=self.s.serve_forever,args=(.02,),daemon=True)
    self.thread.start()
 def tearDown(self):
    self.s.shutdown()
    self.s.server_close()
    self.thread.join()
    self.assertEqual(self.ref.read_bytes(),self.raw)
 def query(self,path='/backup',body=None,headers=None):
    c=http.client.HTTPConnection('127.0.0.1',self.port,timeout=3)
    h={'Content-Type':'application/json','Origin':'http://'+self.s.authority}
    h.update(headers or {})
    c.request('GET' if body is None else 'POST',path,body,h)
    r=c.getresponse()
    b=r.read()
    c.close()
    return r.status,b
 def test_static(self):
    self.assertEqual(self.query('/Enot.html'),(200,x.APP.read_bytes()))
    self.assertEqual(self.query('/health')[0],200)
    self.assertEqual(self.query('/start')[0],200)
    self.assertEqual(self.query('/export')[0],200)
    self.assertNotIn(b'setItem',x.PAGE)
    self.assertNotIn(b'removeItem',x.PAGE)
 def test_host(self):
    for h in [{'Host':'other.test'},{'Sec-Fetch-Site':'cross-site'},{'Sec-Fetch-Site':'same-site'}]:
        self.assertEqual(self.query('/start',headers=h)[0],403)
    for h in [{'Origin':'null'},{'Origin':'https://other.test'},{'Content-Type':'text/plain'}]:
        self.assertEqual(self.query(body=self.raw,headers=h)[0],403)
    for path in ['/', '/EnotStartup.json','/../Enot.html','/backup','/previous.json','/EnotStartup.py']:
        self.assertEqual(self.query(path)[0],404)
 def test_backup(self):
    for _ in range(2):
        code,b=self.query(body=self.raw)
        self.assertEqual(code,200)
        self.assertEqual((self.folder/json.loads(b)['file']).read_bytes(),self.raw)
    self.assertEqual(len(list(self.folder.glob('*.json'))),3)
    self.j['state']['cursor']+=1
    self.j['events'].append(dict(type='exit',t=5))
    self.assertEqual(self.query(body=json.dumps(self.j))[0],200)
 def test_reject(self):
    for v in [dict(),dict(self.j,since=5),dict(self.j,state=dict(cursor=1)),dict(self.j,events=[]),dict(self.j,state=dict(cursor=9999),events=[])]:
        self.assertEqual(self.query(body=json.dumps(v))[0],409)
    self.assertEqual(self.query(body=b'invalid')[0],409)
    self.assertEqual(len(list(self.folder.glob('*.json'))),1)
 def test_only_one(self):
    with self.assertRaises(OSError):
        x.build(self.cfg,self.port)
    self.assertEqual(self.query('/health')[0],200)
 def test_js(self):
    js=x.PAGE.decode().split('<script>')[1].split('</script>')[0].strip().rstrip(';')
    code="""const vm=require('vm'), assert=require('assert/strict');
    (async()=>{ for(const state of ['empty','invalid','busy','ready','export']){
    let out={},target='',calls=0;
    let c={document:{getElementById:()=>out},localStorage:{getItem:k=>state==='empty'?null:'journal'},
    navigator:{locks:{query:async()=>({held:state==='busy'?[{name:'enot-trial'}]:[]})}},
    location:{pathname:state==='export'?'/export':'/start',replace:v=>target=v},fetch:async()=>{calls++;return {ok:state!=='invalid',json:async()=>({reread:true})}}};
    await vm.runInNewContext("""+json.dumps(js)+""",c);
    assert.equal(target,state==='ready'?'/Enot.html':'');assert.equal(calls,state==='empty'?0:1);
    if(state==='export')assert.equal(JSON.parse(out.textContent).journal,'journal');
    }})();"""
    subprocess.run(['node','-e',code],check=True)
if __name__=='__main__':unittest.main()

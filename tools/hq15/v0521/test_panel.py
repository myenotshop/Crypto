import http.client,json,subprocess,re
import tempfile,os,runpy,sys,zipfile,threading
from pathlib import Path
with tempfile.TemporaryDirectory() as td:
    root=Path(td)
    os.environ['LOCALAPPDATA']=td
    with zipfile.ZipFile(sys.argv[1]) as z:z.extractall(root)
    n=runpy.run_path(str(root/'Енот.pyw'))
    s=n['service']
    path=root/'EnotStudy'/'0518';path.mkdir(parents=True)
    s.save(path/'folder.json',str(root))
    s.save(path/'B036.reply',dict(answer='неполный ответ'))
    n['Monitor'].check=lambda self,*a:self.snapshot()
    with n['LocalPage'](root) as app:
        threading.Thread(target=app.serve_forever,daemon=True).start()
        try:
            c=http.client.HTTPConnection(app.host,timeout=5)
            c.request('GET',app.key)
            view=c.getresponse().read().decode()
            assert 'После 112' in view and 'После 114' in view and 'Сверить готовые субтитры' in view
            script=view.split('<script nonce=')[1].split('>',1)[1].split('</script>')[0]
            subprocess.run(['node','--check','-'],input=script.encode(),check=True)
            for allowed in (False,True):
                c.request('POST',app.key+'desk','{"cmd":"state"}',{'Origin':'http://'+app.host if allowed else 'http://example.org','Content-Type':'application/json','X-Enot-View':'1'})
                response=c.getresponse()
                raw=response.read()
                assert response.status==(200 if allowed else 403)
            x=json.loads(raw)
            assert x['lesson']['saved'] and x['lesson']['issues'][0].startswith('B036')
            panel=script[script.index(';(()=>{\n const el=id=>'):]
            harness="""
const assert=require('assert');
const els=new Map(ids.map(id=>[id,widget()]));
function widget(){return {classList:{toggle(){},add(){}},replaceChildren(){},append(){},focus(){},querySelectorAll(){return []}}}
function node(){return widget()}
function btn(){return widget()}
const document={getElementById:id=>{assert(els.has(id),id);return els.get(id)}};
const fetch=async()=>({ok:true,json:async()=>state});
const setInterval=()=>{};
"""
            check="""
setImmediate(()=>{
 const get=id=>els.get(id);
 assert(!get('deskError').textContent);
 assert(!get('audit').hidden);
 assert(get('reviewList').textContent.includes('B036'));
 for(const key of ['video','idea','study']){
  get(key+'Tab').onclick();
  for(const k of ['video','idea','study'])assert.equal(get(k+'Pane').hidden,k!==key);
 }
})
"""
            data='const state='+json.dumps(x)+',ids='+json.dumps(re.findall(r'id="([^"]+)"',view))+';'
            subprocess.run(['node','-'],input=(data+harness+panel+check).encode(),check=True)
            print('HTTP, origin, JS with simulated DOM, 3 tabs, B036, saved folder OK')
        finally:app.shutdown();app.hub.reader.close()

"""Add the opt-in market data viewer to a trusted SCR-004 Control build."""
from pathlib import Path
import json,sys,hashlib
def build(base,data,out):
    root=Path(__file__).resolve().parent
    def read(n):return (root/n).read_text('utf8')
    def change(a,b):
        nonlocal page
        if page.count(a)!=1:raise ValueError(a[:55])
        page=page.replace(a,b)
    page=base.read_text('utf8')
    source=json.dumps(json.loads(data.read_text()),separators=(',',':'),allow_nan=False)
    if '</' in source:raise ValueError('invalid data')
    change('</style>',read('flow.css')+'</style>')
    change('<title>Smart Money · Lightweight Charts</title>','<title>Smart Money · Лента и OI</title>')
    change('<button id="bOpen"', '<button id="fOpen">Лента и OI</button><button id="bOpen"')
    change("let mode = pref.mode==='market'?'market':'archive';","let mode = 'archive';")
    change('  enter();\n}',"  if(document.getElementById('fLab'))document.body.classList.add('bRegular');else enter();\n}")
    change('<button id="aExport"', '<button id="aTape" hidden>Лента и OI</button><button id="aExport"')
    change("    $('aCut').textContent=", """    if(window.flowAt){
      const allowed=['BTC','ETH'].includes(pair)&&T>1747526400000&&T<=1747612800000;
      $('aTape').hidden=!allowed;
      $('aTape').onclick=allowed?()=>window.flowAt(pair+'USDT',T):null;
    }
    $('aCut').textContent=""")
    change('<dialog id="aLab"',read('flow.html')+'<script>\n'+read('model.js')+read('feed.js')+read('view.js')+'\nmountFlow('+source+');\n</script>\n<dialog id="aLab"')
    out.write_text(page,'utf8')
    print(hashlib.sha256(out.read_bytes()).hexdigest(),out.stat().st_size)
if __name__=='__main__':build(*map(Path,sys.argv[1:4]))

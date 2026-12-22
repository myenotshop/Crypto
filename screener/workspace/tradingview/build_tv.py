"""Optional self-contained SCR-004 build. Does not change the parent builder."""
import html, json, sys, tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT))
from build import build

def main(data, target):
    lib=HERE/'node_modules/lightweight-charts'
    version=json.loads((lib/'package.json').read_text('utf8'))['version']
    if version!='5.4.0':
        raise ValueError('Use npm ci with this lockfile')
    vendor=(lib/'dist/lightweight-charts.standalone.production.js').read_text('utf8')
    if '</script' in vendor.lower():
        raise ValueError('Unsafe standalone script boundary')
    with tempfile.TemporaryDirectory() as d:
        f=Path(d)/'base.html'
        build(data,f)
        page=f.read_text('utf8')
    def change(old,new):
        nonlocal page
        if page.count(old)!=1:
            raise ValueError('Unexpected parent template: '+old[:70])
        page=page.replace(old,new)
    change((ROOT/'chart.js').read_text('utf8'),vendor+'\n</script>\n<script>\n'+(HERE/'tv-chart.js').read_text('utf8'))
    change('svg{width:17px;', 'body>svg,button svg,header svg,label svg{width:17px;')
    change('<title>Smart Money · Скринер</title>', '<title>Smart Money · Lightweight Charts</title>')
    change('</style>',"""
#message{z-index:6}
#tvInfo{background:#111520;border:1px solid #353b4d;border-radius:12px;color:#d8ddec;max-width:min(90vw,680px);max-height:80vh}
#tvInfo::backdrop{background:#030510ad}
#tvInfo pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:12px;line-height:1.45}
#tvInfo a,.tvLink{color:#adb5cf;text-decoration:none}
#tvInfo a:hover,.tvLink:hover{text-decoration:underline}
#tvInfo form{position:sticky;top:0;float:right}
#tvInfo button{background:#303751;color:white}
#tvNotice{display:flex;align-items:center;gap:5px;font-size:11px}
#tvNotice button{font-size:12px;padding:0 4px}
#tvNotice a{color:#adb5cf;text-decoration:none}
@media(max-width:700px){footer>span:last-child,.tvLong{display:none}footer{gap:3px}}
</style>""")
    licenses='\n\n'.join(p.read_text('utf8') for p in [HERE/'NOTICE',lib/'LICENSE',HERE/'FANCY-LICENSE'])
    change('<span>Binance USDⓈ-M</span></footer>', '''<div id="tvNotice"><a href="https://www.tradingview.com/" target="_blank" rel="noreferrer"><span class="tvLong">Lightweight Charts™ · </span>TradingView</a><button aria-label="Лицензии графика" title="Лицензии графика" onclick="document.getElementById('tvInfo').showModal()">ⓘ</button></div><span>Binance USDⓈ-M</span></footer>
<dialog id="tvInfo"><form method="dialog"><button>Закрыть</button></form><a href="https://www.tradingview.com/" target="_blank" rel="noreferrer">TradingView Lightweight Charts™</a><pre>'''+html.escape(licenses)+'</pre></dialog>')
    from a1.data import data as read_a1
    panel=ROOT/'a1'
    change('<button id="zone"', '<button id="bOpen" aria-label="Слепой режим A1">Слепой режим</button><button id="aShow" aria-label="Разбор A1">Разбор A1</button><button id="zone"')
    change('</style>',(panel/'panel.css').read_text('utf8')+(panel/'blind.css').read_text('utf8')+'</style>')
    from a1.minute_windows import windows
    raw=read_a1(data)
    ui=(panel/'panel.js').read_text('utf8').replace('/*A1_BARS*/{}',raw)
    ui=ui.replace('/*M1_DATA*/{}',windows(data,raw))
    ui=(panel/'execution.js').read_text('utf8')+(panel/'blind.js').read_text('utf8')+(panel/'blind_ui.js').read_text('utf8')+ui
    change('</body></html>', (panel/'panel.html').read_text('utf8')+(panel/'blind.html').read_text('utf8')+'<script>\n'+(panel/'detect.js').read_text('utf8')+(panel/'context.js').read_text('utf8')+(panel/'cards.js').read_text('utf8')+(panel/'card_ui.js').read_text('utf8')+ui+'</script></body></html>')
    target.write_text(page,encoding='utf8')
if __name__=='__main__':
    main(Path(sys.argv[1]),Path(sys.argv[2]))

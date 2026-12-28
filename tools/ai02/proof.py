"""Generate a self-contained illustration using the installed Plotly JS and its credits."""
import base64,gzip,json,sys
from pathlib import Path
from replay import packet,answer
from enot import decide
OHLC=[(504,511,501,509),(509,520,508,516),(512,513,505,506),(506,512,504,510),
      (510,519,509,517),(509,510,507,508),(508,520,508,516),(516,521,510,514)]
rows=[dict(stream="SIM/M1",end=i,received=i,final=True,o=o,h=h,l=l,c=c)
      for i,(o,h,l,c) in enumerate(OHLC,1)]
doc=[]
for side in ('h','l'):
    src=rows if side=='h' else [dict(r,o=1020-r['o'],c=1020-r['c'],l=1020-r['h'],h=1020-r['l']) for r in rows]
    cases=[]
    for t in range(5,9):
        data=packet(src,t,len(src),2)
        out=answer(data)
        assert out==decide(src,t,8,2)
        print(side,t,out['action'],out['sides'][side]['comparisons'])
        cases.append(dict(rows=src[:t],action=out['action'],**out['sides'][side]))
    doc.append(cases)
if len(sys.argv)>1:
    js=base64.b64encode(gzip.compress(Path(sys.argv[1]).read_bytes(),mtime=0)).decode()
    credits=Path(sys.argv[2]).read_text().replace('--','—')
    page=Path('proof.html').read_text().replace('RAW_CASES',json.dumps(doc)).replace('PLOT_B64',js)
    Path(sys.argv[3]).write_text(page+'\n<!--\n'+credits+'\n-->')

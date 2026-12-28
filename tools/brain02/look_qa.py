import json,sys
from test_link_m1 import sample,ID,T
from link_m1 import inspect,binding_source
for k,(b,x) in json.load(open(sys.argv[1])).items():
    ev=[(e['seq'],e['stream'],e['symbol'][:3],(e['bar']-T)//60000,e['status'],e['tick']['local']-T) for e in x['events']]
    try:
        r=inspect(sample(binding_source(b,'STRKUSDT','fixture')),x,ID,T)
        o=(r['coverage'],'gap' if r['sequence_gap'] else '',len(r['timeline']),[(e['status'],e['received_ms']-T) for e in r['timeline'][-3:]],{z:r[z] for z in r if 'later' in z or 'late' in z})
    except Exception as e:o=type(e).__name__,str(e)
    print(k,'| through',b['through'],'| raw',len(ev),ev[-3:],'\n    ->',o)


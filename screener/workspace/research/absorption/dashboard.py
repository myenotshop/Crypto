from pathlib import Path
import pandas as pd
import json
def records(df):
    return df.to_json(orient='records',double_precision=6,force_ascii=False)
x=pd.read_csv('dec.csv').sort_values('hh')
v=pd.read_csv('comparisons.csv')
t=Path('dashboard.html').read_text().replace('EVENTS_JSON',records(x)).replace('COMPARISONS_JSON',records(v))
import sys
Path(sys.argv[1] if len(sys.argv)>1 else 'Enot_Absorption.html').write_text(t)

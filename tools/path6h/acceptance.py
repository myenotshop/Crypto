"""Offline, deterministic full-month integration test. No market data or network."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
from unittest.mock import patch

import loader
import run
from test_path6h import archive


def check(preview=None):
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        cfg=root/'fixture.json'
        # Fictitious data. This file is temporary and cannot activate the real downloader.
        loader.save_json(cfg,{'approved':dict(start='2001-01-01',end='2001-01-31',
            stop_pct='1',fee_pct_per_side='0.04',min_effect_pp=5,by='fixture',date='2001-02-02')})
        def offline(url):
            raise AssertionError('No network, including exchange listing')
        ld=loader.Loader(root,cfg,offline)
        names=[f'FIX{i}USDT' for i in range(10)]
        ld.freeze(names)
        loader.save_json(root/'symbols.json',names)
        for j, symbol in enumerate(names):
            def spikes(lines):
                # T=00:05, 06:05, 12:05, 18:05. Even days: both candidates reach +3%.
                # Controls and odd days stay flat. All event windows including last have 360 bars.
                if j >= 2:
                    return lines
                for block in range(31*4):
                    for k in range(1,6):
                        index=block*360+k
                        fields=lines[index].split(',')
                        fields[7]='40000'
                        lines[index]=','.join(fields)
                    if (block//4+1)%2 == 0:
                        index=block*360+7
                        fields=lines[index].split(',')
                        fields[2]='103'
                        lines[index]=','.join(fields)
                return lines
            for kind,label,first,last in ld.files:
                raw,checksum=archive(symbol,label,first,last,damage=spikes if kind=='monthly' else None)
                name=symbol+'-1m-'+label+'.zip'
                (root/name).write_bytes(raw)
                (root/(name+'.CHECKSUM')).write_bytes(checksum)
        with patch.object(loader,'Loader',return_value=ld),contextlib.redirect_stdout(io.StringIO()):
            for step in ('download','calc'):
                if run.main([step,str(root)])!=0:
                    raise AssertionError(step)
        html=(root/"result.html").read_text(encoding="utf-8")
        if "ИСКУССТВЕННЫЕ ДАННЫЕ" not in html or "248 / 31" not in html:
            raise AssertionError("synthetic label or coverage")
        if preview:
            Path(preview).write_text(html,encoding="utf-8")
        result=json.loads((root/'result.json').read_text())
        item=result['groups']['narrow_range']
        expected={'events':248,'pairs':248,'days':31,'touched':120,'path_unknown':0,
                  'control_touch_pct':0,'no_control':0}
        for k,v in expected.items():
            if item[k]!=v:
                raise AssertionError((k,item[k],v))
        if abs(item['effect_pp']-100*15/31)>1e-10 or result['mismatches'] or result['missing_archives']:
            raise AssertionError('effect or integrity')
        if any(e['controls']!=names[2:7] or e['controls_known']!=5 for e in result['events']):
            raise AssertionError('alphabetical ties')
        if sum(result['counts'].values()) != 31*288*len(names):
            raise AssertionError('M5 coverage')
        print(json.dumps(dict(source='synthetic',archives=3*len(names),minutes=33*1440*len(names),
                              boundaries=sum(result['counts'].values()),mismatches=result['mismatches'],
                              movements=len(result['moves']),**{k:item[k] for k in expected})))


if __name__=='__main__':
    check()

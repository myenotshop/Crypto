import json
import unittest
from unittest.mock import patch
from pathlib import Path
import first
import test_day

T=1798078500
def status(digest='a'*64):
    return f"""Due={T}
Now={T+600}
LastTriggerUSec=@{T+1}
UnitFileState=enabled
ActiveState=active
Result=success
ExecMainStatus=0
ExecMainStartTimestamp=@{T+2}
ExecMainExitTimestamp=@{T+10}
Collector=active
Checks=active
Stamp={T+5}
{digest}  flow.sqlite.gz
After={T+5}
"""


class First(unittest.TestCase):
    def test_good(self):
        info,src=first.inspect_server(status())
        self.assertTrue(info['latest_cycle_consistent'])
        self.assertEqual(info['due_utc'],'2026-12-24T02:15:00+00:00')
        self.assertEqual(src,(T+5,'a'*64))

    def test_old_manual_ambiguous_failed(self):
        for old,new in [('Result=success','Result=failed'),('Status=0','Status=1'),
                        ('=enabled','=disabled'),('USec=@'+str(T+1),'USec=@'+str(T-86399)),
                        ('After='+str(T+5),'After='+str(T+20)),('a'*64,'bad'),
                        ('Stamp='+str(T+5),'Stamp='+str(T-3600)),
                        ('USec=@'+str(T+1),'USec=n/a')]:
            self.assertFalse(first.inspect_server(status().replace(old,new))[0]['latest_cycle_consistent'])

    def test_transfer_and_privacy(self):
        sample=test_day.DayTest()
        sample.setUp()
        self.addCleanup(sample.doCleanups)
        sample.db.execute("DELETE FROM health WHERE at>?",(test_day.A+8*3600000,))
        archive,meta=sample.pack()
        meta.update(time=T+5)
        (sample.dir/'verified.json').write_text(json.dumps(meta))
        with patch.object(first,'remote',return_value=status(meta['sha256'])):
            result=first.collect(sample.dir,sample.dir)
            self.assertTrue(result['same_snapshot'])
            self.assertEqual(result['local']['window'],'partial')
            self.assertNotIn(meta['sha256'],json.dumps(result))
        with patch.object(first,'remote',return_value=status()):
            self.assertFalse(first.collect(sample.dir,sample.dir)['same_snapshot'])
        with patch.object(first,'remote',side_effect=ValueError('SECRET_HOST')):
            x=first.collect(sample.dir,sample.dir)
            self.assertIsNone(x['same_snapshot'])
            self.assertNotIn('SECRET_HOST',json.dumps(x))
            self.assertTrue(x['local']['verified'])
        archive.write_bytes(b'x')
        with patch.object(first,'remote',return_value=status(meta['sha256'])):
            x=first.collect(sample.dir,sample.dir)
            self.assertIsNone(x['same_snapshot'])
            self.assertNotIn('verified',x['local'])

    def test_missing(self):
        with patch.object(first,'remote',side_effect=FileNotFoundError()):
            self.assertIsNone(first.collect(Path('absent'),Path('absent'))['same_snapshot'])

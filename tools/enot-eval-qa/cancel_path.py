"""Observe the recorded paths without changing any simulated executions."""
from pathlib import Path
import json
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, sys.argv[1])
import case_desktop as d

c = d.case
world = c._world


def path(kind):
    data = world('even' if kind == 'edge' else kind)
    if kind == 'edge':
        for x in data['messages'][c.B]:
            if x['kind'] == 'trade' and x['seq'] == 2:
                x['price'] = 50
    return data


def read(s, n):
    def state():
        return {p:(p.read_bytes(),p.stat().st_mtime_ns) for p in s.home.rglob('*') if p.is_file()}
    old = state()
    with patch.object(c, '_world') as future:
        _, _, b, r = s.read(n)
        future.assert_not_called()
    assert old == state()
    tape = json.loads((s.sessions/n/'outcome/journal/trial/outcome.json').read_bytes())['future']['messages']
    rows = []
    for role in c.ROLES:
        v = r['single_case']['values'][role]
        for entry in v['ledger']:
            if entry['action'] != 'enter':
                continue
            sym = entry['key'][1]
            answer, = [a for a in b['row']['answers'] if (a['actor'],a['symbol']) == (role,sym)]
            level = answer['cancel']['level']
            trades = [t for t in tape[sym] if t['kind'] == 'trade']
            points = [(t['price'],t['event_ms']-c.D,t['received_ms']-c.D)
                      for t in trades if entry['at_ms'] < t['event_ms'] <= c.Q]
            exit_row, = [x for x in v['ledger'] if x['action'] == 'exit']
            rows.append([role, sym, level, [t['seq'] for t in trades], min(points),
                         next((p for p in points if p[0] <= level),None),
                         next((p for p in points if p[0] < level),None),
                         exit_row['after']-exit_row['before']+exit_row['fee'],
                         exit_row['at_ms']-c.D,v['net']])
    assert len(rows)==2 and [t[:2] for t in rows]==[['local',c.A],['A',c.B]]
    print(json.dumps(rows))


def main(folder):
    for kind in ['demo','even','edge','mid-gap']:
        s = d.Episodes(folder/kind)
        n = s.new()
        saved = s.read(n)[2]
        with patch.object(c,'_world',return_value=path(kind)):
            s.reveal(n)
        assert saved == s.read(n)[2]
        cmd = [sys.executable,'-I','-B',__file__,sys.argv[1],str(s.home),n]
        first = subprocess.check_output(cmd)
        assert first == subprocess.check_output(cmd)
        print(kind,first.decode().strip(),flush=True)


if __name__ == '__main__':
    assert __debug__
    if len(sys.argv)==2:
        with TemporaryDirectory() as root:
            main(Path(root))
    else:
        read(d.Episodes(sys.argv[2]),sys.argv[3])


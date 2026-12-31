"""U01 acceptance probe for the archived UI02 synthetic fixture only. Python 3.12."""
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha1, sha256
import sys, json, platform, shutil, subprocess, os

HERE = Path(__file__).resolve().parent
COMMIT = "ee772f010ef00e8f8617ea00431ab6d5afc5071b"
PINS = json.loads((HERE / 'pinned.json').read_bytes())
def check(condition, label):
    if not condition:
        raise ValueError(label)

def inventory(root, version):
    check(version == COMMIT == PINS['commit'], 'version')
    check(len(PINS['files']) == 45, 'inventory')
    for name, pin in PINS['files'].items():
        path = root / name
        check(path.is_file() and not path.is_symlink(), name)
        data = path.read_bytes()
        check(sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest() == pin, name)

def run(root, folder, mode):
    # Record executed source, including manifest_check, loaded via compile/exec.
    executed = set()
    def trace(event, args):
        if event == 'socket.connect':
            raise RuntimeError('network not part of UI02')
        if event == 'exec' and (name := args[0].co_filename).startswith(str(root) + os.sep):
            executed.add(Path(name).relative_to(root).as_posix())
    sys.addaudithook(trace)
    sys.path.insert(0, str(root))
    try:
        import build
    except Exception as err:
        if mode == 'u02' and type(err).__name__ == 'Refused' and 'другой версии' in str(err):
            check(not any(folder.iterdir()), 'profile touched')
            return {'rejected':'implementation removed before profile creation'}
        raise
    check(mode != 'u02', 'missing DATA01 was accepted')
    paper_calls = set()
    def observe(frame, event, arg):
        if event == 'call' and frame.f_globals.get('__name__') == 'training_paper':
            paper_calls.add(frame.f_code.co_name)
    sys.setprofile(observe)
    original = build.app.Episodes.reveal
    opened = []
    def before_reveal(obj, name, *, expected_pin):
        path = folder / 'decision.json'
        plan = json.loads(path.read_bytes())
        check(plan['episode'] == name and plan['pin'] == expected_pin, 'pre-reveal binding')
        check(plan['source'] == 'fixture-m1-count-v1', 'source')
        check(not (folder / 'result.json').exists(), 'early outcome')
        opened.append(sha256(path.read_bytes()).hexdigest())
        return original(obj, name, expected_pin=expected_pin)
    build.app.Episodes.reveal = before_reveal
    if mode == 'same_id_roster':
        snapshot = (folder / 'result.json').read_bytes()
        name = json.loads(snapshot)['plan']['episode']
        source = build.app.Episodes(folder/'journal').paths(name)[0] / 'plan/journal/source'
        roster = source.read_bytes()
        check(b'TEST-C#1' in roster, 'fixture roster')
        source.write_bytes(roster.replace(b'TEST-C#1',b'TEST-X#1'))
        try:
            build.run(folder)
        except ValueError as error:
            check(str(error)=='Changed episode' and not opened, 'wrong roster rejection')
            check(snapshot==(folder/'result.json').read_bytes(), 'result overwritten')
            return {'rejected':str(error)}
        raise ValueError('changed roster accepted')
    if mode == 'wrong_id':
        try:
            build.run(folder)
        except ValueError as error:
            check(str(error) == 'missing or changed original' and not opened, 'wrong rejection')
            return {'rejected':str(error)}
        raise ValueError('wrong episode accepted')
    data = build.run(folder)
    sys.setprofile(None)
    check('choice' not in paper_calls and {'variants','paper_result'} <= paper_calls,'paper calls')
    asset = folder / 'output.html'
    build.export(data, asset)
    plan, result = data['plan'], data['result']
    name = plan['episode']
    receipt = (folder / 'decision.json').read_bytes()
    check(opened == ([sha256(receipt).hexdigest()] if mode == 'fresh' else []), 'reveal count')
    engine = build.app.Episodes(folder / 'journal')
    check(engine.names() == [name], 'one episode')
    pin, ds, before, _ = engine.read(name)
    check(ds == data['disclosure'] and pin == plan['pin'] and result['episode'] == name, 'ID')
    check(all(e['episode'] == name for e in data['events']), 'event ID')
    row, snap = before['row'], before['snapshot']
    selected = row['selection']['selected']
    check(row['snapshot'] == snap['id'] and row['roster_source'] == 'listing-fixture', 'snapshot')
    check(row['selection']['rule']['version'] == plan['source'], 'source version')
    roster = {x['symbol']: x['volume'] for x in plan['universe']}
    check(roster == {'TEST-A#1':230,'TEST-B#1':287,'TEST-C#1':98}
          == {s:selected[s]['value'] for s in row['symbols']}, 'roster')
    check(len(row['symbols']) == len(plan['universe']) == 3, 'duplicates')
    qualified = {s for s,v in roster.items() if v >= 150}
    prices = {c['symbol']:c['inputs'] for c in snap['candidates']}
    check(qualified == set(prices) and max(prices,key=lambda s: prices[s]['oi']['value']) == plan['symbol'], 'OI')
    quote = prices[plan['symbol']]['price']
    check(plan['received'] == quote['available_ms'] and plan['verified'] == quote['verified_ms']
          and plan['priceTime'] == quote['event_ms'] <= plan['received'] <= plan['verified'] <= plan['at']
          == row['received_ms'] == snap['at_ms'] <= plan['decision'] == row['decision_ms'], 'times')
    check(all(m['available_ms'] <= plan['at'] for m in selected.values()), 'too late')
    first = json.loads(row['originals']['local']['response_json'])[plan['symbol']]
    check([first[k]['level'] for k in ('trigger','cancel','target')] ==
          [plan[k] for k in ('entry','stop','target')] == [60,40,80], 'CARD-30')
    enter, skipped, leave = result['entries']
    cash = 101 - 60 - 1
    check(enter['before'] == 101 and enter['locked'] == 60 and enter['fee'] == 1
          and enter['after'] == cash == skipped['after'] and skipped['reason'] == 'capital', 'risk')
    check(leave['after'] == cash + 68 - 1 == result['cash'] and result['net'] == 6, 'cash')
    check(enter['key'] == leave['key'] == (snap['id'], plan['symbol']), 'execution ID')
    modules = {Path(m.__file__).relative_to(root).as_posix() for m in sys.modules.values()
               if getattr(m, '__file__', None) and Path(m.__file__).is_relative_to(root)}
    check(modules <= executed <= set(PINS['files']), 'unlisted module')
    required = {'case_desktop.py','volume_scan.py','capital.py','build.py','training_paper.py','manifest_check.py'}
    check(required <= {Path(s).name for s in executed}, 'missing component')
    return dict(episode=name, paper_calls=sorted(paper_calls), executed=sorted(executed), hashes={
        f:sha256((folder/f).read_bytes()).hexdigest() for f in ('decision.json','result.json','output.html')},
        roster=roster, quote_ms=plan['received'], snapshot_ms=plan['at'], decision_ms=plan['decision'],
        locked=enter['locked'], fee=enter['fee'], free=cash, total=result['cash'])

def suite(src, version):
    inventory(src, version)
    with TemporaryDirectory() as tmp:
        root=Path(tmp)/'ui02'
        for name in PINS['files']:
            (root/name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src/name, root/name)
        inventory(root, version)
        def child(folder, mode):
            return json.loads(subprocess.check_output([sys.executable, '-I','-B','-S',__file__,
                                            '--worker',root,folder,mode],text=True))
        profile = Path(tmp)/'profile'
        profile.mkdir()
        report=child(profile,'fresh')
        check(report == child(profile,'restart'), 'different after restart')
        wrong = Path(tmp)/'wrong'
        shutil.copytree(profile,wrong)
        paper = wrong/'decision.json'
        paper.write_bytes(paper.read_bytes().replace(report['episode'].encode(),b'other-episode'))
        denied = child(wrong,'wrong_id')
        altered=Path(tmp)/'roster'
        shutil.copytree(profile,altered)
        roster_denied=child(altered,'same_id_roster')
        path = 'source/tools/enot-eval/volume_scan.py'
        (root/path).write_text('# DATA01 omitted in negative control\n')
        try:
            inventory(root,version)
        except ValueError as err:
            check(str(err)==path,'unexpected inventory rejection')
        else:
            raise ValueError('lost module accepted')
        clean = Path(tmp)/'empty'
        clean.mkdir()
        missing = child(clean,'u02')
        return dict(commit=version,os=platform.system(),machine=platform.machine(),python=platform.python_version(),
                    pinned=len(PINS['files']), executed_count=len(report['executed']),first=report,
                    restarted_identically=True,wrong_id=denied,same_id_roster=roster_denied,u02=missing)

if __name__=='__main__':
    check(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode,'use python3 -I -B -S')
    if sys.argv[1]=='--worker':
        out=run(Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[4])
    else:
        check(len(sys.argv)==3,'probe.py PATH_TO_UI02 COMMIT')
        out=suite(Path(sys.argv[1]),sys.argv[2])
    print(json.dumps(out,ensure_ascii=False,indent=2))

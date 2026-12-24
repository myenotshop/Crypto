"""One-off verification. Read-only systemd status and SHA-256 via the existing Windows profile."""
import datetime as dt
import ipaddress
import json
import os
from pathlib import Path
import re
import subprocess
import sys

import day

# Fixed read-only commands. Only whitelisted fields make it into the report.
COMMAND = """set -eu
cd /var/lib/enot-flow
export LC_ALL=C TZ=Europe/Kyiv SYSTEMD_COLORS=0
now=$(date +%s)
due=$(date -d 'today 04:15' +%s)
if [ "$due" -gt "$now" ]; then due=$(date -d 'yesterday 04:15' +%s); fi
echo "Due=$due"
echo "Now=$now"
systemctl --timestamp=unix show enot-backup.timer -p LastTriggerUSec -p ActiveState -p UnitFileState
systemctl --timestamp=unix show enot-backup.service -p Result -p ExecMainStatus -p ExecMainStartTimestamp -p ExecMainExitTimestamp
printf 'Collector='
systemctl show enot-flow.service -p ActiveState --value
printf 'Checks='
systemctl show enot-check.timer -p ActiveState --value
if [ -f flow.sqlite.gz ]; then
  stat -c 'Stamp=%Y' flow.sqlite.gz
  sha256sum flow.sqlite.gz
  stat -c 'After=%Y' flow.sqlite.gz
fi"""


def remote(profile):
    pin=profile/'enot_known_hosts'
    host=str(ipaddress.IPv4Address(pin.read_text('ascii').split()[0]))
    ssh=Path(os.environ['SystemRoot'])/'System32/OpenSSH/ssh.exe'
    args=[str(ssh),'-T','-F','none','-i',str(Path.home()/'.ssh/enot-hq')]
    for opt in ('BatchMode=yes','IdentitiesOnly=yes','StrictHostKeyChecking=yes',
                'HostKeyAlgorithms=ssh-ed25519','UserKnownHostsFile=enot_known_hosts',
                'UpdateHostKeys=no','ClearAllForwardings=yes','ConnectTimeout=12'):
        args.extend(['-o',opt])
    result=subprocess.run(args+['root@'+host,COMMAND],cwd=profile,stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=300,check=True)
    return result.stdout.decode('ascii')


def stamp(text):
    match=re.fullmatch(r'@?([0-9]{10})(?:[.][0-9]+)?',text.strip())
    return int(match[1]) if match else None


def utc(t):
    return dt.datetime.fromtimestamp(t,dt.timezone.utc).isoformat() if t else None


def inspect_server(raw):
    fields=dict(line.split('=',1) for line in raw.splitlines() if '=' in line)
    names=('Due','Now','LastTriggerUSec','ExecMainStartTimestamp','ExecMainExitTimestamp','Stamp','After')
    due,now,trigger,start,end,ts,after=[stamp(fields.get(k,'')) for k in names]
    digest=re.search(r'^([0-9a-f]{64})  flow[.]sqlite[.]gz$',raw,re.M)
    meta=dict(timer_active=fields.get('ActiveState')=='active',
              timer_enabled=fields.get('UnitFileState')=='enabled',
              collector_active=fields.get('Collector')=='active', checks_active=fields.get('Checks')=='active',
              due_utc=utc(due),observed_utc=utc(now),trigger_utc=utc(trigger),
              start_utc=utc(start),end_utc=utc(end),file_utc=utc(ts),
              exit_ok=fields.get('Result')=='success' and fields.get('ExecMainStatus')=='0')
    stable=ts is not None and ts==after and digest is not None
    aligned=bool(stable and all((due,now,trigger,start,end)) and
                 due<=trigger<=start<=ts<=end<=now and start-trigger<=120)
    meta['latest_cycle_consistent']=bool(meta['timer_active'] and meta['timer_enabled']
                                        and meta['exit_ok'] and aligned)
    meta['delay_s']=trigger-due if due and trigger and trigger>=due else None
    return meta,(ts,digest[1]) if stable else None


def inspect_local(folder):
    m=json.loads((folder/'verified.json').read_text(encoding='utf-8-sig'))
    if not isinstance(m.get('time'),int):
        raise ValueError('stamp')
    if [r[0] for r in m['series']]!=list(range(12)) or [r[0] for r in m['oi']]!=list(range(6,12)):
        raise ValueError('incomplete series')
    with day.snapshot(folder/'flow.sqlite.gz',m) as db:
        info=day.report(db)
    if json.loads((folder/'verified.json').read_text(encoding='utf-8-sig'))!=m:
        raise ValueError('manifest changed')
    return dict(file_utc=utc(m['time']),verified=True,window=info['window'],
                start_utc=info['start_utc'],end_utc=info['end_exclusive_utc'],
                flags=info['flags'],minutes=info['elapsed_ms']//60000,
                trades=sum(r[1] for r in m['series']),oi_answers=sum(r[1] for r in m['oi']),
                missing_ids=sum(r['snapshot_missing_ids'] for r in info['series']),
                rest=sum(r['rest'] for r in info['series']),storage=info['storage'],
                starts=info['service_starts_utc'],oi=info['oi'],
                latency_p95_ms=[x['p95_raw_ms'] for x in info['series']]),(m['time'],m['sha256'])


def collect(profile,folder):
    report={}
    a=b=None
    try:
        report['server'],a=inspect_server(remote(profile))
    except Exception as e:
        report['server']={'unverified':type(e).__name__}
    try:
        report['local'],b=inspect_local(folder)
    except Exception as e:
        report['local']={'unverified':type(e).__name__}
    report['same_snapshot']=a==b if a and b else None
    return report


def main():
    if os.name!='nt':
        raise SystemExit('Windows only')
    print('Проверяю расписание и локальную копию. Не закрывай окно.')
    report=collect(Path.home()/'EnotFlow',Path('D:/Enot-Backups'))
    path=Path(sys.argv[0]).resolve().parent/('Enot-status-'+dt.datetime.now().strftime('%Y%m%d-%H%M%S')+'.txt')
    with path.open('x',encoding='utf-8') as f:
        json.dump(report,f,indent=2,ensure_ascii=False,allow_nan=False)
    for label,flag in [('Последняя копия по расписанию', report['server'].get('latest_cycle_consistent')),
                       ('Локальная копия проверена',report['local'].get('verified')),
                       ('Копии совпадают',report['same_snapshot'])]:
        print(label,'-',{True:'да',False:'нет подтверждения',None:'нет данных'}[flag])
    print('Отчёт рядом с программой:',path.name)
    print('Для разбора отправь только этот TXT.')


if __name__=='__main__':
    main()

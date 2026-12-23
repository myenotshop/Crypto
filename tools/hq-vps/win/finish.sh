echo '2/4   Local checks, then a 90 second Binance test with one disconnect ...' >&2
node --test test.mjs >&2
rc=0
timeout 290 sh run.sh test.sqlite drop 90 > sample.json || rc=$?
echo "3/4   Checking restore and trade IDs (collector exit $rc) ..." >&2
test -s test.sqlite || exit 4
sh run.sh test.sqlite backup copy >/dev/null
auditrc=0
node audit.mjs test.sqlite > check.json || auditrc=$?
copyrc=0
node audit.mjs copy/enot.sqlite > restored.json || copyrc=$?
test "$auditrc" = "$copyrc"
cmp check.json restored.json
node - "$rc" "$auditrc" <<'JS'
const fs = require('node:fs');
const read = f => JSON.parse(fs.readFileSync(f,'utf8'));
const audit=read('check.json');
const sample=fs.statSync('sample.json').size ? read('sample.json') : {};
const codes=process.argv.slice(2).map(Number);
const result = {
  status: codes.every(n=>n===0) && sample.reconnected ? 'SAMPLE_RECEIVED' : 'INCOMPLETE',
  codes, copy_verified: true, node:process.version, duration_seconds:90,
  live_series:sample.liveSeries, reconnects:sample.reconnects,
  rss_bytes:sample.rss, storage:sample.storage, clocks:sample.clocks,
  ...audit
};
process.stdout.write(JSON.stringify(result,null,2)+'\n');
JS
echo '4/4   Report ready. Temporary work directory will be removed.' >&2
if [ "$rc" != 0 ] || [ "$auditrc" != 0 ]; then exit 2; fi

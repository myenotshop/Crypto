'use strict';
// Run from any directory. Only use with a trusted checkout, Node 24 and python3.
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const {spawnSync} = require('node:child_process');
const {performance} = require('node:perf_hooks');
const workers = process.argv[2] || String(Math.min(4, os.availableParallelism()));
if (!/^[1-4]$/.test(workers) || process.argv.length>3) throw Error('node check.cjs [1–4]');
const start = performance.now();
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'enot-check-'));
const env = {...process.env, PYTHONDONTWRITEBYTECODE:'1'};
delete env.BRAIN_FIXTURE;
function run(args, extra = {}) {
 const p=spawnSync(process.execPath,args,{cwd:__dirname, env, stdio:'inherit', ...extra});
 if(p.error) throw p.error;
 if(p.signal || p.status!==0) throw Error('Проверка не пройдена ('+(p.signal||p.status)+')');
}
try{
 const candidate = path.join(dir,'Enot-Radar.html');
 run(['build.js',candidate]);
 if(!fs.readFileSync(candidate).equals(fs.readFileSync(path.join(__dirname,'Enot-Radar.html')))){
  throw Error('Сборка отличается от исходников. Проверьте версию и пересоберите радар.');
 }
 const tests=fs.readdirSync(__dirname).filter(f=>/^(test|[A-Za-z0-9_.-]+\.test)\.js$/.test(f)).sort();
 // Snapshot of the 54 files in the reviewed suite. Do not silently lose a suite.
 const required=["active_steps.test.js","alt_review.test.js","alternative.test.js","backups.test.js","bridge.test.js","btc.test.js","candle_input.test.js","cooldown.test.js","correction.test.js","cost_summary.test.js","coverage.test.js","direction.test.js","exclusions.test.js","exit_review.test.js","export_scope.test.js","focus.test.js","history_resume.test.js","history_start.test.js","history_time.test.js","integration.test.js","integration_http.test.js","interrupt.test.js","isolation.test.js","joint_exits.test.js","kyiv.test.js","net_display.test.js","outbox.test.js","pair_timing.test.js","paper_chart.test.js","paper_cohorts.test.js","paper_path.test.js","plan_closes.test.js","plan_replay.test.js","plan_review.test.js","plan_sources.test.js","pool.test.js","priority.test.js","qa.test.js","quote_order.test.js","quote_pairs.test.js","quote_recovery.test.js","quotes.test.js","receipt.test.js","reentry.test.js","restore.test.js","retention.test.js","revision.test.js","selection.test.js","spread.test.js","storage.test.js","test.js","tracking.test.js","turnover.test.js","windows.test.js"];
 for(const f of required)if(!tests.includes(f))throw Error('Отсутствует '+f);
 const log=path.join(dir,'test.tap');
 const fd=fs.openSync(log,'wx');
 try {
  run(['--test','--test-reporter=tap','--test-concurrency='+workers,...tests.map(f=>'./'+f)],{stdio:['ignore',fd,'inherit']});
 } catch(error) {
  process.stdout.write(fs.readFileSync(log,'utf8'));
  throw error;
 } finally {fs.closeSync(fd)}
 const report=fs.readFileSync(log,'utf8');
 const counts=Object.fromEntries(Array.from(report.matchAll(/^# (tests|pass|fail|cancelled|skipped|todo) (\d+)\r?$/gm),m=>[m[1],Number(m[2])]));
 if(!(counts.tests>=409 && counts.tests===counts.pass && ['fail','cancelled','skipped','todo'].every(k=>counts[k]===0))){
  process.stdout.write(report);throw Error('Неполная проверка радара');
 }
 console.log(JSON.stringify({files:tests.length,workers:Number(workers),...counts,seconds:+((performance.now()-start)/1000).toFixed(3)}));
} finally {fs.rmSync(dir,{recursive:true,force:true})}

'use strict';
// One exact candidate, no owner archive or network. Node 24.
// node pilot-1170-offline.cjs /path/to/pinned/screener/radar /new/empty-output
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),{spawnSync}=require('node:child_process');
const manifest=require('./pilot-1170-locked.json');
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const die=m=>{throw Error(m)};
try{
 if(process.argv.length!==4)die('Usage: node pilot-1170-offline.cjs pinned-radar new-output');
 if(Number(process.versions.node.split('.')[0])!==manifest.node_major)die('Expected Node '+manifest.node_major);
 const src=fs.realpathSync(process.argv[2]),out=path.resolve(process.argv[3]);
 if(fs.existsSync(out))die('Output must not already exist');
 // Read and verify all inputs before executing any candidate code or creating the output.
 const verified={};
 for(const [name,sha] of Object.entries(manifest.source_sha256)){
  if(path.basename(name)!==name)die('Manifest path not a basename');
  const p=path.join(src,name);
  if(!fs.lstatSync(p).isFile())die('Source is not a regular file: '+name);
  const b=fs.readFileSync(p);if(hash(b)!==sha)die('Source mismatch: '+name);
  verified[name]=b;
 }
 fs.mkdirSync(out,{recursive:false});
 const copy=path.join(out,'locked-source');fs.mkdirSync(copy);
 for(const [name,b] of Object.entries(verified))fs.writeFileSync(path.join(copy,name),b,{flag:'wx'});
 const report={schema:'enot-pilot-offline/1',scope:'synthetic-only; not live, not browser, not training credit',source_commit:manifest.source_commit,node:process.version,builds:[],checks:[]};
 const write=()=>fs.writeFileSync(path.join(out,'report.json'),JSON.stringify(report,null,2)+'\n',{flag:'wx'});
 const run=(script,args,log)=>{
  const p=spawnSync(process.execPath,[path.join(copy,script),...args],{cwd:copy,encoding:'utf8',timeout:90000,maxBuffer:4*1024*1024,env:{PATH:process.env.PATH,HOME:copy}});
  fs.writeFileSync(path.join(out,log),String(p.stdout||'')+String(p.stderr||''),{flag:'wx'});
  return {exit:p.status,signal:p.signal,error:p.error?.code??null,last:(p.stdout||'').trim().split('\n').at(-1)};
 };
 try{
  for(const i of [1,2]){
   const dest=path.join(out,'fixture-'+i);
   const b=run('chart-fixture1160.cjs',[copy,dest],'build-'+i+'.log');
   const artifact=path.join(dest,'Enot-SYNTHETIC.html'),sha=fs.existsSync(artifact)?hash(fs.readFileSync(artifact)):null;
   report.builds.push({build:i,exit:b.exit,sha256:sha});
   if(b.exit!==0||sha!==manifest.synthetic_sha256)die('Synthetic build mismatch '+i);
   for(const [name,expect] of Object.entries(manifest.checks)){
    const check=run(name,[artifact],i+'-'+name+'.log');
    report.checks.push({build:i,name,exit:check.exit,last:check.last,pass:check.exit===0&&check.last===expect});
   }
  }
  // The fixture builder must not alter any pinned source; fail if any bytes shifted.
  for(const [name,sha] of Object.entries(manifest.source_sha256))if(hash(fs.readFileSync(path.join(copy,name)))!==sha)die('Locked source changed: '+name);
  const failed=report.checks.filter(x=>!x.pass);
  report.pass=failed.length===0&&report.checks.length===2*Object.keys(manifest.checks).length;
 }catch(e){report.pass=false;report.error=e.message}
 write();
 console.log('SYNTHETIC ONLY · '+report.checks.filter(x=>x.pass).length+'/'+(2*Object.keys(manifest.checks).length)+' checks · '+(report.pass?'PASS':'FAIL'));
 if(!report.pass)process.exitCode=2;
}catch(e){console.error(e.message);process.exitCode=2}

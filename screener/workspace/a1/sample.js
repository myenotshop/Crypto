// Descriptive count by final decision time. No entry/exit simulation or return data.
'use strict';
const {detect}=require('./detect.js');
const start=Date.UTC(2025,2,1),stop=Date.UTC(2025,5,1);
function selected(rows){
  return detect(rows.map(r=>r.slice(0,6))).filter(x=>x.at>=start&&x.at<stop&&x.code!=='pending');
}
if(require.main===module){
  const fs=require('node:fs'),data=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
  const results=[];
  for(const [coin,rows] of Object.entries(data)){
    const closed=selected(rows), reactions=closed.filter(x=>x.code==='reaction');
    const counts={};
    for(const x of closed)counts[x.code]=(counts[x.code]||0)+1;
    const n=key=>closed.filter(x=>x[key]).length;
    results.push({coin,closed:closed.length,sweep:n('sweep'),choch:n('confirm'),retest:n('test'),
      counts,reactions:reactions.map(x=>[new Date(x.at).toISOString(),x.side===1?'long':'short']),
      prior:closed.filter(x=>x.touch<start).length,
      excludedAtEnd:detect(rows.map(r=>r.slice(0,6))).filter(x=>x.at>=stop||x.code==='pending').length});
  }
  console.log(JSON.stringify(results,null,2));
}

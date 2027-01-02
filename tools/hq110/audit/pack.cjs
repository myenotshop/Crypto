'use strict';
// Run after check.cjs against the same staging directory.
const code=require('node:fs').readFileSync(__dirname+'/check.cjs','utf8')
 .replace("cases:pack(rows,['S'])","cases:JSON.parse(JSON.stringify(pack(rows,['S'])))")
 .replace("trim().split('cases:')[1]","trim().replace('+c.r.toFixed(3)','c.r').replace('c.x.map(v=>+v.toFixed(6))','c.x').split('cases:')[1]")
 .replaceAll("['yes','yes','no']","['yes','yes','yes']")
 .replace("['unknown','yes','unknown']","['unknown','yes','yes']");
Function('require','__dirname',code)(require,__dirname);

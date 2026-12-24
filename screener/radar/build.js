'use strict';
const fs=require('node:fs'),path=require('node:path');
const read=name=>fs.readFileSync(path.join(__dirname,name),'utf8');
const html=read('view.html').replace('/* ENGINE */',()=>read('radar.js')).replace('/* VIEW */',()=>read('view.js'));
fs.writeFileSync(process.argv[2]||'Enot-Radar.html',html);

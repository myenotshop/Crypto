'use strict';
const fs=require('node:fs'),path=require('node:path');
const read=name=>fs.readFileSync(path.join(__dirname,name),'utf8');
const html=read('view.html').replace('/* ENGINE */',()=>read('radar.js')).replace('/* VIEW */',()=>read('view.js')).replace('/* HISTORY */',()=>read('history.js')).replace('/* FEED */',()=>read('feed.js')).replace('/* FOCUS */',()=>read('focus.js')).replace('/* JOURNAL */',()=>read('journal.js'));
fs.writeFileSync(process.argv[2]||'Enot-Radar.html',html);

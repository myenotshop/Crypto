'use strict'
const {inspectSet}=require('./cue_review.js')
const pattern=/(?<![\p{L}\p{N}_])(?:наприклад|приклад[а-яіїєґ]*|допустимо|уявіть|представте|якби|припустимо|скажімо|умовно|гіпотетично)(?![\p{L}\p{N}_])/giu
const vocabulary=new Set(["наприклад","прикладі","допустимо","приклади","скажімо","прикладів","представте","уявіть"])
function inspect(srt,table,read,digest){
 return inspectSet(srt,table,read,digest,pattern,vocabulary,'215a07e68be2a6ed477448ae485977559c7be7b036ae6f263f3a7f4c8761dc59')
}
module.exports={inspect}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [srt,meta,chunks,mode]=process.argv.slice(2)
 const read=f=>fs.readFileSync(f,'utf8')
 const x=inspect(read(srt),read(path.join(__dirname,'examples.tsv')),
    f=>read(f==='meta.json'?meta:path.join(chunks,f)),s=>crypto.createHash('sha256').update(s).digest('hex'))
 if(mode!==undefined&&mode!=='table'&&!/^[1-9]\d*$/.test(mode))throw Error('use [table|N]')
 process.stdout.write(mode==='table'?x.table:JSON.stringify(mode===undefined?x.stats:x.lookup(+mode),null,2)+'\n')
}

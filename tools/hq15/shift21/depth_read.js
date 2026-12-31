'use strict'
const pattern=new RegExp("(?<![\\d.,])(?:20|30|70)(?:\\s*[–—\\-…/]\\s*\\d+)?\\s*(?:%|процент|відсот)|(?<![\\d.,])0[.,][237]0*(?!\\d)|(?<!\\d)20\\s*[-—–/…]\\s*30(?!\\d)",'giu')
function inspect(srt,table,read,digest){
 return require('./word_check.js').inspect(srt,table,read,digest,pattern,'e67c6e69291f99007b9c152ab6dd814e8649630479813d3a6f017ede851c0c72')
}
module.exports={inspect}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [srt,meta,chunks,mode]=process.argv.slice(2)
 const read=f=>fs.readFileSync(f,'utf8')
 const x=inspect(read(srt),read(path.join(__dirname,'depth_read.tsv')),
    f=>read(f==='meta.json'?meta:path.join(chunks,f)),s=>crypto.createHash('sha256').update(s).digest('hex'))
 process.stdout.write(mode==='table'?x.table:JSON.stringify(mode===undefined?x.stats:x.lookup(mode),null,2)+'\n')
}

'use strict'
// Test fixture for one frozen snapshot, not an editor or a model launcher.
const expected={
  "inputs/L1.srt": "1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c",
  "inputs/meta.json": "48e6dc4c6ed71cb03f852f5951fb96c66efc6f9f60dc8e825c922f29f54d41aa",
  "inputs/report.json": "d7aec7f4fb69379627d2084f581df01af592ecab76c78c063785e893c1087c3b",
  "work/readers.py": "bf06201debba01f15dd27bff185b600e41c6a7e150ed6b5547988b01254722d7",
  "work/watch.py": "2bf06dead57e4f4e9b9348a64e46cbce493352b8f5e71715f12acaccc0ad9687",
  "tools/hq14/attribution.txt": "31ad09afae400da387ecb206277aa63af35e109b0fa4bad69ed3ec3c3dd99fd2",
  "tools/hq14/matrix.csv": "1d57a799776b10e37b4c45ff9ae274abb7e4b8998f8bbc57d4b5f307765b8d1e",
  "tools/hq14/template.json": "cc5a648baf21ae2c06bfaa3260844262cc0372637469bb39a8b81a646c544f49",
  "tools/hq14/opus.diff": "5f36e0d02bd28014d542b6e37594381051bc25b3900803f3737fc2fcf408b856",
  "tools/hq15/shift21/roll.txt": "8915707ac3c23d3b1cd7c5413ff7a8a76fda96f03ca419b469c966aa829c8145",
  "tools/hq15/shift21/bottleneck.txt": "741adf135bb5a88887e4cd61c08a6fc19748f1d4272ae9adb9e97db184d423b5",
  "tools/hq15/shift21/mixed.js": "566449d20f77c30092337ccad5a5e75c4226b885134ecf8374948f787385efa2",
  "tools/hq15/shift21/mixed.txt": "fe3a969d4b5fcf96e303fdacb1287149a322b419d259e0a4a35d39b42e7883fc",
  "tools/hq15/shift21/pair_masks.js": "2cd0736c24a8879f3a112852b1719f8a171f3d3bc41d3ceb17a20aba13274228",
  "tools/hq15/shift21/pair_masks.txt": "b793e3131261f8762841668320bade366fc203e7241d87ec6d6961ae164bcca9",
  "tools/hq15/shift21/mentions.js": "3fec9e7d59353dc3058da83113c425dc673ca59e7dac3fb57c3a908671c76836",
  "tools/hq15/shift21/mentions.txt": "e7f2ab774499e75d9ed4c98958cdc25ec7773b53db43c16eb8e455fd3554aa81",
  "tools/hq15/shift21/instruction_prefix.js": "36c5e5f6c1cd26b933d173ce441892a093482de84276ef82b6e032103e77f26f",
  "tools/hq15/shift21/instruction_prefix.txt": "34629c8be9faa483810bfd8e13e4b6e32307dcf49d583e4cf4bf3e620fdb20b5",
  "tools/hq15/shift21/recheck.js": "1da87c48cffdf244fff734572d1370fe3ab39f361cdd1e76e6a3eeb6715445a2",
  "tools/hq15/shift21/recheck.tsv": "5ae48e50bcbae9bb7594397b30ff23282955b704848e215fdc8b91057893c11e",
  "tools/hq15/shift21/one_more.js": "f786cdb56c2f6f103cfd9df8a64d9b4a89178d3258c2c2faa0bca9dfcf6fe866",
  "tools/hq15/shift21/one_more.txt": "fe3791eeb1ca006be58395b23c872859319e71410238789bbd1200607007a9a9",
  "tools/hq15/shift21/counts.js": "5da9160a738a08b92874d5cbf48ca7afc1f7c4746d4783d7b401db1c5988a4c5",
  "tools/hq15/shift21/counts.txt": "107d121ca73bb0d2bf206cb4f11ca7a4557febd392a565f8983571773ff754e1",
  "tools/hq15/shift21/forecast_hits.js": "7b20d29c7a60edc409745dd06828ef3d30a1dd99291a880599f272260ceca192",
  "tools/hq15/shift21/forecast_hits.txt": "88d184c1007430510b14903ba8b633f5de1bf64cef6d4e1f7faf6ae97427b105",
  "tools/hq15/shift21/separated_words.js": "e1bbd3731e37134c8b3459eb1736aff7aad70a987e13371c1ea9daacaa255d20",
  "tools/hq15/shift21/separated_words.txt": "c237c29194066470fdc48c9ef4a5fca588a7171e8bfe8189f7a7c0e51f78c4a1"
}
const exercises=["mixed","pair_masks","mentions","instruction_prefix","recheck","one_more","counts","forecast_hits","separated_words"]
function verify(args,dirname,fs,path,crypto,invoke){
    const [srt,manifest,chunks,report,work]=args
    function ensure(v,k){if(!v)throw Error('incomplete check '+k)}
    ensure(args.length===5&&args.every(Boolean),'arguments')
    const routes={'inputs/L1.srt':srt,'inputs/meta.json':manifest,'inputs/report.json':report}
    const local=name=>path.join(dirname,name)
    const hq14=local('../../hq14')
    function location(key){
        if(Object.hasOwn(routes,key))return routes[key]
        if(key.startsWith('inputs/data/'))return path.join(chunks,path.basename(key))
        if(key.startsWith('work/'))return path.join(work,path.basename(key))
        if(key.startsWith('tools/hq14/'))return path.join(hq14,path.basename(key))
        ensure(key.startsWith('tools/hq15/shift21/'),key)
        return local(path.basename(key))
    }
    function pinned(k,h){
        const data=fs.readFileSync(location(k))
        ensure(crypto.createHash('sha256').update(data).digest('hex')===h,k)
        return data.toString('utf8')
    }
    function checkInput(){
        const source={}
        for(let [k,h] of Object.entries(expected))source[k]=pinned(k,h)
        const order=JSON.parse(source['inputs/meta.json']).chunks
        ensure(order.length===14 && new Set(order).size===14,'manifest')
        for(let h of order){
            ensure(/^[a-f0-9]{64}$/.test(h),'filename')
            pinned('inputs/data/'+h+'.json',h)
        }
        return source
    }
    const initial=checkInput()
    const standard=[srt,manifest,chunks]
    const cases={
        recheck:[...standard,hq14],
        instruction_prefix:[path.join(hq14,'template.json'),manifest,chunks],
        counts:[report,work,manifest,chunks],
        forecast_hits:[path.join(work,'readers.py'),manifest,chunks]
    }
    const done=[]
    for(let item of exercises){
        const output=invoke(local(item+'.js'),cases[item]||standard)
        const key='tools/hq15/shift21/'+item+(item==='recheck'?'.tsv':'.txt')
        ensure(output===initial[key],key)
        done.push(item)
    }
    checkInput()
    return done.join(' ')+'\n'
}
if(typeof require==='function' && require.main===module){
    const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
    const execFileSync=require('node:child_process').execFileSync
    const invoke=(file,args)=>execFileSync(process.execPath,[file,...args],{encoding:'utf8',timeout:120000})
    process.stdout.write(verify(process.argv.slice(2),__dirname,fs,path,crypto,invoke))
}

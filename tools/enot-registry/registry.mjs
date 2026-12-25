// Чтение того же справочника со стороны сборщика. Хеши и историю проверяет registry.py до запуска.
import { readFileSync } from 'node:fs';
export function openRegistry(file) {
  const {series,versions}=JSON.parse(readFileSync(file,'utf8'));
  if(series.some((s,i)=>s.k!==i)) throw Error('codes out of order');
  const at=t=>{
    const v=versions.findLast(x=>x.from<=t);
    if(!v) throw Error('no composition');
    return v;
  };
  return {
    name:k=>{ if(!series[k]) throw Error('unknown code '+k); return series[k].market+'/'+series[k].symbol; },
    code:(m,s,t)=>{
      const k=at(t).trades.find(i=>series[i].market===m&&series[i].symbol===s);
      if(k===undefined) throw Error('inactive series '+m+'/'+s);
      return k;
    },
    active:(kind,t)=>at(t)[kind].slice()
  };
}

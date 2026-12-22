'use strict';
// Times on the input bars are UTC open times in ms. All milestones are CLOSE times.
// Direction-normalized prices let the two sides share the same comparisons.
const A1=(()=>{
  const M=900000,H=4*M;
  function aggregate(rows,n){
    const out=[];
    for(let i=0;i+n<=rows.length;i++){
      if(rows[i][0]%(n*M))continue;
      const a=rows.slice(i,i+n);
      out.push([a[0][0],a[0][1],Math.max(...a.map(r=>r[2])),Math.min(...a.map(r=>r[3])),a[n-1][4],a.reduce((s,r)=>s+r[5],0)]);
      i+=n-1;
    }
    return out;
  }
  function series(rows){
    if(!Array.isArray(rows))throw Error('Нет ряда M15');
    rows.forEach((r,i)=>{
      if(!Array.isArray(r)||r.length!==6||!r.every(Number.isFinite))throw Error('Формат M15');
      const [t,o,h,l,c,v]=r;
      if(!Number.isSafeInteger(t)||t%M||t<0||(i&&t!==rows[i-1][0]+M)||l<=0||l>Math.min(o,c)||h<Math.max(o,c)||v<0)
        throw Error('Разрыв или ошибка в M15');
    });
    return {15:rows,60:aggregate(rows,4),240:aggregate(rows,16)};
  }
  function detect(rows){
    const data=series(rows), events=[];
    for(const side of [1,-1]){
      const norm=(r)=>({end:r[0]+M,lo:side===1?r[3]:-r[2],hi:side===1?r[2]:-r[3],c:side*r[4]});
      const m=rows.map(norm),h=data[60].map(r=>({...norm(r),end:r[0]+H})),
        big=data[240].map(r=>({...norm(r),end:r[0]+4*H}));
      const zone=(a,b)=>({t:b.end,near:b.lo,far:a.hi});
      let fresh=[],bottom=null,top=null,k=0;
      for(let i=0;i<h.length;i++){
        const b=h[i],start=b.end-H;
        while(k<big.length&&big[k].end<=start){
          if(k>=2&&big[k].lo>big[k-2].hi)fresh.push(zone(big[k-2],big[k]));
          k++;
        }
        if(i>=3){
          const p=h[i-2],l=h[i-3],r=h[i-1];
          if(p.lo<l.lo&&p.lo<r.lo)bottom=p;
          if(p.hi>l.hi&&p.hi>r.hi)top=p;
        }
        const z=fresh.at(-1);
        // Every touch consumes a zone, including a touch while a newer zone has priority.
        fresh=fresh.filter(x=>b.lo>x.near);
        if(!z||b.lo>z.near)continue;
        const x={side,zone:z,touch:b.end,low:b.lo,pivot:bottom,level:top};
        events.push(x);
        if(b.hi<z.far){end(x,'jump',b.end);continue}
        if(!bottom){end(x,'pivot',b.end);continue}
        if(!(b.lo<bottom.lo&&b.c>bottom.lo)){end(x,'sweep',b.end);continue}
        if(b.end%(4*H)===0&&b.c<z.far){end(x,'broken4',b.end);continue}
        if(!top){end(x,'level',b.end);continue}
        x.sweep=b.end;
        next(x,m);
      }
    }
    return events.sort((a,b)=>a.touch-b.touch||b.side-a.side);
  }
  function end(x,code,t){x.code=code;x.at=t}
  function next(x,m){
    const first=(x.sweep-m[0].end)/M+1;
    for(let j=first;j<m.length;j++){
      const b=m[j],t=b.end;
      // Both cancel the idea. If simultaneous, report the nearer H1 check first.
      if(t%H===0&&b.c<x.low)return end(x,'broken1',t);
      if(t%(4*H)===0&&b.c<x.zone.far)return end(x,'broken4',t);
      if(!x.confirm){
        if(t%H===0&&b.c>x.level.hi){
          x.confirm=t;
          // Only M15 triplets entirely between the sweep and CHoCH.
          for(let q=j;q>=first+2;q--){
            if(m[q].lo<=m[q-2].hi)continue;
            x.fvg={t:m[q].end,near:m[q].lo,far:m[q-2].hi};
            const hit=m.slice(q+1,j+1).find(r=>r.lo<=x.fvg.near);
            if(hit){x.early=hit.end;return end(x,'used',t)}
            break;
          }
          if(!x.fvg)return end(x,'nozone',t);
        }else if(t>=x.sweep+12*H)return end(x,'timeout1',t);
      }else{
        if(b.lo<=x.fvg.near){
          x.test=t;
          return end(x,b.hi<x.fvg.far?'jump15':b.c>x.fvg.near?'reaction':'weak',t);
        }
        if(t>=x.confirm+16*M)return end(x,'timeout15',t);
      }
    }
    end(x,'pending',m.at(-1).end);
  }
  return {series,detect};
})();
if(typeof module!=='undefined'&&module.exports)module.exports=A1;

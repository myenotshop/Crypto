// SCR-004 chart adapter. Candle timestamps in the terminal are milliseconds UTC.
window.createChart = function createChart(container, onHover, relativeTime) {
  const L=window.LightweightCharts;
  const up='#22c497', down='#f05b76', grid='#1b2130';
  const tickMarkFormatter= (t,type)=>{
      if(relativeTime)return relativeTime(t*1000);
      const s=Workspace.stamp(t*1000);
      return type<3?s.slice(8,10)+'.'+s.slice(5,7):s.slice(11);
    };
  const chart=L.createChart(container,{
    autoSize:true,
    layout:{background:{type:L.ColorType.Solid,color:'#0d1019'},textColor:'#a5aec2',
      fontFamily:'"Segoe UI", Arial, sans-serif',fontSize:11,attributionLogo:true},
    grid:{vertLines:{color:grid},horzLines:{color:grid}},
    crosshair:{mode:L.CrosshairMode.Normal,vertLine:{color:'#80899f',labelBackgroundColor:'#4c496c'},
      horzLine:{color:'#80899f',labelBackgroundColor:'#4c496c'}},
    localization:{locale:'ru-RU',timeFormatter:t=>relativeTime?relativeTime(t*1000):Workspace.stamp(t*1000)+' '+Workspace.zone()},
    rightPriceScale:{borderColor:'#293043',scaleMargins:{top:0.08,bottom:0.26}},
    timeScale:{tickMarkFormatter,timeVisible:true,secondsVisible:false,borderColor:'#293043',barSpacing:7.5,
      rightOffset:5,minBarSpacing:2,fixLeftEdge:true,fixRightEdge:false,allowShiftVisibleRangeOnWhitespaceReplacement:false},
    handleScroll:{mouseWheel:true,pressedMouseMove:true,horzTouchDrag:true,vertTouchDrag:false},
    handleScale:{pinch:true,mouseWheel:true,axisPressedMouseMove:true,axisDoubleClickReset:true}
  });
  const bars=chart.addSeries(L.CandlestickSeries,{upColor:up,downColor:down,borderVisible:false,
    wickUpColor:up,wickDownColor:down,priceLineWidth:1,priceLineStyle:L.LineStyle.Dashed});
  const trades=chart.addSeries(L.HistogramSeries,{priceScaleId:'turnover',
    priceFormat:{type:'volume'},priceLineVisible:false,lastValueVisible:false});
  trades.priceScale().applyOptions({scaleMargins:{top:0.815,bottom:0.003}});
  const marks=L.createSeriesMarkers(bars,[]);
  const scale=chart.timeScale();
  let lookup=new Map(),width=0;
  const cross=e=>onHover(lookup.get(e.time)||null);
  chart.subscribeCrosshairMove(cross);
  function reset(){
    chart.priceScale('right').applyOptions({autoScale:true});
    scale.applyOptions({barSpacing:7.5,rightOffset:5});
    scale.scrollToPosition(5,false);
    onHover(null);
  }
  function zoom(factor){
    const r=scale.getVisibleLogicalRange();
    if(!r||!lookup.size)return;
    const span=Math.max(12,Math.min(lookup.size+6,(r.to-r.from)/factor));
    scale.setVisibleLogicalRange({from:r.to-span,to:r.to});
  }
  function setData(rows,tf,decimals,eventEnd=0){
    chart.timeScale().applyOptions({tickMarkFormatter});
    const byTime=new Map(),prices=[],volumes=[];
    for(const b of rows){
      const time=b.t/1000;
      byTime.set(time,b);
      prices.push({time,open:b.o,high:b.h,low:b.l,close:b.c});
      volumes.push({time,value:b.v,color:(b.c>=b.o?up:down)+'88'});
    }
    lookup=byTime;
    marks.setMarkers([]);
    bars.applyOptions({priceFormat:{type:'price',precision:decimals,minMove:10**(-decimals)}});
    bars.setData(prices);
    trades.setData(volumes);
    const tag=(eventEnd-(tf==='1m'?60000:300000))/1000;
    if((tf==='1m'||tf==='5m')&&eventEnd&&byTime.has(tag)){
      marks.setMarkers([{time:tag,shape:'circle',color:'#b599ff',position:'aboveBar',size:1}]);
    }
    width=container.clientWidth;
    reset();
    if(rows.length<=65)scale.fitContent();
  }
  // A hidden phone tab has zero dimensions until the chart is opened.
  const observer=new ResizeObserver(()=>{
    const next=container.clientWidth;
    if(next>0&&width===0&&lookup.size)reset();
    width=next;
  });
  observer.observe(container);
  container.addEventListener('dblclick',reset);
  let lines=[];
  function study(levels,points){
    for(const line of lines)bars.removePriceLine(line);
    lines=levels.map(({price,color})=>bars.createPriceLine({price,color,lineWidth:1,
      lineStyle:L.LineStyle.Dashed,axisLabelVisible:false}));
    marks.setMarkers(points);
    const n=lookup.size,count=Math.min(n,Math.max(31,Math.round(container.clientWidth/13)));
    if(n)scale.setVisibleLogicalRange({from:n-count,to:n+3});
  }
  return {setData,study,zoom,reset,destroy(){
    observer.disconnect();container.removeEventListener('dblclick',reset);
    chart.unsubscribeCrosshairMove(cross);marks.detach();chart.remove();
  }};
};

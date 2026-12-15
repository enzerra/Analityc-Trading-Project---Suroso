// The heatmap owns its viewport. It never alters a sketch, test range or result.
function setupHeatmap(){
 const panel=$('heatPanel'),box=$('heatGraph'),canvas=$('heatCanvas'),ctx=canvas.getContext('2d');
 const cursor=$('heatCursor'),tip=$('levelTip'),input=$('heatWindow'),notice=$('heatNotice');

 const palettes={
  ocean:['#def7fb','#8bdee9','#48acd9','#3977ca','#284b9d','#0a2964'],
  iris:['#eeeafd','#c4b4fa','#9e82de','#7c56cc','#5131a1','#2b185e'],
  ember:['#ffefc8','#ffc888','#ed9453','#da5643','#a9384a','#692239']
 };

 const units=new Intl.NumberFormat('en-US',{notation:'compact',maximumFractionDigits:2,style:'currency',currency:'USD'});
 const money=v=>units.format(v);
 const colors=Object.fromEntries(Object.entries(palettes).map(([name,stops])=>{
  const ramp=Array.from({length:101},(_,i)=>{
   const pos=i/100*(stops.length-1),left=Math.min(stops.length-2,Math.floor(pos));
   const rgb=[1,3,5].map(k=>{
    const a=parseInt(stops[left].slice(k,k+2),16),b=parseInt(stops[left+1].slice(k,k+2),16);
    return Math.round(a+(b-a)*(pos-left))
   });
   return 'rgb('+rgb.join(',')+')';
  });
  return [name,ramp];
 }));
 let data,record,first=0,last=0,frame,raf=0,drag=null,pin=null,hover=null;
 let cached,loading=false,activeVenue;
 const stampLabel=stamp=>fmt(stamp)+' · '+new Date(stamp).toISOString().slice(11,16)+' UTC';
 const endpoint='coingecko.json';
 function open(){
  if(!data)loadSnapshot();
  else requestDraw()
 }
 async function loadSnapshot(){
  if(loading)return;
  loading=true;
  $('reloadHeat').disabled=true;
  $('levelSource').textContent='Loading CoinGecko snapshot…';
  if(!data){
   notice.hidden=false;notice.textContent='Loading price activity…';
   $('heatPanel').inert=true;$('depthPanel').hidden=true;$('jumpDepth').disabled=true;
  }
  try{
   const response=await fetch(endpoint,{credentials:'same-origin',cache:'no-cache',signal:AbortSignal.timeout(15000)});
   if(!response.ok)throw Error('Snapshot unavailable (HTTP '+response.status+').');
   const result=parseGecko(await response.json());
   const repeat=record&&record.stamp===result.stamp;
   if(record&&result.stamp<record.stamp)throw Error('An older snapshot was returned.');
   record=result;data=record.days;cached=null;
   $('levelSource').textContent='Snapshot · '+stampLabel(record.stamp);
   $('heatPanel').inert=false;$('depthPanel').hidden=false;$('jumpDepth').disabled=false;
   if(repeat)toast('This is the latest saved snapshot.');
   fitDays(28);renderDepth()
  }catch(error){
   $('levelSource').textContent=record?'Reload failed · '+stampLabel(record.stamp):'Snapshot unavailable';
   if(record)return toast('Could not refresh. Showing the previous snapshot.');
   notice.textContent=location.protocol==='file:'?'Open BackSketch on localhost to load the CoinGecko snapshot.':'Could not load CoinGecko data. Use the reload button above to retry.';
  }finally{loading=false;$('reloadHeat').disabled=false}
 }
 function leave(){
  drag=null;panel.classList.remove('fullHeat');
  expansionIcon();cancelAnimationFrame(raf);raf=0;release()
 }
 function fitDays(n){
  last=data.length-1;
  first=Math.max(0,last-n+1);
  update()
 }
 function pan(start){
  const diff=last-first;
  first=clamp(Math.round(start),0,data.length-1-diff);last=first+diff;
  update()
 }
 function update(){
  release();
  const length=last-first+1;
  const hasCandles=data.slice(first,last+1).every(r=>r.open!==undefined);
  const opt=$('heatStyle').querySelector('[value=candles]');
  opt.disabled=!hasCandles;
  opt.textContent=hasCandles?'1D candles':'1D candles · incomplete OHLC';
  if(!hasCandles&&value('heatStyle')==='candles'){
   $('heatStyle').value='line';toast('Switched to the hourly line. This period has incomplete OHLC.')
  }
  input.max=data.length-length;input.value=first;input.disabled=length===data.length;
  $('heatPrev').disabled=first===0;$('heatNext').disabled=last===data.length-1;
  for(const b of all('#heatPeriods button'))b.disabled=+b.dataset.val>=data.length;
  toggle('heatPeriods',length===data.length?'all':String(length));
  $('heatPercent').textContent='≥ '+value('intensity')+'%';
  panel.style.setProperty('--ramp','linear-gradient(90deg,'+palettes[value('palette')].join(',')+')');
  $('heatDates').textContent=fmt(data[first].date)+' – '+fmt(data[last].date);
  input.setAttribute('aria-valuetext',$('heatDates').textContent);
  requestDraw();
 }
 function requestDraw(){
  if(raf||$('heatmap').hidden||!data)return;
  raf=requestAnimationFrame(()=>{raf=0;draw()})
 }
 function draw(){
  const width=box.clientWidth,height=box.clientHeight;
  if(!width||!height||!data)return;
  const dpr=Math.min(window.devicePixelRatio||1,2);
  canvas.width=Math.round(width*dpr);canvas.height=Math.round(height*dpr);
  ctx.setTransform(dpr,0,0,dpr,0,0);
  const left=width<560?8:16,right=width-(width<560?62:80),top=17,bottom=height-35;
  const series=data.slice(first,last+1),count=series.length,step=(right-left)/count;
  const side=value('heatSide'),palette=colors[value('palette')];
  if(!cached||cached.side!==side)cached={side,snapshots:priceActivity(data,+side)};
  const cells=cached.snapshots.slice(first,last+1).flat();
  const peak=cells.reduce((n,c)=>Math.max(n,c.amount),0);
  const minimum=Math.max(1,Math.ceil(peak*Number(value('intensity'))/100));
  const visible=cells.filter(c=>c.amount>=minimum);
  let min=Infinity,max=-Infinity;
  for(const r of series){
   min=Math.min(min,...r.samples,r.low??r.price);max=Math.max(max,...r.samples,r.high??r.price)
  }
  for(const c of cells){min=Math.min(min,c.price);max=Math.max(max,c.price)}
  const span=Math.max(max-min,.50);
  min-=span*.09;max+=span*.09;
  const x=i=>left+(i-first+.5)*step,y=p=>top+(max-p)/(max-min)*(bottom-top);
  const pAt=b=>max-(max-min)*(b-top)/(bottom-top);
  const byDay=Array.from({length:count},()=>[]);
  const at=(a,b)=>({index:clamp(first+Math.floor((a-left)/step),first,last),price:pAt(b)});
  frame={left,right,top,bottom,x,y,at,byDay,step,peak,width,height};
  ctx.fillStyle='#fbfcfe';ctx.fillRect(0,0,width,height);
  ctx.font='480 12px Inter, Arial, sans-serif';ctx.textBaseline='middle';
  const line=(a,b,c,d,ink,size=1)=>{
   ctx.strokeStyle=ink;ctx.lineWidth=size;ctx.beginPath();ctx.moveTo(a,b);ctx.lineTo(c,d);ctx.stroke()
  };
  const overlay=value('heatStyle'),lastPrice=overlay==='candles'?series.at(-1).price:series.at(-1).samples.at(-1);
  const target=(max-min)/Math.max(4,Math.floor(height/50)),base=10**Math.floor(Math.log10(target));
  const tick=base*[1,1.5,2,2.5,3,4,5,6,8,10].find(n=>n*base>=target*.88);
  const precision=tick>=1?0:Math.min(6,Math.ceil(-Math.log10(tick))+1);
  ctx.textAlign='left';
  for(let j=0;j<30;j++){
   const p=(Math.ceil(min/tick)+j)*tick;if(p>max)break;
   const yy=Math.round(y(p))+.5;
   line(left,yy,right,yy,'#e8eef4');
   if(overlay==='none'||Math.abs(yy-y(lastPrice))>19){
    ctx.fillStyle='#536580';ctx.fillText(num(p,tick%1!==0?Math.max(1,precision):0),right+10,yy)
   }
  }
  const labels=Math.max(2,Math.min(count,Math.floor((right-left)/83)));
  for(let j=0;j<labels;j++){
   const i=Math.round(first+j*(last-first)/(labels-1));
   ctx.textAlign=j===0?'left':j===labels-1?'right':'center';ctx.fillStyle='#5c6d85';
   ctx.fillText(fmt(data[i].date,count>365?'year':'short'),x(i),height-14);
  }
  ctx.save();ctx.beginPath();ctx.rect(left,top-4,right-left,bottom-top+8);ctx.clip();
  // Paint one snapshot column at a time. Empty dates stay empty, even between identical levels.
  const strokes=Array.from({length:101},()=>[]);
  for(const cell of visible){
   strokes[Math.round(100*cell.amount/peak)].push(cell);
   byDay[cell.index-first].push(cell)
  }
  for(let k=0;k<strokes.length;k++){
   ctx.fillStyle=palette[Math.round(Math.sqrt(k/100)*100)];
   const thickness=Math.max(.85,Math.min(6,Math.abs(y(.1)-y(0))*.83));
   for(const c of strokes[k])ctx.fillRect(x(c.index)-step/2,y(c.price)-thickness/2,step+.12,thickness)
  }
  if(overlay==='candles'){
   const body=clamp(step*.62,.8,14);
   series.forEach((r,i)=>{
    const xx=x(first+i),ink=r.price>=r.open?'#cf8b05':'#182234';
    line(xx,y(r.high),xx,y(r.low),ink,clamp(step*.135,.75,1.55));
    ctx.fillStyle=ink;
    ctx.fillRect(xx-body/2,y(Math.max(r.open,r.price)),body,Math.max(1.15,Math.abs(y(r.price)-y(r.open))))
   })
  }else if(overlay==='line'){
   const points=series.flatMap((r,i)=>r.samples.map((p,j)=>[x(first+i)+step*(j/24-.5),y(p)]));
   ctx.beginPath();
   points.forEach(([a,b],i)=>ctx[i?'lineTo':'moveTo'](a,b));
   ctx.lineJoin='round';ctx.strokeStyle='#ffffffd9';ctx.lineWidth=3.7;ctx.stroke();
   ctx.strokeStyle='#1b2736';ctx.lineWidth=1.65;ctx.stroke();
   for(let i=1;i<points.length;i++){
    const [a,b]=points[i-1],[c,d]=points[i];
    if(d<b)line(a,b,c,d,'#c58208',1.3)
   }
  }
  ctx.restore();
  if(overlay!=='none'){
   const yy=y(lastPrice);
   ctx.setLineDash([4,4]);line(left,yy,right,yy,'#13203988');ctx.setLineDash([]);
   ctx.fillStyle='#162036';ctx.beginPath();ctx.roundRect(right+3,yy-11,width-right-6,22,4);ctx.fill();
   ctx.fillStyle='white';ctx.textAlign='center';ctx.fillText(num(lastPrice),(right+width)/2,yy,width-right-10)
  }
  notice.hidden=!!visible.length;
  if(!visible.length)notice.textContent='This section has no complete rolling windows. Move to later dates or shorten the lookback.';
  const cutoff=peak?minimum/peak:0;
  const ramp=Array.from({length:8},(_,i)=>palette[Math.round(100*Math.sqrt(cutoff+(1-cutoff)*i/7))]);
  panel.querySelector('.scaleStrip').style.background='linear-gradient(90deg,'+ramp.join(',')+')';
  $('heatLow').textContent=peak?minimum+'h':'—';
  $('heatHigh').textContent=peak?peak+'h':'—';
  $('heatUnits').textContent='Hourly samples';
  const missing=cached.snapshots.slice(first,last+1).filter(d=>!d.length).length;
  $('heatNote').textContent='Each band counts hourly price samples in a $0.10 range over the prior '+side+' days, including that UTC day. Darker bands indicate more observations. '+(missing?'The first '+missing+' days lack a full window. ':'')+'These bands do not measure liquidations or resting orders.';
  if(pin)inspect(pin);else if(hover)release();
 }
 function renderDepth(){
  const markets=record.markets.slice(),sort=value('sortDepth'),root=$('levelList');
  $('levelHint').textContent=markets.length+' exchanges';
  $('sortDepth').disabled=markets.length<2;
  if(!markets.length){
   root.innerHTML=blank('No SOL/USD depth available','No eligible exchange returned two-sided depth in this snapshot.');
   $('depthDetail').replaceChildren();return;
  }
  markets.sort((a,b)=>sort==='name'?a.exchange.localeCompare(b.exchange):b[sort]-a[sort]);
  const max=Math.max(...markets.flatMap(r=>[r.down,r.up]));
  const cell=(r,side)=>{
   const ratio=Math.sqrt(r[side]/max);
   const color=colors.ocean[Math.round(ratio*100)];
   return `<span class="depthAmount" style="background:${color};color:${ratio>=.6?'white':'#0b243c'}" title="$${num(r[side])}">${money(r[side])}</span>`;
  };
  root.innerHTML=`<div class="depthLabels"><b>Exchange</b><span>−2% depth</span><span>+2% depth</span></div>`+
   markets.map((r,i)=>`<button data-market="${i}" aria-pressed="false"><b title="${esc(r.exchange)}">${esc(r.exchange.replace(' by Robinhood','').replace(' Exchange',''))}</b>${cell(r,'down')}${cell(r,'up')}</button>`).join('');
  function select(i){
   const r=markets[i];activeVenue=r.id;
   for(const el of root.querySelectorAll('button'))el.setAttribute('aria-pressed',String(+el.dataset.market===i));
   $('depthDetail').innerHTML=`<strong>${esc(r.exchange)}</strong><span>SOL/USD &nbsp;$${num(r.last)}</span><span>−2% &nbsp;$${num(r.down)}</span><span>+2% &nbsp;$${num(r.up)}</span><span>${stampLabel(Date.parse(r.timestamp))}</span>`;
  }
  root.onclick=e=>{
   const b=e.target.closest('[data-market]');if(b)select(+b.dataset.market)
  };
  select(Math.max(0,markets.findIndex(r=>r.id===activeVenue)))
 }
 function release(){
  pin=hover=null;cursor.hidden=tip.hidden=true;
  canvas.setAttribute('aria-label','Daily price activity. Use arrow keys to explore, Enter to pin and Escape to release.')
 }
 function inspect(point){
  if(!frame||!point||point.index<first||point.index>last)return;
  const {x,y,byDay,peak,width,height}=frame;
  const {index,price}=point,list=byDay[index-first]||[],row=data[index];
  const near=list.reduce((best,c)=>!best||Math.abs(c.price-price)<Math.abs(best.price-price)?c:best,null);
  const hit=near&&Math.abs(y(near.price)-y(price))<=8?near:null;
  const xx=x(index),yy=y(hit?.price??price);
  hover={index,price:hit?.price??price};
  cursor.hidden=tip.hidden=false;
  cursor.style.setProperty('--x',xx+'px');cursor.style.setProperty('--y',yy+'px');
  tip.innerHTML=`<div>${fmt(row.date)} · UTC${pin?' · Pinned':''}</div>`+
   pair('Price band',hit?'$'+num(hit.price-.05)+'–'+num(hit.price+.05):'$'+num(hover.price))+
   (hit?pair('Hourly samples',String(hit.amount))+pair('Intensity',pct(hit.amount/peak*100,1)):'<div>No visible band here</div>')+
   pair('23:00 UTC','$'+num(row.samples[23]));
  tip.style.left=clamp(xx+tip.offsetWidth+22>width?xx-tip.offsetWidth-14:xx+14,4,width-tip.offsetWidth-4)+'px';
  tip.style.top=clamp(yy-45,6,height-tip.offsetHeight-6)+'px';
  if(pin)canvas.setAttribute('aria-label',tip.innerText.replace(/\n/g,' ')+'. Press Escape to release.')
 }
 function expansionIcon(){
  const full=panel.classList.contains('fullHeat'),button=$('heatExpand');
  button.innerHTML=icon(full?'close':'expand');
  button.title=full?'Exit expanded view':'Expand heatmap';
  button.setAttribute('aria-label',button.title)
 }
 function expandMap(){
  panel.classList.toggle('fullHeat');expansionIcon();requestDraw()
 }
 const position=e=>{
  const r=canvas.getBoundingClientRect();
  return frame.at(clamp(e.clientX-r.left,frame.left,frame.right),clamp(e.clientY-r.top,frame.top,frame.bottom))
 };
 canvas.onpointerdown=e=>{
  if(!frame||raf||e.button!==0)return;
  drag={x:e.clientX,origin:first,moved:false};
  canvas.setPointerCapture(e.pointerId)
 };
 canvas.onpointermove=e=>{
  if(!frame||raf)return;
  if(drag){
   const dx=drag.x-e.clientX;
   if(Math.abs(dx)>5)drag.moved=true;
   if(drag.moved)pan(drag.origin+dx/frame.step);
  }else if(!pin)inspect(position(e))
 };
 canvas.onpointerup=e=>{
  if(!drag)return;
  if(!drag.moved){if(pin)release();else{pin=position(e);inspect(pin)}}
  drag=null
 };
 canvas.onlostpointercapture=()=>{drag=null};
 canvas.onpointerleave=()=>{if(!pin&&!drag)release()};
 canvas.onkeydown=e=>{
  if(!frame||raf)return;
  if(e.key==='Enter'||e.key===' '){
   e.preventDefault();
   if(pin)release();
   else{pin=hover||{index:last,price:data[last].price};inspect(pin)}
  }
  if(!e.key.startsWith('Arrow'))return;
  e.preventDefault();
  const point=hover||{index:last,price:data[last].price};
  const index=clamp(point.index+(e.key==='ArrowLeft'?-1:e.key==='ArrowRight'?1:0),first,last);
  const candidates=frame.byDay[index-first].slice().sort((a,b)=>a.price-b.price);
  let price=point.price;
  if(e.key==='ArrowUp')price=candidates.find(c=>c.price>price+.001)?.price??price;
  if(e.key==='ArrowDown')price=candidates.reverse().find(c=>c.price<price-.001)?.price??price;
  pin={index,price};inspect(pin)
 };
 document.addEventListener('keydown',e=>{
  if(e.key!=='Escape'||$('heatmap').hidden||$('modal').open)return;
  if(pin)release();else if(panel.classList.contains('fullHeat'))expandMap()
 });
 $('heatExpand').onclick=expandMap;
 $('heatReset').onclick=()=>{
  $('heatSide').value='14';$('palette').value='ocean';$('heatStyle').value='line';$('intensity').value='0';fitDays(28)
 };
 $('intensity').oninput=update;
 $('heatStyle').onchange=$('heatSide').onchange=$('palette').onchange=update;
 segmented('heatPeriods',n=>fitDays(n==='all'?data.length:Number(n)));
 $('heatPrev').onclick=()=>pan(first-Math.ceil((last-first+1)/2));
 $('heatNext').onclick=()=>pan(first+Math.ceil((last-first+1)/2));
 input.oninput=()=>pan(+input.value);
 $('reloadHeat').onclick=loadSnapshot;
 $('sortDepth').onchange=renderDepth;
 $('jumpDepth').onclick=()=>{
  $('depthPanel').focus({preventScroll:true});
  $('depthPanel').scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth',block:'center'})
 };
 $('heatInfo').onclick=()=>modal('CoinGecko · SOL/USD',`<p>${record?'Snapshot saved '+stampLabel(record.stamp)+'. '+record.days.length+' complete UTC days from '+fmt(record.days[0].date)+' to '+fmt(record.days.at(-1).date)+'.':'No snapshot loaded.'}</p><h3>Historical price activity</h3><p>Each day shows how often CoinGecko sampled SOL/USD in each $0.10 price band during the rolling window. Every sample represents one UTC hour. The intensity filter uses a percentage of the busiest band in the visible period.</p>
 <p>Drag to pan, hover to inspect, and click to pin a day. Daily candles require six complete four-hour OHLC bars. The hourly line uses the price series.</p>
 <h3>Exchange depth</h3><p>CoinGecko reports the estimated USD cost to move the price down or up 2% at each listed exchange. This snapshot excludes stale or anomalous tickers and non-USD pairs. Select an exchange for exact values and its timestamp.</p>
 <p>Historical liquidation positions are unavailable. The heatmap runs independently of the backtest and its selected dataset.</p>
 <p>Reload reads the saved CoinGecko snapshot. This data is independent of the backtest period.</p>`);
 new ResizeObserver(requestDraw).observe(box);
 document.fonts.ready.then(()=>{if(record)requestDraw()});
 return {open,leave}
}

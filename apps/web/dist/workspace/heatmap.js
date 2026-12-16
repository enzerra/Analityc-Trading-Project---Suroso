// The detailed inspector has its own viewport. The daily layer follows the main price chart.
function setupHeatmap(chart){
 const panel=$('heatPanel'),box=$('heatGraph'),canvas=$('heatCanvas'),ctx=canvas.getContext('2d');
 const cursor=$('heatCursor'),tip=$('levelTip'),input=$('heatWindow'),notice=$('heatNotice');

 const palettes={
  graphite:['#f3f3f4','#dededf','#bcbcbf','#87878b','#515154','#18181b'],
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
 // Choose the higher contrast text for the actual interpolated color.
 const depthStyles=colors.ocean.map(bg=>{
  const [r,g,b]=bg.match(/\d+/g).map(n=>Number(n)/255).map(c=>c<=.04045?c/12.92:((c+.055)/1.055)**2.4);
  const luminance=.2126*r+.7152*g+.0722*b;
  const ink=luminance>.179?'black':'white';
  return 'background:'+bg+';color:'+ink;
 });
 const depthStyle=(amount,peak)=>depthStyles[peak>0?Math.round(100*Math.sqrt(amount/peak)):0];
 let data,record,first=0,last=0,frame,raf=0,drag=null,pin=null,hover=null;
 let cached,loading=false,activeVenue;
 const stampLabel=stamp=>fmt(stamp)+' · '+new Date(stamp).toISOString().slice(11,16)+' UTC';
 let run=null,archive=null,live=null,timer,controller,stepUSD=.1,nextCheck=0;
 const samples=[];
 const layer=$('chartHeatmap'),toggleButton=$('chartHeat');
 let overlay=false;
 function toggleOverlay(enabled){
  overlay=enabled;
  if(enabled&&!historical()){
   $('heatMode').value='test';
   showPeriod();
  }
  chart.draw();
 }
 toggleButton.onclick=()=>{
  if(remote()&&layer.hidden)openHeatmap();
  else toggleOverlay(!overlay||!historical());
 };

 // Both views count the same closes in the same USD bands, using only days up to each column.
 function activity(){
  const side=+value('heatSide');
  if(!cached||cached.side!==side)cached={side,snapshots:priceActivity(data,side,stepUSD)};
  return cached.snapshots;
 }
 function activityRamp(palette,minimum,peak){
  const cutoff=peak?minimum/peak:0;
  const ramp=Array.from({length:8},(_,i)=>palette[Math.round(100*Math.sqrt(cutoff+(1-cutoff)*i/7))]);
  return 'linear-gradient(90deg,'+ramp.join(',')+')';
 }
 function paint({first,last,x,y,left,right,top,bottom,stepX,relative}){
  const active=overlay&&historical()&&!relative&&run?.rows===chart.data;
  layer.hidden=!active;
  toggleButton.setAttribute('aria-pressed',String(active));
  toggleButton.title=active?'Hide daily price activity':remote()?'SOL/USDT liquidation heatmap · 5m':'Show daily price activity';
  toggleButton.setAttribute('aria-controls',!active&&remote()?'futuresBoard':'chartHeatmap');
  toggleButton.setAttribute('aria-label',toggleButton.title);
  if(!active)return;
  const ctx=layer.getContext('2d'),dpr=Math.min(devicePixelRatio||1,2);
  layer.width=Math.round(layer.clientWidth*dpr);
  layer.height=Math.round(layer.clientHeight*dpr);
  ctx.scale(dpr,dpr);
  ctx.beginPath();ctx.rect(left,top,right-left,bottom-top);ctx.clip();
  const snapshots=activity(),palette=colors[value('palette')];
  const thickness=clamp(Math.abs(y(stepUSD)-y(0))*.85,1,10);
  let peak=0;
  for(let i=first;i<=last;i++){
   for(const cell of snapshots[i]){
    const py=y(cell.price);
    if(py+thickness/2>=top&&py-thickness/2<=bottom)peak=Math.max(peak,cell.amount);
   }
  }
  const minimum=Math.max(1,Math.ceil(peak*Number(value('intensity'))/100));
  for(let i=first;i<=last;i++){
   const start=Math.round((x(i)-stepX/2)*dpr)/dpr;
   const end=Math.round((x(i)+stepX/2)*dpr)/dpr;
   for(const {price,amount} of snapshots[i]){
    const py=y(price);
    if(amount<minimum||py+thickness/2<top||py-thickness/2>bottom)continue;
    ctx.fillStyle=palette[Math.round(100*Math.sqrt(amount/peak))];
    ctx.fillRect(start,py-thickness/2,Math.max(1/dpr,end-start),thickness);
   }
  }
  const key=document.createElement('span');
  key.className='activityKey';
  key.title='Daily closes per $'+num(stepUSD)+' price band over the last '+value('heatSide')+' days';
  if(peak){
   const swatch=document.createElement('i');
   swatch.style.background=activityRamp(palette,minimum,peak);
   key.append(swatch,(minimum===peak?peak:minimum+'–'+peak)+(peak===1?' close · ':' closes · ')+value('heatSide')+'D');
  }else key.textContent='No full '+value('heatSide')+'D window in view';
  $('legend').append(key);
 }
 function rememberDepth(feed){
  const t=Math.max(...feed.markets.map(m=>Date.parse(m.timestamp)));
  if(feed.stale||t<=(samples.at(-1)?.t??0))return;
  samples.push({t,markets:feed.markets});
  if(samples.length>30)samples.shift();
 }
 function renderHistory(){
  const root=$('depthHistory');
  root.hidden=!run?.meta||!live||!samples.length;
  if(root.hidden)return;
  const key=value('historySide'),recent=samples.slice().reverse();
  const peak=Math.max(...recent.flatMap(s=>s.markets.map(m=>m[key])));
  const venues=[...new Map(recent.flatMap(s=>s.markets.map(m=>[m.id,m.exchange])))];
  const time=t=>new Date(t).toISOString().slice(11,16);
  const cells=venues.map(([id,name])=>'<tr><th scope="row">'+esc(name)+'</th>'+recent.map(({markets})=>{
   const m=markets.find(m=>m.id===id);
   if(!m)return '<td>—</td>';
   return '<td style="'+depthStyle(m[key],peak)+'" title="'+esc(name)+' · '+stampLabel(Date.parse(m.timestamp))+' · $'+num(m[key])+'">'+money(m[key])+'</td>';
  }).join('')+'</tr>').join('');
  $('depthTimeline').innerHTML='<table><thead><tr><th>Exchange</th>'+recent.map(s=>'<th title="'+stampLabel(s.t)+'">'+time(s.t)+' UTC</th>').join('')+'</tr></thead><tbody>'+cells+'</tbody></table>';
  $('historyLabel').textContent=samples.length===1?'First observation · New quotes appear on the left.':samples.length+' observations in this tab · Newest first';
 }
 $('historySide').onchange=renderHistory;
 const historical=()=>value('heatMode')==='test';
 const visible=()=>!!run&&!$('heatBody').closest('[hidden]')&&!document.hidden;
 function showPeriod(){
  frame=cached=null;
  const daily=historical();
  if(daily){
   data=run.rows.map(r=>({...r,samples:[r.price]}));
   const prices=data.map(r=>r.price);
   const target=(Math.max(...prices)-Math.min(...prices))/95;
   const base=10**Math.floor(Math.log10(Math.max(target,.01)));
   stepUSD=base*([1,2,5,10].find(n=>n*base>=target)||10);
  }else{
   data=archive.days;stepUSD=.1;
  }
  $('heatStyle').querySelector('[value=line]').textContent=daily?'Daily line':'Hourly line';
  const fromGecko=!daily||run.meta?.source==='coingecko';
  $('heatCredit').hidden=!fromGecko;
  $('heatOrigin').textContent=daily?(fromGecko?'Test period':sourceName(run)):'Saved snapshot';
  $('heatSourceTag').textContent=daily?'SOL/USD · '+sourceName(run):'CoinGecko · '+fmt(archive.stamp);
  if(+value('heatSide')>data.length)$('heatSide').value=data.length>=14?'14':'3';
  for(const opt of $('heatSide').options)opt.disabled=+opt.value>data.length;
  fitDays(daily?data.length:28);
 }
 function displayDepth(){
  const feed=run.meta?live:null;
  if(feed&&Date.now()-feed.stamp>300000)feed.stale=true;
  record=feed||archive;
  renderHistory();
  $('sortDepth').disabled=!record;
  $('levelSource').classList.toggle('fresh',!!feed&&!feed.stale);
  $('levelSource').textContent=feed?(feed.stale?'Last known · ':'Depth · ')+stampLabel(feed.stamp):
   record?'Saved depth · '+stampLabel(record.stamp):'Depth unavailable';
  $('depthCredit').hidden=!record;
  $('depthMode').textContent=feed&&!feed.stale?'Checks every 2 min':feed?'Refresh failed · Last known values':record?'Saved snapshot · Not live':'No recent SOL/USD quotes';
  if(record)renderDepth();
  else{
   $('levelList').innerHTML=blank('Depth unavailable','Try refreshing later.');
   $('depthDetail').replaceChildren();$('levelHint').textContent='';
  }
 }
 async function snapshot(signal){
  const response=await fetch('coingecko.json',{credentials:'same-origin',cache:'no-cache',signal});
  if(!response.ok)throw Error('Snapshot unavailable');
  return parseGecko(await response.json());
 }
 async function refresh(force=false){
  clearTimeout(timer);
  if(loading||!visible())return;
  loading=true;
  const task=controller=new AbortController();
  const signal=AbortSignal.any([task.signal,AbortSignal.timeout(15000)]);
  $('reloadHeat').disabled=true;
  try{
   if(run.meta){
    if(force||Date.now()>=nextCheck){
     const res=await fetch('depth.json',{cache:'no-store',credentials:'same-origin',signal});
     if(!res.ok)throw Error('Depth unavailable');
     const body=await res.json(),stamp=Date.parse(body.fetched_at);
     const markets=body.markets?.map(r=>({...r,total:r.down+r.up}));
     if(body.pair!=='SOL/USD'||body.source!=='coingecko'||!Number.isFinite(stamp)||!markets?.length||
       !markets.every(r=>[r.last,r.up,r.down].every(v=>Number.isFinite(v)&&v>0)&&Number.isFinite(Date.parse(r.timestamp))))throw Error('Invalid depth');
     if(!signal.aborted){
      live={markets,stamp,stale:body.stale||Date.now()-stamp>300000};
      rememberDepth(live);nextCheck=Date.now()+120000;
     }
    }
   }else if(force||!archive){
    const saved=await snapshot(signal);
    if(!signal.aborted)archive=saved;
   }
  }catch{
   if(task.signal.aborted)return;
   if(run.meta){nextCheck=Date.now()+120000;if(live)live.stale=true;}
   if(!archive&&!live){
    try{const saved=await snapshot(signal);if(!signal.aborted)archive=saved}catch{}
   }
   if(force)toast('Could not refresh. Check the timestamp before using depth.');
  }finally{
   if(controller===task){
    loading=false;$('reloadHeat').disabled=false;
    displayDepth();
    if(run.meta&&visible())timer=setTimeout(()=>refresh(),Math.max(1500,nextCheck-Date.now()+200));
   }
  }
 }
 function leave(){
  clearTimeout(timer);timer=null;controller?.abort();controller=null;loading=false;
  drag=null;panel.classList.remove('fullHeat');
  expansionIcon();cancelAnimationFrame(raf);raf=0;release()
 }
 function fold(folded){
  $('heatBody').hidden=folded;
  $('foldHeat').textContent=folded?'⌄':'⌃';
  $('foldHeat').title=folded?'Expand heatmap':'Collapse heatmap';
  $('foldHeat').setAttribute('aria-label',$('foldHeat').title);
  $('foldHeat').setAttribute('aria-expanded',String(!folded));
  $('reloadHeat').hidden=$('jumpDepth').hidden=folded;
  if(folded)leave();else if(visible()){requestDraw();refresh()}
 }
 function sync(next){
  if(next?.rows!==run?.rows){
   leave();run=next;$('heatmap').hidden=!next;
   if(!run)return;
   $('heatMode').value='test';$('heatSide').value=run.rows.length>=180?'90':'14';showPeriod();displayDepth();fold(false);
  }else{
   const changed=run!==next;
   run=next;
   if(!visible())leave();
   else{
    if(changed||!timer)requestDraw();
    if(!timer&&!loading)refresh()
   }
  }
 }
 function reveal(){if(run){fold(false);toggleOverlay(true)}}
 $('foldHeat').onclick=()=>fold(!$('heatBody').hidden);
 document.addEventListener('visibilitychange',()=>sync(run));
 $('heatMode').onchange=async()=>{
  const origin=run;
  if(!historical()&&!archive){
   $('heatMode').disabled=true;
   try{archive=await snapshot(AbortSignal.timeout(15000))}
   catch{$('heatMode').value='test';toast('Hourly snapshot unavailable.')}
   finally{$('heatMode').disabled=false}
  }
  if(origin===run){$('heatSide').value=historical()&&run.rows.length>=180?'90':'14';showPeriod()}
 };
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
  if(overlay)chart.draw();
  requestDraw();
 }
 function requestDraw(){
  if(raf||!visible()||!data)return;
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
  const cells=activity().slice(first,last+1).flat();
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
  const theme=canvasTheme();
  ctx.fillStyle=theme.heat.paper;ctx.fillRect(0,0,width,height);
  ctx.font='480 12px '+theme.font;ctx.textBaseline='middle';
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
   line(left,yy,right,yy,theme.heat.grid);
   if(overlay==='none'||Math.abs(yy-y(lastPrice))>19){
    ctx.fillStyle=theme.heat.price;ctx.fillText(num(p,tick%1!==0?Math.max(1,precision):0),right+10,yy)
   }
  }
  const labels=Math.max(2,Math.min(count,Math.floor((right-left)/83)));
  for(let j=0;j<labels;j++){
   const i=Math.round(first+j*(last-first)/(labels-1));
   ctx.textAlign=j===0?'left':j===labels-1?'right':'center';ctx.fillStyle=theme.heat.date;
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
   const thickness=Math.max(.85,Math.min(6,Math.abs(y(stepUSD)-y(0))*.83));
   for(const c of strokes[k])ctx.fillRect(x(c.index)-step/2,y(c.price)-thickness/2,step+.12,thickness)
  }
  if(overlay==='candles'){
   const body=clamp(step*.62,.8,14);
   series.forEach((r,i)=>{
    const xx=x(first+i),ink=r.price>=r.open?theme.heat.up:theme.heat.down;
    line(xx,y(r.high),xx,y(r.low),ink,clamp(step*.135,.75,1.55));
    ctx.fillStyle=ink;
    ctx.fillRect(xx-body/2,y(Math.max(r.open,r.price)),body,Math.max(1.15,Math.abs(y(r.price)-y(r.open))))
   })
  }else if(overlay==='line'){
   const points=series.flatMap((r,i)=>r.samples.map((p,j)=>[x(first+i)+step*(historical()?0:j/24-.5),y(p)]));
   ctx.beginPath();
   points.forEach(([a,b],i)=>ctx[i?'lineTo':'moveTo'](a,b));
   ctx.lineJoin='round';ctx.strokeStyle=theme.heat.halo;ctx.lineWidth=3.7;ctx.stroke();
   ctx.strokeStyle=theme.heat.ink;ctx.lineWidth=1.65;ctx.stroke();
   for(let i=1;i<points.length;i++){
    const [a,b]=points[i-1],[c,d]=points[i];
    if(d<b)line(a,b,c,d,theme.heat.rising,1.3)
   }
  }
  if(historical()){
   for(const m of run.matches){
    if(m.end<first||m.end>last)continue;
    const py=y(data[m.end].price);
    ctx.beginPath();ctx.arc(x(m.end),py,3.5,0,2*Math.PI);
    ctx.fillStyle=m.correct===null?'#8793a6':m.correct?theme.heat.correct:theme.heat.incorrect;
    ctx.fill();ctx.strokeStyle=theme.paper;ctx.lineWidth=1.3;ctx.stroke();
   }
  }
  ctx.restore();
  if(overlay!=='none'){
   const yy=y(lastPrice);
   ctx.setLineDash([4,4]);line(left,yy,right,yy,theme.heat.cross);ctx.setLineDash([]);
   ctx.fillStyle=theme.heat.label;ctx.beginPath();ctx.roundRect(right+3,yy-11,width-right-6,22,4);ctx.fill();
   ctx.fillStyle=theme.paper;ctx.textAlign='center';ctx.fillText(num(lastPrice),(right+width)/2,yy,width-right-10)
  }
  notice.hidden=!!visible.length;
  if(!visible.length)notice.textContent='This section has no complete rolling windows. Move to later dates or shorten the lookback.';
  panel.querySelector('.scaleStrip').style.background=activityRamp(palette,minimum,peak);
  const unit=historical()?'d':'h';
  $('heatLow').textContent=peak?minimum+unit:'—';
  $('heatHigh').textContent=peak?peak+unit:'—';
  $('heatUnits').textContent=historical()?'Daily closes':'Hourly samples';
  const missing=cached.snapshots.slice(first,last+1).filter(d=>!d.length).length;
  $('heatNote').textContent=historical()?
   'Darker bands show more daily closes per $'+num(stepUSD)+' across '+side+' days. Select a dot to inspect a correct (green), incorrect (red) or unresolved (gray) signal. Exchange depth is independent of this test.':
   'Each band counts hourly price samples in a $0.10 range over the prior '+side+' days, including that UTC day. Darker bands indicate more observations. '+(missing?'The first '+missing+' days lack a full window. ':'')+'These bands do not measure liquidations or resting orders.';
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
   return `<span class="depthAmount" style="${depthStyle(r[side],max)}" title="$${num(r[side])}">${money(r[side])}</span>`;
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
   pair('Price band',hit?'$'+num(hit.price-stepUSD/2)+'–'+num(hit.price+stepUSD/2):'$'+num(hover.price))+
   (hit?pair(historical()?'Daily closes':'Hourly samples',String(hit.amount))+pair('Intensity',pct(hit.amount/peak*100,1)):'<div>No visible band here</div>')+
   pair(historical()?'Close':'23:00 UTC','$'+num(row.samples.at(-1)))+
   (historical()?run.matches.filter(m=>m.end===index).map(m=>pair(directionName(m.dir),outcome(m))).join(''):'');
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
  if(!drag.moved){
   const {x,y}=frame,bounds=canvas.getBoundingClientRect();
   const hit=historical()&&run.matches.map(m=>[m,Math.hypot(x(m.end)-e.clientX+bounds.left,y(data[m.end].price)-e.clientY+bounds.top)])
    .filter(([m,d])=>m.end>=first&&m.end<=last&&d<=7).sort((a,b)=>a[1]-b[1])[0];
   if(hit){
    release();
    if(panel.classList.contains('fullHeat'))expandMap();
    if(!filtered().includes(hit[0]))filterMatches('all');
    selectMatch(hit[0]);
   }else if(pin)release();else{pin=position(e);inspect(pin)}
  }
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
  if(e.key!=='Escape'||$('heatmap').hidden||document.querySelector('dialog[open]'))return;
  if(pin)release();else if(panel.classList.contains('fullHeat'))expandMap()
 });
 $('heatExpand').onclick=expandMap;
 $('heatReset').onclick=()=>{
  $('heatSide').value=historical()&&data.length>=180?'90':data.length>=14?'14':'3';$('palette').value='graphite';$('heatStyle').value='line';$('intensity').value='0';fitDays(historical()?data.length:28)
 };
 $('intensity').oninput=update;
 $('heatStyle').onchange=$('heatSide').onchange=$('palette').onchange=update;
 segmented('heatPeriods',n=>fitDays(n==='all'?data.length:Number(n)));
 $('heatPrev').onclick=()=>pan(first-Math.ceil((last-first+1)/2));
 $('heatNext').onclick=()=>pan(first+Math.ceil((last-first+1)/2));
 input.oninput=()=>pan(+input.value);
 $('reloadHeat').onclick=()=>refresh(true);
 $('sortDepth').onchange=renderDepth;
 $('jumpDepth').onclick=()=>{
  $('depthPanel').focus({preventScroll:true});
  $('depthPanel').scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth',block:'center'})
 };
 $('heatInfo').onclick=()=>modal('Price activity',`<h3>Test period</h3><p>Each column counts daily closes in rolling price bands. Dots show test outcomes at confirmation. The hourly option uses a separate saved CoinGecko price sample.</p><h3>Market depth</h3><p>CoinGecko estimates the USD cost to move SOL/USD down or up 2% on each exchange. Select an exchange for its quote time. When connected, the workspace checks every two minutes while open. Offline data is marked as saved.</p><p>Price activity does not measure liquidations. Current depth never enters historical backtests.</p>`);
 window.addEventListener('themechange',requestDraw);
 new ResizeObserver(requestDraw).observe(box);
 document.fonts.ready.then(()=>{if(record)requestDraw()});
 return {sync,reveal,leave,paint,toggleOverlay}
}

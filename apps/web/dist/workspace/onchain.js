// Solana pool activity stays separate from the price series and the pattern score.
function setupOnchain(base) {
 const credit='<a class="credit" href="https://www.geckoterminal.com/" target="_blank" rel="noopener noreferrer">GeckoTerminal</a>';
 const usd=new Intl.NumberFormat('en-US',{style:'currency',currency:'USD',notation:'compact',maximumFractionDigits:2});
 const integer=new Intl.NumberFormat('en-US');
 const money=v=>usd.format(v);
 const multiple=v=>v.toFixed(2)+'×';
 const groupName={covered:'All covered',above:'Above median',normal:'At or below'};
 const percent=s=>s.accuracy_pct==null?'—':num(s.accuracy_pct,2)+'%';
 const count=s=>s.correct+' / '+s.evaluated;
 const dateTime=value=>fmt(value,'short')+' · '+new Date(value).toISOString().slice(11,16)+' UTC';
 let target,pool,poll,request,running,active;
 function poolStatus(message) {
  target.innerHTML=`<span></span><small>On-chain data provided by ${credit}</small>`;
  target.querySelector('span').textContent=message;
 }
 async function get(path,signal) {
  const response=await fetch(base+path,{credentials:'same-origin',cache:'no-store',
   signal:AbortSignal.any([signal,AbortSignal.timeout(25000)])});
  if(!response.ok)throw Error('Data unavailable');
  return response.json();
 }
 function renderPool() {
  if(!target||!pool)return;
  const p=pool,total=p.buys_1h+p.sells_1h;
  const buys=total?100*p.buys_1h/total:null;
  const age=Date.now()-Date.parse(p.fetched_at);
  if(age>900000){pool=null;poolStatus('Pool data unavailable. Retrying automatically.');return}
  const source='https://www.geckoterminal.com/solana/pools/'+encodeURIComponent(p.pool);
  target.innerHTML=`<div class="poolSource"><a href="${source}" target="_blank" rel="noopener noreferrer" title="Open pool on GeckoTerminal · ${esc(p.pool)}"><i class="sol" aria-hidden="true">${document.querySelector(".symbol .sol").innerHTML}</i>Orca · SOL/USDC ↗</a>
   <span>${p.stale||age>=120000?'Last update · ':''}${dateTime(p.fetched_at)}</span></div>
   <div class="poolMetrics">
    <div><span>Volume · 24h</span><strong>${money(p.volume_24h_usd)}</strong></div>
    <div><span>Liquidity</span><strong>${money(p.liquidity_usd)}</strong></div>
    <div class="poolFlow"><span>Swaps · 1h</span><strong>${integer.format(p.buys_1h)} buys <span> / </span> ${integer.format(p.sells_1h)} sells</strong>
     ${total?`<div class="poolMeter" title="${num(buys,1)}% buys by swap count"><i style="width:${buys}%"></i></div>`:''}</div>
   </div>
   <small>On-chain data provided by ${credit}</small>`;
 }
 async function loadPool() {
  if(!target||document.hidden||running)return;
  const controller=running=new AbortController();
  try {
   const data=await get('/onchain/solana',controller.signal);
   if(controller.signal.aborted)return;
   pool=data;
   renderPool();
  } catch {
   if(controller.signal.aborted||!target)return;
   if(pool){pool.stale=true;renderPool()}
   else poolStatus('Orca pool unavailable. Retrying automatically.');
  } finally {if(running===controller)running=null}
 }
 function sync(live,open,run) {
  const next=live?$('liveChain'):open?$('chainPool'):null;
  if(next!==target){
   clearInterval(poll);running?.abort();running=null;
   target=next;
   if(target){
    poolStatus('Loading Solana pool…');
    renderPool();
    if(!pool||Date.now()-Date.parse(pool.fetched_at)>120000)void loadPool();
    poll=setInterval(loadPool,120000);
   }
  }
  if(open)show(run);
  else {request?.abort();active=null}
 }
 function renderReport(root,data,onEvent,live=false) {
  const groups=['covered','above','normal'];
  const c=data.current;
  const regime=c?`Latest close · ${fmt(c.day,'short')} · ${multiple(c.ratio)} median`:'Latest closed volume unavailable';
  root.innerHTML=`<div class="chainTitle"><h3>Volume before confirmation</h3><span>${regime}</span></div>
   <div class="chainGroups" role="group" aria-label="Filter by previous daily volume">
    ${groups.map(group=>{
     const t=data[group];
     return `<button type="button" data-group="${group}" aria-pressed="false">
      <span>${groupName[group]}</span><strong>${percent(t)}</strong><small>${t.evaluated?count(t)+' correct':'No matches'}${t.evaluated>0&&t.evaluated<30?' · small sample':''}</small>
      <i><b style="width:${t.accuracy_pct??0}%"></b></i></button>`;
    }).join('')}
   </div>
   <div class="chainFoot">${live?'Powered by '+credit+' · ':''}${data.days} pool days · ${fmt(data.first_day)} – ${fmt(data.last_day)} UTC · ${data.missing} without coverage · ${data.unresolved} unresolved · ${data.in_sample} in sample</div>
   <details class="chainMethod"><summary>How this is measured</summary>
    <p>Orca SOL/USDC on Solana · CoinGecko Onchain · daily USD volume. We compare the day before each confirmation with the median of the 30 preceding UTC days. Every day is required. ${c?`On ${fmt(c.day)}, volume was ${money(c.volume_usd)} vs ${money(c.median_usd)}.`:''}</p>
    <p>All covered uses the same eligible outcomes as the two groups combined. In-sample, unresolved and missing observations are excluded. Accuracy measures direction at the chosen horizon. Fewer than 10 outcomes show counts only. Under 30 is a small sample. Overlapping patterns can share price moves.</p>
    <p>Liquidity and hourly swaps are current context only. History fetched ${dateTime(data.fetched_at)}.</p>
   </details><div class="chainEvents" id="${live?'liveChainEvents':'chainEvents'}"></div>`;
  const table=root.querySelector('.chainEvents');
  const buttons=root.querySelectorAll('[data-group]');
  function select(group){
   for(const b of buttons)b.setAttribute('aria-pressed',String(b.dataset.group===group));
   const rows=data.events.filter(e=>group==='covered'||e.condition.group===group);
   if(!rows.length){
    table.textContent=data.covered.evaluated?'No evaluated matches in this group.':'No evaluated matches with a full 31-day volume history.';
    return;
   }
   table.innerHTML=`<table><thead><tr><th>Pattern date</th><th>Prior volume</th><th>30D median</th><th>Ratio</th><th>Outcome</th></tr></thead><tbody>${rows.map((e,i)=>{
    const v=e.condition;
    return `<tr><td><button type="button" data-event="${i}" aria-label="Show match on ${esc(e.confirmation_date)}">${esc(e.confirmation_date)}</button></td>
     <td title="${esc(v.day)} UTC">${money(v.volume_usd)}</td><td>${money(v.median_usd)}</td>
     <td>${multiple(v.ratio)}</td><td class="${e.outcome==='correct'?'up':'down'}">${e.outcome==='correct'?'Correct':'Incorrect'}</td></tr>`;
   }).join('')}</tbody></table>`;
   table.onclick=e=>{
    const b=e.target.closest('[data-event]');
    if(b)onEvent(rows[Number(b.dataset.event)]);
   };
  }
  for(const button of buttons)button.onclick=()=>select(button.dataset.group);
  select('covered');
 }
 async function show(run) {
  const root=$('chainReport');
  if(run&&active===run)return;
  request?.abort();active=run;
  if(!run?.id||!run.meta){
   root.textContent=busy?'Waiting for backtest…':'Run a SOL/USD backtest to compare volume conditions.';
   return;
  }
  const controller=request=new AbortController();
  root.textContent='Matching on-chain volume to each pattern…';
  try{
   const body=await get('/backtests/'+encodeURIComponent(run.id)+'/onchain',controller.signal);
   if(controller.signal.aborted||active!==run)return;
   if(body.run_id!==run.id)throw Error('Run changed');
   renderReport(root,body.report,event=>{
    if(current!==run)return;
    const match=run.matches.find(m=>m.id===event.id);
    if(match)selectMatch(match);
   });
  }catch{
   if(controller.signal.aborted)return;
   root.innerHTML='Volume history unavailable. Your price backtest is unchanged. <button type="button" class="outline">Retry</button>';
   root.querySelector('button').onclick=()=>{active=null;show(run)};
  }
 }
 function annotate(card,report) {
  const line=document.createElement('p');
  line.className='chainSignal';
  const c=report?.current;
  if(!c)line.textContent='On-chain history unavailable';
  else{
   const t=report[c.group];
   const same=t.evaluated?count(t)+' correct'+(t.accuracy_pct==null?'': ' ('+percent(t)+')'):'No matches with this volume';
   line.textContent=`Orca · ${multiple(c.ratio)} median volume`;
   const sub=document.createElement('span');
   sub.textContent=groupName[c.group]+' · '+same+(t.evaluated>0&&t.evaluated<30?' · small sample':'');
   line.append(sub);
   line.title=fmt(c.day)+' UTC · '+money(c.volume_usd)+' vs '+money(c.median_usd)+' over the prior 30 days';
  }
  card.append(line);
 }
 function snapshot(result,openMatch){
  const report=result.recommendation.onchain;
  if(report)renderReport($('liveChainResult'),report,e=>openMatch(e.confirmation_date),true);
 }
 return {sync,show,annotate,snapshot};
}

// A point becomes observable on its evaluation date. Group simultaneous outcomes
// before measuring accuracy, even when both directions confirm on the same day.
function accuracySeries(report,first,eligible){
 const days=new Map(),matches=[];
 for(const m of report.matches){
  if(eligible&&!eligible.has(report.rows[m.end].date))continue;
  const index=m.end+report.horizon;
  if(m.correct===null){if(m.end>=first)matches.push(m);continue}
  if(index<first)continue;
  matches.push(m);
  const bucket=days.get(index)||[0,0];
  bucket[0]+=Number(m.correct);bucket[1]++;
  days.set(index,bucket);
 }
 let right=0,n=0;
 const points=Array.from(days.keys()).sort((a,b)=>a-b).map(i=>{
  const [wins,count]=days.get(i);
  right+=wins;n+=count;
  return [i,100*right/n,n];
 });
 return {matches,points,stats:summarize(matches)};
}

function setupComparison(){
 const box=$('comparison'),button=$('compareMethods');
 const colors=['var(--plot-up,#00896c)','var(--trace-2,#2463df)','var(--trace-3,#923dcc)','var(--trace-4,#ca5322)','var(--trace-5,#bb3362)','var(--trace-6,#27788f)','var(--trace-7,#766230)','var(--trace-8,#415074)','var(--trace-9,#874655)'];
 let emphasis=-1;
 let anchor,choices=[],picks=[],reports=[],direction,controller,common=null,shared=false,periodDays=0;
 const sides=d=>['up','down'].filter(s=>d==='both'||d===s);
 const keyOf=r=>r.kind==='custom'?'saved-'+r.editing:r.kind;
 const label=c=>c.entry?c.entry.name+' · v'+c.entry.version:c.label;
 const supports=(c,d)=>!c.entry||sides(d).every(k=>c.entry.draft[k].points.length>=3);
 const stage=$('compareOutput');
 function present(active=!$('dockCompare').hidden){
  const visible=active&&!box.hidden&&stage.childElementCount>0;
  stage.hidden=!visible;
  stage.closest('.workGrid').classList.toggle('comparing',visible);
  $('historicalTools').inert=visible;
 }
 function close(){
  stage.replaceChildren();present(false);
  controller?.abort();controller=null;box.hidden=true;box.replaceChildren();
  button.setAttribute('aria-expanded','false');
 }
 function sync(run){
  if(anchor===run)return;
  close();anchor=run;choices=[];reports=[];picks=[];common=null;
 }
 function open(){
  if(!anchor)return;
  choices=Array.from($('pattern').options).filter(o=>!o.disabled&&o.value!=='custom')
   .map(o=>({key:o.value,label:o.textContent}));
  const seen=new Set();
  for(const entry of versions){
   if(seen.has(entry.id))continue;
   seen.add(entry.id);choices.push({key:'saved-'+entry.id,entry});
  }
  direction=anchor.patterns.length===2?'both':anchor.patterns[0].dir;
  const valid=choices.filter(c=>supports(c,direction));
  const base=valid.find(c=>c.key===keyOf(anchor))||valid[0];
  picks=[base,valid.find(c=>c!==base)].filter(Boolean);
  box.hidden=false;button.setAttribute('aria-expanded','true');
  box.innerHTML='<div class="between compareTitle"><div><h2>Compare methods</h2><p id="compareConfig"></p></div><button class="icon" id="closeCompare" aria-label="Close comparison">'+icon('close')+'</button></div>'+
   '<div id="compareEditor"></div><div id="compareDetails"></div>';
  $('closeCompare').onclick=()=>{showDock('results');$('showResults').focus()};
  periodDays=0;shared=false;
  edit();
 }
 function describeRange(first){
  $('compareConfig').textContent='SOL/USD · '+fmt(anchor.rows[first].date)+' – '+fmt(anchor.rows.at(-1).date)+' · '+anchor.horizon+'d horizon · '+anchor.move+'% min. move · '+sourceName(anchor);
 }
 function edit(){
  controller?.abort();controller=null;
  stage.replaceChildren();$('compareDetails').replaceChildren();present(false);
  describeRange(0);
  $('compareEditor').innerHTML=`<div class="between chooseSides"><b>Select 2–9 methods</b>
    <select id="compareDir" aria-label="Comparison direction">${['both','up','down'].map(d=>'<option value="'+d+'" '+(direction===d?'selected':'')+'>'+directionName(d)+'</option>').join('')}</select></div>
    <div class="compareChoices">${choices.map((c,i)=>{
     const ok=supports(c,direction);
     const info=c.entry?['up','down'].filter(d=>c.entry.draft[d].points.length).map(directionName).join(' + ')+' · Saved':builtins[c.key]?.rule?'OHLC rule':'Match ≥ '+anchor.threshold+'/100';
     return '<label><input type="checkbox" value="'+i+'" '+(picks.includes(c)?'checked ':'')+(ok?'':'disabled')+'><span>'+esc(label(c))+'<small>'+info+'</small></span></label>';
    }).join('')}</div>
    <div class="between compareFoot"><span id="pickHint"></span><button id="runComparison" class="btn primary">Run comparison</button></div>
    <div role="status" id="compareStatus"></div>`;
  const boxes=all('.compareChoices input');
  function update(){
   picks=boxes.filter(b=>b.checked).map(b=>choices[b.value])
    .sort((a,b)=>Number(b.key===keyOf(anchor))-Number(a.key===keyOf(anchor)));
   for(const b of boxes)b.disabled=!supports(choices[b.value],direction)||(!b.checked&&picks.length>=9);
   $('pickHint').textContent=picks.length+' selected · Saved sketches must support the selected direction.';
   $('runComparison').disabled=picks.length<2;
  }
  $('compareDir').onchange=e=>{
   direction=e.target.value;picks=picks.filter(c=>supports(c,direction));edit();
  };
  boxes.forEach(b=>b.onchange=update);
  update();$('runComparison').onclick=runAll;
 }
 function build(c){
  const entry=c.entry,kind=entry?'custom':c.key;
  const patterns=sides(direction).map(dir=>({dir,points:entry?clone(entry.draft[dir].points):templatePoints(kind,dir)}));
  if(entry&&patterns.some(p=>p.points.at(-1)[0]>=anchor.rows.length))throw Error('Choose a longer period for '+entry.name+'.');
  return {kind,rule:builtins[kind]?.rule,editing:entry?.id,editingVersion:entry?.version,
   slots:entry?.slots,patterns,dir:direction,name:entry?.name||c.label,rows:anchor.rows,meta:anchor.meta,
   threshold:anchor.threshold,horizon:anchor.horizon,move:anchor.move};
 }
 async function runAll(){
  const task=controller=new AbortController(),signal=task.signal,output=[];
  const status=$('compareStatus'),editor=$('compareEditor');
  editor.inert=true;common=null;shared=false;
  try{
   for(const c of picks){
    status.textContent='Testing '+(output.length+1)+' of '+picks.length+' · '+label(c);
    const spec=build(c);
    const reuse=c.key===keyOf(anchor)&&spec.editingVersion===(c.entry?anchor.editingVersion:undefined)&&
     anchor.patterns.length===spec.patterns.length&&spec.patterns.every(p=>anchor.patterns.some(q=>q.dir===p.dir));
    const result=reuse?anchor:spec.meta?await api.run(spec,spec.editing||builtins[c.key].id,signal):await localReport(spec,signal);
    if(signal.aborted)return;
    if(spec.meta&&(result.hash!==anchor.hash||result.engine!==anchor.engine))throw Error('Market data or engine changed. Rerun the main test.');
    output.push({...spec,...result});
   }
   if(anchor.meta&&picks.every(c=>!c.entry)){
    const dates=await api.shared(output,signal);
    if(signal.aborted)return;
    common=new Set(dates);
   }
   emphasis=-1;reports=output;editor.replaceChildren();draw();
   $('dockBody').scrollTop=0;
   if(!stage.hidden)stage.scrollIntoView({block:'nearest'});
  }catch(e){
   if(!signal.aborted)status.textContent=e.message;
  }finally{editor.inert=false}
 }
 function draw(){
  const n=anchor.rows.length,end=anchor.rows.at(-1).date;
  const cutoff=periodDays<=0?end.slice(0,4)+'-01-01':
   new Date(Date.parse(end)-(periodDays-1)*86400000).toISOString().slice(0,10);
  const first=periodDays?anchor.rows.findIndex(row=>row.date>=cutoff):0;
  describeRange(first);
  const series=reports.map(r=>accuracySeries(r,first,shared?common:null));
  const target=$('compareOutput');
  target.innerHTML=`<div class="between compareHead"><div><b>Directional accuracy</b> · ${directionName(direction)}</div>
   <div class="row">${common?'<label><input type="checkbox" id="sharedDays" '+(shared?'checked':'')+'> Shared dates</label>':''}
   <button class="outline" id="editComparison">Edit methods</button></div></div>
   <div class="methodCards">${series.map(({stats:t},i)=>`<button type="button" style="--trace:${colors[i]}" data-series="${i}" aria-pressed="${emphasis===i}" title="Highlight this method on the chart"><span class="methodTitle"><i></i>${esc(label(picks[i]))}</span><strong>${pct(t.accuracy,1)}</strong><span>${t.evaluated?t.correct+' / '+t.evaluated+' correct':'None evaluated'}</span></button>`).join('')}</div>
   <div id="compareGraph" tabindex="0" role="img" aria-label="Running accuracy by evaluation date. Use left and right arrows to inspect."></div>
   <div class="between comparePeriods"><span>${fmt(anchor.rows[first].date)} – ${fmt(anchor.rows.at(-1).date)}</span>
    <div class="row">${[[7,'1W'],[30,'1M'],[90,'3M'],[180,'6M'],[-1,'YTD'],[365,'1Y'],[0,'All']].filter(([d])=>d<n).map(([d,l])=>'<button data-window="'+d+'" aria-pressed="'+(d===periodDays)+'">'+l+'</button>').join('')}</div></div>
   `;
  present();
  $('compareDetails').innerHTML=`<p class="compareExplain">Each line shows correct calls divided by evaluated signals in this range. ${shared?'Only confirmation dates eligible for every method are included.':'Each method uses all its own signals.'} ${picks.some(c=>c.entry)?'Saved sketches may include in-sample matches. ':''}Small samples can be misleading. Accuracy measures direction only.</p>
   <div class="table compareTable">${thead(['Method','Evaluated','Correct','Incorrect','Unresolved','Accuracy'])}
    ${series.map(({stats:t},i)=>'<tr>'+td(['<span style="--trace:'+colors[i]+'"><i></i>'+esc(label(picks[i]))+'</span>',t.evaluated,t.correct,t.incorrect,t.unresolved,pct(t.accuracy,1)])+'</tr>').join('')}</tbody></table></div>`;
  $('editComparison').onclick=()=>{edit();$('compareDir').focus()};
  $('closeCompare').onclick=()=>{showDock('results');$('showResults').focus()};
  if(common)$('sharedDays').onchange=e=>{shared=e.target.checked;draw()};
  for(const b of all('[data-window]'))b.onclick=()=>{periodDays=+b.dataset.window;draw()};
  for(const b of all('.methodCards button'))b.onclick=()=>{
   const index=+b.dataset.series;
   emphasis=emphasis===index?-1:index;
   all('.methodCards button').forEach((el,i)=>el.setAttribute('aria-pressed',String(i===emphasis)));
   renderGraph(series,first,n-1);
  };
  renderGraph(series,first,n-1);
 }
 function renderGraph(series,first,last){
  const graph=$('compareGraph');
  const w=Math.max(250,graph.clientWidth),h=Math.max(140,graph.clientHeight),left=10,right=w-52,
   x=i=>left+(i-first)/Math.max(1,last-first)*(right-left),y=v=>h-32-(h-49)*v/100;
  let svg='';
  for(const v of [0,25,50,75,100])svg+=poly([[left,y(v)],[right,y(v)]],'var(--plot-grid)',1)+txt(w-2,y(v)+4,v+'%','end');
  const ticks=Math.min(last-first+1,Math.max(2,Math.min(7,Math.floor(w/106))));
  for(let j=0;j<ticks;j++){
   const i=Math.round(first+(last-first)*j/Math.max(1,ticks-1));
   svg+=txt(x(i),h-8,fmt(anchor.rows[i].date,last-first>270?'year':'short'),j===0?'start':j===ticks-1?'end':'middle');
  }
  const order=series.map((_,i)=>i).sort((a,b)=>Number(a===emphasis)-Number(b===emphasis));
  order.forEach(i=>{
   const {points}=series[i];
   if(!points.length)return;
   const path=points.map(([d,v],k)=>(k?'H'+x(d)+'V':'M'+x(d)+' ')+y(v)).join('')+'H'+right;
   svg+='<g opacity="'+(emphasis<0||emphasis===i?1:.16)+'"><path d="'+path+'" stroke="'+colors[i]+'" stroke-width="2.4" fill="none" stroke-linejoin="round"/>'+circle(right,y(points.at(-1)[1]),3.8,colors[i])+'</g>';
  });
  graph.innerHTML='<svg viewBox="0 0 '+w+' '+h+'" aria-hidden="true">'+svg+'<path id="compareCursor" stroke="var(--plot-dash,#758299)" stroke-dasharray="3 3"/></svg><div id="compareTip" hidden></div>'+
   (series.every(s=>!s.points.length)?'<b class="noEvaluations">No evaluated signals in this range</b>':'');
  let dayIndex=last;
  const tip=$('compareTip'),cursor=$('compareCursor');
  function inspect(i){
   dayIndex=clamp(i,first,last);
   const xx=x(dayIndex);cursor.setAttribute('d','M'+xx+' 12V'+(h-31));
   tip.hidden=false;
   tip.innerHTML='<strong>'+fmt(anchor.rows[dayIndex].date)+'</strong>'+series.map(({points},j)=>{
    const p=points.findLast(([d])=>d<=dayIndex);
    return pair(esc(label(picks[j])),p?pct(p[1],1):'—');
   }).join('');
   tip.style.left=clamp(xx>w/2?xx-tip.offsetWidth-12:xx+12,0,w-tip.offsetWidth)+'px';
   graph.setAttribute('aria-label',tip.innerText);
  }
  graph.onpointermove=e=>inspect(Math.round(first+(e.clientX-graph.getBoundingClientRect().left-left)/(right-left)*(last-first)));
  graph.onblur=graph.onpointerleave=()=>{tip.hidden=true;cursor.setAttribute('d','')};
  graph.onkeydown=e=>{
   if(e.key==='Escape')graph.onblur();
   if(['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();e.stopPropagation();inspect(dayIndex+(e.key==='ArrowRight'?1:-1))}
  };
 }
 new ResizeObserver(()=>{
  if(stage.hidden||!reports.length||!$('compareGraph'))return;
  const svg=$('compareGraph').querySelector('svg')?.viewBox.baseVal;
  const graph=$('compareGraph');
  if(!svg||svg.width!==Math.max(250,graph.clientWidth)||svg.height!==Math.max(140,graph.clientHeight))draw();
 }).observe(stage);
 function reveal(){if(box.hidden)open()}
 return {close,sync,reveal,present};
}

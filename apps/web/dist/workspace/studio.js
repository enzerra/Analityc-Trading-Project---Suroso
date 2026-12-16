// Product views share the existing page state. Called after lab.js has initialized.
let catalogScope='all', activeReport=null, reportSide='all';
let sortMatches={key:'end',direction:-1};
const runSide=r=>r.patterns.length===2?'Both directions':directionName(r.patterns[0].dir);
const patternName=(run,side)=>run.kind==='custom'?run.name:methods[run.kind][side==='up'?0:1];
const runName=r=>r.patterns.length===1?patternName(r,r.patterns[0].dir):r.name;
const sourceName=r=>r.meta?(r.meta.source==='coingecko'?'CoinGecko':String(r.meta.source))+' · API':r.source;
const sourceCredit=r=>r.meta?.source==='coingecko'
 ?'<a class="credit" href="https://www.coingecko.com/" target="_blank" rel="noopener noreferrer">Price data by CoinGecko</a>'
 :esc(sourceName(r));
const displayTime=t=>t?new Date(t).toLocaleString('en-US',{month:'short',day:'numeric',hour:'2-digit',minute:'2-digit'}):'';

// The art is an illustration of the template, never market OHLC.
function templateArt(kind,side,points=null){
 if(ruleMethods[kind]){
  const values=ruleMethods[kind].at(-1);
  points=values.map((p,i)=>[i,side==='up'?p:1-p]);
 }
 points??=builtins[kind]?.[side];
 const up=side==='up',color=up?'var(--plot-up,#00876e)':'var(--plot-down,#d34450)';
 if(points&&points.length<2)return '';
 const levels=points?normalize(points.map(p=>p[1])):shapes[kind].map(p=>up?p:1-p);
 if(!levels||levels.length<2)return '';
 const path=levels.map((v,i)=>[22+244*(points?points[i][0]/points.at(-1)[0]:i/(levels.length-1)),104-68*v+(up?4:-4)]);
 const [lastX,lastY]=path.at(-1),endY=clamp(lastY+(up?-43:43),11,129);
 const reference=(kind==='double'||kind==='head')?poly([[9,path[kind==='double'?Math.floor(path.length/2):2][1]],[311,path[kind==='double'?Math.floor(path.length/2):2][1]]],'var(--plot-dash,#b3b3b5)',1,'stroke-dasharray="4 4"'):'';
 const arrow=poly([[lastX,lastY],[301,endY]],color,2.4,'stroke-dasharray="4 5"');
 const angle=Math.atan2(endY-lastY,301-lastX);
 const head=poly([angle-.65,0,angle+.65].map((a,i)=>i===1?[301,endY]:[301-10*Math.cos(a),endY-10*Math.sin(a)]),color,2.4);
 return `<svg viewBox="0 0 320 140" class="templateArt" aria-hidden="true">
  ${reference}${poly(path,'var(--plot-line,#19191b)',2.5)}${path.length>=3?arrow+head:''}
  ${path.length<=40?path.map(([x,y])=>circle(x,y,4,'var(--paper)','stroke="var(--plot-line,#19191b)" stroke-width="2.2"')).join(''):''}
 </svg>`;
}
// Reuse the library artwork with relative day offsets. The dashed projection is illustrative.
function draftCheck(points){
 const span=points.length?points.at(-1)[0]-points[0][0]:0;
 if(points.length<3)return 'Add '+(3-points.length)+(points.length===2?' more pivot':' more pivots');
 if(span<minSpan())return 'Extend to at least '+minSpan()+' days';
 if(!normalize(points.map(p=>p[1])))return 'Use two different prices';
 if(span>=rows.length)return 'Select a longer period';
 return '';
}
function renderSketch(){
 const {points}=activeDraft(),count=points.length,dir=directionName(side),warning=draftCheck(points);
 const relative=points.map(([i,p])=>[i-points[0][0],p]);
 const days=relative.at(-1)?.[0]||0;
 const art=templateArt('',side,relative);
 const other=side==='up'?'down':'up',paired=!draftCheck(draft[other].points);
 const reminder=paired?directionName(other)+' is ready.':draft[other].points.length?'Finish or clear your '+directionName(other).toLowerCase()+' sketch.':'Add a '+directionName(other).toLowerCase()+' sketch for combined accuracy.';
 $('summary').innerHTML=`<div class="sketchPreview">
  <div class="art">${art||`<div class="placeholder">${icon('draw')}<span>${count?'Keep drawing':'Mark your first pivot'}</span></div>`}</div>
  <div class="sketchData">
   <div class="between"><strong>${dir} sketch</strong><span class="${side}">${side==='up'?'↗ Up':'↘ Down'}</span></div>
   ${pair('Pivots',count)}${pair('Duration',days+(days===1?' day':' days'))}
   <div class="sketchStatus ${warning?'':'up'}">${warning||'✓ Shape ready'}</div>
   <p>${reminder}</p>
  </div>
 </div>`;
 const heading=`<div class="between"><h2>${dir} pivots</h2><button class="textAction" id="openPivots">${count?'Edit pivots':'Enter dates and prices'}</button></div>`;
 const sheet=$('draftSheet');
 sheet.innerHTML=heading+(count?
  '<div class="table">'+thead(['Pivot','Preview date','Price (USD)','Day','Change'])+
   points.map(([index,price],i)=>{
    const change=i?(price/points[i-1][1]-1)*100:null;
    return '<tr>'+td([i+1,rows[index]?fmt(rows[index].date):'Outside range',num(price),relative[i][0],
     `<span class="${cls(change)}">${i?signed(change):'—'}</span>`])+'</tr>';
   }).join('')+'</tbody></table></div>':
  `<div class="drawHelp">${[['D','Draw pivots'],['P','Set prediction'],['H','Pan chart'],['F','Fit chart']].map(([key,name])=>`<span><kbd>${key}</kbd>${name}</span>`).join('')}</div>`);
 $('openPivots').onclick=editPoints;
}
function tile(kind,side,more){
 const info=methods[kind],i=side==='up'?0:1;
 return `<button class="tile" data-kind="${kind}" data-dir="${side}">
  <span class="art">${templateArt(kind,side)}</span>
  <span class="desc">
   <strong>${info[i]}</strong>
   <span class="strategyStatus" data-status="${strategyStatus(kind)}">${strategyStatus(kind)}</span>
   ${more?`<span class="explain">${info[i+2]}</span><span class="tileFoot">${builtins[kind]?.rule?'OHLC rule':templatePoints(kind,side).at(-1)[0]+'d template'} <b>Test pattern ${icon('arrow')}</b></span>`:icon('arrow')}
  </span></button>`;
}
function library(){
 toggle('librarySide',librarySide);
 const q=value('strategyQuery').toLowerCase().trim();
 const matches=name=>name.toLowerCase().includes(q);
 const builtinsVisible=catalogScope!=='saved';
 const savedVisible=catalogScope!=='builtin';
 for(const b of all('[data-scope]')){
  b.classList.toggle('on',b.dataset.scope===catalogScope);
  b.setAttribute('aria-pressed',String(b.dataset.scope===catalogScope));
 }
 $('builtinsHead').hidden=$('library').hidden=!builtinsVisible;
 $('savedHead').hidden=$('saved').hidden=!savedVisible;
 const cards=Object.keys(methods).filter(k=>(!remote()||builtins[k])&&matches(methods[k][librarySide==='up'?0:1])).sort(betaFirst);
 $('library').innerHTML=cards.map(k=>tile(k,librarySide,true)).join('')||blank('No templates found','Try the other direction or a different name.');
 $('saved').innerHTML=versions.map((v,i)=>{
  if(!matches(v.name))return '';
  const dirs=['up','down'].filter(d=>v.draft[d].points.length);
  const art=dirs.map(d=>templateArt('',d,v.draft[d].points)).join('');
  return `<article class="versionRow">
   <div class="art">${art}</div>
   <div><h3>${esc(v.name)} <small>v${v.version}</small></h3><p>${dirs.map(directionName).join(' + ')}${v.updated?' · '+displayTime(v.updated):''}</p></div>
   <div class="row"><button class="outline" data-open="${i}">Open &amp; edit</button>
   <button class="icon" aria-label="Manage ${esc(v.name)} version ${v.version}" data-manage="${i}">${icon('more')}</button></div>
  </article>`;
 }).join('')||(q?blank('No saved strategies found','Try a different name.'):
  `<div class="startHere">${icon('draw')}<div><b>Save a pattern for later</b><p>Draw both directions or start with one. Changes are versioned when you save.</p></div><button data-do="draw" class="outline">Draw a pattern</button></div>`);
}
function manageVersion(i){
 const entry=versions[i];
 if(!entry)return;
 const local=!remote();
 modal('Manage strategy',`<p>${esc(entry.name)} · v${entry.version}</p>
  <div class="versionActions">
   <button id="makeCopy" class="outline">Duplicate as draft</button>
   ${local?'<button id="renameVersion" class="outline">Rename version</button><button class="outline down" id="deleteVersion">Delete version</button>':'<p>Server versions are managed by your team. You can edit a copy here.</p>'}
  </div>`);
 $('makeCopy').onclick=()=>{
  $('modal').close();
  protectDraft(()=>{
   if(!rangeValid)setPeriod(preferredPeriod());
   initMethod('custom','both',entry);
   editing=editingVersion=null;unsaved=true;
   $('strategyName').value=entry.name.slice(0,37)+' (copy)';
   sync();selectSide('setup');go('workspace');
  });
 };
 if(!local)return;
 const commit=(next,message)=>{
  try{
   localStorage.setItem(userStorageKey('backsketch.strategies'),JSON.stringify(next));
  }catch{return toast('Could not update browser storage.')}
  if(editing===entry.id&&editingVersion===entry.version){
   if(!next[i]||next[i].id!==entry.id||next[i].version!==entry.version){
    editingVersion=null;unsaved=true;sync();
   }else if(!unsaved)$('strategyName').value=next[i].name;
  }
  versions=next;library();$('modal').close();toast(message)
 };
 $('renameVersion').onclick=()=>{
  modal('Rename version',`<form id="renameForm"><label for="newName">Strategy name</label>
   <input id="newName" required maxlength="44" value="${esc(entry.name)}"><button class="btn primary">Save name</button></form>`);
  $('newName').select();
  $('renameForm').onsubmit=e=>{
   e.preventDefault();const name=value('newName').trim();
   if(!name)return toast('Enter a name.');
   commit(versions.map(v=>v===entry?{...v,name,updated:Date.now()}:v),'Version renamed');
  };
 };
 $('deleteVersion').onclick=()=>{
  modal('Delete this version?',`<p>${esc(entry.name)} · v${entry.version} will be removed from this browser. Previous runs stay in this tab.</p>
   <div class="versionActions"><button class="outline" id="cancelRemove">Cancel</button><button class="outline down" id="removeNow">Delete version</button></div>`);
  $('cancelRemove').onclick=()=>$('modal').close();
  $('removeNow').onclick=()=>commit(versions.filter(v=>v!==entry),'Version deleted');
 };
}
function stacked(t){
 return `<div class="stacked" aria-hidden="true"><i style="flex:${t.correct}"></i><i style="flex:${t.incorrect}"></i><i style="flex:${t.unresolved}"></i></div>`;
}
function directionBars(run){
 return run.patterns.map(({dir})=>{
  const group=run[dir];
  const ratio=group.evaluated?group.correct+' / '+group.evaluated:'—';
  return `<div class="dirStat"><span>${directionName(dir)}</span>
   <span class="meter" aria-hidden="true"><i style="width:${group.accuracy||0}%"></i></span>
   <small title="Correct / evaluated">${ratio}</small><b>${pct(group.accuracy,1)}</b></div>`;
 }).join('');
}
function outcomeList(t,interactive=false){
 const items=[['right','Correct',t.correct],['wrong','Incorrect',t.incorrect],['unknown','Unresolved',t.unresolved]];
 return `<div class="outcomeList">${items.map(([key,label,count])=>{
  if(!interactive)return pair('<i></i>'+label,count);
  return `<button class="between" data-outcome="${key}" aria-pressed="false" aria-controls="table" aria-label="Filter by ${label.toLowerCase()} matches, ${count}" ${count?'':'disabled'}>
   <span><i></i>${label}</span><span>${count}</span></button>`;
 }).join('')}</div>`;
}
const marketSide=dir=>dir==='up'?'bullish':'bearish';
const gapLabel=value=>value===null?'—':(value>0?'+':'')+num(value,2)+' pp';
const sampleNote=n=>n===0?'No evaluated matches':n<10?'Very small sample':n<30?'Small sample':'';
function marketRates(r,side='all'){
 if(!r.market)return '';
 const body=r.patterns.filter(p=>side==='all'||p.dir===side).map(({dir})=>{
  const t=r[dir],base=r.market.baseline[marketSide(dir)],gap=base.difference_pp;
  return `<div class="rateLine" data-direction="${dir}">
   <span>${directionName(dir)} <small>${t.correct}/${t.evaluated}</small></span>
   <b>${pct(t.accuracy)}</b><span title="${base.hits} of ${base.days} eligible days">${pct(base.rate_pct)}</span>
   <b class="${cls(gap)}">${gapLabel(gap)}</b></div>`;
 }).join('');
 return `<div class="marketRates"><div class="rateLine rateLabels"><span>Direction</span><span>Pattern</span><span>SOL baseline</span><span>Difference</span></div>${body}</div>`;
}
function yearDirection(dir,group){
 const {baseline:base,accuracy_pct:accuracy,correct,evaluated,unresolved}=group;
 const gap=base.difference_pp,note=sampleNote(evaluated);
 const rate=(label,percent,hits,total)=>`<span class="annualRate"><span>${label}</span>
  <i aria-hidden="true"><i style="width:${percent??0}%"></i></i>
  <span>${num(hits,0)} / ${num(total,0)}</span><b>${pct(percent)}</b></span>`;
 return `<span class="yearDirection">
  <span class="yearSide">${directionName(dir)}<b class="${cls(gap)}">${gapLabel(gap)}</b></span>
  ${rate('Pattern',accuracy,correct,evaluated)}
  ${rate('SOL',base.rate_pct,base.hits,base.days)}
  <small>${[note,unresolved+' unresolved'].filter(Boolean).join(' · ')}</small>
 </span>`;
}
function performanceByYear(r){
 if(!r.market)return '';
 const years=r.market.years.slice().reverse().map(({year,partial,directions})=>{
  const hasEvents=r.patterns.some(({dir})=>directions[marketSide(dir)].found);
  return `<button type="button" data-market-year="${year}" aria-pressed="false" ${hasEvents?'':'disabled'}>
   <span class="yearLabel">${year}${partial?'<small>Partial</small>':''}</span>
   ${r.patterns.map(({dir})=>yearDirection(dir,directions[marketSide(dir)])).join('')}
   ${hasEvents?icon('arrow'):''}
  </button>`;
 }).join('');
 const counts=r.patterns.map(({dir})=>{
  const {hits,days}=r.market.baseline[marketSide(dir)];
  return directionName(dir)+' '+num(hits,0)+' / '+num(days,0);
 }).join(' · ');
 return `<details id="yearPerformance"><summary>Performance by year</summary>
  <div class="yearHelp"><p>Select a year to filter matches by confirmation date (UTC).</p>
   <details><summary>How to read this</summary>
    <p>The SOL baseline uses all days with enough prior history and a close ${r.horizon} days later, including days with a pattern. Both rates use the same minimum move (${num(r.move,1)}%).</p>
    <p>Full-period baseline · ${counts}. The difference is measured in percentage points (pp) before rounding.</p>
    <p>Partial marks years with missing dates or a shorter date range. Unresolved matches are excluded from accuracy. Overlapping windows can share the same price moves.</p>
   </details>
  </div>
  <div class="annualRows ${r.patterns.length===1?'single':''}">${years}</div></details>`;
}
function scoreBlock(r){
 const {total:t,patterns}=r;
 const title=patterns.length===2?'Combined':directionName(patterns[0].dir);
 return `<div class="resultStrip">
   <div class="accuracy">
    <div class="scoreValue">${pct(t.accuracy,1)}</div>
    <div><strong>${title} accuracy · ${r.horizon}d</strong><div class="scoreSub">${t.evaluated?t.correct+' correct · '+t.evaluated+' evaluated':'No evaluated matches'}</div></div>
   </div>
   ${outcomeList(t,true)}
   ${r.market?marketRates(r):'<div class="directionStats">'+directionBars(r)+'</div>'}
  </div>`;
}
function summaryNotes(r){
 const t=r.total,notes=new Set();
 if(!t.found)notes.add(r.rule?'No matches. Try a longer period.':'No matches. Try lowering similarity.');
 else if(!t.evaluated)notes.add('No matches with enough future data. Try a shorter horizon or a longer period.');
 else if(r.market){
  if(r.patterns.length===2&&sampleNote(r.up.evaluated)===sampleNote(r.down.evaluated)){
   if(sampleNote(r.up.evaluated))notes.add(sampleNote(r.up.evaluated)+' in both directions');
  }else for(const {dir} of r.patterns){
   const note=sampleNote(r[dir].evaluated);
   if(note)notes.add((r.patterns.length>1?directionName(dir)+' · ':'')+note);
  }
 }else if(t.evaluated<30)notes.add('Small sample');
 else if(r.warnings?.includes('LOW_SAMPLE_SIZE'))notes.add('Small sample in one direction');
 if(r.kind==='custom')notes.add('May include in-sample matches.');
 if(r.patterns.length===1)notes.add('Combined accuracy needs both directions.');
 if(r.warnings?.includes('DIRECTION_CONFLICT'))notes.add('Some dates have opposing signals.');
 if(r.market?.overlaps)notes.add('Some pattern windows overlap.');
 const experimental=r.warnings?.includes('EXPERIMENTAL_ENGINE');
 return `<div class="testNotes">${[...notes].map(note=>'<p>'+note+'</p>').join('')}
  <div>${r.engine?'Engine '+esc(r.engine)+(experimental?' · Experimental':''):esc(r.source)}</div>
  ${t.found?'<button class="textAction jumpResults" id="inspectFirst">Inspect matches '+icon('arrow')+'</button>':''}</div>`;
}

// Reports are always derived from one immutable run and one direction selection.
const binLabels=['<−10','−10…−5','−5…0','0','0…5','5…10','>10'];
const binDescriptions=['Below −10%','−10% to under −5%','−5% to under 0%','Exactly 0%','Over 0% to 5%','Over 5% to 10%','Above 10%'];
function moveBin(n){
 if(n===null)return -1;
 return n<-10?0:n<-5?1:n<0?2:n===0?3:n<=5?4:n<=10?5:6;
}
function reportStats(run,list,t){
 const years=new Map(), bins=Array(7).fill(0);
 const moves=list.filter(m=>m.change!==null);
 for(const m of list){
  const year=run.rows[m.end].date.slice(0,4);
  if(!years.has(year))years.set(year,[]);
  years.get(year).push(m);
  if(m.change!==null)bins[moveBin(m.change)]++;
 }
 const peak=Math.max(...bins,1);
 const yearStats=[...years].sort(([a],[b])=>b.localeCompare(a)).map(([year,matches])=>{
  const group=summarize(matches);
  return `<div class="yearRow"><b>${year}</b><div>${stacked(group)}</div><span>${group.correct} / ${group.evaluated}</span><b>${pct(group.accuracy,1)}</b></div>`;
 }).join('');
 const histogram=bins.map((count,i)=>{
  const contents=`<strong>${count}</strong><i style="height:${count*88/peak}px"></i><span>${esc(binLabels[i])}</span>`;
  const title=binDescriptions[i]+' · '+count+(count===1?' match':' matches');
  return count?`<button type="button" data-bin="${i}" aria-controls="reportMatches" aria-pressed="false" title="${title}" aria-label="Show ${title}">${contents}</button>`:`<div>${contents}</div>`;
 }).join('');
 return `<div class="reportGrid">
  <div class="reportOverview"><h3>Directional accuracy</h3><strong>${pct(t.accuracy,2)}</strong>
  <p>${t.correct} correct out of ${t.evaluated} evaluated</p>${stacked(t)}${outcomeList(t)}</div>
  <div><h3>Price change after ${run.horizon} days</h3><p>${moves.length} evaluated · Select a bar to inspect matches (%)</p>
   ${moves.length?'<div class="histogram">'+histogram+'</div>':'<p>No evaluated matches in this selection.</p>'}</div>
  <div><h3>Accuracy by year</h3><p>Correct / evaluated by confirmation year</p>
   <div class="yearTable">${yearStats||'No matches in this selection.'}</div></div>
 </div>`;
}
function enableReportMatches(run,list){
 const tray=$('reportMatches'),toggleList=$('toggleMatches');
 if(!list.length)return;
 let selection=null,shown=[];
 function show(bin){
  selection=bin;
  const visible=bin!==null;
  tray.hidden=!visible;
  toggleList.setAttribute('aria-expanded',String(visible));
  toggleList.textContent=visible?'Hide matches':'View matches ('+list.length+')';
  for(const b of all('#report [data-bin]'))b.setAttribute('aria-pressed',String(+b.dataset.bin===bin));
  if(!visible){tray.replaceChildren();return}
  shown=bin==='all'?list:list.filter(m=>moveBin(m.change)===bin);
  const label=bin==='all'?'All price changes':binDescriptions[bin];
  tray.innerHTML=`<div class="between"><h3>${label} · ${shown.length} ${shown.length===1?'match':'matches'}</h3>
    ${bin==='all'?'':'<button class="textAction" data-all>Show all</button>'}</div>
    <div class="table" role="region" aria-label="Historical matches" tabindex="0">`+
    thead(['Confirmation','Pattern','Direction','Similarity','Change','Outcome','Replay'])+
    shown.map((m,i)=>{
     const status=m.correct===null?'':m.correct?'up':'down';
     const date=fmt(run.rows[m.end].date);
     return '<tr>'+td([
      `<button data-inspect="${i}" aria-label="Inspect ${date} in workspace">${date}</button>`,
      esc(patternName(run,m.dir)),`<span class="${m.dir}">${directionName(m.dir)}</span>`,run.rule?'Rule':shapeScore(m.score),
      `<span class="${cls(m.change)}">${signed(m.change)}</span>`,
      `<span class="badge ${status}">${outcome(m)}</span>`,
      `<button class="icon" data-play="${i}" aria-label="Replay ${date}" title="Replay pattern">${icon('play')}</button>`
     ])+'</tr>';
    }).join('')+'</tbody></table></div>';
  tray.scrollIntoView({block:'nearest'});
 }
 for(const b of all('#report [data-bin]'))b.onclick=()=>show(selection===+b.dataset.bin?null:+b.dataset.bin);
 toggleList.onclick=()=>show(selection===null?'all':null);
 tray.onclick=e=>{
  const target=e.target.closest('button');if(!target)return;
  const {play,inspect,all}=target.dataset;
  if(play!==undefined)replay(run,shown[play]);
  if(all!==undefined){show('all');tray.querySelector('.table').focus({preventScroll:true})}
  if(inspect!==undefined){
   const match=shown[inspect];
   protectDraft(()=>{
    restore(runs.indexOf(run));
    $('filter').value=reportSide;table();
    requestAnimationFrame(()=>{if(current===run)selectMatch(match)});
   })
  }
 };
}
function renderReport(){
 const r=activeReport;
 if(!r){$('report').replaceChildren();return}
 const both=r.patterns.length===2;
 const group=reportSide==='all'?r.total:r[reportSide];
 const list=r.matches.filter(m=>reportSide==='all'||m.dir===reportSide);
 const first=r.rows[0].date,last=r.rows.at(-1).date;
 $('report').innerHTML=`<div class="reportHead">
  <div><div class="microLabel">${r===runs[0]?'Latest run':'Selected run'} · ${sourceCredit(r)}</div>
   <h2>${esc(runName(r))}</h2><p>${fmt(first)} – ${fmt(last)} · ${r.rule?"OHLC rule":r.threshold+"/100 minimum match"} · ${r.horizon}d horizon · ${r.move}% minimum move</p>
  </div>
  ${both?`<div class="seg" id="reportSide" role="group" aria-label="Report direction">
   <button data-val="all">Both</button><button data-val="up">Bullish</button><button data-val="down">Bearish</button>
  </div>`:`<strong class="${r.patterns[0].dir}">${runSide(r)}</strong>`}
 </div>${marketRates(r,reportSide)}${reportStats(r,list,group)}
 <div id="reportMatches" hidden></div>
 <div class="between reportBottom"><p>${group.evaluated<30?'Small sample. ':''}${!both?'Combined accuracy needs both directions. ':''}Matches can overlap. Accuracy measures direction, not profit.${r.kind==='custom'?' Matches may be in-sample.':''}</p>
 <div class="row">
  ${list.length?`<button class="outline" id="toggleMatches" aria-controls="reportMatches" aria-expanded="false">View matches (${list.length})</button>`:''}
  <button class="textAction" id="reportOpen">Open in workspace ${icon('arrow')}</button></div></div>`;
 enableReportMatches(r,list);
 if(both){
  toggle('reportSide',reportSide);
  segmented('reportSide',key=>{
   reportSide=key;renderReport();
   $('reportSide').querySelector('[data-val="'+key+'"]').focus({preventScroll:true});
  });
 }
 $('reportOpen').onclick=()=>protectDraft(()=>{
  restore(runs.indexOf(r));
  $('filter').value=reportSide;fit();table();
 });
}
function historyRows(){
 const q=value('runQuery').trim().toLowerCase();
 const list=runs.map((r,i)=>({r,i})).filter(({r})=>(runName(r)+' '+runSide(r)).toLowerCase().includes(q));
 if(!list.length){$('history').innerHTML=blank('No runs found','Try a different name or direction.');return}
 $('history').innerHTML=thead(['Strategy','Accuracy','Report','Evaluated','Source','Test period','Similarity','Horizon','Min. move','Matches'])+
 list.map(({r,i})=>`<tr data-history="${i}" class="${activeReport===r?'selected':''}">`+td([
  `<button>${esc(runName(r))}</button><div class="sub">${runSide(r)}${r.kind==='custom'&&r.editingVersion?' · v'+r.editingVersion:''}</div>`,
  pct(r.total.accuracy),`<button class="outline" data-report="${i}">Review</button>`,
  r.total.evaluated,esc(sourceName(r)),fmt(r.rows[0].date)+' – '+fmt(r.rows.at(-1).date),r.rule?'Rule':r.threshold+'/100',r.horizon+'d',r.move+'%',r.total.found
 ])+'</tr>').join('')+'</tbody></table>';
}
function historyView(){
 $('runHeading').hidden=!runs.length;
 if(!runs.length){
  activeReport=null;$('report').replaceChildren();
  $('history').innerHTML=`<div class="emptyHistory"><div class="art">${templateArt('double','up')}</div>
   <h2>No backtests yet</h2><p>Test a pattern to see your matches, accuracy and price changes here.</p>
   <button class="btn primary" data-kind="double" data-dir="both">Test double bottom / top ${icon('arrow')}</button>
   <button class="textAction" data-do="draw">Draw a pattern</button></div>`;
  return;
 }
 if(!runs.includes(activeReport)){activeReport=runs[0];reportSide='all'}
 renderReport();historyRows();
}
function sortableHead(labels){
 const keys=['end','start','dir','score','change','correct'];
 return '<table><thead><tr>'+labels.map((name,i)=>{
  const key=keys[i],active=key===sortMatches.key;
  const order=sortMatches.direction===1?'ascending':'descending';
  return `<th aria-sort="${active?order:'none'}"><button data-sort="${key}">${name}<span aria-hidden="true">${active?(sortMatches.direction===1?'↑':'↓'):'↕'}</span></button></th>`;
 }).join('')+'</tr></thead><tbody>';
}
function orderMatches(matches){
 const {key,direction}=sortMatches;
 return matches.sort((a,b)=>{
  const left=a[key],right=b[key];
  if(left===right)return b.end-a.end;
  if(left===null||right===null)return left===null?1:-1;
  return direction*(left>right?1:-1)
 });
}
function setupStudio(){
 $('catalogTabs').onclick=e=>{
  const tab=e.target.closest('[data-scope]');if(tab){catalogScope=tab.dataset.scope;library()}
 };
 $('saved').onclick=e=>{
  const b=e.target.closest('[data-manage]');if(b)manageVersion(+b.dataset.manage)
 };
 $('strategyQuery').oninput=library;
 $('runQuery').oninput=historyRows;
 $('history').onclick=e=>{
  const b=e.target.closest('[data-report]');if(!b)return;
  e.stopPropagation();
  activeReport=runs[+b.dataset.report];reportSide='all';
  renderReport();historyRows();$('report').scrollIntoView({block:'start'})
 };
 $('table').onclick=e=>{
  const b=e.target.closest('[data-sort]');if(!b)return;
  const key=b.dataset.sort;
  sortMatches={key,direction:sortMatches.key===key?-sortMatches.direction:-1};
  table();$('table').scrollTop=0;
  if(selected)inspector(selected);
  $('table').querySelector('[data-sort="'+key+'"]').focus({preventScroll:true})
 };
 const bindings={h:'pan',d:'draw',p:'predict'};
 for(const [key,tool] of Object.entries(bindings)){
  const b=document.querySelector('.rail [data-tool="'+tool+'"]');
  b.title+=' ('+key.toUpperCase()+')';b.setAttribute('aria-keyshortcuts',key);
 }
 document.addEventListener('keydown',e=>{
  if(e.defaultPrevented||e.repeat||e.ctrlKey||e.metaKey||e.altKey||document.querySelector('dialog[open]')||workspaceMode==='live'||!$('futuresBoard').hidden||!ready||
   e.target.matches('input,select,textarea,[contenteditable]'))return;
  const key=e.key.toLowerCase();
  if(Object.hasOwn(bindings,key)){setTool(bindings[key]);return}
  if(key==='f')fit(true);
  if(selected&&['arrowright','arrowleft'].includes(key)){
   e.preventDefault();
   $('inspector').querySelector(key==='arrowright'?'[data-step="1"]':'[data-step="-1"]').click();
  }
 });
 $('fit').title='Fit chart (F)';
}

// Replay uses only an existing match. Recompute the y-axis from revealed prices.
function replay(run,match){
 const {start,end,dir}=match;
 const endIndex=Math.min(run.rows.length-1,end+run.horizon);
 const series=run.rows.slice(start,endIndex+1);
 const confirm=end-start,last=series.length-1,candles=series[0].open!==undefined;
 let frame=0,timer=null;
 const dialog=$('modal');
 modal('Pattern replay',`<div class="replayIntro"><div class="microLabel">SOL/USD · 1D · ${sourceCredit(run)}</div><h3>${esc(patternName(run,dir))} · ${directionName(dir)}</h3></div>
 <div class="replayTop"><strong id="replayPrice"></strong><span id="replayDate"></span><b id="replayState"></b></div>
 <svg id="replayChart" role="img" aria-label="Price path up to the selected replay date"></svg>
 <label class="scrubber"><input id="replayPosition" aria-label="Replay day" type="range" min="0" max="${last}" step="1" value="0"></label>
 <div class="between replayDates"><span>${fmt(series[0].date)}</span><span>${fmt(series[last].date)}</span></div>
 <div class="replayControls">
  <button id="replayPlay" class="btn primary"></button>
  <button id="replayJump" class="outline">Confirmation</button>
  <select id="replaySpeed" aria-label="Replay speed"><option value="0.5">0.5×</option><option value="1" selected>1×</option><option value="2">2×</option><option value="4">4×</option></select>
 </div><p id="replayNote" role="status"></p>`);
 const svg=$('replayChart'),position=$('replayPosition'),play=$('replayPlay');
 function paint(){
  const w=svg.clientWidth,h=svg.clientHeight;
  if(w<100||!h)return;
  const visible=series.slice(0,frame+1),prices=visible.map(r=>r.price);
  const first=series[0].price,latest=prices.at(-1);
  const lo=Math.min(...visible.map(r=>r.low??r.price)),hi=Math.max(...visible.map(r=>r.high??r.price)),span=Math.max(first*.025,hi-lo);
  const step=(w-83)/(last+1);
  const x=i=>10+step*(i+.5);
  const y=p=>h/2-(p-(lo+hi)/2)/span*(h-70);
  const line=prices.map((p,i)=>[x(i),y(p)]);
  const ink='var(--plot-line,#161d2a)',dirColor=dir==='up'?green:red;
  let plot='';
  for(let i=-2;i<=2;i++){
   const p=(lo+hi)/2+span*i/4;
   plot+=poly([[10,y(p)],[w-73,y(p)]],'var(--plot-grid,#e9e9ea)',1)+txt(w-4,y(p)+4,num(p),'end');
  }
  if(frame>=confirm){
   plot+=rect(x(confirm),8,x(frame)-x(confirm),h-16,'var(--plot-highlight,#f5f5f6)','opacity=".65"')+confirmationBand(x(confirm),step,23,h-8);
   plot+=poly([[x(confirm),8],[x(confirm),h-8]],ink,1,'stroke-dasharray="4 4"');
   plot+=txt(x(confirm)+(x(confirm)>w/2?-5:5),18,'Signal',x(confirm)>w/2?'end':'start',ink);
  }
  if(candles){
   plot+=candleSeries(visible,x,y,step);
  }else{
  if(line.length>1)plot+=poly(line.slice(0,confirm+1),dirColor,2.6);
  if(frame>confirm)plot+=poly(line.slice(confirm),chartInk,2.6);
  if(frame>=confirm)plot+=circle(x(confirm),y(prices[confirm]),4,ink);
  plot+=circle(x(frame),y(latest),8,chartInk,'opacity=".14"')+circle(x(frame),y(latest),4.6,chartInk,'stroke="var(--paper)" stroke-width="2"');
  }
  svg.innerHTML=plot;
  $('replayPrice').textContent='$'+num(latest);
  $('replayDate').textContent=fmt(series[frame].date)+' · UTC';
  const state=$('replayState');
  state.className=frame===last&&match.correct!==null?(match.correct?'up':'down'):'';
  state.textContent=frame===last?outcome(match):frame<confirm?'Forming':frame===confirm?'Confirmed':'Day '+(frame-confirm);
  position.value=frame;
  position.setAttribute('aria-valuetext',fmt(series[frame].date));
  play.innerHTML=timer?'Pause':frame===last?icon('reset')+'Replay':icon('play')+(frame===confirm?'Reveal outcome':'Play');
  const note=frame===last?(match.change===null?'This period ends before day '+run.horizon+'. The match is excluded from accuracy.':
    signed(match.change)+' after '+run.horizon+' days. The '+directionName(dir).toLowerCase()+' call was '+outcome(match).toLowerCase()+' at a '+run.move+'% minimum move.'):
   frame===confirm?'The pattern is confirmed. Reveal the next price moves to test the call.':
   frame<confirm?'Playback pauses at confirmation. Later prices are hidden.':
   signed((latest/series[confirm].price-1)*100)+' since confirmation. Evaluation horizon · '+run.horizon+' days.';
  if($('replayNote').textContent!==note)$('replayNote').textContent=note;
 }
 function stop(){clearTimeout(timer);timer=null}
 function jump(i){stop();frame=i;paint()}
 function tick(){
  if(!dialog.open||!svg.isConnected)return stop();
  frame++;
  if(frame===last||frame===confirm)stop();
  else schedule();
  paint()
 }
 function schedule(){timer=setTimeout(tick,clamp(3800/(frame<confirm?confirm:last-confirm),38,340)/Number(value('replaySpeed')))}
 play.onclick=()=>{
  if(timer)stop();
  else{if(frame===last)frame=0;schedule()}
  paint();
 };
 position.oninput=()=>jump(+position.value);
 $('replayJump').onclick=()=>jump(confirm);
 const observer=new ResizeObserver(paint);observer.observe(svg);
 dialog.addEventListener('close',()=>{stop();observer.disconnect()},{once:true});
 paint();
 if(!matchMedia('(prefers-reduced-motion: reduce)').matches)play.click();
}

// Xemem v1, served by the same FastAPI origin. No credentials or provider keys in client config.
const XememAPI = (() => {
 const rulePairs={
  support_bounce:'resistance_rejection',resistance_breakout:'support_breakdown',
  bullish_retest:'bearish_retest',ascending_triangle:'descending_triangle',triple_bottom:'triple_top',
  bullish_engulfing:'bearish_engulfing',bullish_pin_bar:'bearish_pin_bar'
 };
 const sideName = {up:'bullish',down:'bearish'};
 const localSide = {bullish:'up',bearish:'down'};
 const id = value => {
  if(typeof value!=='string'||!/^[-a-zA-Z0-9_]+$/.test(value)) throw Error('Invalid resource ID.');
  return value;
 };
 function requireData(condition,message='Unexpected API response. Check the server contract.'){
  if(!condition) throw Error(message);
 }
 function parseMarket(body){
  const meta=body, rows=body.bars;
  requireData(meta?.coin_id==='solana' && meta.currency==='usd' && meta.resolution==='1d'
   && meta.price_kind==='ohlc_close' && typeof meta.source==='string'
   && meta.source.trim() && /^[a-f0-9]{64}$/.test(meta.dataset_hash)
   && Number.isFinite(Date.parse(meta.fetched_at)) && Array.isArray(rows),
   'Expected a dated SOL/USD daily dataset with source and snapshot metadata.');
  requireData(rows.length>=6,'Insufficient data. At least six daily prices are needed.');
  requireData(rows[0].date===meta.coverage?.actual_start && rows.at(-1).date===meta.coverage?.actual_end,
   'Coverage does not match the returned dates.');
  const positive=v=>Number.isFinite(v)&&v>0;
  return rows.map((row,i)=>{
   const date=row.date,t=Date.parse(date);
   requireData(Number.isFinite(t)&&dateStr(t)===date && t+day<=Date.now() &&
    (!i||t-Date.parse(rows[i-1].date)===day) &&
    ['coin_id','currency','resolution','source'].every(k=>row[k]===undefined||row[k]===meta[k]),
    'Invalid market data. Check UTC dates, gaps, asset and currency.');
   const price=row.close;
   requireData(positive(price)&&row.price===price,'Invalid daily close.');
   const {open,high,low}=row;
   requireData([open,high,low].every(positive)&&high>=Math.max(open,price)&&low<=Math.min(open,price),'Invalid OHLC values.');
   return {date,price,open,high,low};
  });
 }
 function payload(side,obj,version=0){
  return {expected_version:version,duration_days:obj.points.at(-1)[0],
   points:obj.points.map(([t,p])=>({t,p})),prediction:{direction:side},
   source_start:obj.startDate,source_end:obj.endDate};
 }
 function decodeStrategy(entry){
  const draft={up:{points:[],arrow:null},down:{points:[],arrow:null}};
  const slots={};
  requireData(typeof entry.name==='string'&&entry.patterns);
  for(const [key,pattern] of Object.entries(entry.patterns)){
   if(!pattern)continue;
   requireData(key===pattern.direction&&Number.isInteger(pattern.version)&&pattern.version>0);
   const {points,direction,duration_days}=pattern,side=localSide[direction];
   requireData(['up','down'].includes(side)&&!draft[side].points.length&&pattern.prediction?.direction===side
    && Array.isArray(points)&&points.length>=3&&points[0].t===0&&points.at(-1).t===duration_days&&duration_days>=2
    && points.every(({t,p},i)=>Number.isSafeInteger(t)&&(!i||t>points[i-1].t)&&Number.isFinite(p)&&p>0)
    && new Set(points.map(pt=>pt.p)).size>1,'Invalid saved pattern.');
   slots[side]=pattern.version;
   draft[side]={points:points.map(({t,p})=>[t,p]),arrow:null,startDate:pattern.source_start,endDate:pattern.source_end};
  }
  requireData(Object.keys(slots).length);
  return {id:id(entry.id),version:versionLabel(slots),slots,name:entry.name,draft,remote:true};
 }
 function versionLabel(slots){
  return ['up','down'].map(s=>slots[s]).filter(Boolean).join(' / v');
 }
 function config(run,strategyId){
  return {strategy_id:id(strategyId),coin_id:'solana',start_date:run.rows[0].date,
   end_date:run.rows.at(-1).date,timeframe:'1d',directions:run.patterns.map(t=>sideName[t.dir]),
   horizon_days:run.horizon,similarity_threshold:run.threshold,min_move_pct:run.move,expected_dataset_hash:run.meta.dataset_hash};
 }
 function decodeMatch(m,run,index){
  const dir=localSide[m.direction],start=index.get(m.start_date),end=index.get(m.confirmation_date);
  const at=run.rows[end+run.horizon], unresolved=m.outcome==='unresolved';
  requireData(run.patterns.some(p=>p.dir===dir) && start>=0 && end>=start &&
   (run.rule ? m.score===null && m.evidence?.rule===run.rule[dir] :
    end>start && Number.isFinite(m.score)&&m.score>=run.threshold-1e-8&&m.score<=100) &&
   m.confirmation_price===run.rows[end].price &&
   (unresolved ? !at&&m.evaluation_price==null&&m.return_pct==null :
    at&&m.evaluation_date===at.date&&m.evaluation_price===at.price&&Number.isFinite(m.return_pct)
    && ['correct','incorrect'].includes(m.outcome)),
   'A result does not match the selected dates, prices or direction. Reload the dataset.');
  if(!unresolved){
   const change=100*(at.price/run.rows[end].price-1);
   const correct=dir==='up'?change>run.move+1e-10:change< -run.move-1e-10;
   requireData(Math.abs(change-m.return_pct)<.0051 && correct===(m.outcome==='correct'),
    'The reported outcome does not agree with the prices or minimum move.');
  }
  return {id:id(m.id),start,end,dir,score:m.score,change:unresolved?null:m.return_pct,
   correct:unresolved?null:m.outcome==='correct'};
 }
 function decodeMarket(summary,matches,run){
  const {baseline,yearly_performance:years,overlap_pairs:overlaps}=summary;
  if(!baseline&&!years)return null;
  const check=ok=>requireData(ok,'Market comparison does not match this backtest.');
  const count=n=>Number.isSafeInteger(n)&&n>=0;
  const agrees=(value,exact)=>exact===null?value===null:Number.isFinite(value)&&Math.abs(value-exact)<.00501;
  const first=Number(run.rows[0].date.slice(0,4)),last=Number(run.rows.at(-1).date.slice(0,4));
  check(baseline&&count(overlaps)&&Array.isArray(years)&&years.length===last-first+1);
  function verify(base,stats){
   check(base&&count(base.hits)&&count(base.days)&&base.hits<=base.days&&base.days<=run.rows.length);
   const rate=base.days?100*base.hits/base.days:null;
   check(agrees(base.rate_pct,rate)&&agrees(base.difference_pp,
    stats.evaluated&&rate!==null?100*stats.correct/stats.evaluated-rate:null));
  }
  for(const {dir} of run.patterns){
   const side=sideName[dir],total=baseline[side];
   verify(total,summary[side]);
   let hits=0,days=0;
   years.forEach((entry,i)=>{
    check(entry.year===first+i&&typeof entry.partial==='boolean');
    const group=entry.directions?.[side];
    const actual=summarize(matches.filter(m=>m.dir===dir&&run.rows[m.end].date.startsWith(String(entry.year))));
    check(group&&['found','evaluated','correct','incorrect','unresolved'].every(k=>group[k]===actual[k])
     &&agrees(group.accuracy_pct,actual.accuracy));
    verify(group.baseline,group);
    hits+=group.baseline.hits;days+=group.baseline.days;
   });
   check(total.days===days&&total.hits===hits);
  }
  return {baseline,years,overlaps};
 }
 function decodeReport(body,items,run){
  requireData(body.dataset_hash===run.meta.dataset_hash,'Market snapshot changed. Reload data before comparing results.');
  const index=new Map(run.rows.map((r,i)=>[r.date,i]));
  const matches=items.map(m=>decodeMatch(m,run,index)).sort((a,b)=>b.end-a.end);
  requireData(new Set(matches.map(m=>m.id)).size===matches.length &&
   new Set(matches.map(m=>m.dir+'-'+m.end)).size===matches.length,'Duplicate matches.');
  function group(side){
   const actual=summarize(side?matches.filter(m=>m.dir===side):matches);
   const expected=body.summary?.[side?sideName[side]:'overall'];
   if(side?!run.patterns.some(p=>p.dir===side):run.patterns.length===1) return actual;
   requireData(expected && ['found','evaluated','correct','incorrect','unresolved'].every(k=>expected[k]===actual[k])
    && (actual.accuracy===null?expected.accuracy_pct===null:Number.isFinite(expected.accuracy_pct)&&Math.abs(expected.accuracy_pct-actual.accuracy)<.006),
    'Summary and match totals differ. Check the dataset and pagination.');
   return {...actual,accuracy:expected.accuracy_pct};
  }
  return {id:id(body.id),engine:body.engine_version,hash:body.dataset_hash,matches,total:group(),up:group('up'),down:group('down'),
   market:decodeMarket(body.summary,matches,run),
   warnings:Array.isArray(body.warnings)?body.warnings.map(String):[]};
 }
 function connect(base){
  const root=base.replace(/\/+$/,'');
  // Retry a lost response with the same key, including a partially saved pair.
  const pending=new Map();
  function operation(path,data){
   const signature=JSON.stringify([path,data]);
   if(!pending.has(signature))pending.set(signature,crypto.randomUUID());
   return {key:pending.get(signature),finish:()=>pending.delete(signature)};
  }
  async function request(path,signal,method='GET',data,key){
   const timeout=AbortSignal.timeout(path.startsWith('/market/')?70000:40000);
   const headers=data?{'Content-Type':'application/json'}:{};
   if(key)headers['Idempotency-Key']=key;
   let response;
   try{
    response=await fetch(root+path,{method,signal:signal?AbortSignal.any([signal,timeout]):timeout,
     credentials:'include',headers,body:data?JSON.stringify(data):undefined});
    if(response.status===401 && document.querySelector('meta[name="xemem-user"]'))location.replace(location.href);
   }catch(e){
    if(signal?.aborted) throw e;
    throw Error(timeout.aborted?'The request timed out. Try again.':'Cannot reach the Xemem API. Check your connection.');
   }
   const body=await response.json().catch(()=>null);
   if(!response.ok){
    const errors={401:'Session expired. Reload the workspace to start a new session.',403:'Access denied.',
     404:'Resource not found.',409:'The saved data changed. Reload before trying again.',
     422:'Check your dates, strategy and input values.',429:'Too many requests. Try again later.',
     502:'CoinGecko history is unavailable. Check the server’s Pro API key or use simulated data.',
     503:'Service temporarily unavailable. Try again shortly.'};
    const codes={VERSION_CONFLICT:'This strategy changed in another tab. Reload the latest version before editing.',
     DATASET_CHANGED:'Market prices changed. Reload the market data before testing.',
     INSUFFICIENT_DATA:'Not enough daily prices for this period. Try a longer range.'};
    throw Error(codes[body?.error?.code]||errors[response.status]||'The server could not complete this request.');
   }
   requireData(body);
   if(path==='/coins'&&response.headers.get('X-BackSketch-Market')==='unconfigured'){
    return {...body,unconfigured:true};
   }
   if(path==='/coins'&&response.headers.get('X-Xemem-Market')==='refresh'){
    return {...body,refresh:true};
   }
   return body;
  }
  async function pages(path,signal){
   const items=[];
   let total;
   for(let page=1;;page++){
    const result=await request(path+'?page='+page+'&page_size=100',signal);
    total??=result.total_items;
    requireData(result.page===page && Number.isSafeInteger(total) && total>=0 && total===result.total_items &&
     Array.isArray(result.items) && result.items.length===Math.min(result.page_size,total-items.length) &&
     (total===0||result.items.length>0),'The result list changed. Please retry.');
    items.push(...result.items);
    if(items.length===total)return items;
   }
  }
  function market(start,end,signal){
   return request('/market/solana?'+new URLSearchParams({start,end}),signal);
  }
  async function snapshot(run,signal){
   const start=run.rows[0].date,end=run.rows.at(-1).date;
   if(start===run.meta.actual_start&&end===run.meta.actual_end)return run.meta;
   // FastAPI hashes coverage as well as bars. Verify the slice against the chart.
   const subset=await market(start,end,signal);
   const rows=parseMarket(subset);
   requireData(rows.length===run.rows.length&&rows.every((bar,i)=>
    Object.keys(bar).every(k=>bar[k]===run.rows[i][k])),
    'Prices changed in this period. Reload market data before testing.');
   return { ...run.meta,dataset_hash:subset.dataset_hash,actual_start:start,actual_end:end };
  }
  return {
   async load(signal){
    // /coins sets the HttpOnly session required by /strategies.
    const coins=await request('/coins',signal);
    if(coins.unconfigured)return {unconfigured:true};
    const asset=coins.items.find(c=>c.coin_id==='solana'&&c.currency==='usd'&&c.resolution==='1d');
    requireData(asset,'SOL/USD coverage is unavailable.');
    // An empty cache uses the server's latest four completed UTC years.
    let prices;
    if(asset.coverage?.actual_end){
     const end=asset.coverage.actual_end,first=new Date(Date.parse(end)+day);
     first.setUTCFullYear(first.getUTCFullYear()-4);
     const start=[asset.coverage.actual_start,dateStr(first)].sort().at(-1);
     // After UTC midnight, prefer the new close once the provider has published it.
     const cached=()=>market(start,end,signal);
     prices=coins.refresh?request('/market/solana',signal).catch(error=>{
      if(signal?.aborted)throw error;
      return cached();
     }):cached();
    }else prices=request('/market/solana',signal);
    const [response,entries]=await Promise.all([prices,pages('/strategies',signal)]);
    const builtins={},versions=[];
    function preset(entry){
     const preset={id:id(entry.id)};
     for(const [direction,pattern] of Object.entries(entry.patterns)){
      const points=pattern.points;
      requireData(points.length>=3&&points[0].t===0&&points.at(-1).t===pattern.duration_days&&
       points.every(({t,p},i)=>Number.isInteger(t)&&(!i||t>points[i-1].t)&&Number.isFinite(p)),
       'Invalid server template.');
      preset[localSide[direction]]=points.map(({t,p})=>[t,p]);
     }
     return preset;
    }
    for(const entry of entries){
     const {bullish,bearish}=entry.patterns;
     if(entry.type==='builtin'&&bullish?.match_mode==='rule'&&bearish?.match_mode==='rule'&&
        rulePairs[bullish.rule_type]===bearish.rule_type){
      builtins[bullish.rule_type]={id:id(entry.id),rule:{up:bullish.rule_type,down:bearish.rule_type}};
      continue;
     }
     if(entry.type==='custom'){
      if(bullish||bearish)versions.push(decodeStrategy(entry));
      continue;
     }
     if(bullish?.rule_type==='double_bottom'&&bearish?.rule_type==='double_top')builtins.double=preset(entry);
     if(bullish?.rule_type==='inverse_head_shoulders'&&bearish?.rule_type==='head_shoulders')builtins.head=preset(entry);
    }
    requireData(builtins.double&&builtins.head,'Both reversal strategies must be available.');
    const {bars,coverage,...info}=response;
    return {rows:parseMarket(response),meta:{...info,...coverage},builtins,versions};
   },
   async save(entry,signal){
    const op=operation('/strategies',entry);
    const strategy=entry.id?entry:await request('/strategies',signal,'POST',{name:entry.name},op.key);
    const key=id(strategy.id),slots={};
    for(const side of ['up','down']){
     if(!entry.draft[side].points.length)continue;
     const data=payload(side,entry.draft[side],entry.slots?.[side]||0);
     const result=await request('/strategies/'+key+'/patterns/'+sideName[side],signal,'PUT',data);
     requireData(result.strategy_id===key&&result.direction===sideName[side]&&Number.isSafeInteger(result.version)&&result.version>0,'Invalid strategy version.');
     slots[side]=result.version;
    }
    op.finish();
    return {id:key,slots,version:versionLabel(slots)};
   },
   async run(run,strategyId,signal){
    const meta=await snapshot(run,signal);
    const data=config({...run,meta},strategyId);
    const op=operation('/backtests',[data,run.slots]);
    let report=await request('/backtests',signal,'POST',data,op.key);
    const path='/backtests/'+id(report.id);
    if(report.status==='running')report=await request(path,signal);
    if(report.status==='failed')op.finish();
    requireData(report.status==='completed'&&report.summary&&path==='/backtests/'+id(report.id)&&
     report.strategy_id===strategyId,'Backtest not complete. Please retry.');
    requireData(!run.slots||run.patterns.every(({dir})=>report.pattern_versions?.[sideName[dir]]===run.slots[dir]),
     'The saved sketch changed. Reload strategies before testing.');
    const items=await pages(path+'/matches',signal);
    const result=decodeReport(report,items,{...run,meta});
    op.finish();
    return result;
   },
   async shared(reports,signal){
    const query=new URLSearchParams();
    for(const r of reports)query.append('run_id',id(r.id));
    const result=await request('/comparisons?'+query,signal);
    requireData(result.dataset_hash===reports[0].hash&&result.engine_version===reports[0].engine&&
     Array.isArray(result.common_dates)&&result.items.length===reports.length&&
     reports.every((r,i)=>r.id===result.items[i].run_id),'Mismatched comparison results.');
    return result.common_dates;
   },
   async detail(run,match,signal){
    const data=await request('/backtests/'+id(run.id)+'/matches/'+id(match.id),signal);
    requireData(data.backtest_id===run.id&&data.dataset_hash===run.hash,'Match snapshot changed.');
    const detail=decodeMatch(data,run,new Map(run.rows.map((row,i)=>[row.date,i])));
    requireData(Object.keys(detail).every(k=>detail[k]===match[k]),'Match details differ from this run.');
    return detail;
   }
  };
 }
 return {connect,parseMarket,payload,config,decodeReport,decodeStrategy};
})();

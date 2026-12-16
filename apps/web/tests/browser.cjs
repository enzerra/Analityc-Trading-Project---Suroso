// Optional developer tests. Uses an existing Playwright install. No production server required.
const {chromium}=require('playwright');
const fs=require('node:fs');
const path=require('node:path');
const assert=require('node:assert/strict');
const root=path.resolve(__dirname,'../dist');
const base='http://127.0.0.1:5173/', work=base+'workspace/index.html';
const errors=[];
const fixture=Array.from({length:100},(_,i)=>({
 date:new Date(Date.UTC(2024,0,i+1)).toISOString().slice(0,10),price:100+i
}));
const metadata={coin_id:'solana',currency:'usd',resolution:'1d',source:'Synthetic QA',
 price_kind:'ohlc_close',dataset_hash:'a'.repeat(64),coverage:{actual_start:fixture[0].date,
 actual_end:fixture.at(-1).date},fetched_at:'2025-01-01T00:00:00Z'};
async function setup(browser,remote=false,hasTouch=false,source=metadata.source){
 const page=await browser.newPage({hasTouch,viewport:{width:1366,height:768},reducedMotion:'reduce'});
 page.setDefaultTimeout(40000);
 page.on('pageerror',e=>errors.push(e.message));
 const calls=[];
 const feeds=[];
 let connected;
 const subscribed=new Promise(resolve=>{connected=resolve});
 await page.routeWebSocket('wss://ws-feed.exchange.coinbase.com/',ws=>ws.onMessage(raw=>{
  feeds.push({ws,subscription:JSON.parse(raw)});
  connected();
 }));
 let failMarket=remote,failScan=true;
 const matches=['bullish','bearish'].map((direction,i)=>({
  id:'m'+i,direction,start_date:fixture[5].date,confirmation_date:fixture[30].date,
  evaluation_date:fixture[44].date,confirmation_price:130,evaluation_price:144,
  return_pct:100*(144/130-1),score:94,outcome:i?'incorrect':'correct'
 }));
 const group=(n,correct)=>({found:n,evaluated:n,correct,incorrect:n-correct,unresolved:0,accuracy_pct:100*correct/n});
 let both=true;
 const template={duration_days:6,points:[{t:0,p:100},{t:3,p:90},{t:6,p:100}]};
 await page.route('**/*',async route=>{
  const req=route.request(),url=new URL(req.url()),key=url.pathname;
  if(remote&&key==='/workspace/depth.json'){
   calls.push({key,method:req.method()});
   if(calls.filter(c=>c.key===key).length!==2)return route.fulfill({status:503});
   const stamp=new Date().toISOString();
   return route.fulfill({json:{pair:'SOL/USD',source:'coingecko',fetched_at:stamp,markets:[
    {id:'test',exchange:'Test venue',up:300,down:450,last:197,timestamp:stamp}
   ]}});
  }
  if(key==='/api/v1/auth/session')return route.fulfill({json:{required:false}});
  if(key==='/api/v1/aggregator/ticker')return route.fulfill({json:{
   source:'CoinGecko',currency:'USD',quotes:Object.fromEntries(['BTC','ETH','BCH'].map(
    symbol=>[symbol,{price:200,change:1.2,time:Date.now()/1000}]))
  }});
  if(key.startsWith('/api/v1/')){
   const json=req.postDataJSON();
   calls.push({key,method:req.method(),json,token:req.headers()['idempotency-key']});
   const reply=(json,status=200)=>route.fulfill({json,status});
   if(key.endsWith('/coins'))return reply({items:[metadata]});
   if(key.endsWith('/strategies'))return reply(req.method()==='POST'?{id:'mine'}:
    {page:1,page_size:100,total_items:2,items:[
     {id:'double-id',type:'builtin',patterns:{bullish:{...template,rule_type:'double_bottom'},bearish:{...template,rule_type:'double_top'}}},
     {id:'head-id',type:'builtin',patterns:{bullish:{...template,rule_type:'inverse_head_shoulders'},bearish:{...template,rule_type:'head_shoulders'}}}]});
   if(key.endsWith('/market/solana')){
    if(failMarket){failMarket=false;return reply({error:{message:'Synthetic outage'}},503)}
    return reply({...metadata,source,bars:fixture.map(r=>({...r,open:r.price,high:r.price+1,low:r.price-1,close:r.price}))})
   }
   if(key.includes('/patterns/'))return reply({version:1,strategy_id:'mine',direction:'bullish'});
   if(key.endsWith('/backtests')){
    if(failScan){failScan=false;return reply({error:{message:'Synthetic rate limit'}},429)}
    both=json.directions.length===2;
    return reply({id:'run1',status:'running'});
   }
   if(key.endsWith('/run1'))return reply({id:'run1',status:'completed',dataset_hash:metadata.dataset_hash,strategy_id:both?'double-id':'mine',pattern_versions:{bullish:1},
    summary:{bullish:group(1,1),bearish:both?group(1,0):null,overall:both?group(2,1):null}});
   if(key.endsWith('/matches')){
    const n=Number(url.searchParams.get('page'));
    return reply({items:[matches[n-1]],page:n,page_size:1,total_items:both?2:1})
   }
   if(key.includes('/matches/'))return reply({...matches.find(m=>key.endsWith(m.id)),backtest_id:'run1',dataset_hash:metadata.dataset_hash});
   return reply({},404);
  }
  let file=path.resolve(root,'.'+(key==='/'?'/index.html':key));
  if(!file.startsWith(root+path.sep)||!fs.existsSync(file))return route.fulfill({status:404});
  if(!remote&&key==='/workspace/index.html')return route.fulfill({contentType:'text/html; charset=utf-8',
   body:fs.readFileSync(file,'utf8').replace('name="xemem-api" content="/api/v1"','name="xemem-api" content=""')});
  return route.fulfill({path:file})
 });
 return {page,calls,feeds,subscribed};
}
async function enterPoints(p,side='up'){
 await p.click('#editPoints');
 const rows=p.locator('.pointRow');
 const values=side==='up'?[120,105,118]:[100,125,105];
 for(let i=0;i<3;i++){
  await rows.nth(i).locator('input[type=date]').fill('2024-01-'+[10,15,20][i]);
  await rows.nth(i).locator('input[type=number]').fill(String(values[i]));
 }
 await p.click('#pointForm .primary')
}
async function reviewHistory(page){
 await page.click('#showResults');
 if(!await page.locator('#results').evaluate(el=>el.open))await page.click('#results > summary');
}
async function local(browser){
 const {page:p}=await setup(browser);
 await p.goto(work+'?pattern=double');
 await p.waitForSelector('#backtestChart:visible');
 assert.ok(await p.isHidden('#dockBody'));
 await p.click('#showResults');
 await p.waitForSelector('#summary .scoreValue');
 assert.equal(p.url(),work+'#workspace');
 await p.click('#compareMethods');
 await p.click('#runComparison');
 await p.waitForSelector('#compareOutput:not([hidden]) #compareGraph svg');
 assert.ok(await p.isHidden('#backtestChart'));
 assert.ok(await p.evaluate(()=>!document.querySelector('#workspaceDock #compareGraph')));
 await p.click('[data-window="7"]');
 assert.equal(await p.getAttribute('[data-window="7"]','aria-pressed'),'true');
 await p.click('[data-window="0"]');
 assert.equal(await p.locator('.methodCards>button').count(),2);
 assert.equal(await p.innerText('.methodCards button:first-child strong'),await p.innerText('#summary .scoreValue'));
 await p.click('#closeCompare');
 assert.ok(await p.isVisible('#backtestChart'));
 assert.ok(await p.isHidden('#compareOutput'));
 assert.equal(await p.inputValue('#type'),'candles');
 await p.click('header [data-do=import]');
 await p.click('#priceDemo');
 await p.waitForSelector('#summary .scoreValue');
 assert.equal(await p.inputValue('#type'),'line');
 await p.click('#direction [data-val=up]');await p.click('#run');
 await p.waitForSelector('#summary .scoreValue');
 assert.equal(await p.locator('[data-match]').count(),11);
 await p.click('#direction [data-val=both]');
 await p.click('#run');
 await p.waitForSelector('#summary .scoreValue');
 assert.equal(await p.locator('[data-match]').count(),25);
 await p.selectOption('#filter','wrong');
 assert.equal(await p.locator('[data-match]').count(),14);
 await p.click('[data-match] button');
 assert.match(await p.innerText('#inspector'),/Incorrect/);
 await p.click('#inspector .compare');
 assert.match(await p.innerText('#legend'),/Scaled template/);
 assert.ok(await p.isVisible('#clockLabel'));
 assert.equal(await p.innerText('#clockLabel'),'D = confirmation');
 await p.click('#replay');
 assert.match(await p.innerText('.replayIntro'),/Double top · Bearish/);
 await p.click('#replayJump');
 assert.equal(await p.innerText('#replayState'),'Confirmed');
 assert.doesNotMatch(await p.innerText('#replayNote'),/incorrect|8\.78/i);
 await p.selectOption('#replaySpeed','4');
 await p.click('#replayPlay');
 await p.waitForSelector('#replayState:text("Incorrect")');
 assert.match(await p.innerText('#replayNote'),/\+8\.78% after 14 days/);
 await p.click('#close');
 await p.click('[data-step="1"]');
 assert.match(await p.innerText('#inspector'),/2 \/ 14/);
 await p.selectOption('#filter','right');
 assert.ok(await p.isHidden('#inspector'));
 await p.click('[data-sort="score"]');
 const scores=await p.locator('#table .similarity').allTextContents();
 const values=scores.map(s=>parseFloat(s));
 assert.deepEqual(values,[...values].sort((a,b)=>b-a));
 await reviewHistory(p);
 await p.click('[data-bin="5"]');
 assert.equal(await p.locator('#reportMatches tbody tr').count(),3);
 const changes=await p.locator('#reportMatches td:nth-child(5)').allTextContents();
 assert.deepEqual(changes,['+8.78%','+7.90%','+6.68%']);
 await p.click('[data-play="0"]');
 assert.match(await p.innerText('.replayIntro'),/Simulated data/i);
 await p.click('#close');
 await p.click('[data-all]');
 assert.equal(await p.locator('#reportMatches tbody tr').count(),25);
 await p.click('#reportSide [data-val="down"]');
 assert.match(await p.innerText('.reportOverview'),/6 correct out of 14/);
 await p.click('#toggleMatches');
 await p.click('[data-inspect="0"]');
 await p.waitForSelector('#inspector:visible');
 assert.equal(await p.inputValue('#filter'),'down');
 assert.match(await p.innerText('#inspector'),/1 \/ 14/);
 await p.click('#fit');
 await p.click('#customDates');
 await p.fill('#from','2025-12-26');
 await p.click('#run');
 assert.match(await p.innerText('#error'),/19 daily prices/);
 await p.click('#reset');
 await p.click('#sketch');
 await enterPoints(p);
 assert.match(await p.innerText('.sketchData'),/Shape ready/);
 assert.equal(await p.locator('#draftSheet tbody tr').count(),3);
 await p.fill('#strategyName','Audit test');
 await p.click('#run');
 await p.waitForSelector('#summary .scoreValue');
 await p.click('#showStrategies');
 await p.click('#strategies [data-do="draw"]');
 await p.click('#keep');
 await p.waitForSelector('#editor:visible');
 await p.click('#customDates');
 await p.fill('#to','2023-12-31');
 await p.click('#save');
 await p.waitForSelector('#draftStatus:text("Saved")');
 const stored=await p.evaluate(()=>JSON.parse(localStorage.getItem('backsketch.strategies'))[0]);
 assert.equal(stored.draft.up.startDate,'2024-01-10');
 await p.evaluate(()=>location.hash='strategies');
 await p.reload();
 await p.click('[data-open="0"]');
 await p.click('#draftSide [data-val=down]');
 await enterPoints(p,'down');
 await p.click('#save');
 await p.click('#run');
 await p.waitForSelector('#summary .scoreValue');
 assert.match(await p.innerText('#summary'),/Combined/);
 await p.click('[data-panel=metrics]');
 assert.doesNotMatch(await p.innerText('#table'),/Incomplete/);
 await reviewHistory(p);
 await p.click('#reportSide [data-val="down"]');
 assert.equal(await p.getAttribute('#reportSide [data-val="down"]','aria-pressed'),'true');
 await p.click('#reportSide [data-val="all"]');
 await p.click('[data-history] button');
 await p.waitForSelector('#summary .scoreValue');
 assert.match(await p.innerText('#summary'),/Combined/);
 for(const width of [320,390,768,1366]){
  await p.setViewportSize({width,height:800});
  assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
 }
 await p.click('#showStrategies');
 await p.click('[data-scope="saved"]');
 await p.fill('#strategyQuery','audit');
 await p.click('[data-manage="0"]');
 await p.click('#renameVersion');
 await p.fill('#newName','Momentum');
 await p.click('#renameForm .primary');
 await p.fill('#strategyQuery','momentum');
 assert.equal(await p.locator('#saved .versionRow').count(),1);
 await p.click('[data-manage="0"]');await p.click('#makeCopy');
 await p.waitForSelector('#editor:visible');
 assert.equal(await p.inputValue('#strategyName'),'Momentum (copy)');
 await p.click('#save');
 await p.waitForSelector('#draftStatus:text("Saved")');
 assert.equal(await p.evaluate(()=>new Set(JSON.parse(localStorage.getItem('backsketch.strategies')).map(v=>v.id)).size),2);
 await p.click('#showStrategies');
 await p.click('[data-manage="0"]');await p.click('#deleteVersion');await p.click('#removeNow');
 assert.equal(await p.locator('#saved .versionRow').count(),1);
 await p.close();
 console.log('OK · worker, presets, filters, sorting, replay, report drilldown, pivot editor, storage, versions, history and responsive width');
}
async function demo(browser){
 const {page:p}=await setup(browser);
 await p.goto(base);
 await p.click('.scrollCue');
 await p.waitForSelector('#match.active');
 await p.click('#match [aria-label="Head and shoulders"]');
 await p.waitForSelector('#match a[href*="pattern=head"]');
 await p.click('#match .primary');
 await p.click('#showResults');
 await p.waitForSelector('#summary .scoreValue');
 assert.equal(await p.inputValue('#pattern'),'head');
 assert.equal(await p.getAttribute('#direction [data-val=down]','aria-pressed'),'true');
 await p.click('#reset');
 await p.click('#run');
 await p.waitForSelector('#summary .scoreValue');
 const numeric=await p.evaluate(async()=>{
  await document.fonts.ready;
  const label=document.querySelector('.scoreSub'),probe=label.cloneNode(false);
  probe.style.cssText='position:absolute;width:max-content';
  label.parentNode.append(probe);
  const widths=Array.from('0123456789',digit=>{probe.textContent=digit.repeat(6);return probe.getBoundingClientRect().width});
  probe.remove();
  return {loaded:Array.from(document.fonts).some(font=>font.family==='Inter'&&font.status==='loaded'),widths};
 });
 assert.ok(numeric.loaded);
 assert.equal(new Set(numeric.widths).size,1);
 assert.match(await p.innerText('.scoreSub'),/19 correct · 31 evaluated/);
 assert.ok(await p.isDisabled('[data-outcome=unknown]'));
 const score=await p.innerText('.scoreValue');
 await p.click('[data-outcome=wrong]');
 assert.equal(await p.inputValue('#filter'),'wrong');
 assert.equal(await p.locator('[data-match]').count(),12);
 assert.equal(await p.innerText('.scoreValue'),score);
 await p.click('[data-sort=score]');
 const firstDate=await p.locator('[data-match] button').first().innerText();
 assert.equal(await p.innerText('#quickReplay span'),firstDate);
 await p.click('#quickReplay');await p.click('#replayJump');
 assert.equal(await p.innerText('#replayDate'),firstDate+' · UTC');
 await p.click('#close');
 await p.click('[data-outcome=wrong]');
 assert.equal(await p.inputValue('#filter'),'all');
 assert.equal(await p.locator('[data-match]').count(),31);
 await p.selectOption('#filter','wrong');
 assert.equal(await p.getAttribute('[data-outcome=wrong]','aria-pressed'),'true');
 for(const width of [320,390,768,922,1024,1366]){
  await p.setViewportSize({width,height:768});
  assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'workspace overflow at '+width);
  assert.ok(await p.evaluate(()=>new Set([...document.querySelectorAll('[data-days]')].map(el=>el.offsetTop)).size===1),'horizon buttons wrapped at '+width)
 }
 const [download]=await Promise.all([p.waitForEvent('download'),p.click('#export')]);
 const records=fs.readFileSync(await download.path(),'utf8').split(/\r?\n/);
 assert.equal(records.length,1+await p.locator('[data-match]').count());
 assert.ok(records.length>1);
 assert.ok(records.slice(1).every(line=>line.startsWith('Simulated OHLC,SOL/USD,')&&line.endsWith('Incorrect')));
 await p.fill('#horizon','365');
 await p.click('#run');
 await p.waitForSelector('#summary .scoreValue');
 await p.selectOption('#filter','unknown');
 await p.click('[data-match] button');
 await p.click('#replay');
 const last=await p.getAttribute('#replayPosition','max');
 await p.fill('#replayPosition',last);
 assert.equal(await p.innerText('#replayState'),'Unresolved');
 assert.match(await p.innerText('#replayNote'),/excluded from accuracy/);
 await p.click('#close');
 await p.click('header [data-do=import]');
 const csv=symbol=>({name:'fixture.csv',mimeType:'text/csv',buffer:Buffer.from(
   ['date,open,high,low,close,symbol,currency',...fixture.map(r=>[r.date,r.price-1,r.price+1,r.price-2,r.price,symbol,'USD'].join(','))].join('\n'))});
 await p.setInputFiles('#file',csv('OTHER'));
 await p.waitForSelector('#fileError:text("Only SOL/USD")');
 await p.setInputFiles('#file',csv('SOL'));
 await p.waitForSelector('#summary .scoreValue');
 assert.equal(await p.innerText('#summary .scoreValue'),'N/A');
 assert.match(await p.innerText('#table'),/No matching patterns/);
 assert.ok(await p.isHidden('#quickReplay'));
 assert.equal(await p.innerText('#plotName .priceDelta'),'+0.51%');
 assert.equal(await p.inputValue('#type'),'candles');
 assert.equal(await p.locator('#workPlot .candle').count(),100);
 await reviewHistory(p);
 await p.waitForSelector('#report:has-text("Imported CSV")');
 assert.equal(await p.locator('#report [data-bin]').count(),0);
 await p.click('[data-report="1"]');
 await p.click('#reportOpen');
 await p.waitForSelector('#workspace:visible');
 assert.equal(await p.inputValue('#type'),'candles');
 assert.equal(await p.inputValue('#horizon'),'365');
 assert.ok(await p.isEnabled('#type option[value=candles]'));
 await p.close();
 console.log('OK · tabular digits, outcome filters, sorted replay, responsive controls, reduced motion landing, preset deep link, CSV export and import, unresolved replay, OHLC, empty results and snapshot restore');
}
async function strategyLabels(browser){
 const {page:p}=await setup(browser);
 await p.goto(work+'#workspace');
 await p.waitForSelector('#resultActions');
 const labels=()=>p.locator('#pattern option').evaluateAll(list=>list.map(o=>o.getAttribute('aria-label')));
 assert.deepEqual(await labels(),['Head & shoulders \u00b7 Beta','Double bottom / top \u00b7 Experimental','Elliott Wave \u00b7 visual \u00b7 Experimental','Draw my own \u00b7 Experimental']);
 assert.equal(await p.title(),'Workspace \u00b7 Xemem');
 assert.equal(await p.innerText('.brand'),'Xemem');
 assert.doesNotMatch(await p.textContent('.futuresBar'),/Binance perpetual/);
 await p.selectOption('#pattern','head');
 await p.click('#run');
 await p.waitForSelector('#summary .scoreValue');
 assert.match(await p.innerText('#runDescription'),/Head & shoulders · 14 days/);
 await p.click('#showStrategies');
 assert.match(await p.innerText('#library [data-kind=head]'),/Beta/);
 await p.click('#library [data-kind=double]');
 assert.equal(await p.inputValue('#pattern'),'double');
 await p.close();
 console.log('OK · strategy labels in picker and library, clean saved run name');
}
async function chartHeatmap(browser){
 const {page:p}=await setup(browser);
 await p.goto(work+'#workspace');
 await p.waitForSelector('#resultActions');
 await p.click('#period [data-val="1"]');
 assert.ok(await p.isVisible('#viewHeat'),'Heatmap should be available before running the new test');
 const chart=p.locator('#workPlot > svg');
 const layer=p.locator('#workPlot #chartHeatmap');
 const painted=()=>layer.evaluate(canvas=>{
  const ctx=canvas.getContext('2d'),pixels=ctx.getImageData(0,0,canvas.width,canvas.height).data;
  return pixels.some((v,i)=>i%4===3&&v!==0);
 });
 const dates=await chart.getAttribute('aria-label');
 await p.click('#viewHeat');
 await layer.waitFor();
 assert.ok(await painted(),'The main chart must contain visible activity bands');
 const background=()=>p.locator('#heatCanvas').evaluate(c=>Array.from(c.getContext('2d').getImageData(0,0,1,1).data));
 await p.click('#themeToggle');
 await p.waitForFunction(()=>document.querySelector('#heatCanvas').getContext('2d').getImageData(0,0,1,1).data[0]===27);
 assert.deepEqual(await background(),[27,27,31,255]);
 assert.ok(await painted(),'Activity layer disappeared after a theme change');
 await p.click('#themeToggle');
 assert.equal(await chart.getAttribute('aria-label'),dates);
 assert.ok(await p.isVisible('#workPlot .candlesticks'));
 assert.equal(await layer.evaluate(el=>getComputedStyle(el).pointerEvents),'none');
 const before=await layer.evaluate(el=>el.toDataURL());
 await p.selectOption('#palette','ember');
 assert.notEqual(await layer.evaluate(el=>el.toDataURL()),before);
 await p.click('#fit');
 assert.notEqual(await chart.getAttribute('aria-label'),dates);
 assert.ok(await painted());
 await p.selectOption('#heatMode','hourly');
 await p.waitForSelector('#heatUnits:text("Hourly samples")');
 assert.ok(await layer.isHidden(),'A saved hourly snapshot cannot be overlaid on unrelated test dates');
 await p.selectOption('#heatMode','test');
 await layer.waitFor();
 await p.click('#chartHeat');
 assert.ok(await layer.isHidden());
 await p.click('#toggleDock');
 await p.click('#chartHeat');
 assert.ok(await painted());
 await p.click('#period [data-val="2"]');
 assert.ok(await painted());
 await p.click('#run');
 await p.waitForSelector('#summary .scoreValue');
 assert.ok(await painted());
 await p.click('#modeBacktest');
 await p.setViewportSize({width:320,height:740});
 await p.locator('#chartHeat').press('Enter');
 assert.ok(await layer.isHidden());
 assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
 await p.close();
 console.log('OK · main chart heatmap without a run, palette, historical source, zoom, period, keyboard toggle');
}
async function periodChart(browser){
 const {page:p}=await setup(browser);
 await p.goto(work+'#workspace');
 await p.waitForSelector('#resultActions');
 const plot=p.locator('#workPlot > svg');
 const expectDates=async(from,to='Dec 31, 2025')=>{
  assert.equal(await plot.getAttribute('aria-label'),'Daily SOL/USD in USD, '+from+' through '+to);
  assert.equal(await p.innerText('#rangeLabel'),from+' – '+to);
 };
 for(const [value,year] of [['1',2025],['3',2023],['2',2024],['4',2022],['all',2022]]){
  await p.click('#period [data-val="'+value+'"]');
  await expectDates('Jan 1, '+year);
 }
 await p.click('#customDates');
 await p.fill('#from','2023-11-15');
 await p.fill('#to','2024-04-30');
 await p.locator('#to').blur();
 await expectDates('Nov 15, 2023','Apr 30, 2024');
 assert.match(await p.innerText('#stamp'),/Apr 30, 2024/);
 await p.selectOption('#type','line');
 await p.selectOption('#type','candles');
 await expectDates('Nov 15, 2023','Apr 30, 2024');
 await p.click('#run');
 await p.waitForSelector('#summary .scoreValue');
 await expectDates('Nov 15, 2023','Apr 30, 2024');
 await p.click('#fit');
 assert.ok(await p.isVisible('#navigator'));
 await p.click('#fit');
 await expectDates('Nov 15, 2023','Apr 30, 2024');
 await p.close();
 console.log('OK · full chart period, custom dates, backtest, Recent and Fit');
}
async function charts(browser){
 const {page:p}=await setup(browser);
 await p.goto(work+'?pattern=head&view=compare');
 await p.waitForSelector('#workPlot .confirmBand');
 assert.match(await p.innerText('#plotName'),/Normalized/);
 const ticks=await p.locator('#workPlot svg text').allTextContents();
 assert.deepEqual(ticks.slice(0,5),['0.000','0.250','0.500','0.750','1.000']);
 assert.equal(ticks.at(-1),'D');
 const days=Number(ticks[5].slice(2))+1;
 assert.equal(await p.locator('#workPlot .candle').count(),days);
 await p.click('#showTemplate');
 assert.ok(await p.isVisible('#workPlot .templateTrace'));
 await p.click('#replay');await p.click('#replayJump');
 assert.equal(await p.locator('#replayChart .candle').count(),days);
 await p.click('#close');await p.click('#inspector .compare');
 assert.ok(await p.isVisible('#workPlot .callArrow'));
 await p.click('#viewHeat');
 await p.waitForSelector('[data-market]');
 const {parseGecko}=require('../dist/workspace/levels.js');
 const {markets}=parseGecko(require('../dist/workspace/coingecko.json'));
 assert.equal(await p.locator('[data-market]').count(),markets.length);
 assert.ok((await p.innerText('#depthDetail')).includes(markets[0].exchange));
 assert.ok((await p.innerText('#depthDetail')).includes(markets[0].up.toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2})));
 await p.selectOption('#sortDepth','name');
 await p.click('[data-market="1"]');
 assert.equal(await p.getAttribute('[data-market="1"]','aria-pressed'),'true');
 assert.equal(await p.inputValue('#heatMode'),'test');
 await p.selectOption('#heatMode','hourly');
 await p.waitForSelector('#heatUnits:text("Hourly samples")');
 await p.click('#heatPeriods [data-val="7"]');
 await p.click('#heatPrev');
 await p.fill('#intensity','65');
 assert.equal(await p.innerText('#heatPercent'),'≥ 65%');
 await p.click('#heatExpand');await p.keyboard.press('Escape');
 assert.equal(await p.locator('.fullHeat').count(),0);
 await p.locator('#heatCanvas').click();
 assert.match(await p.innerText('#levelTip'),/Pinned/);
 await p.keyboard.press('ArrowLeft');await p.keyboard.press('Escape');
 assert.ok(await p.isHidden('#levelTip'));
 await p.click('#heatReset');
 assert.equal(await p.inputValue('#intensity'),'0');
 // The short desktop layout still reaches Run and its advanced settings.
 for(const height of [460,620,768]){
  await p.setViewportSize({width:1366,height});
  await p.locator('#run').scrollIntoViewIfNeeded();
  const box=await p.locator('#run').boundingBox();
  assert.ok(box.y>=0&&box.y+box.height<=height+1,'Run remains reachable at '+height);
 }
 await p.setViewportSize({width:1366,height:460});
 await p.click('#advanced summary');
 await p.locator('#move').scrollIntoViewIfNeeded();
 const move=await p.locator('#move').boundingBox();
 assert.ok(move.y>=0 && move.y+move.height<=460,'advanced input remains reachable');
 await p.click('#advanced summary');
 await p.evaluate(()=>window.scrollTo(0,0));
 for(const width of [320,390,768,1024,1366]){
  await p.setViewportSize({width,height:800});
  assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'heatmap overflow at '+width);
  if(width<=1100)assert.notEqual(await p.locator('.setup').evaluate(el=>getComputedStyle(el).position),'sticky')
 }
 await p.click('#showResults');
 assert.match(await p.innerText('#inspector'),/Bearish/);
 await p.close();
 console.log('OK · normalized D axis, template toggle, candle replay, CoinGecko depth values, timeline controls and responsive layout');
}
async function mock(browser){
 const {page:p,calls}=await setup(browser,true);
 await p.goto(work+'#workspace');
 await p.waitForSelector('#reconnect');
 assert.match(await p.innerText('#connection'),/temporarily unavailable/);
 assert.ok(await p.isHidden('#backtestChart'));
 await p.click('#reconnect');
 await p.waitForSelector('#retry');
 assert.match(await p.innerText('#error'),/Too many requests/);
 await p.click('#retry');
 await p.waitForSelector('#summary .scoreValue');
 assert.equal(await p.locator('[data-match]').count(),2);
 assert.equal(await p.inputValue('#type'),'candles');
 const posts=calls.filter(c=>c.key.endsWith('/backtests'));
 assert.ok(posts[0].token);
 assert.equal(posts[0].token,posts[1].token);
 assert.equal(posts[0].json.expected_dataset_hash,metadata.dataset_hash);
 assert.match(await p.innerText('#summary'),/50.0%/);
 await p.setViewportSize({width:390,height:844});
 await p.route('**/api/v1/backtests',route=>route.fulfill({status:429,json:{error:{message:'Busy'}}}),{times:1});
 await p.click('#compactRun');
 await p.waitForSelector('#setupSheet[open] #retry',{timeout:4000});
 assert.match(await p.innerText('#error'),/Too many requests/);
 assert.match(await p.textContent('#lastRunScore'),/50.0%/);
 assert.equal(await p.locator('[data-match]').count(),0);
 await p.click('#retry');
 await p.waitForSelector('#summary .scoreValue');
 assert.ok(await p.isHidden('#setupSheet'));
 assert.ok(await p.isHidden('#lastRun'));
 await p.setViewportSize({width:1366,height:768});
 await p.click('[data-match] button');
 await p.waitForSelector('#detailStatus:empty',{state:'attached'});
 assert.ok(calls.some(r=>r.key.endsWith('/matches/m0')));
 await p.click('#sketch');await enterPoints(p);
 await p.fill('#strategyName','Test');
 await p.click('#save');
 await p.waitForSelector('#draftStatus:text("Saved")');
 await p.click('#run');
 await p.waitForSelector('#summary .scoreValue');
 assert.match(await p.innerText('#summary'),/needs both directions/);
 const put=calls.find(r=>r.method==='PUT');
 assert.equal(put.key,'/api/v1/strategies/mine/patterns/bullish');
 assert.deepEqual(put.json.points.map(pt=>pt.t),[0,5,10]);
 assert.deepEqual(put.json.prediction,{direction:'up'});
 const last=calls.filter(c=>c.key.endsWith('/backtests')).at(-1).json;
 assert.equal(last.strategy_id,'mine');assert.equal(last.coin_id,'solana');
 assert.deepEqual(last.directions,['bullish']);
 assert.equal(last.timeframe,'1d');
 const dates=await p.getAttribute('#workPlot > svg','aria-label');
 const stamp=Math.floor(Date.now()/300000)*300000;
 let outage=false;
 await p.route('**/workspace/liquidations.json',route=>route.fulfill(outage?{status:503,json:{}}:{json:{
  symbol:'SOLUSDT',exchange:'Binance',interval:'5m',as_of:stamp,
  bars:Array.from({length:288},(_,i)=>[stamp-(288-i)*300000,100,101,99,100,20]),
  bands:[{side:'short',price:102,weight:4000,start:2,end:null,leverage:50},
   {side:'long',price:98,weight:2000,start:4,end:null,leverage:25}]
 }}));
 await p.click('#viewHeat');
 assert.ok(await p.isVisible('#futuresBoard'));
 await p.waitForSelector('#futuresCanvas:visible');
 assert.match(await p.innerText('#futuresBoard'),/SOL\/USDT/);
 assert.match(await p.innerText('#futuresLevels'),/102\.00/);
 assert.ok(await p.isHidden('#workPlot'));
 await p.click('#futuresRange [data-val="6"]');
 assert.match(await p.getAttribute('#futuresCanvas','aria-label'),/72 candles/);
 await p.click('#closeFutures');
 assert.equal(await p.getAttribute('#workPlot > svg','aria-label'),dates);
 await p.click('#chartHeat');
 await p.waitForSelector('#futuresCanvas:visible');
 outage=true;
 await p.click('#refreshFutures');
 await p.waitForSelector('#futuresState:text("Delayed")');
 assert.ok(await p.isVisible('#futuresCanvas'));
 await p.click('#showActivity');
 await p.waitForSelector('#levelSource:text("Saved depth")');
 assert.ok(await p.locator('[data-market]').count()>0);
 await p.click('#reloadHeat');
 await p.waitForSelector('#depthDetail:has-text("Test venue")');
 const detail=await p.innerText('#depthDetail');
 await p.click('#reloadHeat');
 await p.waitForSelector('#levelSource:text("Last known")');
 assert.equal(await p.innerText('#depthDetail'),detail);
 assert.equal(calls.filter(c=>c.key==='/workspace/depth.json'&&c.method==='GET').length,3);
 await p.click('#showResults');
 assert.match(await p.innerText('#summary'),/needs both directions/);
 console.log('OK · mock API, snapshot recovery, 503, 429, retries, strategy save, pagination, match detail, both and partial results');
 await p.close();
}

async function backtestLive(browser){
 const {page:p,calls}=await setup(browser,true,false,'coingecko');
 await p.clock.install({time:new Date('2024-04-10T12:00:00Z')});
 await p.clock.pauseAt(new Date('2024-04-10T12:01:00Z'));
 let price=205,day='2024-04-10',offline=false,requests=0,lag=0,provider='CoinGecko';
 const previous={date:'2024-04-09',open:197,high:202,low:195,close:200};
 const next=()=>({date:day,open:201,low:198,high:210,close:price});
 const closed=[previous];
 await p.route('**/api/v1/aggregator/chart',async route=>{
  requests++;
  if(offline)return route.fulfill({status:503,json:{}});
  const updated_at=await p.evaluate(lag=>new Date(Date.now()-lag).toISOString(),lag);
  return route.fulfill({json:{product:'SOL-USD',source:provider,status:'live',as_of:day,
   provisional_date:day,utc_today:day,updated_at,candles:[...closed,next()]}});
 });
 await p.goto(work+'#workspace');
 await p.click('#reconnect');
 await p.waitForSelector('#retry');
 await p.click('#retry');
 await p.waitForSelector('#summary .scoreValue');
 const tick=async()=>{await p.clock.fastForward(5000)};
 const quote=text=>p.waitForSelector('#lastPrice:text-is("'+text+'")',{timeout:2500});
 await quote('$205.00');
 assert.doesNotMatch(await p.innerText('#legend'),/SOL\/USD|CoinGecko|provisional/);
 assert.ok(await p.isHidden('#clockLabel'));
 assert.ok(await p.isVisible('#quickReplay'));
 assert.ok(await p.isHidden('#stamp'));
 assert.doesNotMatch(await p.innerText('#historicalQuote'),/Live|Coinbase|UTC|CoinGecko/);
 assert.match(await p.getAttribute('#lastPrice','title'),/CoinGecko.*UTC/);
 assert.match(await p.innerText('#delta'),/2\.50%/);
 assert.match(await p.innerText('#plotName'),/Apr 10, 2024.*205\.00/s);
 assert.equal(await p.locator('#workPlot .candle').count(),101);
 assert.match(await p.innerText('#rangeLabel'),/Apr 9, 2024/);
 assert.equal(calls.filter(c=>c.key.endsWith('/backtests')).at(-1).json.end_date,previous.date);
 const title=()=>p.getAttribute('#workPlot > svg','aria-label');
 await p.click('#more');
 await p.locator('#chartWindow').press('End');
 const range=await title(),summary=await p.innerText('#summary');
 assert.match(range,/Apr 10, 2024/);
 price=202;provider='Coinbase Exchange';
 await tick();await quote('$202.00');
 assert.match(await p.getAttribute('#lastPrice','title'),/Coinbase.*UTC/);
 assert.doesNotMatch(await p.innerText('#legend'),/Coinbase|provisional/);
 assert.ok(await p.isHidden('#stamp'));
 assert.equal(await title(),range.replace('CoinGecko','Coinbase'));
 assert.match(await p.innerText('#plotName'),/202\.00/);
 assert.equal(await p.innerText('#summary'),summary);
 assert.equal(calls.filter(c=>c.key.endsWith('/backtests')).length,2);
 assert.ok(!calls.some(c=>c.key.includes('/recommendations')));
 await p.selectOption('#type','line');
 price=203;lag=120000;
 await tick();await p.waitForSelector('#stamp:text("Delayed")',{timeout:2500});
 assert.match(await p.innerText('#legend'),/delayed/);
 assert.equal(await p.innerText('#lastPrice'),'$202.00');
 lag=0;provider='CoinGecko';await tick();await quote('$203.00');
 assert.match(await p.getAttribute('#lastPrice','title'),/CoinGecko.*UTC/);
 assert.ok(await p.isHidden('#stamp'));
 assert.match(await p.innerText('#plotName'),/203\.00/);
 await p.selectOption('#type','candles');
 offline=true;
 await tick();await p.waitForSelector('#stamp:text("Delayed")',{timeout:2500});
 assert.equal(await p.innerText('#lastPrice'),'$203.00');
 offline=false;
 closed.push(next());day='2024-04-11';price=208;
 await p.clock.setSystemTime(new Date(day+'T00:00:02Z'));
 await tick();await quote('$208.00');
 assert.match(await title(),/Apr 11, 2024/);
 assert.match(await p.innerText('#rangeLabel'),/Apr 9, 2024/);
 await p.click('#fit');
 assert.equal(await p.locator('#workPlot .candle').count(),102);
 await p.click('#run');await p.waitForSelector('#summary .scoreValue');
 assert.equal(calls.filter(c=>c.key.endsWith('/backtests')).at(-1).json.end_date,previous.date);
 await p.locator('[data-match] button').first().click();
 const matchRange=await title();
 assert.equal(await p.locator('#workPlot .spotMarker').count(),0);
 price=209;await tick();await quote('$209.00');
 assert.equal(await title(),matchRange);
 await p.click('#fit');
 assert.ok(await p.isVisible('#workPlot .spotMarker'));
 await p.click('#customDates');
 await quote('$199.00');
 assert.ok(await p.isVisible('#stamp'));
 assert.doesNotMatch(await p.getAttribute('#lastPrice','title'),/Coinbase/);
 assert.doesNotMatch(await title(),/Apr 11, 2024/);
 const stopped=requests;await tick();
 assert.equal(requests,stopped);
 await p.close();
 console.log('OK · CoinGecko preview, Coinbase failover, recovery, zoom, delay, UTC rollover and closed test data');
}
async function marketYears(browser){
 const {page:p}=await setup(browser,true);
 const base={hits:57,days:78,rate_pct:73.08,difference_pp:26.92};
 const opposite={hits:21,days:78,rate_pct:26.92,difference_pp:-26.92};
 const group=(correct,baseline)=>({found:1,evaluated:1,correct,incorrect:1-correct,unresolved:0,accuracy_pct:100*correct,baseline});
 const directions={bullish:group(1,base),bearish:group(0,opposite)};
 await p.route('**/api/v1/backtests/run1',route=>route.fulfill({json:{
  id:'run1',status:'completed',strategy_id:'double-id',engine_version:'3.1.5',dataset_hash:metadata.dataset_hash,
  summary:{...directions,overall:{found:2,evaluated:2,correct:1,incorrect:1,unresolved:0,accuracy_pct:50},
   baseline:{bullish:base,bearish:opposite},overlap_pairs:1,yearly_performance:[{year:2024,partial:true,directions}]}
 }}));
 try{
  await p.goto(work+'#workspace');await p.click('#reconnect');await p.click('#retry');
  await p.waitForSelector('#summary .marketRates',{timeout:4000});
  assert.match(await p.innerText('#summary'),/Very small sample/);
  assert.match(await p.innerText('#summary'),/overlap/);
  assert.match(await p.innerText('#summary .marketRates'),/\+26\.92 pp/);
  assert.match(await p.innerText('#summary .marketRates'),/-26\.92 pp/);
  await p.click('#yearPerformance > summary');
  assert.match(await p.innerText('#yearPerformance'),/Partial/);
  for(const width of [1440,1260,1024,768,390,320]){
   await p.setViewportSize({width,height:820});
   assert.ok(await p.locator('#summary').evaluate(el=>el.scrollWidth<=el.clientWidth+1),'annual overflow at '+width);
  }
  await p.click('[data-market-year="2024"]');
  await p.selectOption('#filter','down');
  assert.equal(await p.locator('#table [data-match]').count(),1);
  await p.click('#clearYear');
  assert.equal(await p.locator('#table [data-match]').count(),2);
  await p.click('#editSetup');await p.click('[data-days="7"]');await p.click('#closeSetup');
  assert.ok(await p.isHidden('#yearPerformance'));
  await p.click('#reviewLast');
  assert.match(await p.innerText('#report'),/73\.08%/);
  assert.equal(await p.inputValue('#horizon'),'7');
  console.log('OK · market baseline, year drilldown, mobile, direction filters and frozen history');
 }finally{await p.close()}
}
async function workspaceUX(browser){
 const checks={
  async layout(p){
   for(const [width,height] of [[1260,635],[1280,649],[1280,650],[1366,768],[1024,550]]){
    await p.setViewportSize({width,height});
    for(const selector of ['#run','#showResults']){
     const box=await p.locator(selector).boundingBox();
     assert.ok(box.y>=0&&box.y+box.height<=height+1,selector+' clipped at '+width+'x'+height);
    }
   }
   await p.click('#advanced summary');
   await p.locator('#move').focus();
   const field=await p.locator('#move').boundingBox(),button=await p.locator('#run').boundingBox();
   assert.ok(field.y+field.height<=button.y&&button.y+button.height<=550);
  },
  async mobile(p){
   for(const [width,height] of [[320,720],[360,740],[390,844],[768,1024]]){
    await p.setViewportSize({width,height});
    const run=await p.locator('#compactRun').boundingBox({timeout:1500});
    assert.ok(run&&run.y+run.height<=height&&run.height>=44);
    assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),width);
   }
   await p.setViewportSize({width:390,height:844});
   await p.click('#more');
   const axis=()=>p.getAttribute('#workPlot > svg','aria-label');
   const zoom=await axis();
   await p.click('#editSetup');await p.click('.shortcuts [data-days="7"]');
   await p.keyboard.press('Escape');
   assert.ok(await p.isHidden('#setupSheet'));
   assert.ok(await p.isHidden('#backtestChart .below'),'the empty chart footer should collapse on mobile');
   assert.equal(await axis(),zoom);
   assert.match(await p.innerText('#compactSetup'),/7 days/);
   await p.click('#compactRun');
   await p.waitForSelector('#summary .scoreValue');
   assert.match(await p.innerText('#runDescription'),/7 days/);
   await p.click('#backToChart');
   assert.equal(await p.evaluate(()=>scrollY),0);
   assert.ok(await p.locator('#workPlot').evaluate(el=>el.getBoundingClientRect().top<innerHeight));
   await p.click('#editSetup');await p.click('#showStrategies');
   assert.ok(await p.isVisible('#library'));
   await p.click('#showSettings');await p.click('#closeSetup');
   await p.click('#modeLive');await p.waitForSelector('#liveSide:visible');
   assert.ok(await p.isHidden('#compactSetup'));
   await p.click('#modeBacktest');
   await p.setViewportSize({width:1260,height:635});
   await p.waitForSelector('#run:visible',{timeout:2000});
   assert.equal(await p.inputValue('#horizon'),'7');
  },
  async context(p){
   await p.click('#showResults');
   assert.match(await p.locator('.similarity').first().innerText(),/\/100/);
   assert.match(await p.innerText('.scoreValue'),/%/);
   assert.equal(await p.inputValue('#thresholdNumber',{timeout:1500}),'85');
   await p.fill('#thresholdNumber','88');await p.keyboard.press('Tab');
   assert.equal(await p.inputValue('#threshold'),'88');
   assert.ok(await p.isHidden('#backtestChart .below'),'the empty chart footer should collapse on desktop');
   await p.click('.shortcuts [data-days="7"]');
   assert.match(await p.innerText('#lastRun'),/14 days/);
   assert.match(await p.innerText('#lastRun'),/7 days/);
   assert.match(await p.innerText('#lastRunTitle'),/85\/100/);
   assert.match(await p.innerText('#pendingRun'),/88\/100/);
   assert.equal(await p.locator('[data-match]').count(),0);
   assert.ok(await p.isHidden('#quickReplay'));
   await p.click('#reviewLast');assert.match(await p.innerText('#report'),/14d horizon/);
   assert.equal(await p.inputValue('#horizon'),'7');
   await p.fill('#thresholdNumber','110');
   await p.click('#run');
   assert.match(await p.innerText('#error'),/60 to 100/);
   assert.ok(await p.isVisible('#lastRun'));
   await p.fill('#thresholdNumber','88');
   await p.click('#run');await p.waitForSelector('#summary .scoreValue');
   assert.ok(await p.isHidden('#lastRun'));
   assert.match(await p.innerText('#runDescription'),/7 days/);
  },
  async ticker(p){
   await p.emulateMedia({reducedMotion:'no-preference'});
   await p.click('#displayOptions',{timeout:1500});
   await p.selectOption('#tickerMode','static');await p.keyboard.press('Escape');
   const motion=()=>p.locator('.tickerGroup').first().evaluate(el=>getComputedStyle(el).animationName);
   assert.equal(await motion(),'none');
   await p.click('#modeLive');await p.waitForSelector('#liveQuote:visible');
   assert.equal(await motion(),'none');
   await p.click('#displayOptions');await p.selectOption('#tickerMode','hidden');await p.keyboard.press('Escape');
   assert.ok(await p.isHidden('#marketTicker'));
   const requests=[];
   p.on('request',req=>{if(req.url().endsWith('/aggregator/ticker'))requests.push(req.url())});
   await p.reload();await p.waitForSelector('#modeLive');
   assert.deepEqual(requests,[]);
   await p.click('#displayOptions');assert.equal(await p.inputValue('#tickerMode'),'hidden');
   await p.selectOption('#tickerMode','scrolling');await p.keyboard.press('Escape');
   await p.waitForSelector('#marketTicker:visible');assert.equal(await motion(),'marketScroll');
  }
 };
 const failures=[];
 for(const [name,check] of Object.entries(checks)){
  const {page:p}=await setup(browser);
  try{
   await p.goto(work+'#workspace');await p.waitForSelector('#summary .scoreValue',{state:'attached'});
   await p.waitForSelector('#marketTicker:visible');
   await check(p);console.log('OK · workspace '+name);
  }catch(e){failures.push(name+' '+e.stack.slice(0,380))}
  finally{await p.close()}
 }
 assert.deepEqual(failures,[]);
}
async function primaryTicker(browser){
 const {page:p,feeds}=await setup(browser);
 let available=true;
 await p.clock.install({time:new Date('2026-02-01T12:00:00Z')});
 await p.clock.pauseAt(new Date('2026-02-01T12:01:00Z'));
 await p.route('**/api/v1/aggregator/ticker',async route=>{
  if(!available)return route.fulfill({status:503});
  const time=await p.evaluate(()=>Date.now()/1000);
  const quotes=Object.fromEntries(['ETH','BTC','BCH'].map(id=>[id,{price:200,change:-4.1,time}]));
  await route.fulfill({json:{source:'CoinGecko',currency:'USD',quotes}});
 });
 await p.goto(work);
 const primary='#marketTicker[data-source="CoinGecko"]';
 await p.waitForSelector(primary,{timeout:3000});
 assert.equal(feeds.length,0);
 assert.match(await p.innerText(primary),/-4\.10%/);
 available=false;
 await p.clock.fastForward(31000);
 for(let i=0;!feeds.length&&i<40;i++)await p.waitForTimeout(50);
 assert.equal(feeds.length,1);
 const time=await p.evaluate(()=>new Date().toISOString());
 for(const product_id of ['BTC-USD','ETH-USD','BCH-USD']){
  feeds[0].ws.send(JSON.stringify({type:'ticker',product_id,price:'99',open_24h:'90',time}));
 }
 await p.clock.runFor(150);
 await p.waitForSelector('#marketTicker[data-source="Coinbase"]',{timeout:3000});
 available=true;
 await p.clock.fastForward(31000);
 await p.waitForSelector(primary,{timeout:3000});
 assert.doesNotMatch(await p.innerText(primary),/99\.00/);
 await p.close();
 console.log('OK · CoinGecko batch, fallback during outage, automatic recovery');
}
async function marketTicker(browser){
 const {page:p,feeds,subscribed}=await setup(browser);
 await p.route('**/api/v1/aggregator/ticker',route=>route.fulfill({status:503}));
 await p.emulateMedia({reducedMotion:'no-preference'});
 await p.goto(work);
 await p.waitForSelector('#backtestChart:visible');
 await Promise.race([subscribed,p.waitForTimeout(2000)]);
 assert.equal(feeds.length,1);
 const {ws,subscription}=feeds[0];
 assert.deepEqual(subscription.channels,['ticker_batch']);
 assert.ok(!subscription.product_ids.includes('SOL-USD'));
 const send=(product_id,price,open_24h,age=0)=>ws.send(JSON.stringify({
  type:'ticker',product_id,price,open_24h,time:new Date(Date.now()-age).toISOString()
 }));
 for(const id of subscription.product_ids)send(id,'10','8');
 const ticker=p.locator('#marketTicker'),row=ticker.locator('.tickerGroup').first();
 const btc=row.locator('[data-symbol=BTC]');
 await ticker.waitFor({timeout:3000});
 const checkAlignment=async()=>{
  const aligned=await row.locator('[data-symbol]:visible').evaluateAll(items=>items.every(item=>{
   const [logo,name,price,change]=Array.from(item.querySelectorAll('img,strong,span,small'),el=>el.getBoundingClientRect());
   const mid=box=>box.top+box.height/2;
   return Math.abs(mid(logo)-mid(name))<1&&Math.abs(name.top-price.top)<1&&
    change.top>=price.bottom&&change.height<price.height&&change.bottom<=item.getBoundingClientRect().bottom+1;
  }));
  assert.ok(aligned,'Price and symbol align with the center of the logo, with the change below the price');
 };
 await checkAlignment();
 assert.equal(await ticker.locator('button').count(),0);
 assert.equal(await ticker.evaluate(el=>el.parentElement.offsetHeight),52);
 assert.match(await btc.innerText(),/\+25\.00%/);
 assert.equal(await row.locator('[data-symbol]:visible').count(),subscription.product_ids.length);
 const position=()=>row.evaluate(el=>el.getBoundingClientRect().x);
 const seam=await ticker.locator('.tickerGroup').evaluateAll(([a,b])=>
  b.getBoundingClientRect().left-a.getBoundingClientRect().right);
 assert.ok(Math.abs(seam)<1);
 const x=await position();
 await p.waitForFunction(x=>document.querySelector('.tickerGroup').getBoundingClientRect().x<x-3,x);
 await ticker.hover();
 assert.equal(await row.evaluate(el=>getComputedStyle(el).animationPlayState),'paused');
 const stopped=await position();
 send('BTC-USD','9','10');
 await btc.locator('.down').waitFor();
 assert.match(await btc.innerText(),/9\.00.*-10\.00%/s);
 assert.ok(Math.abs(await position()-stopped)<1);
 send('BTC-USD','25','0');
 send('BTC-USD','80','10',350000);
 send('OTHER-USD','77','80');
 await p.click('#modeLive');
 assert.equal(feeds.length,1);
 assert.doesNotMatch(await p.innerText('#liveQuote'),/Coinbase|UTC/);
 assert.match(await btc.innerText(),/-10\.00%/);
 assert.equal(await row.locator('[data-symbol=OTHER]').count(),0);
 assert.equal(await row.evaluate(el=>getComputedStyle(el).animationPlayState),'running');
 await ticker.locator('.tickerWindow').focus();
 assert.equal(await row.evaluate(el=>getComputedStyle(el).animationPlayState),'paused');
 await p.emulateMedia({reducedMotion:'reduce'});
 assert.equal(await row.evaluate(el=>getComputedStyle(el).animationName),'none');
 for(const width of [320,390,768,1024,1440]){
  await p.setViewportSize({width,height:880});
  assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),width);
  assert.ok(await ticker.isVisible());
  await checkAlignment();
 }
 await ws.close();
 await ticker.waitFor({state:'hidden',timeout:2000});
 await p.close();
 console.log('OK · centered ticker, hover and focus pause, reduced motion, switching modes and disconnect');
}
async function liveWorkspace(browser){
 const {page:p}=await setup(browser);
 const candles=fixture.slice(-38).map(row=>({date:row.date,open:row.price-1,high:row.price+2,low:row.price-2,close:row.price}));
 const asOf=candles.at(-1).date;
 let close=candles.at(-1).close, delayed=false, expired=false, opened;
 let snapshot='live-snapshot', releaseGemini;
 const geminiReady=new Promise(resolve=>{releaseGemini=resolve});
 const card={method_id:'support_bounce',name:'Support Bounce',direction:'bullish',detected:false,
  similarity:91,shape_comparison:{baseline:87,points_above_baseline:4,reference_windows:13},
  totals:{correct:8,evaluated:12,accuracy_pct:66.67},small_sample:true,evidence:[{text:'Public rule evidence'}]};
 const condition={day:'2024-04-08',median_usd:10,volume_usd:14,ratio:1.4,group:'above'};
 const totals={evaluated:1,correct:1,accuracy_pct:null};
 card.onchain={current:condition,covered:totals,above:totals,normal:{correct:0,evaluated:0,accuracy_pct:null},
  missing:11,in_sample:0,unresolved:0,days:62,first_day:'2024-01-01',last_day:'2024-04-08',
  fetched_at:asOf+'T18:15:00Z',events:[{confirmation_date:'2024-02-04',outcome:'correct',
  condition:{...condition,day:'2024-02-03'}}]};
 await p.route('**/api/v1/onchain/solana',r=>r.fulfill({status:503}));
 let recommendations=[card];
 await p.route('**/api/v1/aggregator/**',async route=>{
  const url=new URL(route.request().url());
  const endpoint=url.pathname.split('/').at(-1);
  const chart={as_of:asOf,source:'Coinbase Exchange',status:delayed?'reconnecting':'live',
    provisional_date:asOf,updated_at:asOf+'T18:15:00Z',
    candles:delayed?[]:[...candles.slice(0,-1),{...candles.at(-1),close}]};
  if(endpoint==='chart'){
   const selected=url.searchParams.get('date');
   return route.fulfill({json:selected?{...chart,as_of:selected,status:'confirmed',provisional_date:null,candles:[{...candles.at(-1),date:selected}]}:chart});
  }
  if(endpoint==='recommendations')return route.fulfill({json:{chart,horizon:Number(url.searchParams.get('horizon')),
   calculated_at:chart.updated_at,snapshot_id:snapshot,recommendations}});
  if(endpoint==='backtests'){
   opened=route.request().postDataJSON();
   if(expired)return route.fulfill({status:409,json:{error:{code:'SNAPSHOT_EXPIRED'}}});
   return route.fulfill({json:{snapshot_id:snapshot,recommendation:card,horizon:7,matches:[
    {confirmation_date:'2024-02-04',evaluation_date:'2024-02-11',score:92,return_pct:5,outcome:'correct'}
   ]}});
  }
  await geminiReady;
  return route.fulfill({json:{status:'gemini',snapshot_id:endpoint,evidence:{
   support_bounce:[{text:'Selected Gemini evidence'}]
  }}});
 });
 await p.goto(work+'?demo=1');
 await p.waitForSelector('#backtestChart:visible');
 assert.ok(await p.isHidden('#dockBody'));
 await p.click('#sketch');
 await enterPoints(p);
 await p.fill('#strategyName','Keep this live switch draft');
 assert.match(await p.innerText('#historicalQuote'),/Simulated/);
 await p.click('#modeLive');
 await p.waitForSelector('.liveCard:visible');
 assert.doesNotMatch(await p.innerText('#liveQuote'),/Coinbase|UTC/);
 assert.equal(await p.locator('#liveQuote a[href*="coingecko"]').count(),0);
 assert.ok(await p.isHidden('#historicalQuote'));
 assert.ok(await p.isVisible('#liveSide a[href="https://www.geckoterminal.com/"]'));
 assert.match(await p.innerText('#liveChain'),/unavailable/);
 assert.match(await p.innerText('.chainSignal'),/1\.40/);
 assert.equal(await p.locator('.liveCard button').first().innerText(),'Open backtest');
 const picks=p.locator('#livePlot #livePicks button');
 assert.equal(await picks.count(),1);
 assert.match(await picks.first().innerText(),/Support Bounce/);
 assert.match(await picks.first().innerText(),/\+4 pts/);
 assert.doesNotMatch(await p.innerText('#liveSide'),/Coinbase snapshot/);
 await p.click('#liveRange [data-val="7"]');
 assert.match(await p.getAttribute('#liveCanvas','aria-label'),/2024-04-03 through 2024-04-09/);
 const containsCandle=()=>p.locator('#liveCanvas').evaluate(c=>{
  const pixels=c.getContext('2d').getImageData(0,0,c.width,c.height).data;
  return pixels.some((v,i)=>i%4===0&&v===57&&pixels[i+1]===198&&pixels[i+2]===161&&pixels[i+3]===255);
 });
 const period=await p.getAttribute('#liveCanvas','aria-label');
 assert.equal(await containsCandle(),false);
 await p.click('#themeToggle');
 assert.equal(await containsCandle(),true,'Live canvas should repaint on the same snapshot');
 assert.equal(await p.getAttribute('#liveCanvas','aria-label'),period);
 await p.click('#themeToggle');
 assert.equal(await containsCandle(),false);
 assert.equal(await p.inputValue('#liveHorizon'),'7');
 await p.click('#liveRange [data-val="38"]');
 assert.match(await p.getAttribute('#liveCanvas','aria-label'),/2024-03-03 through 2024-04-09/);
 assert.match(await p.innerText('.liveCard'),/vs baseline/);
 await p.click('.liveCard .liveEvidence summary');
 assert.match(await p.innerText('.liveCard'),/Public rule evidence/);
 close += 0.5;
 snapshot='second-live-snapshot';
 card.shape_comparison.points_above_baseline=4.9;
 await p.click('#refreshLive');
 await p.waitForSelector('#livePrice:text("199.50")');
 assert.match(await p.innerText('.liveCard'),/\+4\.9 pts/);
 assert.match(await picks.first().innerText(),/\+4\.9 pts/);
 const pending=p.waitForResponse(r=>r.url().endsWith('explanations/live-snapshot'));
 releaseGemini();
 await (await pending).finished();
 assert.doesNotMatch(await p.innerText('#liveSide'),/previous snapshot|Selected Gemini evidence/i);
 assert.match(await p.innerText('.liveCard'),/Public rule evidence/);
 delayed=true;
 await p.click('#refreshLive');
 await p.waitForSelector('#liveStatus:text("Feed delayed")');
 assert.match(await p.innerText('#livePrice'),/199.50/);
 await picks.first().click();
 await p.waitForSelector('#liveResultMatches tbody tr');
 assert.equal(await p.locator('#liveChainEvents [data-event]').count(),1);
 assert.deepEqual(opened,{snapshot_id:snapshot,method_id:card.method_id});
 await p.getByRole('button',{name:'Show match on chart for 2024-02-04'}).click();
 await p.waitForSelector('#liveMatchStatus:text("Historical match · 2024-02-04 UTC")');
 assert.match(await p.getAttribute('#liveCanvas','aria-label'),/2024-02-04 UTC/);
 assert.ok(await p.isHidden('#livePicks'));
 await p.click('#returnToLive');
 assert.ok(await picks.first().isVisible());
 assert.match(await p.getAttribute('#liveCanvas','aria-label'),new RegExp(asOf));
 expired=true;
 await p.click('.liveCard button');
 await p.waitForSelector('#reloadLiveResult:visible');
 assert.match(await p.innerText('#liveResultSummary'),/snapshot expired/i);
 assert.equal(await p.locator('#liveChainResult [data-event]').count(),0);
 delayed=false;expired=false;snapshot='new-horizon';
 recommendations=[
  {...card,method_id:'resistance_rejection',name:'Resistance Rejection',direction:'bearish',
   shape_comparison:{...card.shape_comparison,points_above_baseline:6}},
  card,
  {...card,method_id:'bullish_retest',name:'Bullish Retest',shape_comparison:null}
 ];
 await p.selectOption('#liveHorizon','14');
 await picks.nth(2).waitFor();
 assert.deepEqual(await p.locator('#liveRanks .pickName').allTextContents(),
  ['Resistance Rejection','Support Bounce','Bullish Retest']);
 assert.match(await picks.first().innerText(),/\+6 pts/);
 assert.match(await picks.last().innerText(),/—/);
 await p.setViewportSize({width:320,height:740});
 assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
 await picks.nth(1).press('Enter');
 await p.waitForSelector('#liveResultMatches tbody tr');
 assert.equal(await p.locator('#liveChainEvents [data-event]').count(),1);
 assert.deepEqual(opened,{snapshot_id:snapshot,method_id:'support_bounce'});
 recommendations=[];snapshot='empty-horizon';
 await p.selectOption('#liveHorizon','30');
 await p.waitForSelector('#liveRankingStatus:text("No comparable")');
 assert.equal(await picks.count(),0);
 assert.ok(await p.isHidden('#livePicks'));
 await p.setViewportSize({width:1366,height:768});
 await p.click('#modeBacktest');
 await p.waitForSelector('#backtestChart:visible');
 assert.equal(await p.inputValue('#strategyName'),'Keep this live switch draft');
 assert.equal(await p.locator('#draftSheet tbody tr').count(),3);
 await p.evaluate(()=>location.hash='strategies');
 await p.waitForSelector('#strategies:visible');
 assert.ok(await p.isVisible('#backtestChart'));
 await p.close();
 console.log('OK · chart rankings, live ranges, keyboard backtest, reconnect, stale Gemini, expiry and sketch restore');
}
(async()=>{
 const browser=await chromium.launch(process.env.BROWSER_CHANNEL?{channel:process.env.BROWSER_CHANNEL}:{});
 try{
  if(process.argv.includes('--theme')){await require('./theme.cjs')(browser,setup,work);assert.deepEqual(errors,[]);return}
  if(process.argv.includes('--market-years')){await marketYears(browser);assert.deepEqual(errors,[]);return}
  if(process.argv.includes('--workspace-ux')){await workspaceUX(browser);assert.deepEqual(errors,[]);return}
  if(!process.argv.includes('--drawings-only')){
   await require('./theme.cjs')(browser,setup,work);
   await marketYears(browser);
   await workspaceUX(browser);
   await primaryTicker(browser);await marketTicker(browser);await backtestLive(browser);await strategyLabels(browser);await chartHeatmap(browser);await periodChart(browser);await local(browser);await demo(browser);await charts(browser);await mock(browser);await liveWorkspace(browser);
  }
  await require('./drawings.cjs')(browser,setup,work);assert.deepEqual(errors,[]);
 }finally{await browser.close()}
})().catch(error=>{console.error(error);process.exitCode=1});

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
async function setup(browser,remote=false,hasTouch=false){
 const page=await browser.newPage({hasTouch,viewport:{width:1366,height:768},reducedMotion:'reduce'});
 page.setDefaultTimeout(40000);
 page.on('pageerror',e=>errors.push(e.message));
 const calls=[];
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
    return reply({...metadata,bars:fixture.map(r=>({...r,open:r.price,high:r.price+1,low:r.price-1,close:r.price}))})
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
   body:fs.readFileSync(file,'utf8').replace('name="backsketch-api" content="/api/v1"','name="backsketch-api" content=""')});
  return route.fulfill({path:file})
 });
 return {page,calls};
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
async function local(browser){
 const {page:p}=await setup(browser);
 await p.goto(work+'?pattern=double');
 await p.waitForSelector('#summary .scoreValue');
 assert.equal(p.url(),work+'#workspace');
 await p.click('#compareMethods');
 await p.click('#runComparison');
 await p.waitForSelector('#compareGraph svg');
 assert.equal(await p.locator('.methodCards>button').count(),2);
 assert.equal(await p.innerText('.methodCards button:first-child strong'),await p.innerText('#summary .scoreValue'));
 await p.click('#closeCompare');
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
 await p.click('nav [href="#results"]');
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
 await p.click('nav [href="#strategies"]');
 await p.click('#strategies [data-do="draw"]');
 await p.click('#keep');
 await p.waitForSelector('#editor:visible');
 await p.click('#customDates');
 await p.fill('#to','2023-12-31');
 await p.click('#save');
 await p.waitForSelector('#draftStatus:text("Saved")');
 const stored=await p.evaluate(()=>JSON.parse(localStorage.getItem('backsketch.strategies'))[0]);
 assert.equal(stored.draft.up.startDate,'2024-01-10');
 await p.click('nav [href="#strategies"]');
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
 await p.click('nav [href="#results"]');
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
 await p.click('nav [href="#strategies"]');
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
 await p.click('nav [href="#strategies"]');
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
 await p.click('#fit');
 assert.equal(await p.locator('#workPlot .candle').count(),100);
 await p.click('nav [href="#results"]');
 assert.match(await p.innerText('#report'),/Imported CSV/i);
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
 // Scrolling past the heatmap must keep setup usable on short laptop screens.
 for(const height of [460,620,768]){
  await p.setViewportSize({width:1366,height});
  await p.evaluate(()=>window.scrollTo(0,document.documentElement.scrollHeight));
  const panel=await p.locator('.setup').evaluate(el=>{
   const rect=el.getBoundingClientRect(),run=el.querySelector('#run').getBoundingClientRect();
   return {top:rect.top,bottom:rect.bottom,runTop:run.top,runBottom:run.bottom,scrollY};
  });
  assert.ok(panel.scrollY>100 && Math.abs(panel.top)<1 && panel.bottom<=height+1,'setup at '+height);
  assert.ok(panel.runTop>0 && panel.runBottom<=height,'run button at '+height);
 }
 await p.setViewportSize({width:1366,height:460});
 await p.click('#advanced summary');
 await p.locator('#move').scrollIntoViewIfNeeded();
 const move=await p.locator('#move').boundingBox(),run=await p.locator('#run').boundingBox();
 assert.ok(move.y>=0 && move.y+move.height<=run.y && run.y+run.height<=460,'advanced input above Run');
 await p.click('#advanced summary');
 await p.evaluate(()=>window.scrollTo(0,0));
 for(const width of [320,390,768,1024,1366]){
  await p.setViewportSize({width,height:800});
  assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'heatmap overflow at '+width);
  if(width<=1100)assert.notEqual(await p.locator('.setup').evaluate(el=>getComputedStyle(el).position),'sticky')
 }
 await p.click('nav [href="#workspace"]');
 assert.match(await p.innerText('#inspector'),/Bearish/);
 await p.close();
 console.log('OK · normalized D axis, template toggle, candle replay, CoinGecko depth values, timeline controls and responsive layout');
}
async function mock(browser){
 const {page:p,calls}=await setup(browser,true);
 await p.goto(work+'#workspace');
 await p.waitForSelector('#reconnect');
 assert.match(await p.innerText('#connection'),/temporarily unavailable/);
 assert.ok(await p.isHidden('#workspace'));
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
 await p.click('#viewHeat');
 await p.waitForSelector('#levelSource:text("Saved depth")');
 assert.ok(await p.locator('[data-market]').count()>0);
 await p.click('#reloadHeat');
 await p.waitForSelector('#depthDetail:has-text("Test venue")');
 const detail=await p.innerText('#depthDetail');
 await p.click('#reloadHeat');
 await p.waitForSelector('#levelSource:text("Last known")');
 assert.equal(await p.innerText('#depthDetail'),detail);
 assert.equal(calls.filter(c=>c.key==='/workspace/depth.json'&&c.method==='GET').length,3);
 await p.click('nav [href="#workspace"]');
 assert.match(await p.innerText('#summary'),/needs both directions/);
 console.log('OK · mock API, snapshot recovery, 503, 429, retries, strategy save, pagination, match detail, both and partial results');
 await p.close();
}
(async()=>{
 const browser=await chromium.launch(process.env.BROWSER_CHANNEL?{channel:process.env.BROWSER_CHANNEL}:{});
 try{
  if(!process.argv.includes('--drawings-only')){
   await local(browser);await demo(browser);await charts(browser);await mock(browser);
  }
  await require('./drawings.cjs')(browser,setup,work);assert.deepEqual(errors,[]);
 }finally{await browser.close()}
})().catch(error=>{console.error(error);process.exitCode=1});

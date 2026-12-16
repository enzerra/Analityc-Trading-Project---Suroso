
function setupLiveWorkspace(apiBase, revealResults) {
 const canvas = $('liveCanvas'), plot = canvas.getContext('2d');
 const day = 86400000, interval = 5000;
 const price = new Intl.NumberFormat('en-US', {style:'currency',currency:'USD'});
 const decimal = new Intl.NumberFormat('en-US', {maximumFractionDigits:2});
 const date = new Intl.DateTimeFormat('en-US', {month:'short',day:'numeric',timeZone:'UTC'});
 const time = new Intl.DateTimeFormat('en-GB', {hour:'2-digit',minute:'2-digit',second:'2-digit',timeZone:'UTC'});
 const signedPoints = value => (value > 0 ? '+' : '') + decimal.format(value);
 const utc = stamp => stamp ? time.format(new Date(stamp)) + ' UTC' : '';
 let scope, timer, chart, ranking, activeBacktest, hover, busy = false, queued = false;
 const picks = $('livePicks');
 let daysVisible = 38;
 let nextExplanation = 0;
 let matchRequest, matchChart, explained;

 function node(parent, tag, className, content) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (content !== undefined) element.textContent = content;
  parent.append(element);
  return element;
 }

 async function request(path, signal, body) {
  const response = await fetch(apiBase + '/aggregator' + path, {
   signal: AbortSignal.any([signal, AbortSignal.timeout(20000)]),
   cache: 'no-store',
   ...(body ? {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)} : {}),
  });
  const payload = await response.json();
  if (!response.ok) {
   const error = new Error(payload.error?.message || 'The live request failed.');
   error.code = payload.error?.code;
   throw error;
  }
  return payload;
 }

 function barsChanged(before, after) {
  return !before || before.length !== after.length || after.some((bar,i) =>
   ['date','open','high','low','close'].some(key => before[i][key] !== bar[key]));
 }

 // Only the chart feed is shared. Backtest never requests rankings or Gemini.
 function watchBacktest(after, update) {
  const controller = new AbortController();
  const {signal} = controller;
  let pending = false, latest = 0, cached;
  async function poll() {
   if (pending || document.hidden || signal.aborted) return;
   pending = true;
   let quote = null;
   try {
    const feed = await request('/chart', signal);
    if (signal.aborted) return;
    const now = Date.now(), stamp = Date.parse(feed.updated_at);
    const today = dateStr(now);
    if (feed.product !== 'SOL-USD' || !['CoinGecko','Coinbase Exchange'].includes(feed.source) || feed.utc_today !== today ||
        feed.status !== 'live' || feed.as_of !== today || feed.provisional_date !== today ||
        !Number.isFinite(stamp) || dateStr(stamp) !== today || (feed.source === cached?.provider && stamp < latest) ||
        Math.abs(now - stamp) > 60000) throw Error('Delayed feed');
    // A tab can stay open across midnight. Bridge only consecutive daily
    // bars after the frozen CoinGecko cutoff and keep them display-only.
    const bars = feed.candles.filter(bar => bar.date > after);
    const previous = feed.candles.at(-2);
    if (bars.at(-1)?.date !== today || previous?.date !== dateStr(now - day) ||
        !Number.isFinite(previous.close) || previous.close <= 0 ||
        bars.some(({date,open,high,low,close},i) =>
         date !== dateStr(Date.parse(after) + (i+1)*day) ||
         ![open,high,low,close].every(v => Number.isFinite(v) && v > 0) ||
         high < Math.max(open,close) || low > Math.min(open,close))) throw Error('Invalid candles');
    latest = stamp;
    let preview = cached?.bars;
    if (feed.source !== cached?.provider || barsChanged(preview,bars) || previous.close !== preview.at(-1).previousClose) {
     preview = bars.map(bar => ({...bar,price:bar.close}));
     preview.at(-1).previousClose = previous.close;
    }
    cached = {bars:preview,time:utc(stamp),provider:feed.source,source:feed.source==='CoinGecko'?'CoinGecko':'Coinbase'};
    quote = cached;
   } catch {
    if (cached?.bars.at(-1).date !== dateStr(Date.now())) cached = null;
    quote = {...cached, delayed:true};
   } finally {
    pending = false;
   }
   if (!signal.aborted) update(quote);
  }
  void poll();
  const timer = setInterval(poll,interval);
  document.addEventListener('visibilitychange',poll,{signal});
  return () => { controller.abort(); clearInterval(timer); };
 }

 // Anchor the list near the last candle when the wicks leave enough room.
 // On crowded charts reserve space outside the price scale instead.
 function positionPicks(width, height, candles, start, min, max) {
  const bounds = {left:8, right:width-64, top:20, bottom:height-30};
  picks.hidden = !!matchChart || !$('liveRanks').childElementCount;
  if (picks.hidden) return bounds;
  const w = picks.offsetWidth, h = picks.offsetHeight;
  const spacing = (bounds.right-bounds.left)/daysVisible;
  const span = candles.filter(bar =>
   (daysVisible - 1 - (Date.parse(bar.date)-start)/day) * spacing <= w + 8);
  const y = quote => bounds.top + (max - quote) * (bounds.bottom - bounds.top) / (max - min);
  const high = y(Math.max(...span.map(bar => bar.high)));
  const low = y(Math.min(...span.map(bar => bar.low)));
  let top = 0, right = 64;
  if (width >= 520 && high - h >= bounds.top + 16) {
   top = high - h - 16;
  } else if (width >= 520 && low + h <= bounds.bottom - 16) {
   top = low + 16;
  } else if (height < h + 200 && width >= 520) {
   bounds.right -= w + 16;
   top = (height-h)/2;
   right = 0;
  } else {
   bounds.top += h;
   right = width < 520 ? 0 : 64;
  }
  picks.style.right = right + 'px';
  picks.style.top = Math.round(top) + 'px';
  return bounds;
 }

 function draw() {
  const width = canvas.clientWidth, height = canvas.clientHeight;
  if (width < 100 || height < 100) return;
  const scale = devicePixelRatio || 1;
  canvas.width = Math.round(width * scale); canvas.height = Math.round(height * scale);
  plot.scale(scale,scale);
  const visibleChart = matchChart || chart;
  const start = firstVisibleDay(visibleChart);
  const candles = visibleChart?.candles.filter(bar => Date.parse(bar.date) >= start) || [];
  $('liveTooltip').hidden = true;
  const last = candles.at(-1);
  if (!last) { picks.hidden = true; return; }
  const low = Math.min(...candles.map(bar => bar.low)), high = Math.max(...candles.map(bar => bar.high));
  const pad = (high - low) * 0.09 || high * 0.01;
  const min = low - pad, max = high + pad;
  const {left,right,top,bottom} = positionPicks(width,height,candles,start,min,max);
  const spacing = (right - left) / daysVisible;
  const x = index => left + (index + 0.5) * spacing;
  const y = quote => top + (max - quote) * (bottom - top) / (max - min);
  function line(x1,y1,x2,y2) {
   plot.beginPath(); plot.moveTo(x1,y1); plot.lineTo(x2,y2); plot.stroke();
  }
  const theme = canvasTheme();
  plot.font = '11px ' + theme.font;
  plot.textBaseline = 'middle';
  plot.fillStyle = theme.axis; plot.strokeStyle = theme.grid;
  if (theme.mode === 'dark') plot.setLineDash([1,3]);
  for (let index = 0; index <= 5; index++) {
   const level = max - (max - min) * index / 5;
   line(left,y(level),right,y(level));
   if (Math.abs(y(level)-y(last.close)) > 18) plot.fillText(decimal.format(level),right+8,y(level));
  }
  const labelStep = Math.max(1,Math.ceil(66 / spacing));
  for (let index = 0; index < daysVisible; index += labelStep) {
   line(x(index),top,x(index),bottom);
   plot.fillText(date.format(new Date(start + index * day)),x(index),height-11);
  }

  plot.setLineDash([]);
  const body = Math.min(36,Math.max(2, spacing * 0.58));
  for (const bar of candles) {
   const center = x((Date.parse(bar.date)-start)/day);
   plot.strokeStyle = plot.fillStyle = bar.close >= bar.open ? theme.up : theme.down;
   line(center,y(bar.high),center,y(bar.low));
   const upper = y(Math.max(bar.open,bar.close));
   const size = Math.max(2,Math.abs(y(bar.open)-y(bar.close)));
   if (bar.date === visibleChart.provisional_date) plot.strokeRect(center-body/2,upper,body,size);
   else plot.fillRect(center-body/2,upper,body,size);
  }

  if (matchChart) {
   const selected = x((Date.parse(matchChart.as_of) - start) / day);
   plot.strokeStyle = theme.ink;
   plot.strokeRect(selected-body/2-3,y(last.high)-5,body+6,y(last.low)-y(last.high)+10);
  }
  const lastColor = last.close >= last.open ? theme.up : theme.down;
  const dark = theme.mode === 'dark';
  plot.strokeStyle = dark ? lastColor : theme.last; plot.setLineDash([4,4]);
  line(left,y(last.close),right,y(last.close));
  plot.setLineDash([]);
  plot.fillStyle = dark ? lastColor : theme.ink; plot.fillRect(right+2,y(last.close)-9,58,18);
  plot.fillStyle = theme.paper; plot.fillText(decimal.format(last.close),right+7,y(last.close));

  const index = hover == null ? -1 : Math.floor((hover-left)/spacing);
  const hovered = candles.find(bar => Date.parse(bar.date) === start + index * day);
  if (hovered) {
   plot.strokeStyle = theme.cross; plot.setLineDash([3,4]);
   line(x(index),top,x(index),bottom);
   const tip = $('liveTooltip');
   tip.textContent = hovered.date + ' · O ' + decimal.format(hovered.open) + ' · H ' + decimal.format(hovered.high)
    + ' · L ' + decimal.format(hovered.low) + ' · C ' + decimal.format(hovered.close);
   tip.style.top = Math.max(8,top-8) + 'px';
   tip.hidden = false;
  }
 }

 function renderChart(next) {
  chart = next;
  const last = next.candles.at(-1), previous = next.candles.at(-2);
  $('livePrice').textContent = last ? price.format(last.close) : '—';
  if (last && previous && Date.parse(last.date)-Date.parse(previous.date) === day) {
   const change = (last.close/previous.close-1)*100;
   $('liveChange').textContent = signedPoints(change) + '%';
   $('liveChange').className = change >= 0 ? 'up' : 'down';
  } else $('liveChange').textContent = '';
  $('livePrice').title = next.updated_at ? (next.source === 'CoinGecko' ? 'CoinGecko' : 'Coinbase') + ' · ' + utc(next.updated_at) : '';
  $('liveStatus').dataset.state = next.status;
  $('liveStatus').textContent = {
   live:'Live · provisional candle', confirmed:'Closed candle',
   reconnecting:'Feed delayed', gap:'Incomplete daily candles',
  }[next.status] || 'Waiting for data';
  if (!matchChart) setChartLabel(next);
  draw();
 }

 const firstVisibleDay = data => Date.parse(data?.as_of) - (daysVisible - 1) * day;

 function setChartLabel(data) {
  const last = data?.candles.at(-1);
  const start = firstVisibleDay(data);
  const first = data?.candles.find(bar => Date.parse(bar.date) >= start);
  canvas.setAttribute('aria-label',first && last ? data.source + ' SOL/USD daily candles from ' + first.date + ' through ' + last.date + ' UTC, last price ' + price.format(last.close) : 'Waiting for SOL/USD candles');
 }

 function resetMatch() {
  matchRequest?.abort();
  matchChart = null;
  $('liveMatchView').hidden = true;
  setChartLabel(chart);
  draw();
 }

 async function openMatch(date,source) {
  matchRequest?.abort();
  const load = matchRequest = new AbortController();
  const signal = AbortSignal.any([scope.signal,load.signal]);
  $('liveMatchView').hidden = false;
  $('liveMatchStatus').textContent = 'Loading daily candles for ' + date + ' UTC…';
  try {
   const provider = source === 'CoinGecko' ? 'coingecko' : 'coinbase';
   const result = await request('/chart?date=' + encodeURIComponent(date) + '&provider=' + provider,signal);
   if (signal.aborted) return;
   if (result.source !== source || result.candles.at(-1)?.date !== date) throw new Error('Candle unavailable for ' + date + ' UTC.');
   matchChart = result;
   $('liveMatchStatus').textContent = 'Historical match · ' + date + ' UTC';
   setChartLabel(result);
   draw();
   if (innerWidth <= 850) $('liveChart').scrollIntoView({block:'nearest'});
  } catch (error) {
   if (!signal.aborted) $('liveMatchStatus').textContent = error.message;
  }
 }

 function renderAvailableChart(next) {
  if (next.status !== 'live' && ranking) renderChart({...ranking.chart,status:next.status});
  else renderChart(next);
 }

 function notice(text) {
  $('liveNotice').textContent = text;
  $('liveNotice').hidden = !text;
 }

 function evidence(list, facts) {
  list.replaceChildren();
  for (const fact of facts) node(list,'li','',fact.text);
 }

 function rankingStatus(message) {
  $('liveRankingStatus').hidden = !message;
  $('liveRankingStatus').textContent = message;
 }

 function renderRanking(next) {
  const root = $('liveCards');
  const focus = document.activeElement?.closest('.liveCard')?.dataset.method;
  const expanded = new Set([...root.children].filter(card => card.querySelector('details').open)
   .map(card => card.dataset.method));
  const ranks = $('liveRanks');
  const focusedPick = ranks.contains(document.activeElement) ? document.activeElement.dataset.method : null;
  root.replaceChildren();
  ranks.replaceChildren();
  const methods = next.recommendations;
  rankingStatus(methods.length ? '' : 'No comparable candidates in this snapshot.');
  $('livePickTitle').textContent = methods.length === 1 ? 'Top candidate' : 'Top ' + methods.length + ' candidates';
  for (const [index,method] of methods.entries()) {
   const comparison = method.shape_comparison, totals = method.totals;
   const score = comparison ? signedPoints(comparison.points_above_baseline) + ' pts' : '—';
   const bullish = method.direction === 'bullish';
   const direction = bullish ? 'Bullish' : 'Bearish';
   const open = () => backtest(next.snapshot_id,method,next.chart.updated_at || next.calculated_at,next.chart.source);
   const pick = node(node(ranks,'li'),'button');
   pick.type = 'button';
   pick.dataset.method = method.method_id;
   pick.title = 'Open backtest · ' + method.name;
   pick.setAttribute('aria-label',pick.title + ', ' + direction + ', ' + score + ' vs baseline');
   node(pick,'span','pickIndex',index + 1);
   node(pick,'span',bullish ? 'up' : 'down').innerHTML = icon('predict');
   node(pick,'span','pickName',method.name);
   node(pick,'strong','',score);
   pick.onclick = open;
   if (focusedPick === method.method_id) pick.focus({preventScroll:true});
   const card = node(root,'li','liveCard');
   card.dataset.method = method.method_id;
   const header = node(card,'div','liveCardHeading');
   node(header,'h3','',method.name);
   node(header,'span',bullish ? 'up' : 'down',direction);
   node(card,'p','sub',method.detected ? 'Detected on the open candle' : 'Developing pattern');
   const metrics = node(card,'div','liveMetrics');
   const relative = node(metrics,'div');
   node(relative,'span','','vs baseline');
   node(relative,'strong','',score);
   const historical = node(metrics,'div');
   node(historical,'span','',totals.accuracy_pct === null ? 'Correct / evaluated' : 'Historical accuracy');
   node(historical,'strong','',totals.accuracy_pct === null
    ? totals.correct+' / '+totals.evaluated
    : decimal.format(totals.accuracy_pct) + '%');
   node(card,'p','sub',totals.accuracy_pct === null
    ? 'Accuracy requires 10 evaluated matches.'
    : totals.correct + ' of ' + totals.evaluated + ' matched the direction' + (method.small_sample ? ' · small sample' : ''));
   chain.annotate(card,method.onchain);
   const facts = node(card,'details','liveEvidence');
   facts.open = expanded.has(method.method_id);
   node(facts,'summary','','Rule evidence');
   const raw = 'Shape score ' + decimal.format(method.similarity) + '/100';
   node(facts,'p','sub',comparison
    ? raw + ' · baseline ' + decimal.format(comparison.baseline) + '/100 · ' + comparison.reference_windows + ' reference charts'
    : raw + ' · limited reference history');
   evidence(node(facts,'ul'),method.evidence);
   const button = node(card,'button','outline','Open backtest');
   button.type = 'button';
   button.onclick = open;
   if (focus === method.method_id) button.focus({preventScroll:true});
  }
 }

 function showExplanation() {
  if (!explained || ranking?.snapshot_id !== explained.snapshot_id) return;
  const result = explained;
  for (const card of $('liveCards').children) {
   const facts = result.evidence[card.dataset.method];
   if (!facts?.length) continue;
   card.querySelector('summary').textContent = 'Gemini analysis';
   evidence(card.querySelector('ul'),facts);
  }
 }

 async function explain(snapshot, signal) {
  if (explained?.snapshot_id === snapshot.snapshot_id || Date.now() < nextExplanation) return;
  nextExplanation = Date.now() + 60000;
  try {
   const result = await request('/explanations/'+encodeURIComponent(snapshot.snapshot_id),signal);
   if (signal.aborted || snapshot.snapshot_id !== result.snapshot_id || result.status !== 'gemini') return;
   if (ranking?.snapshot_id !== result.snapshot_id) return;
   explained = result;
   showExplanation();
  } catch {
   // Rule evidence stays available for this snapshot.
  }
 }

 function candlesChanged(next) {
  const previous = ranking?.chart;
  return !previous || previous.source !== next.source || previous.status !== next.status || previous.as_of !== next.as_of ||
   barsChanged(previous.candles,next.candles);
 }

 async function refresh(force = false) {
  const signal = scope?.signal;
  if (!signal || signal.aborted) return;
  if (busy) { queued ||= force; return; }
  busy = true;
  $('refreshLive').disabled = true;
  try {
   const next = await request('/chart',signal);
   if (signal.aborted) return;
   if (next.status !== 'live' || !ranking) renderAvailableChart(next);
   if (next.status !== 'live') {
    notice(ranking ? 'Last complete ranking is still shown. Waiting for the price feed to reconnect.'
     : next.status === 'gap' ? 'Analysis needs 38 consecutive daily candles.' : 'Waiting for a fresh SOL price.');
    return;
   }
   notice('');
   const horizon = $('liveHorizon').value;
   if (!force && ranking?.horizon === Number(horizon) && !candlesChanged(next)) {
    renderChart(next);
    if (ranking.recommendations.length) void explain(ranking,signal);
    return;
   }
   const report = await request('/recommendations?horizon=' + encodeURIComponent(horizon),signal);
   if (signal.aborted || horizon !== $('liveHorizon').value) return;
   if (report.chart.status !== 'live') {
    renderAvailableChart(report.chart);
    notice(ranking ? 'Last complete ranking is still shown. Waiting for the price feed to reconnect.'
      : 'Waiting for a complete live snapshot.');
    return;
   }
   if (ranking?.snapshot_id !== report.snapshot_id) {
    ranking = report;
    renderRanking(report);
    showExplanation();
   }
   renderChart(report.chart);
   if (report.recommendations.length) void explain(report,signal);
  } catch (error) {
   if (signal.aborted) return;
   $('liveStatus').dataset.state = 'reconnecting';
   $('liveStatus').textContent = 'Feed delayed';
   notice((ranking ? 'Last available ranking · ' : '') + error.message);
  } finally {
   if (!signal.aborted) {
    busy = false;
    $('refreshLive').disabled = false;
    if (queued) { queued = false; void refresh(true); }
   }
  }
 }

 async function backtest(snapshot, method, stamp, source) {
  if (!scope) return;
  activeBacktest?.abort();
  resetMatch();
  const load = activeBacktest = new AbortController();
  const signal = AbortSignal.any([scope.signal,load.signal]);
  revealResults();
  $('liveResultTitle').textContent = method.name + ' · snapshot backtest';
  $('liveResultSummary').textContent = 'Loading historical matches…';
  $('liveChainResult').replaceChildren();
  $('liveResultMatches').replaceChildren();
  $('reloadLiveResult').hidden = true;
  try {
   const result = await request('/backtests',signal,{snapshot_id:snapshot, method_id:method.method_id});
   if (signal.aborted) return;
   if (result.snapshot_id !== snapshot || result.recommendation.method_id !== method.method_id)
    throw Error('Snapshot mismatch. Reload this candidate.');
   const totals = result.recommendation.totals;
   chain.snapshot(result,date => openMatch(date,source));
   $('liveResultSummary').textContent = 'SOL/USD · ' + utc(stamp) + ' · ' + result.horizon + ' days · '
    + totals.correct + ' / ' + totals.evaluated + ' matched the direction'
    + (totals.accuracy_pct === null ? ' · at least 10 outcomes needed for a percentage' : ' · ' + decimal.format(totals.accuracy_pct) + '%');
   if (!result.matches.length) return;
   const table = node($('liveResultMatches'),'table');
   const headers = table.createTHead().insertRow();
   for (const label of ['Pattern date','Evaluation date','Shape score','Price change','Outcome']) {
    node(headers,'th','',label).scope = 'col';
   }
   const body = table.createTBody();
   for (const match of result.matches) {
    const row = body.insertRow();
    const date = node(row.insertCell(),'button','',match.confirmation_date);
    date.type = 'button';
    date.setAttribute('aria-label','Show match on chart for ' + match.confirmation_date);
    date.onclick = () => openMatch(match.confirmation_date,source);
    for (const value of [match.evaluation_date,decimal.format(match.score)+'/100',
     match.return_pct === null ? '—' : signedPoints(match.return_pct)+'%',
     {correct:'Correct',incorrect:'Incorrect',unresolved:'Unresolved'}[match.outcome] || match.outcome]) {
     row.insertCell().textContent = value;
    }
   }
  } catch (error) {
   if (signal.aborted) return;
   const expired = error.code === 'SNAPSHOT_EXPIRED';
   $('liveResultSummary').textContent = expired ? 'This snapshot expired. Refresh and select a new candidate.' : error.message;
   $('reloadLiveResult').hidden = !expired;
  }
 }

 toggle('liveRange',String(daysVisible));
 segmented('liveRange',value => {
  daysVisible = Number(value);
  toggle('liveRange',value);
  setChartLabel(matchChart || chart);
  draw();
 });
 $('returnToLive').onclick = resetMatch;
 $('liveHorizon').onchange = () => {
  ranking = null;
  $('liveCards').replaceChildren();
  $('liveRanks').replaceChildren();
  rankingStatus('Updating candidates…');
  draw();
  void refresh(true);
 };
 $('refreshLive').onclick = () => refresh(true);
 $('reloadLiveResult').onclick = () => {
  $('reloadLiveResult').hidden = true;
  $('liveResultSummary').textContent = 'Choose a candidate from the refreshed ranking.';
  void refresh(true);
 };
 canvas.addEventListener('pointermove', event => { hover = event.offsetX; draw(); });
 canvas.addEventListener('pointerleave', () => { hover = null; draw(); });
 window.addEventListener('themechange', draw);
 new ResizeObserver(draw).observe($('livePlot'));

 return {
  watchBacktest,
  start() {
   if (scope) return;
   scope = new AbortController();
   if (!ranking) rankingStatus('Analyzing SOL/USD candles…');
   draw();
   void refresh(true);
   timer = setInterval(() => { if (!document.hidden) void refresh(); },interval);
  },
  stop() {
   if (!scope) return;
   scope.abort();
   resetMatch();
   scope = null;
   clearInterval(timer);
   busy = queued = false;
  },
 };
}

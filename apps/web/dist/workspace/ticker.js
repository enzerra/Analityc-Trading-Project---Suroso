// Shared CoinGecko quotes serve both modes. Only open a public socket during outages.
(() => {
 const ticker = document.getElementById('marketTicker');
 const viewport = ticker.querySelector('.tickerWindow');
 const display = document.getElementById('displayDialog');
 const mode = document.getElementById('tickerMode');
 const preference = userStorageKey('marketTicker');
 const reduced = matchMedia('(prefers-reduced-motion: reduce)');
 const hidden = () => document.hidden || mode.value === 'hidden';
 const maxAge = 5 * 60 * 1000;
 const products = 'BTC ETH XRP DOGE ADA AVAX LINK LTC BCH DOT UNI XLM AAVE ETC'.split(' ').map(symbol => symbol + '-USD');
 const money = digits => new Intl.NumberFormat('en-US', {
  style:'currency', currency:'USD', minimumFractionDigits:digits, maximumFractionDigits:digits,
 });
 const dollars = money(2), fractions = money(4), small = money(5);
 const quotes = new Map();
 const group = document.createElement('div');
 group.className = 'tickerGroup';
 for (const product of products) {
  const symbol = product.split('-')[0];
  const item = document.createElement('div');
  item.dataset.symbol = symbol;
  item.hidden = true;
  item.innerHTML = `<img src="../assets/coins/${symbol.toLowerCase()}.svg" width="22" height="22" alt="">
   <strong>${symbol}</strong><span></span><small></small>`;
  group.append(item);
 }
 // Two identical rows move by exactly one row width. Updating a quote in
 // place keeps the animation at the same position across market updates.
 const copy = group.cloneNode(true);
 copy.setAttribute('aria-hidden','true');
 viewport.append(group,copy);
 function displayMode() {
  const still = mode.value === 'static' || reduced.matches;
  ticker.classList.toggle('static',still);
  viewport.scrollLeft = 0;
  document.getElementById('tickerHint').textContent = mode.value === 'hidden'
   ? 'Ticker updates are off. The SOL/USD chart stays active.'
   : still ? (mode.value === 'scrolling' ? 'Reduced motion is on. ' : '') +
    'Scroll by hand. Prices still update automatically.'
   : 'Prices scroll automatically. Hover or focus the ticker to pause.';
 }
 try {
  const saved = localStorage.getItem(preference);
  if (['scrolling','static','hidden'].includes(saved)) mode.value = saved;
 } catch { /* Preferences remain available in this tab. */ }
 document.getElementById('displayOptions').onclick = () => display.showModal();
 document.getElementById('closeDisplay').onclick = () => display.close();
 document.getElementById('openGuide').onclick = () => { display.close(); help(); };
 mode.onchange = () => {
  try { localStorage.setItem(preference, mode.value); } catch { /* Session only. */ }
  displayMode();
  if (hidden()) disconnect();
  else if (ticker.hidden) void load();
 };
 reduced.addEventListener('change',displayMode);
 displayMode();

 let socket, retry, expiry, frame, refresh, pending, backoff = 2000;
 let source = 'CoinGecko';
 function paint() {
  frame = 0;
  const now = Date.now();
  products.forEach((id,i) => {
   const quote = quotes.get(id);
   const stale = !quote || now - quote.time > maxAge;
   if (!stale && !quote.changed) return;
   if (stale) quotes.delete(id);
   for (const row of [group,copy]) {
    const item = row.children[i];
    if (item.hidden !== stale) item.hidden = stale;
    if (stale) continue;
    const {price,change} = quote;
    item.title = source + ' · 24h change · ' + new Date(quote.time).toISOString().slice(11,19) + ' UTC';
    item.querySelector('span').textContent = (price >= 10 ? dollars : price >= 1 ? fractions : small).format(price);
    const delta = item.querySelector('small');
    delta.textContent = (change > 0 ? '+' : '') + change.toFixed(2) + '%';
    delta.className = change > 0 ? 'up' : change < 0 ? 'down' : '';
   }
   if (quote) quote.changed = false;
  });
  ticker.dataset.source = source;
  ticker.hidden = quotes.size < 3;
 }

 function stopSocket() {
  clearTimeout(retry);
  clearTimeout(expiry);
  cancelAnimationFrame(frame);
  frame = 0;
  if (socket) {
   socket.onclose = socket.onmessage = socket.onopen = null;
   socket.close();
   socket = null;
  }
  quotes.clear();
 }
 function reconnect() {
  stopSocket();
  ticker.hidden = true;
  if (hidden()) return;
  retry = setTimeout(connect,backoff);
  backoff = Math.min(backoff * 2,60000);
 }
 function connect() {
  if (hidden() || socket) return;
  clearTimeout(retry);
  stopSocket();
  source = 'Coinbase';
  ticker.hidden = true;
  try {
   socket = new WebSocket('wss://ws-feed.exchange.coinbase.com');
  } catch {
   reconnect();
   return;
  }
  expiry = setTimeout(reconnect,30000);
  socket.onclose = reconnect;
  socket.onopen = () => socket.send(JSON.stringify({
   type:'subscribe', product_ids:products, channels:['ticker_batch'],
  }));
  socket.onmessage = event => {
   let data;
   try { data = JSON.parse(event.data); } catch { return; }
   if (data?.type !== 'ticker' || !products.includes(data.product_id)) return;
   const id = data.product_id, price = Number(data.price), open = Number(data.open_24h);
   const time = Date.parse(data.time), age = Date.now() - time;
   if (![price,open,time].every(Number.isFinite) || price <= 0 || open <= 0 ||
       age > maxAge || age < -60000 || time < quotes.get(id)?.time) return;
   const change = Math.round((price / open - 1) * 10000) / 100;
   if (!Number.isFinite(change)) return;
   quotes.set(id,{price,change,time,changed:true});
   backoff = 2000;
   clearTimeout(expiry);
   expiry = setTimeout(reconnect,45000);
   if (!frame) frame = requestAnimationFrame(paint);
  };
 }
 async function load() {
  if (hidden() || pending) return;
  clearTimeout(refresh);
  const request = pending = new AbortController();
  try {
   const res = await fetch('/api/v1/aggregator/ticker',{
    signal:AbortSignal.any([request.signal,AbortSignal.timeout(8000)]),cache:'no-store',
   });
   if (!res.ok) throw Error('Market data unavailable');
   const data = await res.json();
   if (request.signal.aborted) return;
   if (data.source !== 'CoinGecko' || data.currency !== 'USD') throw Error('Unexpected source');
   const fresh = new Map();
   for (const id of products) {
    const row = data.quotes?.[id.split('-')[0]];
    if (!row || ![row.price,row.change,row.time].every(Number.isFinite)) continue;
    const time = row.time*1000, age = Date.now()-time;
    if (row.price <= 0 || row.change < -100 || age < -10000 || age > 180000) continue;
    fresh.set(id,{price:row.price,change:row.change,time,changed:true});
   }
   if (fresh.size < 3) throw Error('Incomplete market data');
   stopSocket();
   source = 'CoinGecko';
   backoff = 2000;
   for (const [id,quote] of fresh) quotes.set(id,quote);
   paint();
  } catch {
   if (!request.signal.aborted) connect();
  } finally {
   if (request === pending) {
    pending = null;
    refresh = setTimeout(load,30000);
   }
  }
 }
 function disconnect() {
  clearTimeout(refresh);
  pending?.abort();
  pending = null;
  stopSocket();
  ticker.hidden = true;
 }
 document.addEventListener('visibilitychange',() => document.hidden ? disconnect() : load());
 window.addEventListener('pagehide',disconnect);
 window.addEventListener('pageshow',e=>{ if (e.persisted) load(); });
 void load();
})();

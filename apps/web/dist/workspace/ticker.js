// A single public feed serves both modes. These quotes never enter a SOL test.
(() => {
 const ticker = document.getElementById('marketTicker');
 const viewport = ticker.querySelector('.tickerWindow');
 const pause = document.getElementById('pauseTicker');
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
 pause.onclick = () => {
  const paused = ticker.classList.toggle('paused');
  pause.title = paused ? 'Resume scrolling' : 'Pause scrolling';
  pause.setAttribute('aria-label',pause.title);
 };
 const reduced = matchMedia('(prefers-reduced-motion: reduce)');
 function motion() {
  viewport.tabIndex = reduced.matches ? 0 : -1;
  viewport.scrollLeft = 0;
 }
 reduced.addEventListener('change',motion);
 motion();

 let socket, retry, expiry, frame, backoff = 2000;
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
    item.title = 'Coinbase · 24h change · ' + new Date(quote.time).toISOString().slice(11,19) + ' UTC';
    item.querySelector('span').textContent = (price >= 10 ? dollars : price >= 1 ? fractions : small).format(price);
    const delta = item.querySelector('small');
    delta.textContent = (change > 0 ? '+' : '') + change.toFixed(2) + '%';
    delta.className = change > 0 ? 'up' : change < 0 ? 'down' : '';
   }
   if (quote) quote.changed = false;
  });
  ticker.hidden = quotes.size < 3;
 }

 function disconnect() {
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
  ticker.hidden = true;
 }
 function reconnect() {
  disconnect();
  if (document.hidden) return;
  retry = setTimeout(connect,backoff);
  backoff = Math.min(backoff * 2,60000);
 }
 function connect() {
  if (document.hidden || socket) return;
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
 document.addEventListener('visibilitychange',() => document.hidden ? disconnect() : connect());
 window.addEventListener('pagehide',disconnect);
 window.addEventListener('pageshow',connect);
 connect();
})();

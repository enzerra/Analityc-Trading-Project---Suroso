// One CoinGecko snapshot, isolated from simulation and backtest data.
function parseGecko(raw){
 const DAY=86400000,HOUR=3600000,stamp=Date.parse(raw?.fetched_at);
 if(raw?.coin_id!=='solana'||raw.currency!=='usd'||raw.source!=='coingecko'||raw.resolution!=='1d'||
    !Number.isFinite(stamp)||stamp>Date.now()+300000||!Array.isArray(raw.samples)||!Array.isArray(raw.tickers)||
    !Array.isArray(raw.candles)||raw.samples.length>3000||raw.tickers.length>500||raw.candles.length>240)
  throw Error('Expected a dated CoinGecko SOL/USD snapshot.');
 const positive=n=>Number.isFinite(n)&&n>0&&n<1e16;
 const today=Math.floor(stamp/DAY)*DAY;
 const grouped=new Map(),bars=new Map(),markets=[],seen=new Set();
 let previous=0;
 for(const [t,p] of raw.samples){
  if(!Number.isSafeInteger(t)||t<previous||!positive(p))throw Error('Invalid price samples.');
  previous=t;
  if(t>=today)continue; // Exclude current day and the trailing live quote.
  const d=Math.floor(t/DAY)*DAY;
  if(!grouped.has(d))grouped.set(d,new Map());
  grouped.get(d).set(Math.floor((t-d)/HOUR),p);
 }
 for(const [t,o,h,l,c] of raw.candles){
  if(!Number.isSafeInteger(t)||t%(4*HOUR)!==0||t>today||![o,h,l,c].every(positive)||h<Math.max(o,c)||l>Math.min(o,c))continue;
  bars.set(t,{open:o,high:h,low:l,price:c})
 }
 const days=[];
 for(const [d,hours] of grouped){
  if(hours.size!==24)continue;
  const samples=Array.from(hours.values());
  const parts=Array.from({length:6},(_,i)=>bars.get(d+(i+1)*4*HOUR));
  const ohlc=parts.every(Boolean)?{open:parts[0].open,high:Math.max(...parts.map(p=>p.high)),low:Math.min(...parts.map(p=>p.low)),price:parts[5].price}:{};
  days.push({date:new Date(d).toISOString().slice(0,10),time:d,samples,price:samples[23],...ohlc})
 }
 if(days.length<2||days.some((d,i)=>i&&d.time-days[i-1].time!==DAY))
  throw Error('Incomplete daily SOL/USD coverage. Refresh the price snapshot.');
 for(const t of raw.tickers){
  const date=Date.parse(t.timestamp);
  if(t.coin_id!=='solana'||t.base!=='SOL'||t.target!=='USD'||!positive(t.up)||!positive(t.down)||!positive(t.last)||
     !Number.isFinite(date)||date>stamp+300000||date<stamp-24*HOUR||!t.exchange||typeof t.exchange!=='string'||!t.id||seen.has(t.id))continue;
  seen.add(t.id);
  markets.push({...t,total:t.up+t.down});
 }
 markets.sort((a,b)=>b.total-a.total);
 return {days,markets,stamp}
}
if(typeof module!=='undefined')module.exports={parseGecko,priceActivity};

// Rolling counts of hourly observations by USD price band. No inferred orders or leverage.
function priceActivity(days,lookback){
 const counts=new Map();
 const step=.10;
 function add(d,diff){
  for(const price of d.samples){
   const bin=Math.floor(price/step+1e-9),n=(counts.get(bin)||0)+diff;
   if(n)counts.set(bin,n);else counts.delete(bin)
  }
 }
 return days.map((d,i)=>{
  add(d,1);
  if(i>=lookback)add(days[i-lookback],-1);
  if(i+1<lookback)return [];
  return Array.from(counts,([bin,amount])=>({index:i,price:(bin+.5)*step,amount}))
 })
}

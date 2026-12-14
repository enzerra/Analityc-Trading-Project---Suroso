const samples=data.samples;
const full=Boolean(data.versions);
const omissions=Boolean(data.omissions);
const verdict={valid:"Ditemukan",tolak:"Ditolak",ragu:"Ragu",legacy:"Terlewat"};
document.title="BackSketch · Validasi "+samples.length+" grafik";
document.querySelector("nav span:last-child").textContent=(data.versions||["3.1.0","3.1.1"]).join(" → ");
const kept=samples.filter(s=>s.keep).length;
const label=s=>omissions?verdict[s.status]:s.corrected?"Dikoreksi":s.thin?"Lolos · tipis":s.keep?"Lolos":"Tersaring";
const title=s=>s.rule.split("_").map(w=>w[0].toUpperCase()+w.slice(1)).join(" ").replace("Head Shoulders","Head & Shoulders");
$("title").textContent="Validasi "+samples.length+" grafik SOL/USD";
$("period").textContent="Semua memenuhi geometri versi awal. Uji ulang menyaring "+(samples.length-kept)+" sampel. Harga berhenti di hari konfirmasi.";
$("tools").innerHTML=(full?field("method","Pola"):"")+field("filter","Tampilkan");
const groups=omissions?[
  ["new","Semua kandidat",s=>s.status!=="legacy"],
  ["in","Ditemukan kembali",s=>s.keep],
  ["out","Ragu atau ditolak",s=>!s.keep&&s.status!=="legacy"],
  ["legacy","Label lama terlewat",s=>s.status==="legacy"]
]:[
  ["all","Semua sampel",()=>true],
  ["out","Tersaring",s=>!s.keep],
  ["in","Lolos",s=>s.keep],
  ["changed","Pivot dikoreksi",s=>s.corrected],
  ["thin","Respons tipis",s=>s.thin]
];
function listGroups(){
  const subset=samples.filter(visibleMethod);
  const items=groups.map(([id,name,predicate])=>[id,name,subset.filter(predicate).length]);
  options("filter",items.filter(([, ,n])=>n).map(([id,name,n])=>[id,name+" · "+n]));
  filter();
}
function visibleMethod(s){
  return !full||$("method").value==="all"||$("method").value===s.rule;
}
$("overview").innerHTML='<div id="list"><table><thead><tr><th>No.</th><th style="text-align:left">Pola dan tanggal</th><th>Uji ulang</th></tr></thead><tbody id="cases"></tbody></table></div>';
$("picker").innerHTML='<button id="prev" aria-label="Sebelumnya">←</button>'+field("sample","Sampel asli")+'<button id="next" aria-label="Berikutnya">→</button><button id="zoom">Lihat konteks</button>';
$("extra").innerHTML="<details><summary>Cara membaca pemeriksaan</summary><p>Untuk Double, Head &amp; Shoulders dan Engulfing, versi 3.1.1 memeriksa lima penutupan sebelum pivot atau candle pertama. Kemiringan garis regresi dan perubahan awal ke akhir harus mendukung tren yang akan berbalik. Badan Engulfing kedua juga harus melebihi sepertiga rentangnya. Ambang ini pilihan proyek.</p><p>Penilaian AI memakai grafik dan perhitungan terpisah dari OHLC. Hasil uji ulang menunjukkan apakah mesin masih memilih pola yang sama di hari yang sama. Persentase benar arah dihitung terpisah dalam laporan backtest.</p></details>";
$("foot").textContent="SOL/USD harian UTC · "+new Set(samples.map(s=>s.date)).size+" tanggal unik · Sinyal pertama dan terakhir per aturan dengan temuan. Triple tidak muncul. Dataset "+data.hash.slice(0,12);
if(full){
  options("method",[["all","Semua pola"],...new Map(samples.map(s=>[s.rule,title(s)]))]);
  $("method").onchange=listGroups;
}
if(omissions){
  const count=col=>data.omissions.reduce((n,row)=>n+row[col],0);
  const total=count(3).toLocaleString("id-ID");
  document.title="BackSketch · Pola yang terlewat";
  $("title").textContent="Pola yang terlewat";
  $("period").textContent="SOL/USD 2022–2025 · "+total+" pasangan aturan dan tanggal tanpa sinyal. Dari "+count(4)+" kandidat, "+kept+" kini terdeteksi.";
  $("foot").textContent="SOL/USD harian UTC · "+count(2)+" sinyal lama tetap · "+count(7)+" sinyal setelah perbaikan · Dataset "+data.hash.slice(0,12);
  $("extra").innerHTML='<details><summary>Hasil seluruh aturan dan batas pengujian</summary><p>Pencarian pembanding memeriksa setiap hari dengan riwayat cukup. AI menilai kandidat dari grafik hingga D sebelum perbaikan. Hasil ini mengukur perubahan pada data pengembangan. Pola yang dilewatkan kedua pencarian masih mungkin ada.</p><table><thead><tr><th>Pola</th><th>Tanpa sinyal</th><th>Kandidat</th><th>Pulih</th></tr></thead><tbody id="counts"></tbody></table></details>';
  for(const [rule,,,absent,candidates,recovered] of data.omissions){
    const row=$("counts").insertRow();
    for(const v of [title({rule}),absent,candidates,recovered])row.insertCell().textContent=v;
  }
  if(data.legacy){
    const sum=(version,col)=>data.legacy.filter(r=>r[1]===version).reduce((n,r)=>n+r[col],0);
    const [a,b]=data.versions;
    $("extra").insertAdjacentHTML("afterbegin","<details><summary>Perbandingan dengan label lama</summary><p>Label mencakup Double dan Head &amp; Shoulders pada tiga periode antara 2020 dan 2026. Dari "+(sum(b,3)+sum(b,5))+" label positif, kecocokan naik dari "+sum(a,3)+" ke "+sum(b,3)+". Deteksi pada label negatif naik dari "+sum(a,4)+" ke "+sum(b,4)+". Sebagian definisi visual berbeda dari aturan mesin. Pilih Label lama terlewat untuk melihat selisihnya.</p></details>");
  }
}else if(full){
  const count=samples.filter(s=>s.corrected).length;
  $("period").textContent=(kept-count)+" tetap · "+count+" dikoreksi · "+(samples.length-kept)+" tersaring. Setiap grafik berhenti pada hari konfirmasi.";
  $("extra").innerHTML='<details><summary>Cara membaca pemeriksaan</summary><p>Versi 3.1.2 memeriksa ekstrem lima hari sebelum Double, jarak bahu terhadap garis leher, penyempitan segitiga sebelum perpotongan dan badan pertama Engulfing di atas 10% rentang. Ambang ini pilihan proyek.</p><p>Respons tipis berarti penutupan berjarak kurang dari seperenam rentang harian dari ekstrem setelah menyentuh zona. Sinyal ini tetap lolos. Penilaian AI dan hitung ulang dari OHLC hanya memeriksa pola sampai hari D.</p></details>';
  $("foot").textContent="SOL/USD harian UTC · "+new Set(samples.map(s=>s.date)).size+" tanggal unik · Semua sinyal versi awal dihitung sekali lintas horizon · Dataset "+data.hash.slice(0,12);
  $("stats").insertAdjacentHTML("afterend",'<button hidden id="compare" class="action"></button>');
  $("compare").onclick=()=>{original=!original;render();};
}
let indices=[],wide=false,original=false,active=null;
function render(){
  const i=Number($("sample").value),s=samples[i];
  const row=$("cases").rows[indices.indexOf(i)];
  if(active!==row){
    original=false;
    if(active){
      active.className="";
      active.querySelector("button").setAttribute("aria-pressed","false");
    }
    active=row;
  }
  const view=s.corrected&&!original?s.corrected:s;
  const ev=view.evidence,p=ev.pivots;
  const pos=indices.indexOf(i);
  $("prev").disabled=pos===0;
  $("next").disabled=pos===indices.length-1;
  $("family").textContent="SAMPEL "+(i+1)+"   /   "+date(s.date);
  $("heading").textContent=title(s);
  $("badge").textContent=label(s);
  $("badge").className="badge "+(s.keep?"correct":"incorrect");
  $("stats").textContent=view.note;
  if(full&&!omissions){
    $("compare").hidden=!s.corrected;
    if(s.corrected){
      $("stats").textContent=(original?"Pivot awal · ":"Pivot hasil koreksi · ")+view.note;
      $("compare").textContent=original?"Lihat koreksi":"Lihat pivot awal";
    }
  }
  $("total").textContent=s.status==="legacy"?"Label historis · Di luar daftar kandidat utama":(omissions?"Status deteksi":"Hasil")+" sama pada evaluasi "+[...data.horizons].sort((a,b)=>a-b).join(", ")+" hari.";
  row.className="active";
  row.querySelector("button").setAttribute("aria-pressed","true");
  const list=$("list");
  if(row.offsetTop<list.scrollTop||row.offsetTop+row.offsetHeight>list.scrollTop+list.clientHeight)list.scrollTop=row.offsetTop-55;
  const anchor=s.bars.findIndex(b=>b.date===(p[0]?.date||ev.candles?.[0]?.date));
  const start=Math.max(0,anchor-(ev.zone?2:5));
  $("zoom").textContent=wide?"Perbesar pola":"Lihat konteks";
  $("zoom").disabled=start===0;
  const keys=[["#3252be",omissions&&!s.keep?"D · Hari yang diperiksa":"D · Konfirmasi"]];
  if(ev.breakout_date)keys.push(["#976510","B · Penembusan"]);
  if(p.length)keys.push(["#7652bd",omissions&&!s.keep?"Usulan pivot":"Pivot"]);
  if(ev.zone)keys.push(["#eaba50","Zona"]);
  if(!ev.rule&&(ev.neckline.length||ev.showClose))keys.push(["#23416b","Penutupan"]);
  if(ev.neckline.length)keys.push(["#8b4cc7","Garis leher"]);
  $("legend").replaceChildren(...keys.map(([color,label])=>{
    const key=document.createElement("span");
    key.style.setProperty("--color",color);
    key.textContent=label;
    return key;
  }));
  draw(s.bars.slice(wide?0:start),s.date,ev);
  const items=s.corrected&&!original?["Alasan koreksi · "+s.flags.join(" ")]:[...(s.flags||[])];
  if(omissions&&ev.reason)items.push(ev.reason);
  if(view.stats?.prior)items.push("Lima penutupan sebelum pola · "+view.stats.prior.map(usd).join(" → "),"Kemiringan · "+fmt(view.stats.slope,3)+" USD per hari");
  if(p.length)items.push("Pivot · "+p.map(t=>date(t.date,false)+"  "+usd(t.price)).join("   /   "));
  if(ev.zone)items.push("Zona · "+fmt(ev.zone.lower,5)+" – "+fmt(ev.zone.upper,5)+" USD");
  if(ev.neckline.length)items.push("Garis leher pada D · "+fmt(ev.neckline.at(-1).price,4)+" USD");
  if(ev.breakout_date)items.push("Penembusan · "+date(ev.breakout_date)+"   /   Uji pertama "+(day(s.date)-day(ev.breakout_date))+" hari kemudian");
  if(s.stats?.body_pct)items.push("Badan D · "+pct(s.stats.body_pct)+" dari rentang"+(s.stats.wick_pct?"   /   Sumbu dominan · "+pct(s.stats.wick_pct):""));
  if(s.rule.endsWith("engulfing"))items.push(...s.bars.slice(-2).map(b=>date(b.date,false)+"   ·   Buka "+usd(b.open)+"   →   Tutup "+usd(b.close)));
  $("evidence").replaceChildren(...items.map(t=>{const el=document.createElement("p");el.textContent=t;return el;}));
}
function filter(){
  const test=groups.find(([id])=>id===$("filter").value)[2];
  indices=samples.map((s,i)=>i).filter(i=>visibleMethod(samples[i])&&test(samples[i]));
  options("sample",indices.map(i=>[i,(i+1)+" · "+date(samples[i].date)]));
  $("cases").replaceChildren();
  for(const i of indices){
    const s=samples[i],r=$("cases").insertRow();
    r.dataset.i=i;
    r.insertCell().textContent=i+1;
    const cell=r.insertCell(),b=document.createElement("button"),d=document.createElement("small");
    cell.style.textAlign="left";
    b.textContent=title(s);
    d.textContent=date(s.date);
    cell.append(b,document.createElement("br"),d);
    const status=r.insertCell();
    status.className=s.keep?"correct":"incorrect";
    status.textContent=label(s);
    r.onclick=()=>{$("sample").value=i;render();if(innerWidth<=1050)$("inspector").scrollIntoView({block:"start"});};
  }
  render();
}
$("filter").onchange=filter;
$("sample").onchange=render;
$("prev").onclick=()=>{$("sample").selectedIndex--;render();};
$("next").onclick=()=>{$("sample").selectedIndex++;render();};
$("zoom").onclick=()=>{wide=!wide;render();};
$("layout").classList.add("validation");
listGroups();

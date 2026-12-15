// Demo interaktif lokal. Laporan HTML statis tetap dapat dibuka tanpa server.
{
  const panel=document.createElement("section");
  panel.className="box pad sketch";
  panel.setAttribute("aria-labelledby","sketchTitle");
  panel.innerHTML=`
    <style>
      .sketch{display:grid;grid-template-columns:minmax(310px,1fr) minmax(315px,1.5fr);gap:24px;margin-bottom:18px;align-items:center}
      .sketch .row{gap:7px;margin:12px 0}
      .sketch button{padding:7px 12px;font-weight:600}
      #board{display:block;touch-action:none;width:100%;height:192px;cursor:crosshair;border-radius:10px;border:1px solid #d1dee8;background-color:#f7fafc;background-image:linear-gradient(#e6edf4 1px,transparent 1px),linear-gradient(90deg,#e6edf4 1px,transparent 1px);background-size:5% 20%}
      #sketchStatus{font-size:13px;color:#27526e;margin-top:8px}
      #sketchTitle{margin:3px 0 5px}
      @media(max-width:780px){.sketch{grid-template-columns:1fr;gap:12px}.sketch .row{margin:8px 0}#board{height:155px}}
    </style>
    <div>
      <div class="subtitle">DRAW PATTERN   /   PILOT</div>
      <h2 id="sketchTitle">Uji sketsa sendiri</h2>
      <p class="sub">Klik titik atau tarik dari kiri ke kanan. Gunakan minimal 5 titik. Pilih arah di atas untuk menguji pergerakan sesudah pola.</p>
      <div class="row">
        <button id="exampleW">Contoh W</button><button id="exampleM">Contoh M</button>
        <button id="undo">Urungkan</button><button id="erase">Hapus</button>
      </div>
      <button class="action" id="search">Cari pola</button>
      <p id="sketchStatus" role="status"></p>
    </div>
    <div>
      <svg id="board" viewBox="0 0 600 192" preserveAspectRatio="none" aria-label="Bidang gambar sketsa harga">
        <text id="placeholder" x="300" y="100" text-anchor="middle" font-size="15" fill="#516e89">Mulai gambar di sini</text>
        <polyline id="path" fill="none" stroke="#bc560d" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
        <g id="knots" fill="#bc560d"></g>
      </svg>
      <p class="sub" style="margin-top:6px">Sketsa diproses lokal. Kemiripan mengukur bentuk. Hasil arah dihitung terpisah.</p>
    </div>`;
  $("layout").before(panel);
  $("title").textContent="Bandingkan pola dan sketsa";
  if(combined)$("direction").value="bullish";
  const board=$("board");
  let points=[],stroke=null,busy=false;
  function refresh(){
    const one=$("direction").value!=="overall";
    $("undo").disabled=$("erase").disabled=busy||!points.length;
    $("exampleW").disabled=$("exampleM").disabled=busy;
    $("search").disabled=busy||!one||points.length<5;
    $("search").textContent=busy?"Memindai…":"Cari pola";
    $("sketchStatus").textContent=busy?"Menghitung kecocokan pada candle tertutup…":
      !one?"Pilih Naik atau Turun untuk membandingkan sketsa.":
      sketchRun?"Pilot "+sketchRun.profile+" · "+fmt(sketchRun.candidates,0)+" kandidat · "+sketchRun.signals+" pola terkonfirmasi.":
      points.length?points.length+" titik · "+(points.length<5?"Tambahkan titik lagi.":"Siap diuji."):"Pakai contoh atau gambar pola sendiri.";
    $("path").setAttribute("points",points.map(([x,y])=>x*600+","+y*192).join(" "));
    $("placeholder").style.display=points.length?"none":"";
    $("knots").innerHTML=points.length>30?"":points.map(([x,y])=>'<circle cx="'+x*600+'" cy="'+y*192+'" r="4"/>').join("");
  }
  function edit(next){
    points=next;
    if(sketchRun){sketchRun=null;summary();}
    refresh();
  }
  for(const kind of ["W","M"]){
    $("example"+kind).onclick=()=>edit([.15,.85,.25,.85,.05].map((y,i)=>[.06+i*.22,kind==="W"?y:1-y]));
  }
  $("erase").onclick=()=>edit([]);
  $("undo").onclick=()=>edit(points.slice(0,-1));
  function append(e){
    const rect=board.getBoundingClientRect();
    const x=Math.min(1,Math.max(0,(e.clientX-rect.left)/rect.width));
    const y=Math.min(1,Math.max(0,(e.clientY-rect.top)/rect.height));
    if(points.length && x-points.at(-1)[0]<1/400)return;
    edit([...points,[x,y]]);
  }
  board.onpointerdown=e=>{
    if(busy||!e.isPrimary||e.button!==0)return;
    stroke=e.pointerId;
    board.setPointerCapture(stroke);
    if(points.length&&(e.clientX-board.getBoundingClientRect().left)/board.getBoundingClientRect().width<=points.at(-1)[0]){
      $("sketchStatus").textContent="Lanjutkan di kanan titik terakhir atau tekan Hapus untuk mulai lagi.";
      return;
    }
    append(e);
  };
  board.onpointermove=e=>{if(stroke===e.pointerId)append(e);};
  board.onlostpointercapture=()=>{stroke=null;};
  $("direction").addEventListener("change",refresh);
  $("search").onclick=async()=>{
    busy=true;
    stroke=null;
    refresh();
    try{
      const response=await fetch("/draw",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({points})});
      const result=await response.json();
      if(!response.ok)throw new Error(result.message||"Periksa titik sketsa dan coba lagi.");
      const xs=points.map(p=>p[0]),ys=points.map(p=>p[1]);
      const top=Math.min(...ys),bottom=Math.max(...ys);
      result.points=points.map(([x,y])=>[(x-xs[0])/(xs.at(-1)-xs[0]),(bottom-y)/(bottom-top)]);
      sketchRun=result;
      const active=data.reports.find(r=>r.horizon===Number($("horizon").value));
      index=active.items.length;
      $("outcome").value="all";
      if(!result.reports[active.horizon][$("direction").value]?.common)$("scope").value="full";
      summary();
      busy=false;
      refresh();
      if(record.slug==="draw")$("inspector").scrollIntoView({block:"nearest"});
    }catch(error){
      busy=false;
      refresh();
      $("sketchStatus").textContent=error.message||"Demo lokal tidak merespons.";
    }
  };
  refresh();
  summary();
}

const $=s=>document.querySelector(s), C=$("#c"), G=C.getContext("2d");
let id="binomial", R=null, riwayat=[], shown=0, raf=0, n=0, bins=[], sum=0, drops=[];
const tex=(el,s)=>katex.render(s,el,{displayMode:true,throwOnError:false});
const el=(tag,text,parent)=>{const e=document.createElement(tag);e.textContent=text;parent.append(e);return e};

for(const jenis of ["Diskrit","Kontinu"]){
  el("b",jenis,$("#menu"));
  for(const [k,m] of Object.entries(META)) if(m[1]===jenis){const b=el("button",m[0],$("#menu"));b.dataset.id=k;b.onclick=()=>pilih(k)}
}
function pilih(k){
  id=k;const [nama,jenis,fields,x,rumus]=META[k];
  document.querySelectorAll("nav button").forEach(b=>b.setAttribute("aria-pressed",b.dataset.id===k));
  $("#judul").textContent="Distribusi "+nama;tex($("#rumus"),rumus);
  const f=$("#form");f.innerHTML="";
  for(const [key,label,def] of [...fields,["x",jenis==="Diskrit"?"Nilai k yang dicari":"Nilai x yang dicari",x]]){
    const l=el("label",label,f), i=el("input","",l);i.name=key;i.type="number";i.step="any";i.value=def;i.required=true;
  }
  el("button","Hitung",f);hitung();
}
async function hitung(){
  const q=Object.fromEntries(new FormData($("#form"))), body={params:q,x:q.x}, asal=id;
  const res=await fetch("/api/hitung/"+asal,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
  const data=await res.json();
  if(asal!==id)return;
  $("#err").textContent=data.error||"";if(!res.ok)return;
  R=data;reset();
  const d=R.disc;
  $("#hasil").innerHTML="";
  [[d?`P(X = ${R.x})`:`f(${R.x})`,R.f],[`P(X ≤ ${R.x})`,R.le],[d?`P(X ≥ ${R.x})`:`P(X > ${R.x})`,R.ge],["Mean",R.mean],["Varians",R.var]]
    .forEach(([a,v])=>el("span",`${a}: ${+v.toPrecision(6)}`,$("#hasil")));
  $("#steps").innerHTML="";shown=0;
  for(const s of R.steps){const li=el("li","",$("#steps"));el("strong",s.judul,li);for(const m of s.math)tex(el("div","",li),m);li.hidden=true}
  lanjut();
  const item={d:asal,...body}, s=JSON.stringify(item);
  riwayat=riwayat.filter(r=>JSON.stringify(r)!==s).concat(item).slice(-8);
  $("#riwayat").textContent=`${riwayat.length} hasil hitung siap dirangkum.`;
}
function lanjut(){const li=$("#steps").children;if(shown<li.length)li[shown++].hidden=false;$("#next").disabled=shown>=li.length}
$("#form").onsubmit=e=>{e.preventDefault();hitung()};
$("#next").onclick=lanjut;
$("#all").onclick=()=>{while(shown<$("#steps").children.length)lanjut()};

function reset(){cancelAnimationFrame(raf);raf=0;n=0;sum=0;drops=[];
  bins=Array(R.disc?R.xs.length:30).fill(0);$("#jalan").textContent="Jalankan simulasi";$("#stat").textContent="";gambar()}
function gambar(){
  const W=C.width=C.clientWidth*devicePixelRatio,H=C.height=340*devicePixelRatio,s=devicePixelRatio;
  const lo=R.disc?R.lo-.5:R.lo, hi=R.disc?R.hi+.5:R.hi, w=(hi-lo)/bins.length;
  const top=Math.max(...R.ys)*1.3||1, X=v=>(v-lo)/(hi-lo)*W, Y=v=>H-24*s-v/top*(H-40*s);
  G.clearRect(0,0,W,H);
  bins.forEach((c,i)=>{if(!n)return;G.fillStyle="#2457c588";const y=Y(c/n/w);G.fillRect(X(lo+i*w)+1,y,W/bins.length-2,Y(0)-y)});
  G.strokeStyle=G.fillStyle="#c2185b";G.lineWidth=2*s;
  if(R.disc) R.xs.forEach((x,i)=>{G.beginPath();G.moveTo(X(x),Y(0));G.lineTo(X(x),Y(R.ys[i]));G.stroke();G.beginPath();G.arc(X(x),Y(R.ys[i]),3*s,0,7);G.fill()});
  else{G.fillStyle="#ffe45c88";G.beginPath();G.moveTo(X(R.lo),Y(0));R.xs.forEach((x,i)=>{if(x<=R.x)G.lineTo(X(x),Y(R.ys[i]))});G.lineTo(X(Math.min(R.x,R.hi)),Y(0));G.fill();
    G.beginPath();R.xs.forEach((x,i)=>G[i?"lineTo":"moveTo"](X(x),Y(R.ys[i])));G.stroke()}
  G.fillStyle="#14213d";drops.forEach(d=>{G.beginPath();G.arc(X(d.x),d.t*Y(0),4*s,0,7);G.fill()});
  G.fillRect(0,Y(0),W,s);G.setLineDash([4*s,4*s]);G.fillRect(X(R.x),0,s,Y(0));G.setLineDash([]);
  G.font=`${12*s}px sans-serif`;G.textAlign="center";
  for(let i=0;i<=5;i++){const v=lo+(hi-lo)*(i+.5)/6;G.fillText(R.disc?Math.round(v):+v.toPrecision(3),X(R.disc?Math.round(v):v),H-7*s)}
}
function tik(){
  const lo=R.disc?R.lo-.5:R.lo, hi=R.disc?R.hi+.5:R.hi;
  for(let i=0;i<+$("#laju").value && n+drops.length<R.sample.length;i++)drops.push({x:R.sample[n+drops.length],t:-Math.random()*.3});
  drops.forEach(d=>d.t+=.035);
  while(drops.length&&drops[0].t>=0.99){const {x}=drops.shift();n++;sum+=x;const i=Math.floor((x-lo)/(hi-lo)*bins.length);if(i>=0&&i<bins.length)bins[i]++}
  gambar();
  if(n) $("#stat").textContent=`${n} sampel, rata-rata ${(sum/n).toFixed(3)} (teori ${(+R.mean.toFixed(3))})`;
  if(n<R.sample.length)raf=requestAnimationFrame(tik);else{raf=0;$("#jalan").textContent="Ulangi simulasi"}
}
$("#jalan").onclick=()=>{
  if(!R)return;
  if(raf){cancelAnimationFrame(raf);raf=0;$("#jalan").textContent="Lanjutkan";return}
  if(n>=R.sample.length)reset();
  $("#jalan").textContent="Jeda";raf=requestAnimationFrame(tik);
};
$("#ai").onclick=async e=>{
  const out=$("#keluar");e.target.disabled=true;out.textContent="AI sedang menyusun rangkuman...";
  try{
    const res=await fetch("/api/ai",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({riwayat})});
    const d=await res.json();if(!res.ok)throw new Error(d.error);
    out.textContent="";el("h3","Rangkuman",out);el("p",d.ringkasan,out);
    d.soal.forEach((s,i)=>{el("h3","Studi kasus "+(i+1),out);el("p",s.cerita+"\n"+s.pertanyaan,out);const t=el("details","",out);el("summary","Lihat pembahasan",t);el("p",s.pembahasan,t)});
  }catch(err){out.textContent=err.message}
  e.target.disabled=false;
};
addEventListener("resize",()=>R&&gambar());
pilih(id);

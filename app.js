const demo=[
 {ticker:"MSFT",company:"Microsoft",total_score_100:86,quality_score_50:44,momentum_score_50:42,classification:"Beispiel – Beobachtung",region:"USA"},
 {ticker:"GOOGL",company:"Alphabet",total_score_100:83,quality_score_50:44,momentum_score_50:39,classification:"Beispiel – Kandidat",region:"USA"},
 {ticker:"NVDA",company:"NVIDIA",total_score_100:82,quality_score_50:39,momentum_score_50:43,classification:"Beispiel – Kandidat",region:"USA"},
 {ticker:"SAP.DE",company:"SAP",total_score_100:80,quality_score_50:42,momentum_score_50:38,classification:"Beispiel – Kandidat",region:"Europa"},
 {ticker:"ASML.AS",company:"ASML",total_score_100:78,quality_score_50:43,momentum_score_50:35,classification:"Beispiel – Beobachtung",region:"Europa"},
 {ticker:"SIE.DE",company:"Siemens",total_score_100:74,quality_score_50:40,momentum_score_50:34,classification:"Beispiel – Beobachtung",region:"Europa"}
];
const root=document.querySelector("#stocks");
function esc(x){return String(x??"–").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]))}
function draw(rows){
 root.innerHTML="";
 rows.sort((a,b)=>(Number(b.total_score_100??b.score)||-1)-(Number(a.total_score_100??a.score)||-1)).forEach(s=>{
  const score=s.total_score_100??s.score??null;
  const quality=s.quality_score_50??s.quality??"–";
  const momentum=s.momentum_score_50??s.momentum??"–";
  const name=s.company??s.name??"Unternehmen";
  const el=document.createElement("article");el.className="stock";
  el.innerHTML=`<div class="stocktop"><div><div class="ticker">${esc(s.ticker)}</div><div class="company">${esc(name)} · ${esc(s.region)}</div></div><div class="score">${score===null?"–":esc(Number(score).toFixed(1))}<small>GESAMTSCORE</small></div></div><div class="pills"><span class="pill good">Qualität ${esc(quality)}</span><span class="pill">Momentum ${esc(momentum)}</span><span class="pill warn">${esc(s.classification??s.signal??"Nicht bewertet")}</span></div>`;
  root.append(el);
 });
}
async function loadLive(){
 try{
  const response=await fetch("./scanner_results.json?ts="+Date.now(),{cache:"no-store"});
  if(!response.ok)throw new Error("Noch keine aktuellen Scanner-Ergebnisse veröffentlicht.");
  const rows=await response.json();
  if(!Array.isArray(rows)||!rows.length)throw new Error("Die Ergebnisdatei ist noch leer.");
  draw(rows);
  const date=rows[0].as_of_utc?new Date(rows[0].as_of_utc):null;
  document.querySelector("#status").textContent=date&&!isNaN(date)?"Daten: "+date.toLocaleString("de-DE"):"Live-Daten geladen";
 }catch(err){
  draw(demo);
  document.querySelector("#status").textContent="Noch Demo-Daten";
  console.info("Live-Ergebnisse noch nicht verfügbar:",err.message);
 }
}
loadLive();
document.querySelector("#csv").addEventListener("change",async ev=>{
 const f=ev.target.files[0];if(!f)return;
 const lines=(await f.text()).trim().split(/\r?\n/),sep=lines[0].includes(";")?";":",",h=lines[0].split(sep).map(x=>x.toLowerCase().trim());
 const rows=lines.slice(1).map(l=>{const v=l.split(sep),o={};h.forEach((k,i)=>o[k]=v[i]?.replace(/^"|"$/g,""));return{ticker:o.ticker,company:o.company||o.name,region:o.region,total_score_100:o.total_score_100||o.score,quality_score_50:o.quality_score_50||o.quality_score,momentum_score_50:o.momentum_score_50||o.momentum_score,classification:o.classification}}).filter(x=>x.ticker);
 if(!rows.length){alert("Keine passenden Scanner-Spalten erkannt.");return}draw(rows);document.querySelector("#status").textContent="CSV manuell geladen";
});

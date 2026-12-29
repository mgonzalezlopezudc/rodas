"use strict";
const byId = id => document.getElementById(id);
const measures = {
  timely: ["Delivered within 50 ms", "%", "Every offer counts, including messages that never reached the observer."],
  pdr: ["Packet delivery ratio", "%", "At least one copy arrived before the 1.2 s simulation ended."],
  delay_ms: ["Mean delivery delay", "ms", "Only delivered messages contribute. Read this alongside packet delivery."],
  p95_ms: ["95th percentile delay", "ms", "Each run contributes the nearest-rank 95th percentile of first arrivals."],
  first_ms: ["Time to first information", "ms", "Elapsed since the first offer for each source with a delivery."],
  informed_pct: ["Sources heard at least once", "%", "Each source has one fixed observer. A single delivery informs that observer."],
  age_ms: ["Age of information", "ms", "Average time since generation of the freshest received message, from first arrival through the drain interval. Mixed traffic treats every class as a source update."],
  worst_burst: ["Longest loss burst", "offers", "Each run contributes the largest number of consecutive missed offers from one source."],
  projected_m: ["Projected stopping distance", "m", "Delivered DENM profiles only. The observer coasts during delivery and then decelerates at 4.5 m/s². This projection omits actuator delay and vehicle interactions."]
};
const paths = {G5:["ITS-G5","#16697a"],Uu:["NR Uu","#6051ad"],MEC:["MEC","#b5501e"],PC5:["PC5","#247451"],Hybrid:["Hybrid","#a52e60"]};
for (const [k,v] of Object.entries(measures)) byId("metric").add(new Option(v[0], k));
function draw() {
  const metric = byId("metric").value;
  const [title, unit, note] = measures[metric];
  const kind = byId("kind");
  kind.disabled = metric === "projected_m";
  if (kind.disabled) kind.value = "DENM";
  const data = window.results.filter(r => r.kind === kind.value && r.road === byId("road").value);
  const sizes = [...new Set(data.map(r => r.cars))];
  const rows = data.filter(r => r.path in paths && r[metric] !== null);
  const bounds = rows.flatMap(r => [r[metric]-r[metric+"_ci"],r[metric]+r[metric+"_ci"]]);
  const hi = Math.max(unit==="%" ? 100 : 1, ...bounds);
  const lo = Math.min(0,...bounds);
  const step = Math.pow(10,Math.floor(Math.log10(hi-lo))-1);
  const low = Math.floor(lo/step)*step, high = Math.ceil(hi/step)*step;
  const pos = n => 100*(n-low)/(high-low);
  const ticks = Array.from({length:5},(_,i) => '<span>'+Number((low+i*(high-low)/4).toFixed(2))+'</span>').join("");
  const get = (n,path) => data.find(d => d.cars===n && d.path===path);
  const fmt = r => r[metric]===null ? "—" : r[metric].toFixed(2)+" ± "+r[metric+"_ci"].toFixed(2);
  byId("title").textContent=title;
  byId("unit").textContent=unit==="%" ? "Share · %" : "Units · "+unit;
  byId("note").textContent=note;
  byId("plot").innerHTML=sizes.map(n => {
    const heading = '<div class="line scale"><strong>'+n+' cars</strong><div class="ticks">'+ticks+'</div><span>'+unit+'</span></div>';
    return heading + Object.entries(paths).map(([path,[name,color]]) => {
      const row = get(n,path), x = row[metric], ci = row[metric+"_ci"];
      const glyph = x===null ? "" : '<i style="left:'+pos(x-ci)+'%;width:'+(pos(x+ci)-pos(x-ci))+'%"></i><b style="left:'+pos(x)+'%"></b>';
      return '<div class="line" style="--path:'+color+'"><strong>'+name+'</strong><div class="track">'+glyph+'</div><span>'+fmt(row)+'</span></div>';
    }).join("");
  }).join("");
  byId("effect").textContent="Subtract the second path from the first within each seed. The table shows "+title.toLowerCase()+" differences in "+(unit==="%"?"percentage points":unit)+".";
  byId("contrasts").innerHTML='<table><thead><tr><th>Cars</th><th>Hybrid − G5</th><th>MEC − Uu</th></tr></thead><tbody>'+sizes.map(n=>'<tr><td>'+n+'</td><td>'+fmt(get(n,"Hybrid-G5"))+'</td><td>'+fmt(get(n,"MEC-Uu"))+'</td></tr>').join("")+'</tbody></table>';
}
document.querySelector("form").addEventListener("change",draw);
draw();

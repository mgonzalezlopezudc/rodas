"use strict";

const { trial, frames, packets } = window.FLEET;
const el = id => document.getElementById(id);
const fmt = (n, digits = 1) => Number(n.toFixed(digits)).toString();
const at = new Map();
const paths = ["G5", "PC5", "MEC", "Uu"];
const names = { G5: "ITS-G5", PC5: "NR PC5", MEC: "NR edge", Uu: "NR server" };
const reasons = { half_duplex: "Observer transmitting", data: "Data error", sci1: "Control error · stage 1",
  sci2: "Control error · stage 2", decoded: "Decoded" };
const directions = ["West", "East", "South", "North"];
const duration = 0.5;
const endTime = (slot) => (slot + 1) * duration;
let selection, time, playing = false, previousTime, animation, focusCell;
let gridStart, columns, lastSlot;
let scale;

for (const [seq, packet] of Object.entries(packets)) {
  el("packet").add(new Option(`#${seq} · ${packet.kind} · car ${packet.src} → ${packet.dst}`, seq));
  for (const attempt of packet.attempts) {
    if (!at.has(attempt.slot)) at.set(attempt.slot, []);
    at.get(attempt.slot).push(attempt);
  }
  packet.PC5 = { delivered: packet.attempts.find(a => a.status === "delivered")?.time_ms };
}

function slotNow() {
  // At a boundary show the slot whose outcome has just become available.
  return Math.ceil(time / duration) - 1;
}

// The SUMO layout numbers the four approaches in west, east, south, north order.
// Reproject each approach with the moving direction to the right in the close-up.
function along(id, [x, y]) {
  const dx = x - 1250, dy = y - 1250;
  return [[dx, -dy], [-dx, dy], [dy, dx], [-dy, -dx]][id % 4];
}

function positions() {
  const i = Math.min(Math.floor(time / 100), frames.length - 2);
  return frames[i].map((car, index) =>
    car.map((v, k) => v + (frames[i + 1][index][k] - v) * (time / 100 - i)));
}

function renderRoad() {
  const { src, dst } = packets[selection];
  const cars = positions();
  const center = (along(src, frames[0][src])[0] + along(dst, frames[0][dst])[0]) / 2 + 6;
  const lane = id => {
    const [x, y] = along(id, cars[id]);
    return [270 + (x - center) * 4.6, 120 + y * 6.9];
  };
  const amber = "#ffb453", mint = "#a6f2d3";
  const tint = id => id === src ? amber : id === dst ? mint : "#e6ede8";
  const visible = [], overview = [];
  const occupants = new Set((at.get(slotNow()) || []).map(a => packets[a.seq].src));
  cars.forEach((car, id) => {
    // Preserve along-road distance in the overview and separate parallel lanes.
    const [dx, dy] = car.map(v => v - 1250);
    const cross = v => Math.sign(v) * (Math.abs(v) > 3.2 ? 5 : 2);
    const ox = 100 + (id % 4 < 2 ? dx * .148 : cross(dx));
    const oy = 100 - (id % 4 < 2 ? cross(dy) : dy * .148);
    const highlighted = id === src || id === dst;
    if (highlighted || occupants.has(id))
      overview.push(`<circle cx="${ox}" cy="${oy}" r="5" stroke="${highlighted ? tint(id) : "#ff9282"}" fill="none" stroke-width="1.5"/>`);
    overview.push(`<circle cx="${ox}" cy="${oy}" r="${highlighted ? 2.8 : 1.25}" fill="${tint(id)}"/>`);
    if (id % 4 !== src % 4) return;
    const [x, y] = lane(id);
    if (x < -15 || x > 555) return;
    if (occupants.has(id))
      visible.push(`<circle cx="${x}" cy="${y}" r="17" stroke="${highlighted ? tint(id) : "#ff9282"}" stroke-width="2" fill="none"/>`);
    visible.push(`<use href="#car" x="${x}" y="${y}" color="${tint(id)}"/>`);
  });
  const [x1, y1] = lane(src), [x2, y2] = lane(dst);
  const x = (x1 + x2) / 2;
  const active = (at.get(slotNow()) || []).some(a => a.seq === selection);
  visible.push(`<path d="M${x1} ${y1-10} Q ${x} 39 ${x2} ${y2-10}" fill="none" stroke="${active ? amber : "#dcf2ea"}" stroke-width="2" stroke-dasharray="${active ? "none" : "5 5"}"/>`);
  for (const id of [src, dst]) {
    const [x, y] = lane(id);
    visible.push(`<path d="M${x} 50V${y - 10}" stroke="#11383d" stroke-width="3"/><path d="M${x} 50V${y - 10}" stroke="${tint(id)}" stroke-width="1.6"/>
      <rect x="${x - 68}" y="20" width="136" height="32" fill="#11383d" rx="6"/>
      <text x="${x}" y="42" text-anchor="middle" fill="${tint(id)}" font-size="17" font-weight="bold">${id === src ? "Sender" : "Observer"} ${id}</text>`);
  }
  el("traffic").innerHTML = visible.join("");
  el("locations").innerHTML = overview.join("");
  el("approach").textContent = directions[src % 4] + " approach · " + fmt(cars[src][2] * 3.6) + " km/h";
  el("separation").textContent = fmt(Math.hypot(cars[src][0] - cars[dst][0], cars[src][1] - cars[dst][1])) + " m apart";
}

function users(slot, band) {
  return (at.get(slot) || []).filter(a => a.subchannel <= band && band < a.subchannel + a.width);
}

function buildGrid(start, colCount) {
  gridStart = start;
  columns = colCount;
  const grid = el("grid");
  grid.style.setProperty("--columns", columns);
  let html = "";
  for (let band = 4; band >= 0; --band) {
    html += `<span>${band}</span>`;
    for (let slot = start; slot < start + columns; ++slot) {
      const group = users(slot, band);
      const classes = [group.length ? "occupied" : "", group.length > 1 ? "shared" : "",
        group.some(a => a.seq === selection) ? "picked" : ""];
      const title = `Slot ${slot}, subchannel ${band} · ${group.map(a => "#" + a.seq).join(", ") || "idle"}`;
      html += `<button data-slot="${slot}" data-band="${band}" class="${classes.join(" ")}" aria-label="${title}" title="${title}" tabindex="-1"></button>`;
    }
  }
  for (let col = 0; col <= columns - 5; col += 8)
    html += `<small style="grid-column:${col + 2}/span 5">${fmt(endTime(start + col))} ms</small>`;
  grid.innerHTML = html + '<i id="cursor"></i>';
  (grid.querySelector(".picked") || grid.querySelector(".occupied") || grid.querySelector("button")).tabIndex = 0;
}

function renderGrid() {
  const slot = slotNow();
  const count = el("grid").clientWidth < 500 ? 16 : 32;
  if (slot !== lastSlot || count !== columns) {
    if (gridStart === undefined || count !== columns || slot < gridStart || slot >= gridStart + count)
      buildGrid(Math.min(2400 - count, Math.max(999, slot - Math.floor(count * .28))), count);
    lastSlot = slot;
    el("slot").textContent = "Slot " + slot;
    const band = focusCell?.slot === slot ? focusCell.band : null;
    const group = band === null ? at.get(slot) || [] : users(slot, band);
    el("slotInfo").innerHTML = (band === null ? "In this slot" : "Subchannel " + band) + " " +
      (group.map(a => `<button class="${a.seq === selection ? "current" : ""}" data-seq="${a.seq}">#${a.seq} · car ${packets[a.seq].src}</button>`).join("") || " · idle");
    const cell = el("grid").querySelector(`[data-slot="${slot}"][data-band="${band ?? 2}"]`);
    el("cursor").style.left = (cell.offsetLeft + cell.offsetWidth / 2) + "px";
  }
}

function inspectCell(cell) {
  const slot = +cell.dataset.slot, band = +cell.dataset.band;
  const group = users(slot, band);
  const target = group.find(a => a.seq === selection) || group[0];
  focusCell = { slot, band };
  if (target && target.seq !== selection) selectPacket(target.seq, endTime(slot), true);
  else jump(endTime(slot), true);
  const grid = el("grid");
  grid.querySelector('[tabindex="0"]').tabIndex = -1;
  const focused = grid.querySelector(`[data-slot="${slot}"][data-band="${band}"]`);
  focused.tabIndex = 0;
  focused.focus({ preventScroll: true });
}

el("grid").onclick = event => {
  if (event.target.matches("button")) inspectCell(event.target);
};
el("grid").onkeydown = event => {
  const delta = { ArrowRight: 1, ArrowLeft: -1, ArrowUp: -columns, ArrowDown: columns }[event.key];
  if (!delta) return;
  event.preventDefault();
  const buttons = Array.from(el("grid").querySelectorAll("button"));
  const next = buttons[buttons.indexOf(event.target) + delta];
  if (next) {
    event.target.tabIndex = -1;
    next.tabIndex = 0;
    next.focus();
  }
};
el("slotInfo").onclick = event => {
  if (event.target.dataset.seq) selectPacket(+event.target.dataset.seq, time, true);
};

function showDetails(packet) {
  const { src, dst, kind, bytes, attempts } = packet;
  el("route").textContent = `Car ${src} → ${dst}`;
  el("size").textContent = `${kind} · ${bytes} B`;
  scale = Math.max(50, ...paths.map(path => (packet[path].delivered ?? packet.time) - packet.time));
  el("offer").textContent = `Offered at ${packet.time} ms · bars span ${fmt(scale)} ms`;
  const width = t => Math.max(0, Math.min(100, (t - packet.time) * 100 / scale));
  el("paths").innerHTML = paths.map(path => {
    const record = packet[path], arrival = record.delivered;
    const milestones = ["ingress", "forward"].filter(event => record[event] !== undefined);
    const marks = milestones.map(event => `<i style="left:${width(record[event])}%"></i>`).join("");
    const description = milestones.map(event => `${event} ${fmt(record[event], 3)} ms`);
    description.push(arrival ? `received ${fmt(arrival, 3)} ms` : "no receipt by run end");
    return `<button class="path" title="${description.join(", ")}" data-time="${arrival ?? 1200}">
       <span>${names[path]}</span><b class="${arrival ? "" : "missing"}" style="--length:${width(arrival ?? packet.time)}%">${marks}<i class="cursor"></i></b>
       <small>${arrival ? "+" + fmt(arrival - packet.time, 3) + " ms" : "No receipt"}</small></button>`;
  }).join("");
  el("attempts").innerHTML = attempts.map(a => {
    const signal = a.sinr_db === null ? "" : " · " + fmt(a.sinr_db) + " dB";
    const overlaps = a.interferers === 1 ? "1 overlap" : a.interferers + " overlaps";
    const result = a.status === "duplicate" && a.reason === "decoded" ? "Duplicate" : reasons[a.reason];
    return `<button class="attempt" data-time="${a.time_ms}"><span>
      <strong>${a.attempt === 1 ? "First" : "Repeat"} · ${a.time_ms} ms</strong>
      <small>${overlaps}${signal}</small></span>
      <em class="${a.reason === "decoded" ? "" : "failed"}">${result}</em></button>`;
  }).join("");
  const first = attempts[0], second = attempts[1];
  let explanation = first.reason === "half_duplex" ? "The observer was transmitting and could not listen." :
    first.reason === "decoded" ? "The first copy reached the observer. The sender still used its reserved repeat." :
    first.reason === "data" ? "The observer decoded control information but could not recover the data on the first attempt." :
    "The observer missed control information and could not use the first copy.";
  if (second && first.status === "retry") {
    explanation += second.status === "lost" ? " The repeat also failed." :
      first.combined_db !== null && second.combined_db !== null ?
      ` Combining both copies raised effective SINR to ${fmt(second.combined_db)} dB and the message arrived.` :
      " The repeat delivered the message on its own.";
  }
  el("context").textContent = explanation;
  const stats = el("stats");
  stats.textContent = `CBR ${fmt(100 * first.cbr)}% · ${first.candidates} candidate resources · ${first.tbs_bytes} B block`;

}

function render() {
  el("clock").textContent = time.toFixed(1) + " ms";
  el("scrub").value = time;
  renderRoad();
  renderGrid();
  const packet = packets[selection];
  const fraction = (time - packet.time) / scale;
  el("paths").querySelectorAll("button").forEach((row, i) => {
    row.classList.toggle("done", time >= packet[paths[i]].delivered);
    const cursor = row.querySelector(".cursor");
    cursor.hidden = fraction < 0 || fraction > 1;
    cursor.style.left = `${fraction * 100}%`;
  });
  const active = packet.attempts.filter(a => a.time_ms <= time).at(-1);
  el("attempts").querySelectorAll("button").forEach(row =>
    row.classList.toggle("active", active?.time_ms === +row.dataset.time));
}

function pause() {
  playing = false;
  cancelAnimationFrame(animation);
  el("play").textContent = "▶";
  el("play").setAttribute("aria-label", "Play trace");
}

function jump(t, keepCell = false) {
  pause();
  time = Math.max(500, Math.min(1200, t));
  if (!keepCell) focusCell = null;
  lastSlot = undefined;
  render();
}

function selectPacket(seq, t, keepCell = false) {
  selection = seq;
  el("packet").value = seq;
  const packet = packets[seq];
  showDetails(packet);
  el("stories").querySelectorAll("button").forEach(button =>
    button.setAttribute("aria-pressed", +button.dataset.seq === seq));
  if (keepCell) buildGrid(gridStart, columns);
  else gridStart = undefined;
  jump(t ?? packet.attempts[0].time_ms, keepCell);
}

function advance(now) {
  time = Math.min(1200, time + (now - previousTime) * Number(el("speed").value) / 1000);
  previousTime = now;
  render();
  if (time === 1200) pause();
  else animation = requestAnimationFrame(advance);
}

el("play").onclick = () => {
  if (playing) return pause();
  if (time === 1200) time = packets[selection].time;
  playing = true;
  focusCell = null;
  previousTime = performance.now();
  el("play").textContent = "Ⅱ";
  el("play").setAttribute("aria-label", "Pause trace");
  animation = requestAnimationFrame(advance);
};
el("packet").onchange = e => selectPacket(+e.target.value);
el("scrub").oninput = e => jump(+e.target.value);
el("restart").onclick = () => jump(packets[selection].time);
el("next").onclick = () => jump(endTime(slotNow() + 1));
el("back").onclick = () => jump(endTime(slotNow() - 1));
for (const parent of [el("paths"), el("attempts")])
  parent.onclick = event => {
    const button = event.target.closest("button");
    if (button) jump(+button.dataset.time);
  };

const examples = [
  ["A second chance", "Find a data error followed by a successful repeat.", a => a[0].reason === "data" && a[1]?.status === "delivered" && a[1].time_ms - a[0].time_ms >= 5],
  ["Deaf while sending", "See what happens when the observer also transmits.", a => a[0].reason === "half_duplex" && a[1]?.status === "lost"],
  ["Sharing a slot", "Inspect a first copy that survives interference.", a => a[0].interferers && a[0].status === "delivered"]
];
const list = Object.entries(packets);
const highlights = examples.map(([title, detail, matches], i) => {
  const match = list.find(([seq, p]) => matches(p.attempts) && (i !== 0 || !p.G5.delivered))
    || list.find(([, p]) => matches(p.attempts));
  if (!match) return null;
  const [seq] = match;
  const button = document.createElement("button");
  button.dataset.seq = seq;
  button.innerHTML = `<strong>${title} · #${seq}</strong>${detail}`;
  button.onclick = () => {
    selectPacket(+seq);
    document.querySelector(".player").scrollIntoView({ block: "start" });
  };
  el("stories").append(button);
  return +seq;
});
el("source").textContent = `Recorded SUMO and OMNeT++ runs · ${trial.scenario} · ${trial.cars} cars · seed ${trial.seed} · ${list.length} messages. Playback keeps the selected message in focus while the fleet advances. Select an arrival or a PC5 attempt to jump to it.`;
window.addEventListener("resize", () => { gridStart = lastSlot = undefined; render(); });
selectPacket(highlights.find(Boolean) || 1);

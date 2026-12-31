"use strict";
const $ = (id) => document.getElementById(id);
const cases = window.PREDICTION.cases;
const groupKey = (c) => JSON.stringify([c.group, c.seed]);
const groups = [...new Map(cases.map((c) => [groupKey(c), c])).values()];
const labels = {
  Repeat: "Repeated crossing",
  NoisyGap: "Noisy crossing",
  NearMiss: "Near-miss route",
};
const policies = {
  legacy: "Legacy",
  kalman: "Kalman hold",
  swept: "Swept prediction",
};
let selected = [0, 0],
  time = 0,
  playing = false,
  previous = 0;
for (const c of groups)
  $("group").add(
    new Option(`${labels[c.group] || c.group} · seed ${c.seed}`, groupKey(c)),
  );
for (let i = 0; i < 2; i++) {
  const view = document.createElement("article");
  view.className = "view";
  view.innerHTML = `<div class="view-head"><label for="policy${i}">${i ? "B / COMPARE" : "A / REFERENCE"}</label><select id="policy${i}" aria-label="${i ? "Comparison" : "Reference"} policy"></select></div><div class="scene"><canvas id="scene${i}" role="img" aria-label="Recorded junction replay"></canvas><span class="tag" id="tag${i}"></span></div><div class="statebar"><div><small>Speed</small><strong id="speed${i}">—</strong></div><div><small>Controller</small><strong id="state${i}">—</strong></div><div><small>Run minimum clearance</small><strong id="gap${i}">—</strong></div><div><small>Run contact</small><strong id="contact${i}">—</strong></div></div>`;
  $("views").append(view);
  $("policy" + i).onchange = (e) => {
    selected[i] = +e.target.value;
    draw();
  };
  const panel = document.createElement("article");
  panel.className = "panel";
  panel.id = "panel" + i;
  $("panels").append(panel);
}
function configure() {
  const available = cases
    .map((c, i) => [c, i])
    .filter(([c]) => groupKey(c) === $("group").value);
  const solo = available.length === 1;
  $("views").classList.toggle("solo", solo);
  $("panels").classList.toggle("solo", solo);
  $("views").children[1].hidden = solo;
  $("panel1").hidden = solo;
  for (let i = 0; i < 2; i++) {
    let select = $("policy" + i);
    select.replaceChildren();
    for (const [c, n] of available)
      select.add(new Option(policies[c.policy] || c.policy, n));
    selected[i] = (available.find(
      ([c]) => c.policy === (i ? "swept" : "kalman"),
    ) || available[Math.min(i, available.length - 1)])[1];
    select.value = selected[i];
  }
  time = 0;
  playing = false;
  $("play").textContent = "▶  Play";
  $("time").max = Math.min(...selected.map((i) => cases[i].samples.at(-1)[0]));
  draw();
}
// These histories are immutable once loaded. Preserve the last matching
// sample at a repeated timestamp, including when seeking backwards.
const orderedHistories = new WeakMap();
function lastAt(rows, t) {
  let ordered = orderedHistories.get(rows);
  if (ordered === undefined) {
    ordered = rows.every(([at], i) => Number.isFinite(at) && (!i || at >= rows[i - 1][0]));
    orderedHistories.set(rows, ordered);
  }
  if (!ordered) return rows.findLastIndex((row) => row[0] <= t);
  let lo = 0, hi = rows.length;
  while (lo < hi) {
    const mid = Math.floor((lo + hi) / 2);
    if (rows[mid][0] <= t) lo = mid + 1;
    else hi = mid;
  }
  return lo - 1;
}
function frameAt(samples, t) {
  const i = Math.max(0, lastAt(samples, t));
  const [now, actors, lights] = samples[i],
    [next, following] = samples[i + 1] || [now + 1, {}],
    result = {};
  const f = Math.max(0, Math.min(1, (t - now) / (next - now)));
  for (const id of Object.keys(actors)) {
    const s = actors[id], n = following[id] || s;
    result[id] = [
      s[0] + (n[0] - s[0]) * f,
      s[1] + (n[1] - s[1]) * f,
      s[2],
      s[3],
    ];
  }
  return { actors: result, lights };
}
function latestFrame(samples, t) {
  const last = lastAt(samples, t);
  if (last < 0) return [];
  let first = last;
  while (first > 0 && samples[first - 1][0] === samples[last][0]) first--;
  return samples.slice(first, last + 1);
}
const stateTransitions = new WeakMap();
function state(c, t) {
  if (!stateTransitions.has(c)) {
    const transitions = [];
    let risk = false, brake = false, through = -Infinity;
    for (const [at, kind, value] of c.events) {
      // Playback stops at the first future event. In an unordered log a
      // transition becomes visible only after all preceding events do.
      if (!Number.isNaN(at)) through = Math.max(through, at);
      if (kind === "risk") risk = !!value;
      else if (kind === "brake") brake = true;
      else if (kind === "release") brake = false;
      else continue;
      transitions.push([through, brake ? "Braking" : risk ? "Risk detected" : "Monitoring"]);
    }
    stateTransitions.set(c, transitions);
  }
  const transitions = stateTransitions.get(c);
  const last = Number.isNaN(t) ? transitions.length - 1 : lastAt(transitions, t);
  return transitions[last]?.[1] ?? "Monitoring";
}
function ctx(canvas) {
  let d = devicePixelRatio || 1,
    w = canvas.clientWidth,
    h = canvas.clientHeight;
  if (
    canvas.width !== Math.round(w * d) ||
    canvas.height !== Math.round(h * d)
  ) {
    canvas.width = Math.round(w * d);
    canvas.height = Math.round(h * d);
  }
  let c = canvas.getContext("2d");
  c.setTransform(d, 0, 0, d, 0, 0);
  c.clearRect(0, 0, w, h);
  return c;
}
function interval(name, a, b, max, cls) {
  const valid = a >= 0 && b >= a;
  let left = valid ? Math.max(0, Math.min(100, (a / max) * 100)) : 0,
    width = valid ? Math.max(0, Math.min(100, (b / max) * 100) - left) : 0;
  return `<div class="interval ${cls}"><div class="interval-head"><span>${name}</span><span>${valid ? a.toFixed(2) + "–" + b.toFixed(2) + " s" : "—"}</span></div><div class="track">${valid ? `<i style="left:${left}%;width:${width}%"></i>` : ""}</div></div>`;
}
function panel(run, i) {
  const rows = latestFrame(run.envelopes, time),
    el = $("panel" + i);
  let content = `<h3>${i ? "B" : "A"} / ${policies[run.policy] || run.policy}</h3>`;
  if (!rows.length) {
    el.innerHTML =
      content +
      `<div class="unavailable">${run.policy === "swept" ? "No swept-path evaluation at this time." : "This controller does not record swept-path envelopes."}</div>`;
    return;
  }
  content += `<p class="sub">Last logged at ${rows[0][0].toFixed(3)} s · ${rows.length} ${rows.length === 1 ? "prediction" : "predictions"}</p>`;
  rows.forEach((r, j) => {
    let [, x, y, ce, cx, we, wx, stop, margin, conflict] = r;
    let max = Math.max(1, ce, cx, we, wx);
    content +=
      `<div class="object"><div class="eyebrow">PREDICTION ${j + 1} · ESTIMATE ${x.toFixed(1)}, ${y.toFixed(1)} m</div>` +
      interval("Car at crossing", ce, cx, max, "car") +
      interval("Walker in lane", we, wx, max, "walker") +
      `<div class="axis"><span>0 s ahead</span><span>${max.toFixed(1)} s ahead</span></div><div class="stats"><div class="stat"><small>Stopping distance</small><strong>${stop >= 0 ? stop.toFixed(2) + " m" : "—"}</strong></div><div class="stat"><small>Stopping margin</small><strong>${Number.isFinite(margin) ? margin.toFixed(2) + " m" : "—"}</strong></div><div class="stat"><small>Model conflict</small><strong>${conflict ? "Yes" : "No"}</strong></div></div></div>`;
  });
  el.innerHTML = content;
}
function draw() {
  $("time").value = time;
  $("clock").textContent = time.toFixed(2) + " s";
  selected.forEach((n, i) => {
    let run = cases[n],
      f = frameAt(run.samples, time),
      status = state(run, time);
    drawJunction(
      ctx($("scene" + i)),
      f.actors,
      f.lights,
      "junction",
      status === "Braking",
      null,
      latestFrame(run.estimates, time),
      false,
    );
    $("tag" + i).textContent = run.name;
    $("speed" + i).textContent = f.actors.car
      ? (f.actors.car[3] * 3.6).toFixed(1) + " km/h"
      : "—";
    $("state" + i).textContent = status;
    $("gap" + i).textContent = run.metrics.clearance_m.toFixed(2) + " m";
    $("contact" + i).textContent = run.metrics.contact ? "Yes" : "No";
    panel(run, i);
  });
}
$("group").onchange = configure;
$("time").oninput = (e) => {
  time = +e.target.value;
  draw();
};
$("reset").onclick = () => {
  time = 0;
  playing = false;
  $("play").textContent = "▶  Play";
  draw();
};
$("play").onclick = () => {
  if (time >= +$("time").max) time = 0;
  playing = !playing;
  previous = 0;
  $("play").textContent = playing ? "❚❚  Pause" : "▶  Play";
};
window.addEventListener("resize", draw);
function tick(now) {
  if (playing) {
    if (previous)
      time = Math.min(
        +$("time").max,
        time + ((now - previous) / 1000) * +$("rate").value,
      );
    previous = now;
    if (time >= +$("time").max) {
      playing = false;
      $("play").textContent = "▶  Play";
    }
    draw();
  }
  requestAnimationFrame(tick);
}
configure();
requestAnimationFrame(tick);

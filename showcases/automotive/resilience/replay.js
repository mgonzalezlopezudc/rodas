"use strict";
const $ = (id) => document.getElementById(id);
async function initialize() {
  const bytes = Uint8Array.from(atob(window.RESILIENCE_GZIP), (c) =>
    c.charCodeAt(0),
  );
  const stream = new Blob([bytes])
    .stream()
    .pipeThrough(new DecompressionStream("gzip"));
  const data = JSON.parse(await new Response(stream).text()),
    cases = data.cases,
    rows = data.rows;
  const policies = {
    legacy: "Legacy",
    fixed: "Fixed hold",
    predictive: "Predictive",
    occupancy: "Occupancy",
    kalman: "Kalman",
  };
  const names = {
    risk: "Risk detected",
    brake: "Brake applied",
    release: "Brake released",
    serial: "Command generated",
    accept: "Command accepted",
    sense: "Sensor observation",
    renew: "Risk renewed",
    trust: "Trust check",
    report: "Track received",
    itsg5: "ITS-G5 packet",
    nrv2x: "NR-V2X packet",
    can: "CAN FD packet",
    ethernet: "Ethernet packet",
  };
  const radio = new Set(["sense", "report", "itsg5", "nrv2x"]),
    vehicle = new Set(["can", "ethernet"]);
  function eventName(event) {
    if (event[1] === "risk")
      return event[2] === 0 ? "Risk withdrawn" : "Risk detected";
    if (event[1] === "trust")
      return event[2] === 0 ? "Trust check failed" : "Trust check passed";
    return names[event[1]] || event[1];
  }
  const groupKey = (c) =>
    JSON.stringify([c.group || "Recorded runs", c.seed ?? null]);
  const groupNames = [...new Map(cases.map((c) => [groupKey(c), c])).values()];
  let selected = [0, Math.min(1, cases.length - 1)],
    time = 0,
    start = 0,
    end = 0,
    playing = false,
    previous = 0;
  const viewEls = [];
  let visibleEvents = [],
    currentEventIndex = -1;
  function makeView(i) {
    const div = document.createElement("article");
    div.className = "view";
    div.innerHTML = `<div class="view-head"><label for="policy${i}">${i ? "B / COMPARE" : "A / REFERENCE"}</label><select id="policy${i}" aria-label="${i ? "Comparison" : "Reference"} policy"></select></div><div class="scene"><canvas id="scene${i}" role="img" aria-label="Three-dimensional junction replay"></canvas><div class="scene-tag" id="tag${i}"></div><div class="packet-flash" id="packet${i}" hidden></div></div><div class="statebar"><div><small>Vehicle speed</small><strong id="speed${i}">—</strong></div><div><small>Controller</small><strong id="controller${i}">—</strong></div><div><small>Perception</small><strong id="estimate${i}">—</strong></div><div><small>Local sight</small><strong id="visibility${i}">—</strong></div></div>`;
    $("views").append(div);
    viewEls.push(div);
    $("policy" + i).onchange = (e) => {
      selected[i] = +e.target.value;
      configure(false);
    };
  }
  makeView(0);
  makeView(1);
  groupNames.forEach((c) =>
    $("group").add(
      new Option(
        (c.group || "Recorded runs") +
          (c.seed != null ? " · seed " + c.seed : ""),
        groupKey(c),
      ),
    ),
  );
  function available() {
    return cases
      .map((c, i) => [c, i])
      .filter(([c]) => groupKey(c) === $("group").value);
  }
  function configure(reset) {
    const options = available();
    for (let i = 0; i < 2; i++) {
      if (!options.some(([, n]) => n === selected[i]))
        selected[i] = options[Math.min(i, options.length - 1)][1];
      const select = $("policy" + i);
      select.replaceChildren();
      options.forEach(([c, n]) =>
        select.add(
          new Option(
            `${policies[c.policy] || c.name}${c.seed != null ? " · seed " + c.seed : ""}`,
            n,
          ),
        ),
      );
      select.value = selected[i];
    }
    if (selected[0] === selected[1] && options.length > 1) {
      selected[1] = options.find(([, index]) => index !== selected[0])[1];
      $("policy1").value = selected[1];
    }
    const description = cases[selected[0]].description;
    $("scenario-description").hidden =
      !description || description === cases[selected[0]].group;
    $("scenario-description").textContent = description || "";
    start = Math.max(...selected.map((i) => cases[i].samples[0][0]));
    end = Math.min(...selected.map((i) => cases[i].samples.at(-1)[0]));
    $("time").min = start;
    $("time").max = end;
    time = reset ? start : Math.max(start, Math.min(end, time));
    $("inspect").replaceChildren(
      ...selected.map(
        (n, i) => new Option(`${i ? "B" : "A"} · ${cases[n].name}`, i),
      ),
    );
    showEvents();
    draw();
  }
  function context(canvas) {
    const w = canvas.clientWidth,
      h = canvas.clientHeight,
      d = window.devicePixelRatio || 1;
    if (
      canvas.width !== Math.round(w * d) ||
      canvas.height !== Math.round(h * d)
    ) {
      canvas.width = Math.round(w * d);
      canvas.height = Math.round(h * d);
    }
    const c = canvas.getContext("2d");
    c.setTransform(d, 0, 0, d, 0, 0);
    c.clearRect(0, 0, w, h);
    return c;
  }
  // Rows are in time order. Include all events tied at the requested time.
  function lastAtOrBefore(rows, t) {
    let lo = 0,
      hi = rows.length;
    while (lo < hi) {
      const mid = lo + Math.floor((hi - lo) / 2);
      if (rows[mid][0] <= t) lo = mid + 1;
      else hi = mid;
    }
    return lo - 1;
  }
  function at(samples, t) {
    return samples[lastAtOrBefore(samples, t)] ?? null;
  }
  // Each timestamp can contain several retained tracks. Hold the complete
  // most recent frame, rather than only its final row.
  function estimatesAt(samples, t) {
    const last = lastAtOrBefore(samples, t);
    if (last < 0) return [];
    let first = last;
    while (first > 0 && samples[first - 1][0] === samples[last][0]) first--;
    return samples.slice(first, last + 1);
  }
  function actorsAt(samples, t) {
    const i = Math.max(0, lastAtOrBefore(samples, t));
    const [now, actors, lights] = samples[i],
      [next, following] = samples[i + 1] || [now + 1, {}],
      result = {};
    for (const [id, s] of Object.entries(actors)) {
      if (!s) continue;
      const n = following[id] || s,
        f = Math.max(0, Math.min(1, (t - now) / (next - now)));
      result[id] = [
        s[0] + (n[0] - s[0]) * f,
        s[1] + (n[1] - s[1]) * f,
        s[2],
        s[3],
      ];
    }
    return { actors: result, lights };
  }
  // Keep the original event order, including simultaneous transitions.
  const eventIndexes = cases.map((run) => {
    const states = [],
      packets = [];
    let braking = false,
      risk = false;
    for (const e of run.events) {
      if (e[1] === "itsg5" || e[1] === "nrv2x") packets.push(e);
      if (e[1] === "brake") braking = true;
      else if (e[1] === "release") braking = false;
      else if (e[1] === "risk") risk = e[2] !== 0;
      else continue;
      states.push([
        e[0],
        braking ? "Braking" : risk ? "Risk detected" : "Monitoring",
      ]);
    }
    return { states, packets };
  });
  function state(index, t) {
    return at(index.states, t)?.[1] ?? "Monitoring";
  }
  function draw() {
    $("time").value = time;
    $("clock").textContent = time.toFixed(3) + " s";
    selected.forEach((n, i) => {
      const run = cases[n],
        { actors, lights } = actorsAt(run.samples, time),
        estimates = estimatesAt(run.estimates, time),
        status = state(eventIndexes[n], time);
      drawJunction(
        context($("scene" + i)),
        actors,
        lights,
        "junction",
        status === "Braking",
        null,
        estimates,
        $("coverage").checked,
      );
      $("speed" + i).textContent = actors.car
        ? (actors.car[3] * 3.6).toFixed(1) + " km/h"
        : "—";
      $("controller" + i).textContent = status;
      const tracks = estimates.filter(
        (e) => Number.isFinite(e[2]) && Number.isFinite(e[3]),
      );
      if (tracks.length) {
        const observed = tracks.filter((e) => e[1] === 1).length;
        const degraded = tracks.filter((e) => e[1] === 2).length;
        const parts = [];
        if (observed) parts.push(observed + " observed");
        if (degraded) parts.push(degraded + " degraded");
        $("estimate" + i).textContent =
          tracks.length +
          (tracks.length === 1 ? " estimate" : " estimates") +
          (parts.length ? " · " + parts.join(", ") : "");
      } else {
        $("estimate" + i).textContent = estimates.length
          ? ["Clear", "Observed", "Degraded"][estimates.at(-1)[1]] || "Unknown"
          : "Not recorded";
      }
      const visibility = run.visibility?.length
        ? at(run.visibility, time)
        : null;
      $("visibility" + i).textContent = visibility
        ? visibility[1]
          ? "Visible"
          : "Not visible"
        : "Not recorded";
      const packet = at(eventIndexes[n].packets, time);
      const packetLabel = $("packet" + i);
      packetLabel.hidden = !packet || time - packet[0] > 0.35;
      if (!packetLabel.hidden)
        packetLabel.textContent =
          (names[packet[1]] || packet[1]) + " · " + packet[0].toFixed(3) + " s";
      $("tag" + i).textContent =
        run.name + (run.seed != null ? " · seed " + run.seed : "");
    });
    const index = lastAtOrBefore(visibleEvents, time);
    if (index !== currentEventIndex) {
      $("events").children[currentEventIndex]?.classList.remove("current");
      currentEventIndex = index;
      $("events").children[index]?.classList.add("current");
    }
  }
  function type(key) {
    return radio.has(key) ? "radio" : vehicle.has(key) ? "vehicle" : "control";
  }
  function showEvents() {
    const run = cases[selected[+$("inspect").value || 0]],
      filter = $("filter").value,
      events = run.events.filter(
        (e) => filter === "all" || type(e[1]) === filter,
      );
    $("events").replaceChildren();
    const detail = $("event-detail");
    detail.replaceChildren();
    const heading = document.createElement("h3");
    heading.textContent = "Follow the signal";
    const prompt = document.createElement("p");
    prompt.textContent =
      "Choose an event from the stream to see its recorded time and available packet details.";
    detail.append(heading, prompt);
    visibleEvents = events;
    currentEventIndex = -1;
    if (!events.length) {
      $("events").textContent = "No matching events recorded.";
      return;
    }
    events.forEach((e) => {
      const b = document.createElement("button");
      b.dataset.time = e[0];
      const tm = document.createElement("time");
      tm.textContent = e[0].toFixed(6) + " s";
      const kind = document.createElement("span");
      kind.className = "type";
      kind.textContent = type(e[1]) === "vehicle" ? "vehicle" : type(e[1]);
      const label = document.createElement("span");
      label.textContent =
        eventName(e) +
        (e[2] != null
          ? " · " + (typeof e[2] === "object" ? JSON.stringify(e[2]) : e[2])
          : "");
      b.append(tm, kind, label);
      b.onclick = () => {
        seek(e[0]);
        document
          .querySelectorAll("#events button.active")
          .forEach((x) => x.classList.remove("active"));
        b.classList.add("active");
        const detail = $("event-detail");
        detail.replaceChildren();
        const h = document.createElement("h3");
        h.textContent = eventName(e);
        const p = document.createElement("p");
        p.textContent = `Recorded at ${e[0].toFixed(9)} s · ${run.name}`;
        detail.append(h, p);
        if (e.length > 2) {
          const pre = document.createElement("pre");
          if (["can", "ethernet"].includes(e[1]) && e[3]) {
            pre.textContent = e[2] + "\nFrame bytes (hex)\n" + e[3];
          } else if (e[1] === "report" && e[3] != null) {
            pre.textContent =
              "Station " +
              e[2] +
              "\nMeasured at " +
              Number(e[3]).toFixed(6) +
              " s";
          } else
            pre.textContent = e
              .slice(2)
              .map((v) =>
                typeof v === "object" ? JSON.stringify(v, null, 2) : String(v),
              )
              .join("\n");
          detail.append(pre);
        }
      };
      $("events").append(b);
    });
  }
  function play(on) {
    playing = on;
    $("play").innerHTML = on ? "❚❚ <span>Pause</span>" : "▶ <span>Play</span>";
    previous = performance.now();
  }
  function seek(t) {
    play(false);
    time = Math.max(start, Math.min(end, t));
    draw();
  }
  $("group").onchange = () => configure(true);
  $("coverage").onchange = draw;
  $("inspect").onchange = showEvents;
  $("filter").onchange = showEvents;
  $("time").oninput = (e) => seek(+e.target.value);
  $("reset").onclick = () => seek(start);
  $("play").onclick = () => {
    if (time >= end) seek(start);
    play(!playing);
  };
  window.addEventListener("resize", draw);
  function number(v, unit, digits = 2) {
    return v == null
      ? "—"
      : Number(v).toFixed(digits) + (unit ? " " + unit : "");
  }
  const summaryGroups = [...new Set(rows.map((row) => row.group))];
  summaryGroups.forEach((group) =>
    $("summary-group").add(new Option(group, group)),
  );
  function summarize() {
    const group = $("summary-group").value;
    const matching = rows.filter((row) => row.group === group);
    const keys = [...new Set(matching.map((row) => row.policy))];
    $("policy-summary").replaceChildren(
      ...keys.map((policy) => {
        const records = matching.filter((row) => row.policy === policy);
        const contacts = records.filter((row) => row.contact != null);
        const clearances = records
          .map((row) => row.clearance_m)
          .filter(Number.isFinite);
        const button = document.createElement("button");
        button.className = "summary-card";
        const title = document.createElement("strong");
        title.textContent = policies[policy] || policy;
        const count = document.createElement("span");
        count.textContent =
          records.length + (records.length === 1 ? " run" : " runs");
        const contact = document.createElement("span");
        contact.textContent = contacts.length
          ? (
              (100 * contacts.filter((row) => row.contact).length) /
              contacts.length
            ).toFixed(0) +
            "% contact (" +
            contacts.filter((row) => row.contact).length +
            "/" +
            contacts.length +
            ")"
          : "Contact not recorded";
        const clearance = document.createElement("span");
        clearance.textContent = clearances.length
          ? "Mean clearance " +
            (clearances.reduce((a, b) => a + b, 0) / clearances.length).toFixed(
              2,
            ) +
            " m"
          : "Clearance not recorded";
        button.append(title, count, contact, clearance);
        button.onclick = () => {
          const match = cases.findIndex(
            (c) => c.group === group && c.policy === policy,
          );
          if (match < 0) return;
          $("group").value = groupKey(cases[match]);
          selected[0] = match;
          configure(true);
          document
            .querySelector(".workspace")
            .scrollIntoView({ behavior: "smooth" });
        };
        return button;
      }),
    );
  }
  $("summary-group").onchange = summarize;
  summarize();
  rows.forEach((row) => {
    const tr = document.createElement("tr"),
      cell = document.createElement("td"),
      button = document.createElement("button");
    const exact = cases.some(
      (c) =>
        c.group === row.group && c.policy === row.policy && c.seed === row.seed,
    );
    const representative = cases.find(
      (c) => c.group === row.group && c.policy === row.policy,
    );
    button.textContent =
      (row.group || row.name) +
      (row.seed != null ? " / " + row.seed : "") +
      (!exact && representative ? " → seed " + representative.seed : "");
    button.onclick = () => {
      let match = cases.findIndex(
        (c) =>
          c.group === row.group &&
          c.policy === row.policy &&
          c.seed === row.seed,
      );
      if (match < 0)
        match = cases.findIndex(
          (c) => c.group === row.group && c.policy === row.policy,
        );
      if (match < 0) match = cases.findIndex((c) => c.group === row.group);
      if (match < 0) return;
      $("group").value = groupKey(cases[match]);
      selected[0] = match;
      if (selected[1] === match)
        selected[1] = cases.findIndex(
          (c, i) => i !== match && groupKey(c) === groupKey(cases[match]),
        );
      configure(true);
      document
        .querySelector(".workspace")
        .scrollIntoView({ behavior: "smooth" });
    };
    cell.append(button);
    tr.append(cell);
    for (const v of [
      policies[row.policy] || row.policy || row.name,
      row.contact == null ? "—" : row.contact ? "Yes" : "No",
      number(row.clearance_m, "m"),
      number(row.impact_mps, "m/s"),
      number(row.braking_s, "s"),
      number(row.jerk_mps3, "m/s³"),
      number(row.median_age_ms, "ms"),
      number(row.max_delivery_ms, "ms"),
    ]) {
      const td = document.createElement("td");
      td.textContent = v;
      tr.append(td);
    }
    $("results").append(tr);
  });
  configure(true);
  function frame(now) {
    if (playing) {
      time = Math.min(
        end,
        time + (Math.max(0, now - previous) * Number($("rate").value)) / 1000,
      );
      previous = now;
      draw();
      if (time >= end) play(false);
    }
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
}
initialize().catch((error) => {
  console.error(error);
  document.querySelector("#views").textContent =
    "Unable to load the replay data. A browser with gzip decompression support is required.";
});

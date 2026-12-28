// The question and its reading cue stay legible even when the drawing shrinks.
// Keep the source link so a reader can still inspect the unscaled original.
document.addEventListener("DOMContentLoaded", () => {
  const headings = {
    "lock-queue": ["The lock queues its reply", "Find the first payload byte at event 648.", "door"],
    "stop-timer": ["When will the brakes release?", "Find the release timer at 6.001192 s in the event list.", "vehicle"],
    "slot-end": ["Two packets in the same slot", "Follow the arrivals at 710 ms to the end of the slot at 712 ms.", "radio"],
    "walker-turn": ["Which path reaches the crossing?", "Compare the projected paths just before and after the pedestrian turns.", "pedestrian"],
    "merge-qtenv": ["Two cars approach the merge", "Trace the position reports from the ramp to the main road.", "vehicle"],
    "roadworks-qtenv": ["A speed advisory at the roadside", "Locate the radio station and the car approaching the entry line.", "roadside"],
    "trailer-qtenv": ["Following the trailer’s last frame", "Check both listeners against the frame at the monitor.", "canbus"],
    "can-first-round": ["Three bids at the same instant", "Follow the diagnostic frame from release to confirmation.", "ecu"],
    "ethernet-gate-schedule": ["One Ethernet gate cycle", "Read both queues against the same clock.", "gateway"],
    automotive_brake_update_timing: ["Which commands catch the 900 ms update?", "Compare the first request with the first lower speed sample.", "vehicle"],
    forwarding: ["One warning across three radio hops", "Forwarding and local delivery are separate decisions.", "roadside"],
    deadlines: ["From sampling to actuation", "Compare each maximum with the 2 ms deadline.", "ecu"],
    read: ["Following a diagnostic read", "Trace the request through the gateway and the reply back to the tester.", "client"],
    "can-path": ["Two controllers share the CAN bus", "Compare the winning identifier with the receiver filters.", "ecu"],
    advisory: ["A speed advisory between traffic steps", "Follow the request back to SUMO and look for the first affected sample.", "roadside"],
    "update-gap": ["Three seconds between updates", "Count the transmissions missed by both stops.", "roadside"],
    "salzburg-recording": ["The car and rider at the crossing", "Compare the speed traces with the intervals in the shared area.", "vehicle"],
    "salzburg-vam": ["How often does the rider report?", "Compare the next submission with the car’s stopping position.", "vehicle"],
    "salzburg-warning": ["From detection to the actuator", "Separate radio time, CAN transmission and the wait for FlexRay.", "gateway"],
    "salzburg-steps": ["Which traffic step sees the request?", "The first lower speed appears after the next update.", "vehicle"],
    response: ["From a motorway warning to a speed change", "Compare acceptance with the later response on the road.", "vehicle"],
    "dev-frame-path": ["Which frame reaches the host?", "Follow the identifier through the queue, arbitration and filter."],
    "dev-slot-boundary": ["Which sample goes on the wire?", "Compare the selection time with the later buffer write."],
    "dev-command-trace": ["Where the command waits", "Read the processor, gateway and bus against the same timeline."],
    "dev-step": ["Exchanging traffic and network state", "Trace an observation and a request in opposite directions."],
    "dev-delivery": ["Two decisions inside the destination area", "A station can forward a warning and also deliver it locally."],
    "test-lifecycle": ["How a test earns its verdict", "Follow a gap back to the claim or the check that needs revision.", "monitor"],
    topology: ["Four senders and a monitor", "Locate the four competing controllers on the shared bus.", "canbus"],
    topology1: ["Measuring bit stuffing", "One controller sends the test pattern and the other measures reception.", "canbus"],
    topology2: ["Control and background traffic", "Find the control sender and the competing traffic sources.", "canbus"],
    topology3: ["Isolating a faulty sender", "Compare the fault source, the healthy sender and the observer.", "canbus"],
    topology4: ["One gateway and four filters", "Follow a broadcast to each receiving application.", "gateway"],
    topology5: ["A diagnostic conversation", "Identify the tester, the engine controller and the monitor.", "client"],
    topology6: ["Four controllers on one bus", "Find the master and sensor for the polling runs. The high-priority sender joins the contention runs.", "canbus"],
    "passive-bus": ["A shared FlexRay channel", "All three controllers connect to taps on the same bus.", "controller"],
    "active-star": ["One branch per controller", "The active star connects all three branches.", "star"],
    "mixed-channels": ["Two channels on the same controllers", "Trace the passive bus separately from the active star.", "star"],
    "road-topology": ["Four stations along the road", "Read from the roadside transmitter to the far receiver.", "roadside"],
    itsg5_road: ["From the roadside to the receiver", "Locate the intermediate stations along the road.", "roadside"],
    "load-topology": ["Observing a loaded radio channel", "Compare the sender and receiver under competing transmissions.", "radio"],
    schedule: ["Two schedules for the same processor", "Compare completion with the deadline and the later output.", "ecu"],
    tec_error_state: ["Fault confinement and recovery", "Follow the transmit error counter and the controller state.", "ecu"],
    arbitration_priority: ["Access to a busy CAN bus", "Compare lost bids with time spent waiting.", "ecu"],
    format_throughput: ["Payload delivered per second", "Separate useful bytes from the total traffic on the wire."],
    isotp_comparison: ["One diagnostic message, two frame formats", "Count both directions and measure the span from the first captured frame to the last.", "client"],
    coexistence_blocking: ["Waiting for a frame already on the bus", "Compare the mean and worst lateness relative to each run’s first arrival.", "ecu"],
    filtering_isolation: ["Which payloads reach each application?", "Compare the traffic visible on the bus with delivery after filtering.", "gateway"],
    bitstuffing_overhead: ["How the payload changes wire time", "Compare reception times for equal-length payloads."],
    rtr_oneshot: ["Polling and retry behavior", "Read the polling and contention experiments separately.", "ecu"],
    wakeup: ["Waking the other controllers", "Measure from the start of the pattern to each wakeup.", "controller"],
    startup: ["Joining a FlexRay cluster", "Compare the first normal cycles across controllers.", "controller"],
    synchronization: ["Clock agreement over successive cycles", "Compare the earliest and latest cycle starts."],
    "synchronization-steps": ["Changing an oscillator during a run", "Follow the correction after the rate changes."],
    scheduling: ["FlexRay slot timing", "Compare the same slot on the two channels.", "controller"],
    dependability: ["What survives a channel fault?", "Compare the age of the last accepted sample with the controller state.", "controller"],
    workloads: ["How fresh is the delivered value?", "Compare the age at ECU 2 with the fraction of time each incoming link is busy."],
    "cam-transmissions": ["Position reports from a moving car", "Compare the spacing with a parked car.", "vehicle"],
    "denm-forwarding": ["The first warning on the air", "Time starts at the first captured transmission.", "roadside"],
    "profile-delivery": ["Can the receiver decode the message?", "Compare position reports with accepted warning events."],
    "channel-busy-ratio": ["Channel occupancy at the receiver", "Compare the runs with and without congestion control."],
    "cam-congestion-feedback": ["From generation to reception", "Compare the sender’s transmissions with the receiver’s decoded reports.", "vehicle"],
    "intersection-results": ["Approaching the junction", "Follow the speed change, then compare the trip outcomes.", "roadside"],
    coverage: ["Who can hear the transmitter?", "Compare the same locations under different propagation assumptions."],
    delivery: ["Approaching the turn in A Coruña", "Follow the vehicle along the map and compare both receivers.", "roadside"],
    "highway-topology-map": ["Where the warning travels", "Locate the sender, the junction and the destination area.", "roadside"],
    "cam-kinematics": ["Motion and position reports", "Compare the vehicle’s speed with the timing of its reports.", "vehicle"],
    "denm-closed-loop-braking": ["From reception to a change in speed", "Compare the response with the control run.", "vehicle"],
    "ramp-spatem-observation": ["Observing the ramp signal", "Compare the signal state with the age of the latest report.", "roadside"],
    "profiles-and-obstacles": ["Reception along the motorway", "Compare receiver locations and radio settings."],
    "congestion-dcc-feedback": ["Radio load and reporting frequency", "Compare channel occupancy with the number of reports."],
    timing: ["When the gateway forwards a frame", "Separate the initial delay from the wait for an open gate.", "gateway"],
    phase: ["How incident time changes the outcome", "Compare actuator delay with the first measured speed change.", "vehicle"],
    clearance: ["When the cars make contact", "Each panel uses its own initial gaps and braking conditions.", "vehicle"],
    resilience: ["Can another copy prevent contact?", "Compare the contact counts with the first accepted copy."],
    adaptive: ["The cost of changing the interval", "Read contact, early delivery and sender airtime together."],
    risk: ["Recognizing an urgent warning", "Compare the sender’s estimate with the reference budget.", "vehicle"],
    deadline: ["Choosing an interval from earlier deliveries", "Separate the calibration episodes from the evaluation runs."]
  };

  headings.itsg5_cam_congestion_feedback = headings["cam-congestion-feedback"];
  const diagrams = JSON.parse(document.getElementById("diagram-sources")?.textContent || "{}");
  for (const link of document.querySelectorAll('article a[href*="_images/"]')) {
    const img = link.querySelector("img");
    if (!img || (!link.closest("figure") && !img.src.endsWith(".svg"))) continue;
    const file = img.src.split("/").pop();
    const name = file.replace(/\.(png|svg)$/, "");
    if (Object.hasOwn(headings, name)) {
      const [title, cue, icon] = headings[name];
      const heading = document.createElement("span");
      heading.className = "diagram-heading" + (icon ? " device " + icon : "");
      const label = document.createElement("span");
      label.textContent = title;
      const note = document.createElement("small");
      note.textContent = cue;
      label.append(note);
      heading.append(label);
      link.before(heading);
      link.classList.add("diagram-link");
      if (diagrams[file]) {
        const canvas = vectorDiagram(diagrams[file], img.alt);
        if (canvas) {
          img.hidden = true;
          link.append(canvas);
        }
      }
    }
    if (typeof HTMLDialogElement !== "undefined") {
      link.setAttribute("aria-haspopup", "dialog");
      link.addEventListener("click", event => {
        if (event.ctrlKey || event.shiftKey || event.metaKey || event.altKey || event.button) return;
        event.preventDefault();
        inspectFigure(link, img, diagrams[file]);
      });
    }
  }
});

// Scope each SVG's styles and marker IDs to its own diagram. The HTML
// presentation uses the landscape palette. Downloads retain the source files.
function vectorDiagram(source, alt) {
  const svg = new DOMParser().parseFromString(source, "image/svg+xml").documentElement;
  if (svg.localName !== "svg") return null;
  const canvas = document.createElement("span");
  canvas.className = "diagram-canvas";
  canvas.setAttribute("role", "img");
  canvas.setAttribute("aria-label", alt);
  const root = canvas.attachShadow({mode: "open"});
  const style = document.createElement("style");
  style.textContent = `
    svg { display: block; width: 100%; height: auto; margin: auto; }
    svg > text:not([fill]):not(.head) { fill: #0f172a; }
    svg .wire { stroke: #475569; }
    svg[width="840"][height="512"] text { font-size: 23px; }
    text, tspan { font-family: var(--diagram-font) !important; }
  `;
  // Several chapters use older diagrams with their own local color names.
  // Override presentation attributes only, leaving geometry and units intact.
  const palette = {
    "#182436": "14334b 15233e 153549 18364a 123d56 213c53 223b55 233e58",
    "#334155": "435a73 435f6e 374e67 374c60 485e72 496473 496580 4f6880 566d84",
    "#475569": "677f98 7a94a9 8998ab 8599aa 879eab",
    "#cbd5e1": "94aebd b9c9d1 cddce2 dce6ed b3c9dc bccfda 9cb0c2",
    "#f8fafc": "f3f7fa f7fafc f3f7f9 fafbfd fafcfe fbfdff f9fcff f5f9fe f8fcff",
    "#eff6ff": "def1ff e5f1ff e4f1ff e7f1ff e1efff e2f0ff e2eff7",
    "#f0fdf4": "bceade d7f5eb e1f7ef e5f6ef e1f6ef e2f5ee def7ee d9f3ea",
    "#fffbeb": "ffe4ce ffebdb fff3e8 fff4df fff6df fff0db",
    "#f5f3ff": "e9e9fa efebfd edeafb eeeafa",
    "#7c3aed": "61579c 7049ab b29be1",
    "#2563eb": "1269bc 1666a6 165e98 2263a4 255c93 284be1 235aab 326782",
    "#3b82f6": "4089bc 4373a4 4383bc 477abc 5c78a7 6aa1d9 7eaac1 92b6e3 a1c2e9 aac9e0",
    "#0f766e": "00766e 00766d 007769 007f75 087769 0a8276 00574e 00685f 105746",
    "#16a34a": "228c7a 289784 389e88 49a187 63a798 72bca7 75b7aa 78c7ad 79c7af",
    "#b45309": "a54c13 b44b20 b73e1a b84416 bd5008 863c15 b4561c",
    "#d97706": "bd6e23 cb6628 cc8142 cf884a d9671c e68928 e7b990",
    "#f59e0b": "ffbf30 eeaf70",
    "#dc2626": "ce4032 aa493b"
  };
  for (const [color, shades] of Object.entries(palette)) {
    const used = shades.split(" ").filter(shade => source.includes("#" + shade));
    if (!used.length) continue;
    for (const property of ["fill", "stroke"]) {
      const selectors = used.map(shade => `[${property}="#${shade}"]`);
      style.textContent += selectors.join(",") + ` { ${property}: ${color}; }\n`;
    }
  }
  root.append(svg, style);
  return canvas;
}

function inspectFigure(link, img, source) {
  const dialog = document.createElement("dialog");
  dialog.className = "diagram-view";
  dialog.setAttribute("aria-label", img.alt);
  dialog.innerHTML = `
    <div class="tools">
      <button type="button" aria-pressed="false">Enlarge</button>
      <a>Original</a>
      <button type="button" autofocus>Close</button>
    </div>
    <div class="viewport" tabindex="0"></div>
    <p></p>`;
  const viewport = dialog.querySelector(".viewport");
  const [zoom, close] = dialog.querySelectorAll("button");
  const picture = (source && vectorDiagram(source, img.alt)) || new Image();
  if (picture instanceof HTMLImageElement) {
    picture.src = img.src;
    picture.alt = img.alt;
  }
  viewport.append(picture);
  dialog.querySelector("a").href = link.href;
  dialog.querySelector("p").textContent =
    link.closest("figure")?.querySelector("figcaption")?.innerText || img.alt;
  zoom.onclick = () => {
    const enlarged = viewport.classList.toggle("enlarged");
    zoom.textContent = enlarged ? "Fit" : "Enlarge";
    zoom.setAttribute("aria-pressed", String(enlarged));
    viewport.scrollTo(0, 0);
  };
  close.onclick = () => dialog.close();
  dialog.onclick = event => {
    if (event.target === dialog) dialog.close();
  };
  dialog.onclose = () => dialog.remove();
  document.body.append(dialog);
  dialog.showModal();
}

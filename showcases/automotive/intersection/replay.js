"use strict";

const $ = id => document.getElementById(id);
const runs = window.INTERSECTION.cases;
const reference = runs.find(r => r.name === "Unbraked");
let run, time, start, end, playing = false, previousFrame;
let visibleEvents = [], currentRow = -1;
let pendingIntervals, brakingIntervals, commands, acceptance, playbackStates, hasTrust;

function context(canvas) {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    const dpr = window.devicePixelRatio || 1;
    if (canvas.width !== Math.round(w*dpr) || canvas.height !== Math.round(h*dpr)) {
        canvas.width = Math.round(w*dpr);
        canvas.height = Math.round(h*dpr);
    }
    const c = canvas.getContext("2d");
    c.setTransform(dpr, 0, 0, dpr, 0, 0);
    c.clearRect(0, 0, w, h);
    return c;
}

// A withdrawal only reaches the actuator if it generates a new command and
// that serial is accepted. FirstOnly, for example, ignores later risk changes.
function classifyRequests() {
    pendingIntervals = [];
    brakingIntervals = [];
    commands = [];
    playbackStates = [];
    acceptance = new Map();
    const withdrawals = new Set();
    let brakeStart, withdrawalTime, pending, valid = 0, rejected = 0;
    for (const event of run.events) {
        const [t,key,value] = event;
        if (key === "serial" || key === "accept") commands.push(event);
        if (key === "risk" && value === 0) withdrawalTime = t;
        if (key === "serial" && t === withdrawalTime) withdrawals.add(value);
        if (key === "accept") {
            if (withdrawals.has(value)) {
                if (pending != null) {
                    pendingIntervals.push([pending,t]);
                    acceptance.set(event,"Cancelled before braking");
                    pending = null;
                }
                else acceptance.set(event,"Cancellation accepted");
            }
            else if (brakeStart == null && pending == null) {
                pending = t;
                acceptance.set(event,"Brake pending");
            }
        }
        if (key === "brake") {
            if (pending != null) pendingIntervals.push([pending,t]);
            pending = null;
            brakeStart = t;
        }
        else if (key === "release") {
            if (brakeStart != null) brakingIntervals.push([brakeStart,t]);
            brakeStart = null;
        }
        else if (key === "trust") value ? valid++ : rejected++;
        else continue;
        playbackStates.push([t,brakeStart != null,valid,rejected]);
    }
    if (brakeStart != null) brakingIntervals.push([brakeStart,run.samples.at(-1)[0]]);
    hasTrust = valid + rejected > 0;
}

// A seek includes every event at the selected time, even when moving backwards.
function lastAtOrBefore(rows, t) {
    let lo = 0, hi = rows.length;
    while (lo < hi) {
        const mid = Math.floor((lo + hi) / 2);
        if (rows[mid][0] <= t) lo = mid + 1;
        else hi = mid;
    }
    return lo - 1;
}

function describe(event) {
    const [,key,value] = event;
    if (acceptance.has(event)) return acceptance.get(event) + " #" + value;
    const labels = {
        risk: value ? "Risk detected" : "Risk withdrawn", renew: "Risk renewed",
        serial: "Command #" + value, accept: "Accepted #" + value,
        brake: "Brake applied", release: "Brake released", abort: "Job aborted",
        trust: value ? "Trust check passed" : "Trust check failed",
        sense: "Observed by " + value, send: "CPM sent by " + value,
        report: "Track from " + value,
    };
    return labels[key] ?? key + " " + value;
}

function showEvents() {
    const groups = {
        control: ["risk","brake","release","abort"],
        commands: ["renew","serial","accept","abort"],
        radio: ["sense","send","report"],
        trust: ["report","trust"],
    };
    const keys = groups[$("filter").value];
    visibleEvents = run.events.filter(event => !keys || keys.includes(event[1]) ||
        ($("filter").value === "control" && acceptance.has(event)));
    currentRow = -1;
    $("events").replaceChildren(...visibleEvents.map(event => {
        const button = document.createElement("button");
        const label = document.createElement("span");
        label.textContent = describe(event);
        if (event[1] === "report" && event[3] != null) {
            const origin = document.createElement("small");
            origin.textContent = "Measured at " + event[3].toFixed(3) + " s";
            label.append(origin);
        }
        const stamp = document.createElement("time");
        stamp.textContent = event[0].toFixed(4) + " s";
        button.append(label,stamp);
        button.onclick = () => seek(event[0]);
        return button;
    }));
    if (!visibleEvents.length)
        $("events").textContent = "No matching events in this run.";
    highlight();
}

function highlight() {
    const index = lastAtOrBefore(visibleEvents, time);
    if (index === currentRow) return;
    const list = $("events");
    list.children[currentRow]?.removeAttribute("aria-current");
    currentRow = index;
    const row = list.children[index];
    if (row) {
        row.setAttribute("aria-current", "true");
        list.scrollTop += row.getBoundingClientRect().top - list.getBoundingClientRect().top - list.clientHeight*.42;
    } else list.scrollTop = 0;
}

// Use a shared horizontal scale for speed, braking intervals and every
// command. Two ticks at nearly the same time can coincide at screen scale.
const plotLeft = 85;
function trace() {
    const canvas = $("trace"), c = context(canvas);
    const width = canvas.clientWidth - plotLeft - 20;
    const x = t => plotLeft + (t - start)/(end - start)*width;
    c.font = "12px system-ui";
    c.textAlign = "left";
    c.fillStyle = "#dbeef6";
    ["km/h","Pending","Braking","Generated","Accepted"].forEach((label,i) => c.fillText(label,12,[34,77,96,115,134][i]));
    c.textAlign = "right";
    c.fillText("36",plotLeft-8,21);
    c.fillText("0",plotLeft-8,62);
    c.fillStyle = "#38546a";
    c.fillRect(plotLeft,59,width,1);
    for (let i=0; i<=4; i++) {
        const t = i===0 ? start : end*i/4;
        c.fillStyle = "#38546a";
        c.fillRect(x(t), 11, 1, 127);
        c.fillStyle = "#c5dbe5";
        c.textAlign = "center";
        c.fillText(Number(t.toFixed(2))+(i===4 ? " s" : ""), x(t), 154);
    }
    c.beginPath();
    for (const [t, actors] of run.samples)
        if (actors.car) c.lineTo(x(t), 59 - actors.car[3]*3.6*1.14);
    c.strokeStyle = "#7de1ff";
    c.lineWidth = 2;
    c.stroke();
    c.fillStyle = "#ff947b";
    for (const [from,to] of pendingIntervals)
        c.fillRect(x(from),68,x(to)-x(from),9);
    c.fillStyle = "#ffc571";
    for (const [from,to] of brakingIntervals)
        c.fillRect(x(from),87,x(to)-x(from),9);
    for (const [t,key] of commands) {
        c.fillStyle = key === "serial" ? "#cbb3ff" : "#6ae7ca";
        c.fillRect(x(t)-1,key === "serial" ? 104 : 123,2,12);
    }
    c.fillStyle = "#fff";
    c.fillRect(x(time)-.75,8,1.5,131);
}

function interpolate(samples) {
    const i = Math.max(0,lastAtOrBefore(samples, time));
    const [t, sample, lights] = samples[i];
    const [nextTime, next] = samples[i+1] ?? [t+1,{}];
    const actors = {};
    for (const [id, state] of Object.entries(sample)) {
        if (!state) continue;
        const [x,y,a,v] = state;
        const f = next[id] ? (time-t)/(nextTime-t) : 0;
        const [nx,ny] = next[id] ?? state;
        actors[id] = [x+(nx-x)*f,y+(ny-y)*f,a,v];
    }
    return {actors, lights};
}

function draw() {
    const {actors,lights} = interpolate(run.samples);
    const baseline = reference && interpolate(reference.samples).actors.car;
    const ahead = baseline && actors.car ? baseline[0]-actors.car[0] : 0;
    $("reference").hidden = ahead<.5;
    $("reference").textContent = "Unbraked · " + ahead.toFixed(1) + " m ahead";
    const [,braking,valid,rejected] = playbackStates[lastAtOrBefore(playbackStates, time)] ?? [0,false,0,0];
    $("time").value = time;
    $("clock").textContent = time.toFixed(3) + " s";
    $("speed").textContent = actors.car ? (actors.car[3]*3.6).toFixed(1) : "—";
    const pending = pendingIntervals.some(([from,to]) => from<=time && time<to);
    $("brake").textContent = braking ? "Braking" : pending ? "Pending" : "";
    $("trust").textContent = valid+rejected ? "Trust checks so far · " + valid + " passed, " + rejected + " failed" :
        hasTrust ? "No trust checks yet" : "No trust checks recorded";
    const states = [lights?.[3],lights?.[2]].map(lightState);
    $("signals").innerHTML = states.map(([color,name],i) =>
        '<span><i style="background:'+color+'"></i>' + (i ? "Northbound " : "Eastbound ") + name + '</span>').join(" ");
    $("street").ariaLabel = "Junction with " + Object.keys(actors).join(", ") + ". " + $("signals").textContent;
    drawJunction(context($("street")), actors, lights, $("camera").value, braking, ahead>=.5 ? baseline : null);
    trace();
    highlight();
}

function play(value) {
    playing = value;
    $("play").textContent = playing ? "Pause" : "Play";
    previousFrame = performance.now();
}

function seek(t) {
    play(false);
    time = Math.max(start, Math.min(end,t));
    draw();
}

function select(index) {
    run = runs[index];
    classifyRequests();
    $("run").value = index;
    $("description").textContent = run.description;
    $("time").min = start = run.samples[0][0];
    $("time").max = end = run.samples.at(-1)[0];
    // Find the first sample attaining the minimum. The eastbound car never
    // turns. Its reported point is the centre of its front bumper.
    let minimum = Infinity, closestTime;
    for (const [t,{car,walker,walker2}] of run.samples) {
        for (const person of [walker,walker2]) {
            if (!person || !car) continue;
            const dx = Math.max(0,car[0]-4.5-person[0],person[0]-car[0]);
            const dy = Math.max(0,Math.abs(person[1]-car[1])-.9);
            const gap = Math.hypot(dx,dy)-.3;
            if (gap < minimum) {
                minimum = gap;
                closestTime = t;
            }
        }
    }
    $("closest").hidden = closestTime == null;
    $("closest").textContent = "Closest approach · " + minimum.toFixed(3) + " m";
    $("closest").onclick = () => seek(closestTime);
    // Open near the first approach so the car and walkers are visible together.
    time = Math.min(end, Math.max(start, time ?? 3.8));
    Array.from($("results").rows).forEach((row,i) => row.classList.toggle("selected", i === +index));
    showEvents();
    seek(time);
}

runs.forEach((item,index) => {
    $("run").add(new Option(item.name,index));
    const row = $("results").insertRow();
    const button = document.createElement("button");
    button.textContent = item.name;
    button.onclick = () => {
        select(index);
        $("run").focus();
    };
    row.insertCell().append(button);
    for (const key of ["serial","accept","brake"])
        row.insertCell().textContent = item.events.filter(event => event[1] === key).length;
    row.insertCell().textContent = item.clearance == null ? "—" : item.clearance.toFixed(3) + " m";
    row.insertCell().textContent = item.overlap ? "Yes" : "No";
    if (item.overlap) row.className = "overlap";
});

$("run").onchange = e => select(e.target.value);
$("filter").onchange = showEvents;
$("camera").onchange = draw;
$("time").oninput = e => seek(+e.target.value);
$("reset").onclick = () => seek(start);
$("trace").onclick = e => seek(start+(end-start)*(e.offsetX-plotLeft)/($("trace").clientWidth-plotLeft-20));
$("play").onclick = () => {
    if (time >= end) seek(start);
    play(!playing);
};
window.addEventListener("resize",draw);
select(0);

function frame(now) {
    if (playing) {
        time = Math.min(end,time + Math.max(0,now-previousFrame)*Number($("rate").value)/1000);
        previousFrame = now;
        draw();
        if (time >= end) play(false);
    }
    requestAnimationFrame(frame);
}
requestAnimationFrame(frame);

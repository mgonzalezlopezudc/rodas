"use strict";

const {scene, cases} = window.EMERGENCY;
const $ = id => document.getElementById(id);
const labels = {
    enter: ["Walker enters lane", "The centre of the walker reaches the southern edge of the lane."],
    arrive: ["Car reaches path", "The front bumper reaches the western edge of the footpath."],
    leave: ["Car clears path", "The rear bumper clears the eastern edge of the footpath."],
    exit: ["Walker leaves lane", "The centre of the walker passes the northern edge of the lane."],
    sense: ["Observation", "The sensor measures the walker’s position."],
    send: ["CPM submitted", "The roadside station submits a Collective Perception Message (CPM) with the observation."],
    receive: ["CPM accepted", "The car accepts the received observation for its local tracking logic."],
    risk: ["Risk detected", "The car predicts a conflict at the crossing."],
    command: ["Brake command", "The car submits the command for processing. The 2 ms budget begins here."],
    can1: ["CAN FD source", "The source has generated the tag for the first CAN FD bus."],
    gateway: ["Gateway ingress", "The gateway receives the CAN frame for transport over Ethernet."],
    ethernet: ["Ethernet batch", "The gateway closes its batch for the Ethernet link."],
    can2: ["Second CAN bus", "The listener submits the command to the destination bus."],
    verify: ["Verification", "The receiver starts checking the command’s tag."],
    reject: ["Tag rejected", "The receiver rejects the command because the tag is invalid."],
    abort: ["Verification aborted", "The verifier crashes before completing the check."],
    apply: ["Command accepted", "The sink accepts the command. The transport interval ends here."],
    brake: ["Actuation", "The actuator begins braking after its configured delay."],
    response: ["Speed response", "The first SUMO sample with a speed change is now available."]
};

let run, acceptedReports, time, index, closest, stamp, start, end, frame, lastFrame, holdUntil;
let overhead = false;
for (const item of cases) {
    for (const id of ["run", "compare"]) $(id).add(new Option(item.name, item.name));
}
$("run").selectedIndex = Math.max(0, cases.findIndex(item => item.name === "Cooperative"));
$("compare").selectedIndex = Math.max(0, cases.findIndex(item => item.name === "Reference"));

function separation([,x,y,,px,py]) {
    if ([x,y,px,py].includes(null)) return Infinity;
    return Math.hypot(Math.max(0,px-x,x-4.5-px),Math.max(0,Math.abs(py-y)-.9)) - .3;
}

// Count rows through t, including every update at the same timestamp.
function upperBound(rows, t, column = 0) {
    let lo = 0, hi = rows.length;
    while (lo < hi) {
        const mid = Math.floor((lo + hi) / 2);
        if (rows[mid][column] <= t) lo = mid + 1;
        else hi = mid;
    }
    return lo;
}

function latest(rows, t) {
    return rows?.[upperBound(rows, t) - 1];
}

function reportTable() {
    const tbody = document.querySelector("tbody");
    tbody.replaceChildren();
    $("history").hidden = !run.reports?.length;
    for (const [measured,submitted,accepted,id] of run.reports ?? []) {
        const row = tbody.insertRow();
        row.insertCell().textContent = id;
        for (const t of [measured,submitted,accepted]) {
            const cell = row.insertCell();
            if (t == null) {
                cell.textContent = "—";
                continue;
            }
            const button = document.createElement("button");
            button.textContent = t.toFixed(6) + " s";
            button.onclick = () => {
                seek(t);
                $("street").scrollIntoView({block:"center"});
            };
            cell.append(button);
        }
    }
}

function selectRun() {
    run = cases[$("run").selectedIndex];
    // The table stays in measurement order even if reports arrive out of order.
    acceptedReports = run.reports?.filter(([, ,t]) => t != null).sort((a,b) => a[2] - b[2]);
    if (run === cases[$("compare").selectedIndex])
        $("compare").selectedIndex = cases.findIndex(other => other !== run);
    for (const option of $("compare").options) option.disabled = option.value === run.name;
    reportTable();
    closest = run.samples.reduce((a,b) => separation(a)<=separation(b) ? a : b);
    $("closest").onclick = () => seek(closest[0]);
    $("closest").querySelector("span").textContent = closest[0].toFixed(3) + " s";
    $("description").textContent = run.description;
    $("current").textContent = run.name;
    start = run.samples[0][0];
    end = run.samples.at(-1)[0];
    $("time").min = start;
    $("time").max = end;
    const roadOnly = !run.events.length;
    if (roadOnly) {
        // With no brake sequence to follow, offer the first recorded samples
        // at the edges of the 3.2 m lane and 1.6 m footpath instead.
        const milestones = [
            ["enter", s => s[5] != null && s[5] >= scene.roadY - 1.6],
            ["arrive", s => s[1] != null && s[1] >= scene.crossingX - .8],
            ["leave", s => s[1] != null && s[1] - 4.5 >= scene.crossingX + .8],
            ["exit", s => s[5] != null && s[5] > scene.roadY + 1.6],
        ];
        const events = milestones.map(([key,test]) => [run.samples.find(test)?.[0],key])
            .filter(([t]) => t != null).sort(([a],[b]) => a-b);
        run = {...run, events};
    }
    $("events").replaceChildren();
    run.events.forEach(([t, key], i) => {
        const button = document.createElement("button");
        button.textContent = labels[key][0];
        const stamp = document.createElement("span");
        stamp.textContent = t.toFixed(6) + " s";
        button.append(stamp);
        button.onclick = () => seek(t,i);
        $("events").append(button);
    });
    document.querySelector(".log p").textContent = !roadOnly ?
        "Choose an event to inspect it." : "No brake command. Inspect the first road sample at each boundary.";
    $("clearance").textContent = run.clearance.toFixed(3) + " m" + (run.overlap ? " · overlap" : "");
    $("clearance").classList.toggle("warn",run.overlap);
    stamp = Object.fromEntries(run.events.map(([t,key]) => [key,t]));
    const delay = Math.round((stamp.apply-stamp.command)*1e12) / 1e9;
    const available = Number.isFinite(delay);
    const limit = available ? Math.max(2,delay) : 2;
    $("delay").textContent = available ? delay.toFixed(3) + " ms" : "—";
    $("delay").classList.toggle("warn", delay>2);
    $("bar").classList.toggle("warn", delay>2);
    $("bar").style.width = (available ? 100*delay/limit : 0) + "%";
    $("limit").style.left = (200/limit) + "%";
    $("budget").textContent = "2 ms budget" + (available ? (delay>2 ? " exceeded" : " met") : " · no interval");
    seek(Math.max(start,Math.min(end,time ?? run.events[0]?.[0] ?? start)));
}

// Show each event for a short wall-clock interval, even when two transitions
// share a simulation timestamp. Keep the simulation clock fixed during holds.
function animate(now) {
    if (now >= holdUntil) {
        const next = run.events[index+1];
        time = Math.min(end, time + Math.min(.08,(now-lastFrame)/1000));
        if (next && time >= next[0]) {
            time = next[0];
            index++;
            holdUntil = now + 650;
        }
        render();
    }
    lastFrame = now;
    if (time >= end) pause();
    else frame = requestAnimationFrame(animate);
}
function pause() {
    cancelAnimationFrame(frame);
    frame = null;
    $("play").textContent = time >= end ? "Replay" : "Play";
}
function seek(t, i = run.events.findLastIndex(([stamp]) => stamp <= t)) {
    time = t;
    index = i;
    pause();
    render();
}
$("play").onclick = () => {
    if (frame) return pause();
    if (time >= end) seek(start);
    lastFrame = performance.now();
    holdUntil = lastFrame;
    $("play").textContent = "Pause";
    frame = requestAnimationFrame(animate);
};
$("reset").onclick = () => seek(start);
$("time").oninput = event => seek(event.target.valueAsNumber);
$("run").onchange = selectRun;
$("compare").onchange = () => drawChart(latest(run.samples, time));
$("view").onclick = () => {
    overhead = !overhead;
    $("view").setAttribute("aria-pressed", overhead);
    $("view").textContent = overhead ? "3D view" : "Top view";
    render();
};

// Give equal horizontal space to each recorded stage. Only the lower meter
// encodes duration. Keep the 2 ms marker fixed throughout a selected run.
function drawRoute(key) {
    const stops = {command:0,can1:1,gateway:2,ethernet:3,can2:4,verify:5,abort:5,reject:5,apply:6};
    const stop = stops[key];
    const end = stamp.apply ?? stamp.abort ?? stamp.reject;
    const visible = stamp.can1 != null && stop != null && time <= end;
    $("route").hidden = !visible;
    if (!visible) return;
    const elapsed = (time-stamp.command)*1000;
    const limit = Math.max(2,(end-stamp.command)*1000);
    const hold = (stamp.ethernet-stamp.gateway)*1000;
    $("hold").textContent = "Gateway hold " + (stop<3 ? "—" : hold.toFixed(3) + " ms");
    $("hold").classList.toggle("waiting",stop===2 || stop===3);
    $("packet").style.left = (100*stop/6) + "%";
    $("packet").classList.toggle("failed",key==="reject" || key==="abort");
    document.querySelectorAll(".stops span").forEach((label,i) => {
        label.classList.toggle("selected", i===stop);
    });
    $("elapsed").style.width = (100*elapsed/limit) + "%";
    $("deadline").style.left = (200/limit) + "%";
    $("spent").textContent = elapsed.toFixed(3) + " / 2 ms";
    $("route").classList.toggle("late", elapsed > 2);
}

function render() {
    const key = run.events[index]?.[1];
    const active = time === run.events[index]?.[0];
    drawRoute(key);
    const [stage,detail] = active || !$("route").hidden ? labels[key] :
        time === closest[0] ? ["Closest approach", "This is the first sample at minimum clearance. Use the top view to compare the two footprints."] :
        time < closest[0] ? ["Approach", "The eastbound car and the walker approach the same crossing."] :
        ["After the encounter", "SUMO continues both trajectories independently. The simulation does not model impact dynamics."];
    const sighting = latest(run.visibility, time)?.[1];
    $("local").textContent = sighting == null ? "—" : sighting ? "Visible" : "Unseen";
    $("reports").textContent = acceptedReports ? upperBound(acceptedReports, time, 2) : "—";
    const depth = latest(run.queue, time)?.[1];
    $("depth").textContent = depth == null ? "—" : depth + (depth === 1 ? " packet" : " packets");
    $("stage").textContent = stage;
    $("detail").textContent = detail;
    $("time").value = time;
    $("clock").textContent = time.toFixed(6) + " s";
    Array.from($("events").children).forEach((button,i) => {
        button.classList.toggle("done", i<=index);
        button.setAttribute("aria-current", i===index);
    });
    const row = upperBound(run.samples, time) - 1;
    const a = run.samples[row], b = run.samples[row+1];
    const sample = a && b ? a.map((v,i) =>
        v == null || b[i] == null ? v : v + (b[i]-v)*(time-a[0])/(b[0]-a[0])) : a ?? [];
    $("speed").textContent = a?.[3] == null ? "—" : (a[3]*3.6).toFixed(1);
    $("street").setAttribute("aria-label", stage + ". " + detail + " Speed " + $("speed").textContent + " km/h.");
    drawStreet($("street"),scene,sample,overhead,active ? key : null,key === "brake" || key === "response");
    drawChart(a);
}

function drawChart(sample) {
    const canvas = $("chart");
    const c = canvas.getContext("2d");
    const W = canvas.clientWidth, H = canvas.clientHeight;
    const x = t => 37 + (W-56)*t/end;
    const y = position => 12 + (H-39)*(40-position)/100;
    c.clearRect(0,0,W,H);
    c.font = "12px system-ui";
    c.fillStyle = "#445b68";
    c.textAlign = "right";
    for (let p=-60;p<=40;p+=20) {
        c.fillText(p,29,y(p)+4);
        c.strokeStyle = p===0 ? "#597180" : "#dfebea";
        c.beginPath(); c.moveTo(37,y(p)); c.lineTo(W-19,y(p)); c.stroke();
    }
    c.fillText("Crossing", W-19, y(0)-5);
    c.textAlign = "center";
    for (let i=0;i<=4;i++) {
        const t = end*i/4;
        c.fillText(+t.toFixed(2)+" s",x(t),H-6);
    }
    for (const compare of [true,false]) {
        const item = compare ? cases[$("compare").selectedIndex] : run;
        if (!item) continue;
        c.strokeStyle = compare ? "#aa552c" : "#00736d";
        c.setLineDash(compare ? [5,4] : []);
        c.lineWidth = compare ? 2 : 2.7;
        c.beginPath();
        for (const [t,p] of item.samples) {
            if (t <= end && p != null) c.lineTo(x(t),y(p-scene.crossingX));
        }
        c.stroke();
    }
    c.lineWidth = 1;
    c.strokeStyle = "#102d43";
    c.beginPath(); c.moveTo(x(time),12); c.lineTo(x(time),H-27); c.stroke();
    const p = sample?.[1];
    if (p != null) {
        c.beginPath(); c.arc(x(time),y(p-scene.crossingX),4,0,Math.PI*2); c.fill();
    }
}

function resize() {
    const ratio = Math.max(1.5,devicePixelRatio);
    for (const canvas of [$("street"), $("chart")]) {
        canvas.width = canvas.clientWidth*ratio;
        canvas.height = canvas.clientHeight*ratio;
        canvas.getContext("2d").scale(ratio,ratio);
    }
    render();
}
selectRun();
resize();
window.addEventListener("resize",resize);

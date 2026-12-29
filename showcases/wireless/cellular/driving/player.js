// SPDX-License-Identifier: LGPL-3.0-or-later
const $ = id => document.getElementById(id);
const families = {
    Sensing:["Seeing around a corner","Can the rear car react before it sees the crossing vehicle?",
        {Fusion:"Shared observations",FusionLocal:"Rear sensor only",FusionClear:"Clear sight lines"}],
    Migration:["Moving the service","Does the new edge host remember the leader while its reports go quiet?",
        {Migration:"Transfer live state",Cold:"Cold restart",Slow:"Slow transfer",Fixed:"Fixed service"}],
    Platoon:["Following the leader","How early does the rear car slow when it can hear both cars ahead?",
        {Platoon:"Both cars ahead",Predecessor:"Predecessor only",Degraded:"Reports interrupted",PlatoonSilent:"No reports"}],
    Crossing:["Sharing a crossing","Watch the southbound middle car yield to traffic from the west.",
        {Crossing:"Coordinated",CrossingSilent:"No reports"}],
    Merge:["Opening a gap","How much later does the ramp vehicle reach the main road?",
        {Merge:"Coordinated",MergeSilent:"No reports"}]
};
const lookup = key => window.drivingRuns["Driving"+key];
const names = Object.keys(carNames);
let group, key, run, focusCar, other, clock, duration, paint, playing=false, previous;
const series = name => run.events[name] || [];
const through = name => series(name).filter(([time]) => time<=clock);
const latest = name => through(name).at(-1);
const timeText = t => t.toFixed(3)+" s";
function seek(t) {
    clock = Math.min(duration,Math.max(0,t));
    $("clock").value = clock;
    $("time").textContent = timeText(clock);
    const i = Math.max(0,run.frames.findLastIndex(frame=>frame.t<=clock));
    const a=run.frames[i], b=run.frames[i+1] || a;
    const factor=Math.max(0,(clock-a.t)/.1);
    const poses={}, sight={};
    for(const id of names) {
        poses[id]=a[id].map((v,index) => index<2?v+(b[id][index]-v)*factor:v);
        const sent=through(id+".reportSent").findLast(([,source])=>source>=3);
        const blocked=latest(id+".occluded");
        if(blocked || sent) sight[id]=(blocked?.[0]??-1)>(sent?.[0]??-1)?"blocked":"clear";
        const request=latest(id+".speedCommand");
        const active=request && request[0]>(latest(id+".controlReleased")?.[0]??-1);
        $(id+"-speed").textContent=clock<a.t?"—":a[id][3].toFixed(2);
        $(id+"-request").textContent=active?request[1].toFixed(2):"—";
    }
    paint(poses,sight);
    $("road").setAttribute("aria-label",group+" road at "+timeText(clock)+
        (sight.rear ? ". Rear sight line "+sight.rear : ""));
    const transfer=latest("west.migrationStarted");
    const east=latest("east.serviceStarted");
    const west=latest("west.serviceStarted");
    const count = (ids,metric) => ids.reduce((n,id)=>n+through(id+"."+metric).length,0);
    $("sent").textContent = count(names,"reportSent");
    $("processed").textContent = count(["west","east"],"processedSource");
    $("drops").textContent = count(["west","east"],"serviceDrop");
    $("service").textContent = east?"East host active":transfer?"Moving east":west?"West host active":"Service idle";
    const seen=latest("west.observerCount");
    const reserved=latest("west.reservation");
    $("detail").textContent = east?latest("east.restoredTracks")[1]+" fresh tracks restored":
        transfer?"Reports drop during transfer":seen?seen[1]+" fresh sensor stream"+(seen[1]===1?"":"s"):
        reserved?.[1]===1?"Main road has priority":reserved?"Reservation released":
        west?"Processing vehicle reports":"Waiting for a vehicle report";
    const advice=latest(focusCar+".controlMode"), released=latest(focusCar+".controlReleased");
    const expired=released && released[0]>(advice?.[0]??-1);
    const mode=expired || !advice ? 0 : advice[1];
    $("decision").textContent = carNames[focusCar]+" · "+["SUMO control","Predecessor only","Both cars ahead","Stop requested","Yield requested","Priority"][mode];
    $("notice").textContent = expired?"Request expired at "+timeText(released[0]):
        advice?"Last guidance at "+timeText(advice[0]):"No guidance received";
    for(const mark of $("marks").children) mark.classList.toggle("passed",clock>=Number(mark.dataset.time));
    graph();
    traffic();
}

function graph() {
    const {c,width:w,height:h}=surface($("speed"));
    const left=30, bottom=h-22, right=w-10;
    const max = duration===3?16:10;
    const x=t=>left+t/duration*(right-left);
    const y=v=>bottom-v/max*(bottom-10);
    c.font="13px Lato, Arial, sans-serif";
    c.textAlign="right";
    c.fillStyle="#507172";
    for(const v of [0,max/2,max]) {
        c.fillText(v,left-9,y(v)+4);
        c.fillRect(left,y(v),right-left,.5);
    }
    c.textAlign="center";
    for(let i=0;i<=4;i++) c.fillText((duration*i/4)+"s",Math.min(right-6,x(duration*i/4)),h-4);
    for(const data of [run,other]) {
        c.beginPath();
        data.frames.forEach((frame,i) => {
            const v=frame[focusCar][3];
            if(i) c.lineTo(x(frame.t),y(data.frames[i-1][focusCar][3]));
            c.lineTo(x(frame.t),y(v));
        });
        c.setLineDash(data===run?[]:[5,5]);
        c.strokeStyle=data===run?"#00746c":"#a54b1a";
        c.lineWidth=data===run?3:2;
        c.stroke();
    }
    c.fillStyle="#183f43";
    c.fillRect(x(clock)-1,4,2,bottom-4);
    const point=run.frames.findLast(f=>f.t<=clock);
    if(point) {c.beginPath();c.arc(x(clock),y(point[focusCar][3]),5,0,Math.PI*2);c.fill();}
}

// Every tick corresponds to one recorded application event. Co-located
// ticks can overlap, so the counters above remain the source for totals.
function traffic() {
    const {c,width:w,height:h}=surface($("traffic"));
    const left=w>470?129:94, right=w-10;
    const x=t=>left+t/duration*(right-left);
    const lanes=[
        ["Reports sent",names.map(id=>id+".reportSent")],
        ["West host",["west.processedSource"]],
        ["East host",["east.processedSource"]],
        ["Service drops",["west.serviceDrop","east.serviceDrop"]],
        ["Requests",names.map(id=>id+".speedCommand")]
    ];
    c.textAlign="left";
    c.font="bold "+(w>470?14:12)+"px Lato, Arial, sans-serif";
    for(const [i,[name,streams]] of lanes.entries()) {
        const y=14+i*25;
        c.fillStyle="#315b5b";
        c.fillText(name,0,y+4);
        c.fillStyle="#e8f1ed";
        c.fillRect(left,y-8,right-left,16);
        c.fillStyle=["#468a95","#00746c","#4e60a9","#ac422e","#ae640e"][i];
        for(const stream of streams) {
            for(const [t] of series(stream)) {
                c.globalAlpha=t>clock ? .36 : 1;
                c.fillRect(x(t)-.8,y-7,1.6,14);
            }
        }
        c.globalAlpha=1;
    }
    c.fillStyle="#163d40";
    c.fillRect(x(clock)-1,0,2,h-21);
    c.textAlign="center";
    for(let i=0;i<=4;i++) c.fillText((duration*i/4)+"s",Math.min(right-6,x(duration*i/4)),h-4);
}

function choose(next,selected) {
    pause();
    const same=group===next;
    group=next;
    const [title,question,cases]=families[group];
    key=selected || Object.keys(cases)[0];
    run=lookup(key);
    duration=run.frames.at(-1).t;
    const paired=Object.keys(cases).find(k=>k!==key);
    other=lookup(paired);
    const junction=group==="Crossing"||group==="Merge";
    focusCar=junction?"middle":"rear";
    $("run").replaceChildren(...Object.entries(cases).map(([v,n])=>new Option(n,v,false,v===key)));
    $("title").textContent=title;
    $("question").textContent=question;
    $("source").textContent="OMNeT++ seed "+run.stats.seed+" · SUMO seed 42 · "+run.id;
    $("plotTitle").textContent=carNames[focusCar]+" speed (m/s)";
    $("paired").textContent=cases[paired];
    $("speed").setAttribute("aria-label",carNames[focusCar]+" speeds for "+cases[key]+" and "+cases[paired]);
    $("clock").max=duration;
    for(const b of $("families").children) b.setAttribute("aria-pressed",b.textContent===group);
    for(const row of $("rows").children) row.classList.toggle("chosen",row.dataset.key===key);

    const marks=[];
    function add(label,t) {if(t!=null) marks.push([label,t]);}
    const first = (name,condition=()=>true) => series(name).find(condition)?.[0];
    const sample = t=>t==null?null:Math.round((t+.1)*1000)/1000;
    const stats=run.stats;
    if(group==="Sensing") {
        add("Rear view blocked",first("rear.occluded"));
        add("Stop requested",first("rear.speedCommand"));
        add("Two observers",first("west.observerCount",([,v])=>v===2));
        add("Last release",series("rear.controlReleased").at(-1)?.[0]);
    } else if(group==="Migration") {
        add("Move begins",first("west.migrationStarted"));
        add("East active",first("east.serviceStarted"));
        add("Both sources",first("rear.controlMode",([t,v])=>v===2 && t>=(stats.restart_s??0)));
        add("Rear slows",sample(stats.rear_first_slow_s));
    } else if(junction) {
        add("Order agreed",first("west.reservation"));
        add("Main passes",sample(stats.rear_pass_s));
        add("Side passes",sample(stats.middle_pass_s));
    } else {
        add("First advice",first("rear.controlMode"));
        add("Front slows",run.frames.find((f,i)=>i && f.front[3]<run.frames[i-1].front[3])?.t);
        add("Rear slows",sample(stats.rear_first_slow_s));
        add("Last release",series("rear.controlReleased").at(-1)?.[0]);
    }
    $("marks").replaceChildren(...marks.sort((a,b)=>a[1]-b[1]).map(([label,t])=>{
        const b=document.createElement("button");
        b.dataset.time=t;
        b.textContent=label+" · "+timeText(t);
        b.onclick=()=>{pause();seek(t);};
        return b;
    }));
    const value = s => junction ? (s.middle_pass_s-s.rear_pass_s).toFixed(1)+" s passage gap" :
        s.rear_first_slow_s==null?"no recorded slowing":"first decrease at "+sample(s.rear_first_slow_s).toFixed(1)+" s";
    $("reading").textContent=`${cases[key]} · ${value(stats)}. ${cases[paired]} · ${value(other.stats)}.`;
    paint=roadMap($("road"),group,key);
    seek(same?clock:({Sensing:1.9,Migration:1.24,Platoon:1.3,Merge:3,Crossing:3})[group]);
}

function pause() {
    playing=false;
    $("play").textContent="▶";
    $("play").setAttribute("aria-label","Play recording");
}
function tick(now) {
    if(!playing) return;
    seek(clock+Math.min(100,now-previous)/1000*Number($("rate").value));
    previous=now;
    if(clock>=duration) pause();
    else requestAnimationFrame(tick);
}
$("play").onclick=()=>{
    if(playing) return pause();
    if(clock>=duration) seek(0);
    playing=true;
    $("play").textContent="Ⅱ";
    $("play").setAttribute("aria-label","Pause recording");
    previous=performance.now();
    requestAnimationFrame(tick);
};
$("reset").onclick=()=>{pause();seek(0);};
$("clock").oninput=e=>{pause();seek(Number(e.target.value));};
$("run").onchange=e=>choose(group,e.target.value);
$("traffic").onclick=e=>{
    pause();
    const w=$("traffic").clientWidth, left=w>470?129:94;
    seek(duration*(e.offsetX-left)/(w-left-10));
};
$("speed").onclick=e=>{
    pause();
    seek(duration*(e.offsetX-30)/($("speed").clientWidth-40));
};
for(const id of names) $("cars").insertAdjacentHTML("beforeend",`<tr><th style="color:${carColors[id]}">${carNames[id]}</th><td id="${id}-speed"></td><td id="${id}-request"></td></tr>`);
for(const [family,[,,cases]] of Object.entries(families)) {
    const b=document.createElement("button");
    b.textContent=family;
    b.onclick=()=>choose(family);
    $("families").append(b);
    for(const [code,label] of Object.entries(cases)) {
        const s=lookup(code).stats;
        const row=$("rows").insertRow();
        row.dataset.key=code;
        row.innerHTML=`<td><button>${family} · ${label}</button></td><td>${s.west_reports+s.east_reports}</td><td>${s.rear_first_slow_s??"—"}</td><td>${s.rear_min_mps.toFixed(2)}</td><td>${s.middle_min_mps.toFixed(2)}</td><td>${s.middle_pass_s==null?"—":(s.middle_pass_s-s.rear_pass_s).toFixed(1)}</td>`;
        row.querySelector("button").onclick=()=>{choose(family,code);$("run").focus({preventScroll:true});$("families").scrollIntoView();};
    }
}
choose("Sensing");
window.addEventListener("resize",()=>{paint=roadMap($("road"),group,key);seek(clock);});

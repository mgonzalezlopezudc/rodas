// The trailer body is a cutaway of the receiving buffer. Draw completed CAN
// frames in capture order, then use application events to mark the outcome.
const depot = landscape(random => {
    rect(0,0,1000,335,gradient(0,305,"#102247","#424580","#bd6782","#ff9964"));
    for(let i=0;i<140;i++) disc(random()*1000,random()*157,random()*1.45,"#ffe7cebd");
    disc(855,64,33,"#feeed5");disc(868,54,31,"#293666");
    path("M0 166 L55 144 98 155 139 143 164 129 220 166 293 140 374 181 518 107 669 131 725 119 764 138 817 121 913 179 967 157 1000 159V287H0Z","#403b69");
    path("M0 217L119 166 157 178 215 147 358 185 434 161 616 190 762 181 797 153 821 151 877 190 914 180 1000 197V283H0Z","#263658");
    for(let i=0;i<72;i++) {
        const x=i*15,y=210+random()*54;
        rect(x,y,14,80,"#1b2c4a");rect(x+3,y+8,4,3,sun);
    }
    for (const x of [44,517,953]) {
        rect(x,69,5,222,"#102037");
        path(`M${x} 79l-23 -20h53l-25 20Z`,"#132039");
        rect(x-26,56,60,6,"#ffecac");
        path(`M${x-26} 62l-78 235h216l-78 -235Z`,gradient(62,280,"#ffdca233","#ffbd5300"));
    }
    rect(0,283,1000,117,gradient(283,400,"#33415c","#17263e"));
    for(let i=0;i<120;i++) rect(random()*1000,290+random()*69,random()*55,1,"#e3be9533");
    path("M40 316L117 308H881L955 319 896 326H81Z","#0b1628");
    // Chassis, landing gear, three trailer axles and two tractor axles.
    rect(87,237,800,37,"#09182c");rect(405,270,135,32,"#4f657c");
    rect(405,273,135,5,"#b2cade");rect(423,270,6,32,ink);rect(515,270,6,32,ink);
    rect(571,273,13,35,"#122137");rect(566,307,23,4,"#9ab4c7");
    for (const x of [160,238,316,646,854]) wheel(x,282,37);
    for(let x=162;x<=857;x+=23) rect(x,251,12,4,sun);
    // Sleeper cab, fairing, headlamps and windshield.
    path("M700 248V115Q712 81 760 81H817L858 114 887 181 912 205V279H897Q885 233 851 234 812 234 807 279H698Z",
        gradient(100,270,"#ffdf95","#ff9f3b","#f36131","#ae302b"),"#0f233e",4);
    path("M786 120H850L877 183H786Z","#122c46","#ffe19e",3);
    path("M790 124H846L866 170 794 140Z","#4d8097");
    path("M705 209H904L910 227H702Z","#ffcd77");
    path("M767 115V246H803L815 230 M790 197H807 M716 113H749 M716 121H749 M716 129H749",null,"#ac3929",4);
    rect(880,159,9,37,ink);rect(876,171,10,5,ink);
    rect(893,231,20,11,"#fff4c4");rect(898,255,21,16,"#7598ae");
    path("M911 230L1000 204V289L911 242Z","#fef9db4a");
    // The trailer's illuminated inspection panel.
    rect(78,75,610,175,"#080f22");rect(83,79,600,166,"#30516c");
    rect(90,86,586,149,"#0a2037");
    rect(83,79,600,4,"#bce3e1");rect(83,235,600,4,"#7fabc1");
    for(let x=94;x<680;x+=32) rect(x,238,15,4,"#ffd577");
    rect(75,201,7,23,"#ff5142");
    rect(0,340,1000,60,"#152f47");
});
const milliseconds = t => (1000*t).toFixed(3)+" ms";
const scene = {
    start:.215, initial:1, rate:.025, step:.000001,
    description:"A parked truck with a ten-byte display showing the listener’s incomplete diagnostic record.",
    labels:["Source address","Listener 1 · records","Listener 2 · records"],
    clock:milliseconds,
    name:r => "Off at "+Math.round(1000*r.disconnect_s)+" ms",
    marks(r) {
        const bam = r.frames.filter(f => f.kind==="announcement")[2];
        const listener = r.listeners.target;
        const timeout = listener.transferFailed[0]?.[0];
        const completed = listener.reassembled.map(row => row[0]);
        return [["Third broadcast",bam.time_s],["Disconnect",r.disconnect_s],
                timeout ? ["Timeout",timeout] : ["Delivery",completed[2]],
                ["New address",listener.dynamicAddress.at(-1)[0]],
                ["First fresh record",completed.find(t => t>r.reconnect_s)]].sort((a,b) => a[1]-b[1]);
    },
    draw(r,t) {
        depot();
        const offline = t >= r.disconnect_s && t < r.reconnect_s;
        const listener = r.listeners.target;
        const frames = r.frames.filter(f => f.time_s <= t);
        const frame = frames.at(-1);
        const start = frames.findLastIndex(f => f.kind === "announcement");
        const since = start < 0 ? Infinity : frames[start].time_s;
        const timedOut = latest(listener.transferFailed,t)?.[0] >= since;
        const complete = latest(listener.reassembled,t)?.[0] >= since;
        const waiting = start >= 0 && !timedOut && !complete;
        const bytes = timedOut || start < 0 ? [] : frames.slice(start+1)
            .filter(f => f.kind === "data").flatMap(f => f.data.match(/../g).slice(1,f.payload_bytes+1));
        label("Listener 1",114,120,foam,22,"left");
        const state = timedOut ? "Discarded" : complete ? "Delivered" : waiting ? "Waiting" : "Idle";
        label(state+"   ·   "+bytes.length+"/10",650,120,timedOut?"#ff9379":complete?"#82f8d3":sun,22,"right");
        for (let i=0;i<10;i++) {
            const x=114+i*53.5+(i<7?0:7);
            rect(x,139,47,45,bytes[i] ? (i<7 ? sky : sun) : "#345066");
            label(bytes[i]?.toUpperCase() ?? "–",x+23.5,170,bytes[i]?ink:"#9cb7cc",23);
        }
        const remaining = waiting ? Math.max(0,frame.time_s+r.timeout_s-t) : 0;
        rect(114,200,536,5,"#254056");
        rect(114,200,536*remaining/r.timeout_s,5,sun);
        disc(710,218,10,offline?"#f43629":"#63ffc7");
        const last = frame ? `${milliseconds(frame.time_s)}   ·   ${frame.identifier}   ·   ${frame.data.match(/../g).join(" ")}` : "Waiting for the first CAN frame";
        label(last,500,378,foam,23);
        const count = node => r.listeners[node].reassembled.filter(row => row[0] <= t).length;
        const address = latest(r.source.dynamicAddress,t)[1].toString(16);
        const note = t >= duration ? "The recording ends during a new broadcast. Its outcome is unknown."
            : t >= r.reconnect_s && since < r.reconnect_s ? "The source has selected a new address. A fresh announcement will start a new record."
            : timedOut ? "Both listeners discarded the partial record after 30 ms without another transport frame."
            : offline && waiting ? `Source offline. The listeners are still waiting, with ${milliseconds(remaining)} left on the timer.`
            : complete ? "Both listeners delivered all ten bytes. The last four FF bytes on the wire are padding."
            : waiting ? bytes.length ? "Seven bytes are in. The sequence number is separate from the record." : "The announcement reserves ten bytes. No record bytes have arrived yet."
            : frame ? frame.description+"." : "The trailer application is claiming its first address.";
        return {values:[offline?"Offline":"0x"+address,count("target"),count("second")],note};
    }
};

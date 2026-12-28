// The eastbound lane is a side elevation. The transmitter at x = 100 m is off screen.
const roadX = x => 20 + 14.5 * x;
const signX = roadX(30), entryX = roadX(35);
const coast = landscape(random => {
    rect(0,0,1000,190,gradient(0,185,"#488baf","#ffad86","#ffe5a0"));
    disc(631,124,61,"#ffe7a43d");
    disc(631,124,48,"#ffebac");
    disc(631,124,44,"#fff6ca");
    path("M52 73 Q122 65 134 54 Q156 34 202 49 Q250 31 293 55 L381 62Z M513 86 Q549 77 565 77 L699 76 L773 81Z M719 30 L811 21 L953 30Z","#ffe2aa91");
    for (let i=0; i<36; i++)
        rect(random()*1000,random()*135,15+random()*84,random()*3,"#ffe2bd70");
    for (const [x,y,s] of [[432,54,1],[404,68,.65],[468,43,.75],[759,119,.7]])
        place(x,y,s,() => path("M-12 -3 Q-4 -5 0 1 Q4 -6 15 -7 Q4 -3 0 5Z","#31445a"));
    path("M0 128 L91 105 145 113 184 90 253 106 284 103 321 121 413 112 506 139 566 157 642 162 695 149 715 151 775 126 816 141 911 92 1000 63V193H0Z","#a47c81");
    path("M0 133L145 126 184 135 248 116 314 128 352 139 415 146 458 162 546 173 619 174 692 163 811 144 928 94 1000 90V192H0Z","#5c6780");
    rect(0,176,1000,104,gradient(176,264,"#57b5c3","#167e98","#135575"));
    for (let i=0; i<420; i++) {
        const y=random()*95, glow=i%4===0;
        rect(glow?626+(random()-.5)*(62+y):random()*1000,176+y,random()*32+1,random()*2+.5,glow?"#ffe09cbd":"#adecde5e");
    }
    path("M0 87L59 105 116 99 181 131 212 129 240 153 276 160 296 176 343 189 358 195 0 197Z","#31516a");
    path("M0 126L48 132 93 115 147 140 174 154 234 164 287 192 127 200 73 219 0 221Z","#163953");
    path("M0 115L70 106 107 116 132 140 211 148 246 172 163 156 74 144 0 164Z","#27746d");
    place(144,132,1,() => {
        path("M-19 6L-11 -64H11L18 10Z","#fff1d2");
        path("M2 -64H11L18 10H2Z","#98b4bd");
        rect(-15,-74,30,12,ink);rect(-9,-85,18,14,"#fece76");
        path("M-15 -85L0 -96 15 -85Z","#bc4629");
        for (let i=0;i<3;i++) rect(-6,-56+i*20,5,10,ink);
        rect(0,-104,2,11,ink);
        path("M-51 -3H-18V6H-51Z","#fff1d2");
        path("M-58 -3L-45 -13H-21L-15 -3Z","#e57042");
    });
    path("M672 204L732 187 779 173 832 165 879 144 914 144 1000 88V245L904 222 823 220 786 211Z","#244e60");
    for (let j=0; j<3; j++) for(let i=0;i<11;i++) {
        const x=765+i*25+j*9, y=186-i*6+j*15 - Math.floor(random()*22);
        const h=12+random()*21;
        rect(x,y-h,25,h,["#fdcc8b","#f1dfc1","#f5ecd4"][i%3]);
        rect(x+18,y-h,7,h,"#b97966");
        path(`M${x-3} ${y-h}l7 -6h16l8 6Z`,"#cf5937");
        for(let k=0;k<2;k++) rect(x+3+8*k,y-h+5,4,6,ink);
    }
    for (const [x,y,s] of [[338,221,.9],[558,198,.55],[685,230,.65]]) {
        place(x,y,s,() => {
            path("M-20 1H21L13 7H-14Z",ink);
            path("M-15 -2H0V-42Z M3 -35V-2H16Z","#fff4d4");
            rect(-17,10,36,1,"#e7e8d2");
        });
    }
    for (const [x,y,s] of [[46,264,1.3],[859,260,.8],[968,256,1.1],[12,265,.7]]) {
        place(x,y,s,() => {
            path("M-6 0L-2 -89 -24 -114 -2 -102 16 -149 5 -96 7 0Z",ink);
            for(let i=0;i<22;i++) {
                const px=random()*115-55, py=-114+random()*32+Math.abs(px)*.26;
                disc(px,py,12+random()*17,i<14?"#12394a":"#17565c");
            }
        });
    }
    rect(0,266,1000,134,gradient(266,400,"#506179","#263a54","#172f47"));
    for(let i=0;i<1000;i+=52) rect(i,241,6,28,"#27445a");
    rect(0,238,1000,7,"#467383");rect(0,238,1000,2,"#f3d9ae");
    rect(0,271,1000,3,"#fff5dc");
    for(let i=-40;i<1000;i+=136) rect(i,351,78,4,"#eae5d1");
    rect(entryX,274,1000-entryX,73,"#ffbf441f");
    rect(signX-1,239,3,111,sky);
    rect(entryX-2,269,5,81,sun);
    for(let x=entryX+21;x<1020;x+=64) {
        path(`M${x-9} 266l7 -26h4l7 26Z`,"#fa632b",ink,1);
        rect(x-5,250,10,5,"#fff9e0");rect(x-13,265,26,4,ink);
    }
    label("Recognition  ·  30 m",signX-15,385,sky,21,"right");
    label("Entry  ·  35 m",entryX+15,385,sun,21,"left");
    path(`M${signX} 359v12h72.5v-12`,null,foam,2);
});
function sign() {
    rect(signX-4,188,8,79,"#203b4b");
    disc(signX,185,43,"#1f3848");disc(signX,185,40,"#db4425");disc(signX,185,33,"#fffcf0");
    label("4",signX,189,ink,34);label("m/s",signX,207,ink,15);
}
function coupe(braking) {
    path("M-125 -1 Q-120 -11 -55 -8 L15 -4 9 2 -126 2Z","#0e1e32b8");
    path("M-112 -11 L-117 -30 -104 -33 -86 -48 Q-61 -54 -48 -45 L-26 -34 -8 -29 -1 -22 0 -12 -7 -8 -104 -8Z",
         gradient(-50,-6,"#d1f6fc","#42c6e7","#087ead","#005786"),"#102d43",2);
    path("M-101 -33L-83 -46 Q-64 -49 -53 -44L-33 -33Z","#182e46");
    path("M-67 -45L-62 -45 -59 -33 -66 -33Z M-95 -33L-80 -45 -76 -45 -82 -33Z","#7299ab");
    path("M-110 -28H-27L-8 -25 M-68 -31L-67 -13H-40L-36 -30",null,"#87dded",1.3);
    rect(-63,-26,7,2,ink);rect(-18,-26,13,4,"#fff8c7");
    if (braking) {disc(-114,-25,11,"#ff4c394d");disc(-114,-25,7,"#ff623f96");}
    rect(-117,-28,9,6,braking?"#ff3b22":"#ae3030");
    wheel(-92,-11,12);wheel(-25,-11,12);
}
const scene = {
    start:2.1, initial:0, rate:.5, step:.001,
    description:"Side view of the eastbound car approaching the physical sign and roadworks boundary.",
    labels:["Sampled speed","Radio limit","Sign limit"],
    clock:t => t.toFixed(3) + " s",
    name:r => r.case === "SignOnly" ? "Sign only" : "Send at " + r.send_time.toFixed(2) + " s",
    marks:r => [["First send",r.send_time],["At 2.1 s",2.1],["Sign seen",r.recognition.time],
                ["Entry",r.entry.time],["After cancellation",8.1]],
    draw(r,t) {
        coast();
        const active = latest(r.radio_limit,t)?.[1] > 0;
        const seen = t >= r.recognition.time, entered = t >= r.entry.time;
        const speed = latest(r.speed,t)?.[1];
        const x = roadX(position(r.position,t,[r.recognition.time,r.entry.time])[0]);
        const event = r.milestones.findLast(e => e.time <= t && e.label.endsWith("accepted"));
        if (event && t - event.time < .8) {
            ctx.save();
            ctx.globalAlpha = 1 - (t-event.time)/.8;
            const arc = `M1000 26 Q${(x+940)/2} -64 ${x-64} 267`;
            path(arc,null,"#0e577785",9);path(arc,null,"#cafffc",3);
            disc(x-64,264,7,foam);
            ctx.restore();
        }
        sign();
        place(x,327,1,() => coupe(speed < 10 && speed > 4));
        const note = t >= 9.1 && r.radio_limit.length ? "The older update fails to restore the radio limit. The physical sign still applies."
            : t > 8 && r.radio_limit.length && !active ? "Radio advice has ended. The sign still requests 4 m/s."
            : entered ? `The car entered at ${r.entry.speed.toFixed(2)} m/s. Watch the speed settle at 4 m/s.`
            : seen ? "The car has seen the sign. Watch the front bumper reach the yellow entry line."
            : active ? "The radio request is active. The car can slow down before it sees the sign."
            : r.case === "SignOnly" ? "The car listens on another channel. Its first speed request comes from the sign."
            : t < r.send_time ? "The station has yet to send its first advice. The car approaches at 10 m/s."
            : "The station has sent the message. The car has yet to apply it.";
        return {values:[speed == null ? "—" : speed.toFixed(2)+" m/s", active ? "4 m/s" : "Off", seen ? "4 m/s" : "Unseen"], note};
    }
};

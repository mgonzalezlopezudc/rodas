// Orthographic view of merge.net.xml. Exaggerate the lateral scale for legibility.
const mapX = x => 4.5*x + 5, mapY = y => 130 + (28.4-y)*8.5;
const join = mapX(161.8);
const motorway = landscape(random => {
    rect(0,0,1000,400,"#78b799");
    path("M0 216L183 169 373 232 701 190 823 155 1000 231V400H0Z","#4d9b84");
    path("M63 400L419 223 622 251 1031 306V400Z","#43907d");
    path("M421 400L725 285 1033 379V400Z","#318271");
    for (let i=0;i<1000;i++) rect(1000*random(),400*random(),1+5*random(),2,"#afdfa944");
    rect(0,0,1000,80,gradient(0,80,"#07517a","#1293ab","#75cbbc"));
    for(let i=0;i<190;i++)
        rect(random()*1000,random()*76,5+random()*34,1+random()*1.7,"#aff3eb51");
    for (const [x,y,a] of [[440,32,-.15],[937,23,.06],[881,48,-.15]]) {
        place(x,y,1,() => {
            path("M-157 -18L-21 -4 -21 4 -157 18 -59 0Z","#89d6d378");
            path("M-26 -7 Q7 -13 26 0 Q7 13 -26 7Z","#083958");
            path("M-25 -8 Q6 -13 24 -2 Q7 8 -25 6Z","#fff8d7");
            rect(-18,-6,26,8,"#267c96");rect(-11,-5,9,6,"#ffe7ca");
        },a);
    }
    for (let i=0;i<84;i++) {
        const x=i*12;
        disc(x,83+random()*9,12+random()*13,"#b6e3ca");
        disc(x+2,91,13+random()*12,i%3?"#617a73":"#446877");
    }
    const ramp = "M-35 405L643 159 663 151 688 142 713 133 733 130H1030";
    const main = "M-30 130H1030";
    for (const [width,color] of [[76,"#13565a69"],[62,"#a3b6a3"],[54,"#f1e7c7"],[48,"#293e52"],[38,"#374f63"]])
        for (const lane of [ramp,main]) path(lane,null,color,width);
    ctx.setLineDash([12,10]);
    path("M481 154L589 154 642 147 716 133",null,"#f9e3b2",2);
    ctx.setLineDash([]);
    for(let i=0; i<1000; i+=22) {
        rect(i,93,15,3,"#f3d9b3");
        rect(i,96,15,3,"#6e7774");
    }
    for(const [x,y,a] of [[146,130,0],[512,130,0],[900,130,0],[220,312,-.35],[465,223,-.35]])
        place(x,y,1,()=>path("M-16 -2H4L-1 -8 16 0 -1 8 4 2H-16Z","#b6cccb85"),a);
    for(let i=0;i<145;i++) {
        const x=random()*1030, y=169+random()*252, rad=9+random()*19;
        if (Math.abs(y-(392-.362*x))<48+rad || y < 177+rad || (x>585 && y>230 && y<362)) continue;
        disc(x+8,y+7,rad+3,"#1245536b");
        disc(x,y,rad,"#165c59");
        disc(x-3,y-5,rad*.86,i%3?"#20816a":"#2d916b");
        disc(x-6,y-8,rad*.57,i%3?"#60ac68":"#91c668");
        disc(x+3,y-7,rad*.4,"#50a368");
    }
    rect(join-3,75,6,104,"#061e36");
    for(let i=0;i<12;i++)
        rect(join-3,77+i*8,6,4,foam);
    rect(join-85,31,170,45,ink);
    label("Shared lane",join,61,foam,22);
    rect(27,20,288,46,ink);
    disc(48,43,7,sky);label("Mainline",65,50,foam,20,"left");
    disc(204,43,7,sun);label("Ramp",221,50,foam,20,"left");
});
function car(color, x, y, angle, stopped) {
    place(x,y,1,() => {
        path("M-52 -9H-10Q1 -9 2 -3V9Q0 15 -7 15H-49Z","#081c2e94");
        path("M-54 -8Q-54 -12 -48 -12H-13Q0 -12 0 -6V6Q0 12 -13 12H-48Q-54 12 -54 8Z",color,"#0b2438",2);
        path("M-48 -7L-42 -9H-20L-12 -6V6L-20 9H-42L-48 7Z",ink);
        path("M-18 -9L-13 -6V6L-18 9Z","#698fa6");
        rect(-40,-7,19,14,color);rect(-37,-6,12,2,"#ffffff76");
        rect(-4,-9,4,5,foam);rect(-4,4,4,5,foam);
        for(const py of [-8,8]) {
            if(stopped) disc(-54,py,8,"#ff492197");
            disc(-53,py,2.7,"#ff4c34");
        }
    },angle);
}
function mergeProjection(car,t) {
    const [x,y] = position(car.position,t,[car.crossing_s]);
    return [mapX(x),mapY(y)];
}
const scene = {
    start:9.6, initial:1, rate:1, step:.001,
    description:"Aerial view of a blue mainline car and an amber ramp car beside the sea. The checkered line marks the shared lane.",
    labels:["Blue · Mainline","Amber · Ramp","Mainline cap"],
    clock:t => t.toFixed(3) + " s",
    name:r => r.target_gap_s ? r.target_gap_s+" s target" : "No advice",
    // Jump to the first whole millisecond that includes the recorded decision.
    marks:r => r.milestones.map(e => [e.label,Math.ceil(e.time_s*1000)/1000]),
    draw(r,t) {
        motorway();
        const {main,ramp} = r.cars;
        const [mx,my] = mergeProjection(main,t), [rx,ry] = mergeProjection(ramp,t);
        const accepted = r.received_cams.filter(s => s[0] <= t);
        const age = t - accepted.at(-1)?.[0];
        if (age < .24) {
            ctx.save();
            ctx.globalAlpha = 1 - age/.24;
            const arc = `M${rx-25} ${ry} Q${(rx+mx)/2+12} ${my-50} ${mx-25} ${my}`;
            path(arc,null,ink,7);path(arc,null,foam,3);
            disc(mx-25,my,17+age*73,"#5bdaf581");
            ctx.restore();
        }
        const stopped = latest(ramp.speed,t)?.[1] === 0;
        car(sky,mx,my,0,false);
        car(sun,rx,ry,rx < join ? -.35*Math.min(1,(join-rx)/46) : 0,stopped);
        const cap = latest(r.targets,t)?.[1];
        const crossed = Object.values(r.cars).filter(c => t >= c.crossing_s);
        const first = main.crossing_s < ramp.crossing_s ? "Mainline" : "Ramp";
        rect(613,239,356,115,ink);
        label("Fresh CAMs",635,273,"#c0d8dd",20,"left");
        label(accepted.length,945,273,foam,23,"right");
        rect(635,289,309,1,"#335b72");
        label("First across",635,329,"#c0d8dd",20,"left");
        label(crossed.length ? first : "—",945,329,first==="Ramp"?sun:sky,23,"right");
        const note = crossed.length===2 ? `${first} first. The measured separation is ${Math.abs(main.crossing_s-ramp.crossing_s).toFixed(1)} s.`
            : crossed.length===1 ? `${first} crossed first. The other car is still approaching the shared lane.`
            : stopped && cap < 0 ? "A report of zero speed has released the mainline cap. The ramp car is still waiting."
            : stopped ? "The ramp car has stopped. Its next report will change the mainline car’s request."
            : cap < 0 ? "The mainline car has withdrawn its request. SUMO decides when the ramp car can enter."
            : cap > 0 ? "The mainline car is making room. It recalculates the cap on fresh reports."
            : "The mainline car has priority. The amber car approaches from the ramp.";
        function speed(car) {
            const v = latest(car.speed,t)?.[1];
            if (t >= car.crossing_s) return "At "+car.crossing_s.toFixed(1)+" s";
            return v == null ? "—" : v.toFixed(2)+" m/s";
        }
        return {values:[speed(main),speed(ramp),cap>0 ? cap.toFixed(2)+" m/s" : "Off"],note};
    }
};

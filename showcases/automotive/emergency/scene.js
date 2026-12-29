"use strict";

// SUMO metres, east / north / up. Project the same geometry in both views.
function drawStreet(canvas, scene, sample, overhead, stage, braking) {
    const c = canvas.getContext("2d");
    const W = canvas.clientWidth, H = canvas.clientHeight;
    const [, front, y, , px, py, vx, vy] = sample;
    const {roadY: road, crossingX: cross, station: [sx, sy]} = scene;
    const left = Math.min(front == null ? cross - 14 : front - 4.5, 47);
    const right = Math.max(sx, front ?? sx);
    const cx = (left + right) / 2;
    const cy = (sy + Math.min(py ?? road, road - 5)) / 2;
    const yaw = overhead ? 0 : .285, pitch = overhead ? Math.PI / 2 : .655;
    const u = Math.cos(yaw), v = Math.sin(yaw);
    const b = Math.sin(pitch), h = Math.cos(pitch);
    const scale = Math.min(W / (right - left + 9), H / (b * (2*(sy-cy) + 7) + h * 5));
    const at = (x, y, z = 0) => [
        W / 2 + scale * ((x-cx)*u + (y-cy)*v),
        H / 2 + scale * (((x-cx)*v - (y-cy)*u)*b - h*z)
    ];
    c.lineJoin = c.lineCap = "round";

    function path(nodes, fill, stroke, weight = .06) {
        c.beginPath();
        nodes.forEach(p => c.lineTo(...at(...p)));
        if (fill) {
            c.closePath();
            c.fillStyle = fill;
            c.fill();
        }
        if (stroke) {
            c.strokeStyle = stroke;
            c.lineWidth = Math.max(.65, weight*scale);
            c.stroke();
        }
    }
    function tile(x, y, w, d, color, z = 0) {
        path([[x,y,z],[x+w,y,z],[x+w,y+d,z],[x,y+d,z]], color);
    }
    function block(x, y, z, w, d, height, top, side, end) {
        const X = x+w, Y = y+d, Z = z+height;
        path([[x,y,z],[X,y,z],[X,y,Z],[x,y,Z]], side);
        path([[X,y,z],[X,Y,z],[X,Y,Z],[X,y,Z]], end);
        tile(x, y, w, d, top, Z);
    }
    function oval(x, y, z, radius, color, depth = 1, angle = 0, stroke = false) {
        c.beginPath();
        c.ellipse(...at(x,y,z), scale*radius, scale*radius*depth, angle, 0, 2*Math.PI);
        if (stroke) {
            c.lineWidth = 2;
            c.strokeStyle = color;
            c.stroke();
        } else {
            c.fillStyle = color;
            c.fill();
        }
    }
    const ink = "#102d43", shadow = "#11334248", cream = "#fff6dc";
    function tree(x, y, r) {
        oval(x+r*.75, y-r*.55, 0, r*1.35, shadow, .63, .42);
        block(x-.13,y-.13,0,.26,.26,r*1.6,"#815540","#80534b","#473c3b");
        const gold = (x % 5 === 0);
        const tones = gold ? ["#b76339","#ee974a","#ffc55b","#ffdb76"] :
            ["#195450","#247565","#419864","#72b862"];
        oval(x,y,r*1.7,r,tones[0]);
        oval(x-r*.16,y,r*1.85,r*.9,tones[1]);
        oval(x-r*.3,y+r*.14,r*2.08,r*.69,tones[2]);
        oval(x-r*.5,y+r*.35,r*2.25,r*.4,tones[3]);
        oval(x+r*.46,y+r*.18,r*2,r*.33,tones[2]);
    }
    function bench(x, y) {
        tile(x,y-.22,2.4,.74,shadow);
        for (const t of [.2,1.8]) block(x+t,y,0,.1,.4,.45,ink,ink,ink);
        for (const t of [0,.16,.32])
            block(x,y+t,.45,2,.14,.08,"#ffcc7b","#c07b40","#854d36");
        block(x,y+.44,.48,2,.08,.46,"#ffe5aa","#c7814a","#884840");
    }
    function house(x,y,w,d) {
        tile(x+2,y-2,w,d,shadow);
        block(x,y,0,w,d,4,cream,"#f8deb4","#c6957c");
        for (let i=1;i<w-1;i+=2) {
            path([[x+i,y,1],[x+i+1,y,1],[x+i+1,y,3],[x+i,y,3]],"#38536b");
            block(x+i-.1,y-.16,.95,1.2,.16,.16,cream,"#e7b198","#925851");
        }
        const ridge = y+d/2;
        path([[x+w,y,4],[x+w,y+d,4],[x+w,ridge,6]],"#bc8f72");
        for (const dy of [-.3,d+.3])
            path([[x-.35,y+dy,4],[x+w+.35,y+dy,4],[x+w+.35,ridge,6],[x-.35,ridge,6]],
                dy<0 ? "#cb604e" : "#f08c62");
        block(x+1.6,ridge,5.6,.6,.7,1.5,cream,"#f4c9a1","#b07c63");
    }

    // The parking bay, lane and path follow crossing.net.xml. The surrounding
    // park is an illustration and does not add obstacles to the simulation.
    c.fillStyle = "#a9cb83";
    c.fillRect(0,0,W,H);
    for (let x=-40;x<135;x+=12) tile(x,-30,6,180,"#d5e7993b");
    for (const x of [3,26,79,107]) {
        oval(x,78,0,10,"#86b577",.74);
        oval(x,78,0,9.5,"#5daaaa",.72);
        oval(x,78,0,8.75,"#70c6bf",.7);
        for (let i=0;i<16;i++)
            tile(x+5*Math.sin(i),74+i*.5,1.3,.09,"#c0eee0");
    }
    tile(-40,61.1,200,2,"#f1dab0");
    tile(-40,52,200,2,"#f1dab0");
    tile(cross-.8,-40,1.6,200,"#f5e1b8");
    for (let x=-40;x<125;x+=1.2) {
        tile(x,61.1,.035,2,"#d7c699");
        tile(x,52,.035,2,"#d7c699");
    }
    for (let y=0;y<115;y+=1.2) tile(cross-.8,y,1.6,.04,"#d7c699");
    tile(-40,road-1.8,200,3.6,"#ecdec3");
    tile(-40,road-1.6,200,3.2,"#445264");
    tile(-40,road-1.4,200,2.8,"#4c5c6e");
    tile(44,54.8,10,2.05,"#64717e");
    for (const edge of [-1.46,1.38]) tile(-40,road+edge,200,.08,"#eee9d9");
    for (let x=44;x<54;x+=.82) tile(x,56.9,.45,.08,cream);
    for (let i=0;i<6;i++) tile(cross-.8,road-1.36+i*.49,1.6,.27,"#f6efe0");
    for (let x=0;x<116;x+=12) {
        if (x === 48) continue;
        path([[x,road-.12],[x+1,road-.12],[x+1,road-.42],[x+1.64,road],
              [x+1,road+.42],[x+1,road+.12],[x,road+.12]],"#d3dadd");
    }
    for (const x of [-10,12,39,65,90]) house(x,71,10,7);
    for (const x of [-7,6,10,17,28,30,39,43,47,51,64,68,71,80,85,90,94,100])
        tree(x,65+Math.cos(x)*.8,1.35+Math.sin(x)*.26);
    for (const x of [1,22,34,48,57,74,89]) bench(x,63.3);
    for (const x of [2,8,15,20,28,32,37,42,46,49,60,63,69,76,80,88,92])
        tree(x,49+Math.cos(x)*.8,1.3+Math.sin(x)*.25);

    // Roadside station and a schematic trace of the selected message.
    oval(sx+.65,sy-.4,0,1.12,shadow,.33,.41);
    block(sx-.4,sy-.4,0,.8,.8,.25,"#cbdfeb","#94a8b8","#597389");
    block(sx-.1,sy-.1,.25,.2,.2,2.55,"#a4b9c9","#547389",ink);
    block(sx-.46,sy-.28,2.3,.92,.56,.79,"#f7ffff","#d1eaf2","#648da2");
    for (const dx of [-.32,.32]) block(sx+dx,sy,3.09,.07,.07,.69,ink,ink,ink);
    oval(sx,sy-.32,2.72,.13,"#00a98d");
    const link = ["send","receive"].includes(stage) && front != null;
    const target = stage === "sense" && px != null;
    if (link || target) {
        const end = link ? [front-2,y,1.5] : [px,py,1.5];
        path([[sx,sy,3.3],end],null,"#0a405e",.22);
        c.setLineDash([9,5]);
        path([[sx,sy,3.3],end],null,"#6ffff9",.125);
        c.setLineDash([]);
    }

    function vehicle(x, center, van) {
        const length = van ? 6 : 4.5, width = van ? 2 : 1.8;
        const rear = x-length, side = center-width/2, z = van ? 1.12 : .87;
        const paint = van ? "#fff6e2" : "#3fe1ff";
        const door = van ? "#ecdcc7" : "#008fc5";
        const nose = van ? "#beaf9c" : "#006997";
        const glass = "#173b55";
        tile(rear+.24,side-.38,length+.35,width+.28,"#06203680");
        block(rear,side,.22,length,width,z-.22,paint,door,nose);
        const profile = (a,b,f,e,col) => {
            path([[a,side,z],[b,side,z],[f,side,e],[a,side,e]],col);
            path([[b,side,z],[b,side+width,z],[f,side+width,e],[f,side,e]],glass);
        };
        if (van) {
            block(rear,side,z,4.35,width,1.36,paint,door,nose);
            for (let i=0;i<3;i++) tile(rear+.4,side+.25+i*.62,3.6,.08,"#e4d7c3",2.48);
            profile(x-1.63,x-.17,x-.7,2.12,door);
            path([[x-1.46,side,z+.1],[x-.34,side,z+.1],[x-.81,side,2],[x-1.46,side,2]],glass);
            tile(x-1.65,side,.95,width,paint,2.12);
            for (const dx of [0,.41,.82]) {
                const a = rear+1.3+dx;
                path([[a,side,1.18],[a+.32,side,1.18],[a+.7,side,1.85],[a+.38,side,1.85]],
                    dx ? "#d16d43" : "#137e7c");
            }
        } else {
            profile(rear+.88,x-.82,x-1.58,1.5,door);
            path([[rear+.22,side,z],[rear+.88,side,z],[rear+.88,side,1.5]],door);
            path([[rear+.22,side,z],[rear+.22,side+width,z],[rear+.88,side+width,1.5],[rear+.88,side,1.5]],glass);
            path([[rear+.5,side,.96],[x-1.07,side,.96],[x-1.63,side,1.43],[rear+.91,side,1.43]],glass);
            path([[rear+1.87,side,.96],[rear+1.87,side,1.43]],null,door,.11);
            tile(rear+.88,side,length-2.46,width,paint,1.5);
            tile(x-.79,side+.17,.67,width-.34,"#19bcea",z);
        }
        for (const offset of [.08,width-.45]) {
            tile(x-.22,side+offset,.22,.37,"#fff8c5",z);
            tile(rear,side+offset,.18,.37,"#ff4d40",z);
            if (!van && braking) oval(rear,side+offset,z,.4,"#ff412399");
        }
        if (!overhead) {
            for (const a of [rear+.82,x-.8]) {
                for (const [radius, color] of [[.36,"#0a1e2b"],[.235,"#d5e3e7"],[.115,"#3e5b70"]])
                    oval(a,side,.34,radius,color,.8,.18);
            }
        }
    }
    if (front != null) vehicle(front,y,false);
    if (vx != null) vehicle(vx,vy,true);
    if (px != null) {
        const stride = .26*Math.sin(py*5);
        oval(px+.2,py-.2,0,.55,shadow,.56,.53);
        oval(px,py,0,.3,"#ffcb62",b,0,true);
        for (const sign of [-1,1]) {
            path([[px+.13*sign,py+stride*sign,.1],[px+.12*sign,py,.82]],null,ink,.18);
            path([[px+.28*sign,py-stride*sign,.88],[px+.19*sign,py,1.31]],null,"#a23c18",.15);
        }
        path([[px,py,.88],[px,py,1.3]],null,"#f65e21",.5);
        oval(px,py,1.57,.23,"#6c372d");
        oval(px-.03,py,1.68,.22,"#ffb430");
    }

    const occupied = [[0,0,124,62],[W-106,0,W,62]];
    function tag(text, point, dx, dy, color) {
        const [x,y] = point;
        c.font = "650 " + (W<550 ? 11 : 13) + "px system-ui";
        const half = c.measureText(text).width/2 + 9;
        const a = Math.min(W-half-5, Math.max(half+5,x+dx));
        let b = Math.min(H-15, Math.max(15,y+dy));
        for (const [left,top,right,bottom] of occupied) {
            if (a+half>left && a-half<right && b+13>top && b-13<bottom)
                b = bottom+15 < H-12 ? bottom+15 : top-15;
        }
        occupied.push([a-half,b-12,a+half,b+12]);
        c.strokeStyle = ink;
        c.lineWidth = 1.6;
        c.beginPath(); c.moveTo(x,y); c.lineTo(a,b); c.stroke();
        c.beginPath(); c.roundRect(a-half,b-12,half*2,24,5);
        c.fillStyle = ink; c.fill();
        c.fillStyle = color;
        c.textAlign = "center"; c.fillText(text,a,b+4.5);
    }
    tag("Roadside",at(sx,sy,2.9),-54,-28,"#89f5dc");
    if (px != null) tag("Walker",at(px,py,1.3),48,overhead ? 14 : 31,"#ffcd61");
    if (vx != null) {
        if (overhead) tag("Parked van",at(vx-5.8,vy),-63,8,cream);
        else tag("Parked van",at(vx-3,vy-1,.38),-45,39,cream);
    }
    if (front != null) tag("Car",at(front-2.3,y,1.45),-23,-34,"#79ecff");
}

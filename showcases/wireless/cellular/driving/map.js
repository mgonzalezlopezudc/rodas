// SPDX-License-Identifier: LGPL-3.0-or-later
// Draw positions in SUMO metres, with symbol sizes and labels in CSS pixels.
const carColors = {front:"#ffb655", middle:"#bdb5ff", rear:"#4de1da"};
const carNames = {front:"Front", middle:"Middle", rear:"Rear"};

function surface(canvas) {
    const {width, height} = canvas.getBoundingClientRect();
    const scale = Math.max(2, window.devicePixelRatio || 1);
    if (canvas.width !== Math.round(width * scale)) canvas.width = Math.round(width * scale);
    if (canvas.height !== Math.round(height * scale)) canvas.height = Math.round(height * scale);
    const c = canvas.getContext("2d");
    c.setTransform(scale,0,0,scale,0,0);
    c.clearRect(0,0,width,height);
    return {c, width, height};
}

function roadMap(canvas, family, run) {
    const {c, width:w, height:h} = surface(canvas);
    const fusion = family === "Sensing", merge = family === "Merge";
    const junction = family === "Crossing" || merge;
    const [cx, cy, span] = fusion ? [71,76,145] : junction ? [127,merge ? 82 : 100,220] : [90,10,188];
    const s = Math.min(w / span, h / (fusion ? 68 : junction ? (merge ? 94 : 144) : 64));
    const X = x => w/2 + (x-cx)*s, Y = y => h/2 - (y-cy)*s;
    const road = fusion ? Y(63.2) : junction ? Y(100) : Y(10);
    const axis = fusion ? X(65) : X(100);
    const half = Math.max(9, (fusion ? 9 : 5)*s);
    const ink = "#183c43";
    const line = (points, color, size, dash=[]) => {
        c.beginPath();
        points.forEach(([x,y],i) => i ? c.lineTo(x,y) : c.moveTo(x,y));
        c.strokeStyle = color;
        c.lineWidth = size;
        c.setLineDash(dash);
        c.stroke();
        c.setLineDash([]);
    };
    const rect = (x,y,a,b,color,r=0) => {
        c.fillStyle=color;
        c.beginPath(); c.roundRect(x,y,a,b,r); c.fill();
    };
    const disc = (x,y,r,color) => {
        c.fillStyle=color;
        c.beginPath(); c.arc(x,y,r,0,Math.PI*2); c.fill();
    };
    const label = (x,y,text,color,size=13) => {
        c.font=`bold ${size}px Lato, Arial, sans-serif`;
        c.textAlign="center";
        c.textBaseline="middle";
        c.fillStyle=color;
        c.fillText(text,x,y);
    };

    let seed = 1342;
    const rand = () => (seed = seed * 16807 % 2147483647) / 2147483647;
    rect(0,0,w,h,"#cee3cb");
    // Parcel boundaries and building shadows supply visual scale.
    const tree = (x,y,r) => {
        disc(x+r*.36,y+r*.48,r*1.1,"#35634832");
        disc(x,y,r,"#679e84");
        disc(x-r*.16,y-r*.21,r*.83,rand()<.5?"#8dbd93":"#77b59b");
        disc(x-r*.28,y-r*.41,r*.45,"#e3f59d42");
    };
    const blockSize = Math.max(90, 28*s);
    for(let x=-blockSize*.5;x<w;x+=blockSize) {
        for(let y=-blockSize*.6;y<h;y+=blockSize) {
            const b = blockSize;
            rect(x,y,b,b,"#e0ebd8");
            rect(x+2,y+2,b-4,b-4,"#c0dabc",6);
            if(rand()>.26) {
                const a=x+b*.16, d=y+b*.18, rw=b*.64, rh=b*.49;
                rect(a+6,d+9,rw,rh,"#3e665e45",3);
                rect(a,d+4,rw,rh,"#9cafa9",3);
                rect(a,d,rw,rh,"#f8f6e5",2);
                rect(a+4,d+4,rw-8,rh-8,rand()<.55?"#c8d3cd":"#dad7c4");
                for(let i=0;i<4;i++) rect(a+7+i*rw*.122,d+9,rw*.1,rh*.32,"#72949c",1);
                rect(a+rw*.63,d+rh*.6,rw*.21,rh*.19,"#a4b9ae");
                rect(a+rw*.61,d+rh*.54,rw*.21,rh*.19,"#fbf8e9");
            } else {
                for(let i=0;i<7;i++) tree(x+b*(.15+.7*rand()),y+b*(.2+.5*rand()),b*(.05+.075*rand()));
            }
            for(let i=0;i<4;i++) tree(x+b*(.16+.215*i),y+b*.84,b*(.055+.045*rand()));
        }
    }

    const roads = [[[-10,road],[w+10,road]]];
    if(fusion || family==="Crossing") roads.push([[axis,-10],[axis,h+10]]);
    if(merge) roads.push([[X(-100),Y(-40)],[X(94.61),Y(96.23)],[X(98.03),Y(99.01)],[X(102),road]]);
    for(const [offset,color] of [[10,"#aec3b9"],[8,"#eee9d9"],[2,"#fdfbef"],[0,"#455963"]])
        for(const lane of roads) line(lane,color,2*(half+offset));
    if(fusion || family==="Crossing") {
        for(const sign of [-1,1]) {
            for(let j=-half*.84;j<half*.88;j+=7) {
                rect(axis+j,road+sign*(half+12)-5,3.8,10,"#d4dfd9");
                rect(axis+sign*(half+12)-5,road+j,10,3.8,"#d4dfd9");
            }
        }
        if(fusion) for(const lane of roads) line(lane,"#fff8c798",1.3,[10,10]);
    } else {
        for(const sign of [-1,1]) line([[0,road+half*.77*sign],[w,road+half*.77*sign]],"#e6e5c4",1.4);
        for(let i=20;i<w;i+=90) line([[i,road-4],[i+6,road],[i,road+4]],"#ceddd9a0",2);
    }
    if(junction) {
        disc(axis,road,9,"#f5d4778c");
        disc(axis,road,3,"#ffe399");
    }
    if(fusion && run !== "FusionClear") {
        c.save();
        const x=X(44),y=Y(79),r=12*s;
        disc(x,y,r,"#ab573ef0");
        c.clip();
        for(let k=-2*r;k<=2*r;k+=7) line([[x+k-r,y+r],[x+k+r,y-r]],"#ffc19a80",2);
        label(x,y,"Blind spot","white",Math.min(r*.38,14));
        c.restore();
    }
    if(["Migration","Cold","Slow"].includes(run)) {
        const x = X(133);
        line([[x,road-67],[x,road+67]],"#175d61",2,[4,4]);
        rect(x-49,road-88,98,22,ink,5);
        label(x,road-77,"Move at 133 m","white",12);
    }
    // A metre scale and north mark apply to the projection, not the glyphs.
    const length = w<480 ? 20 : 10;
    rect(12,12,Math.max(58,s*length+14),39,"#f9fcf2ed",5);
    label(12+Math.max(58,s*length+14)/2,25,length+" m",ink,12);
    line([[19,36],[19,41],[19+length*s,41],[19+length*s,36]],ink,2);
    disc(w-31,32,20,"#f9fcf2ed");
    label(w-31,23,"N",ink,11);
    line([[w-36,40],[w-31,32],[w-26,40]],ink,2.4);

    const ground=document.createElement("canvas");
    ground.width=canvas.width; ground.height=canvas.height;
    ground.getContext("2d").drawImage(canvas,0,0);
    function car(x,y,angle,color) {
        c.save();
        c.translate(x,y);
        c.rotate((angle-90)*Math.PI/180);
        const size = Math.max(.54,Math.min(1.02,s*.18));
        c.scale(size,size);
        rect(-30,-8,37,20,"#0926357f",7);
        rect(-32,-11,37,22,"#142f37",6);
        rect(-31,-10,35,20,color,5);
        rect(-26,-8,23,16,"#163b48",4);
        rect(-20,-7,11,14,color,2);
        rect(-19,-6,9,3,"#ffffff78",1);
        rect(-8,-6,3,11,"#74aebb99",2);
        for(const sign of [-1,1]) {
            rect(1,sign*6-2,3,4,"#fffbd9",1);
            rect(-31,sign*6-2,3,4,"#ef775e",1);
            rect(-10,sign*11-1,4,2,color,1);
        }
        c.restore();
    }
    return (poses, sight) => {
        c.drawImage(ground,0,0,w,h);
        const pos = id => [X(poses[id][0]),Y(poses[id][1])];
        if(fusion) for(const id of ["front","rear"]) {
            if(sight[id]) line([pos(id),pos("middle")],sight[id]==="blocked"?"#a94428":"#006c6e",3,sight[id]==="blocked"?[5,5]:[]);
        }
        // Keep labels clear of the cars and each other even when the ramp
        // and mainline appear only a few pixels apart on a phone.
        const occupied = Object.keys(poses).map(id => [...pos(id), 20, 15]);
        occupied.push([103,h-20,104,15],[w-31,32,20,20],[40,31,34,22]);
        if(fusion && run !== "FusionClear") occupied.push([X(44),Y(79),28,10]);
        for(const id of ["rear","front","middle"]) {
            const [x,y]=pos(id);
            const sign = id==="front" ? -1 : 1;
            const offset = w<480?29:35;
            let tx=x-9, ty=y+sign*offset;
            if(id==="middle" && (junction || fusion)) {
                tx=x+(merge ? -48 : 48); ty=y-14;
            }
            const choices = [[tx,ty],[x,y+offset],[x,y-offset],[x+56,y],[x-56,y],
                             [x+42,y+offset],[x-42,y+offset],[x+42,y-offset],[x-42,y-offset],
                             [x,y+2*offset],[x,y-2*offset]];
            for(const [a,b] of choices) {
                tx=Math.max(29,Math.min(w-29,a));
                ty=Math.max(14,Math.min(h-15,b));
                if(occupied.every(([u,v,r,d])=>Math.abs(tx-u)>r+29 || Math.abs(ty-v)>d+12)) break;
            }
            occupied.push([tx,ty,27,11]);
            line([[x-4,y],[tx,ty]],ink,1.5);
            rect(tx-27,ty-11,54,22,ink,6);
            label(tx,ty,carNames[id],carColors[id],13);
        }
        for(const id of Object.keys(poses)) car(...pos(id),poses[id][2],carColors[id]);
    };
}

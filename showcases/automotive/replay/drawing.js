// Draw in 1000 × 400 logical units. Cache the static scenery at print resolution.
const surface = root.querySelector("canvas");
let ctx = surface.getContext("2d");
ctx.scale(2, 2);
const ink = "#102d43", foam = "#f4fcfa", sun = "#ffc452", sky = "#72e8ff";
function path(d, fill, stroke, width = 1) {
    const shape = new Path2D(d);
    if (fill) { ctx.fillStyle = fill; ctx.fill(shape); }
    if (stroke) { ctx.lineWidth = width; ctx.strokeStyle = stroke; ctx.stroke(shape); }
}
function rect(x, y, w, h, color) {
    ctx.fillStyle = color;
    ctx.fillRect(x, y, w, h);
}
function disc(x, y, radius, color) {
    ctx.beginPath();
    ctx.arc(x, y, radius, 0, 2 * Math.PI);
    ctx.fillStyle = color;
    ctx.fill();
}
function label(text, x, y, color = foam, size = 21, align = "center") {
    ctx.textAlign = align;
    ctx.font = "bold " + size + "px system-ui, sans-serif";
    ctx.fillStyle = color;
    ctx.fillText(text, x, y);
}
function gradient(y1, y2, ...colors) {
    const paint = ctx.createLinearGradient(0, y1, 0, y2);
    colors.forEach((color, i) => paint.addColorStop(i / (colors.length - 1), color));
    return paint;
}
function place(x, y, scale, paint, angle = 0) {
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(angle);
    ctx.scale(scale, scale);
    paint();
    ctx.restore();
}
function landscape(paint) {
    const background = document.createElement("canvas");
    background.width = surface.width;
    background.height = surface.height;
    const display = ctx;
    ctx = background.getContext("2d");
    ctx.scale(2, 2);
    let seed = 116;
    paint(() => (seed = seed * 16807 % 2147483647) / 2147483647);
    ctx = display;
    return () => ctx.drawImage(background, 0, 0, 1000, 400);
}
function wheel(x, y, r) {
    disc(x,y,r, "#081826");
    disc(x,y,r * .69, "#436179");
    disc(x,y,r * .55, "#d1e5eb");
    disc(x,y,r * .33, "#38546c");
    disc(x,y,r * .13, "#a9c5d6");
}
function latest(rows, t) {
    return rows.findLast(row => row[0] <= t);
}
// Only the illustrations interpolate. Readouts and events use recorded samples.
function position(rows, t, markers) {
    const index = rows.findLastIndex(row => row[0] <= t);
    const a = rows[Math.max(index, 0)], b = rows[index + 1];
    // Hold the last approach sample until the first observed crossing.
    if (!b || index < 0 || b[0] - a[0] > .101 || markers.includes(b[0])) return a.slice(1);
    return a.slice(1).map((v, i) => v + (b[i+1] - v) * (t - a[0]) / (b[0] - a[0]));
}

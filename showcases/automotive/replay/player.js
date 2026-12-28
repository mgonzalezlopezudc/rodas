// Keep the playhead fixed across configurations, including while paused.
const get = selector => root.querySelector(selector);
const slider = get("input"), play = get(".play"), canvas = get("canvas");
let run = runs[scene.initial], time = scene.start, frame, last;
slider.step = scene.step;
canvas.setAttribute("aria-label", scene.description);
const stats = scene.labels.map(label => {
    const cell = document.createElement("div");
    const value = document.createElement("strong");
    const caption = document.createElement("span");
    caption.textContent = label;
    cell.append(value, caption);
    get(".values").append(cell);
    return value;
});
function draw() {
    // Render on the seek bar's grid so a paused reading can be revisited.
    slider.value = time;
    const displayed = Number(slider.value);
    const {values, note} = scene.draw(run, displayed);
    stats.forEach((element, index) => element.textContent = values[index]);
    get(".note").textContent = note;
    const clock = scene.clock(displayed);
    slider.setAttribute("aria-valuetext", clock);
    get("output").textContent = clock;
    play.textContent = frame ? "Pause" : time >= duration ? "Replay" : "Play";
}
function pause() {
    cancelAnimationFrame(frame);
    frame = null;
}
function seek(t) {
    pause();
    time = t;
    draw();
}
function tick(now) {
    time = Math.min(duration, time + Math.min(now - last, 100) * scene.rate / 1000);
    last = now;
    frame = time < duration ? requestAnimationFrame(tick) : null;
    draw();
}
function button(parent, text, action) {
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = text;
    b.onclick = action;
    get(parent).append(b);
    return b;
}
const choices = runs.map(item => button(".runs", scene.name(item), () => choose(item)));
function choose(item) {
    run = item;
    choices.forEach((b, i) => b.setAttribute("aria-pressed", String(runs[i] === item)));
    get(".marks").replaceChildren();
    for (const [label, t] of scene.marks(run))
        button(".marks", label, () => seek(t)).title = scene.clock(t);
    draw();
}
play.onclick = () => {
    if (frame) pause();
    else {
        if (time >= duration) time = 0;
        last = performance.now();
        frame = requestAnimationFrame(tick);
    }
    draw();
};
slider.oninput = () => seek(+slider.value);
get(".restart").onclick = () => seek(0);
choose(run);

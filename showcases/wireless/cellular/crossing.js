(() => {
  'use strict';
  const data = window.CROSSING_DATA,
    $ = (id) => document.getElementById(id);
  if (!data || !data.samples.length) {
    $('crossing-stats').textContent = 'The crossing recording is not available yet.';
    $('crossing-source').textContent =
      'Create the recording with record_crossing.py and export it with export_crossing.py.';
    $('crossing-play').disabled = $('crossing-time').disabled = true;
    return;
  }
  let t = 0,
    playing = false,
    previous;
  const slider = $('crossing-time');
  slider.max = Math.max(data.samples.at(-1).t, ...data.vectors.flatMap((v) => v.points.map((p) => p[0])));
  const count = (module, name) =>
    data.vectors
      .filter((v) => v.module.endsWith(module) && v.name.startsWith(name))
      .flatMap((v) => v.points)
      .filter((p) => p[0] <= t).length;
  function vehicle(id, x, y, angle) {
    const colors = { front: '#e5a159', middle: '#e5f1e8', rear: '#55b3ab' },
      labels = { front: 'observer', middle: 'observed', rear: 'receiver' };
    return `<g transform="translate(${x} ${y})"><g transform="rotate(${angle - 90})"><rect x="-20" y="-10" width="40" height="20" rx="8" fill="${colors[id]}" stroke="#264f50" stroke-width="2"/><path d="M-5 -8 H8 Q13 -8 15 -4 V4 Q13 8 8 8 H-5Z" fill="#456f70"/><path d="M-18 -6 V6" stroke="#cd7061" stroke-width="3"/></g><text text-anchor="middle" y="28" fill="#ffffff" stroke="#294c4a" stroke-width="3" paint-order="stroke" font-size="17" font-weight="700">${labels[id]}</text></g>`;
  }
  function sample(id) {
    let i = 0,
      s = data.samples;
    while (i < s.length - 2 && s[i + 1].t < t) i++;
    const a = s[i],
      b = s[i + 1] || a,
      av = a.cars[id],
      bv = b.cars[id];
    if (!av) return null;
    if (!bv) return av;
    const f = b.t === a.t ? 0 : Math.max(0, Math.min(1, (t - a.t) / (b.t - a.t)));
    return av.map((v, j) => v + (bv[j] - v) * f);
  }
  function render() {
    slider.value = t;
    $('crossing-clock').textContent = `${t.toFixed(2)} / ${Number(slider.max).toFixed(1)} s`;
    $('crossing-play').textContent = playing ? '❚❚' : '▶';
    $('crossing-play').setAttribute('aria-label', playing ? 'Pause crossing replay' : 'Play crossing replay');
    $('crossing-cars').innerHTML = ['front', 'middle', 'rear']
      .map((id) => {
        const p = sample(id);
        return p ? vehicle(id, 5 * p[0], 570 - 4.5 * p[1], p[2]) : '';
      })
      .join('');
    const risk = data.vectors
      .filter((v) => v.module.endsWith('ue[1].app[0]') && v.name.startsWith('risk'))
      .flatMap((v) => v.points)
      .filter((p) => p[0] <= t)
      .at(-1);
    const stats = [
      ['Reports sent', count('ue[0].app[0]', 'reportSent')],
      ['Queued at MEC', count('mecHost.independentMecApp[0]', 'reportQueued')],
      ['Relayed by MEC', count('mecHost.independentMecApp[0]', 'reportRelayed')],
      ['Reports received', count('ue[1].app[0]', 'reportReceived')],
      ['Latest risk assessment', risk ? (risk[1] ? 'Risk' : 'Clear') : 'Waiting'],
      ['Speed commands', count('ue[1].app[0]', 'speedCommand')],
    ];
    $('crossing-stats').innerHTML = stats
      .map(
        ([name, value]) => `<div class="crossing-stat"><span>${name}</span><strong>${value}</strong></div>`,
      )
      .join('');
  }
  $('crossing-source').innerHTML =
    'Seed 0 · MecPerception. Set INET_ROOT and SIMU5G_ROOT and source <code>setenv</code>, then record into a new directory with <code>python3 showcases/wireless/cellular/record_crossing.py out/cellular-crossing-new</code> and export it with <code>python3 showcases/wireless/cellular/export_crossing.py out/cellular-crossing-new</code>.';
  slider.addEventListener('input', () => {
    t = +slider.value;
    render();
  });
  $('crossing-play').addEventListener('click', () => {
    if (t >= +slider.max) t = 0;
    playing = !playing;
    previous = undefined;
    render();
  });
  $('crossing-reset').addEventListener('click', () => {
    playing = false;
    t = 0;
    render();
  });
  function tick(now) {
    if (playing) {
      if (previous !== undefined) t = Math.min(+slider.max, t + (now - previous) / 1000);
      if (t >= +slider.max) playing = false;
      render();
    }
    previous = now;
    requestAnimationFrame(tick);
  }
  render();
  requestAnimationFrame(tick);
})();

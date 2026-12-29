(() => {
  'use strict';
  const runs = window.CELLULAR_DATA;
  const names = {
    Control: 'No warning',
    ItsG5Only: 'Direct ITS-G5',
    NrEdge: 'NR · edge relay',
    NrMec: 'NR · MEC relay',
    NrCloud: 'NR · cloud relay',
    NrCongested: 'NR · congested',
    NrHandover: 'NR · handover',
    Hybrid: 'Hybrid · direct + NR',
    HybridOneWay: 'Hybrid · one-way failure',
    HybridNrOutage: 'Hybrid · NR outage',
    Adaptive: 'Adaptive mirror',
    AdaptiveBlocked: 'Adaptive · blocked',
    AdaptiveOneWay: 'Adaptive · one-way failure',
    Pc5: 'Experimental PC5',
  };
  const descriptions = {
    HybridOneWay: 'The direct warning is impaired in one direction; the NR mirror remains enabled.',
    HybridNrOutage: 'The direct path remains available while NR uplink power is reduced.',
    Adaptive: 'The lead vehicle uses recent peer messages to decide whether to send an NR mirror.',
    AdaptiveBlocked: 'The adaptive policy operates with both ITS-G5 directions impaired.',
    AdaptiveOneWay:
      'The lead hears the rear but its own direct transmission is impaired; hearing a peer does not prove the forward path works.',
    Pc5: 'The warning uses an experimental slot-level PC5 sidelink model; this is not a full 3GPP radio implementation.',
  };
  const $ = (id) => document.getElementById(id);
  const runSelect = $('run'),
    slider = $('time');
  let run,
    time = 0,
    playing = false,
    previous;
  const label = (r) => names[r.summary.case] || r.summary.case;
  const vec = (module, name) =>
    run.vectors.find((v) => v.module.endsWith(module) && v.name.startsWith(name))?.points || [];
  const first = (module, name) => vec(module, name)[0]?.[0];
  const eventSpecs = [
    ['Lead brake', 'front.brake', 'brakeEngaged'],
    ['NR sent', 'ue[0].app[0]', 'hazardSent'],
    ['Relay received', 'server.app[0]', 'hazardAtRelay'],
    ['MEC relay received', 'mecHost.independentMecApp[0]', 'hazardAtRelay'],
    ['Relay sent', 'server.app[0]', 'hazardRelayed'],
    ['MEC relay sent', 'mecHost.independentMecApp[0]', 'hazardRelayed'],
    ['NR received', 'ue[1].app[0]', 'hazardReceived'],
    ['Warning accepted', 'rear.denm', 'denmReceived'],
    ['ECU command', 'onboard.source.app[0]', 'brakeCommand'],
    ['Brake applied', 'onboard.peer[1].host', 'brakeApplied'],
  ];
  function events() {
    const result = eventSpecs
      .map(([name, mod, vector]) => ({ name, t: first(mod, vector) }))
      .filter((e) => e.t !== undefined);
    for (const [t, value] of vec('ue[0].app[0]', 'peerSilence'))
      result.push({ name: `Peer silence ${(value * 1000).toFixed(1)} ms`, t });
    for (const [t, value] of vec('ue[1].app[0]', 'cellularAccepted'))
      result.push({ name: value ? 'NR warning accepted' : 'Direct warning accepted', t });
    for (const [t, value] of vec('ue[0].app[0]', 'mirrorSelected'))
      result.push({ name: value ? 'NR mirror selected' : 'NR mirror suppressed', t });
    for (const [t, value] of vec('pool', 'transmissionSlot'))
      result.push({ name: `PC5 transmission (slot ${value})`, t });
    for (const [t, cell] of vec('ue[0].cellularNic.rrc.nrConnectionControl', 'servingCell').slice(1))
      result.push({ name: `Lead to gNB ${cell}`, t });
    return result.sort((a, b) => a.t - b.t);
  }
  function choose(index) {
    run = runs[index];
    runSelect.value = index;
    $('run-explainer').textContent =
      descriptions[run.summary.case] ||
      'Follow the recorded warning from the lead vehicle through the selected communication path.';
    slider.max = run.samples.at(-1).t;
    time = Math.min(time, +slider.max);
    $('results').innerHTML = runs
      .map((r, i) => {
        const s = r.summary,
          status =
            s.case === 'Control'
              ? '<span class="badge none">No warning</span>'
              : s.missed === 'True'
                ? '<span class="badge late">Missed</span>'
                : '<span class="badge">Met</span>';
        const ms = (v) => (v === '' ? '—' : `${Number(v).toFixed(2)} ms`);
        return `<tr tabindex="0" role="button" data-index="${i}" class="${i === index ? 'selected' : ''}" aria-label="Inspect ${label(r)}"><td>${label(r)}</td><td>${ms(s.acceptance_ms)}</td><td>${ms(s.actuation_ms)}</td><td>${status}</td><td>${Number(s.min_middle_rear_spacing_m).toFixed(1)} m</td></tr>`;
      })
      .join('');
    $('results')
      .querySelectorAll('tr')
      .forEach((row) => {
        const select = () => choose(+row.dataset.index);
        row.addEventListener('click', select);
        row.addEventListener('keydown', (e) => {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault();
            select();
          }
        });
      });
    $('events').innerHTML = events()
      .map((e) => `<button data-time="${e.t}">${e.name} <strong>${e.t.toFixed(6)} s</strong></button>`)
      .join('');
    $('events')
      .querySelectorAll('button')
      .forEach((b) =>
        b.addEventListener('click', () => {
          time = +b.dataset.time;
          playing = false;
          render();
        }),
      );
    render();
  }
  function interpolate(id) {
    const samples = run.samples;
    let i = 0;
    while (i < samples.length - 2 && samples[i + 1].t < time) i++;
    const a = samples[i],
      b = samples[i + 1] || a,
      av = a.cars[id],
      bv = b.cars[id] || av;
    if (!av) return null;
    const f = b.t === a.t ? 0 : Math.max(0, Math.min(1, (time - a.t) / (b.t - a.t)));
    return [av[0] + (bv[0] - av[0]) * f, av[1] + (bv[1] - av[1]) * f];
  }
  function car(id, x, y, brake) {
    const colors = { front: '#edac61', middle: '#dce8df', rear: '#7bc6c0' };
    return `<g transform="translate(${x} ${y})"><ellipse cx="0" cy="30" rx="41" ry="6" fill="#182f32" opacity=".28"/><path d="M-42 2 L-32 -4 L-19 -19 Q-15 -23 2 -23 L19 -22 Q27 -21 35 -7 L42 -3 L44 14 Q44 18 39 18 L-39 18 Q-44 17 -44 12Z" fill="${colors[id]}" stroke="#294c4a" stroke-width="2"/><path d="M-19 -6 L-12 -17 L2 -18 L2 -6Z M6 -18 L18 -17 Q23 -16 29 -6 L6 -6Z" fill="#426f70"/><path d="M-42 5 H-37" stroke="${brake ? '#ff3e37' : '#a96856'}" stroke-width="6"/><path d="M38 5 H43" stroke="#fff1c6" stroke-width="4"/><circle cx="-27" cy="17" r="9" fill="#1f3436"/><circle cx="27" cy="17" r="9" fill="#1f3436"/><circle cx="-27" cy="17" r="4" fill="#a7bab4"/><circle cx="27" cy="17" r="4" fill="#a7bab4"/><text y="51" text-anchor="middle" fill="#eff9f2" font-size="13" font-weight="700">${id}</text></g>`;
  }
  function render() {
    slider.value = time;
    $('clock').textContent = `${time.toFixed(3)} / ${Number(slider.max).toFixed(1)} s`;
    $('play').textContent = playing ? '❚❚' : '▶';
    $('play').setAttribute('aria-label', playing ? 'Pause replay' : 'Play replay');
    const rear = interpolate('rear');
    if (!rear) return;
    const leadBrake = first('front.brake', 'brakeEngaged'),
      applied = first('onboard.peer[1].host', 'brakeApplied');
    const off = vec('front.brake', 'brakeEngaged')[1]?.[0] ?? Infinity;
    $('cars').innerHTML = ['rear', 'middle', 'front']
      .map((id) => {
        const p = interpolate(id);
        return p
          ? car(
              id,
              150 + (p[0] - rear[0]) * 8.5,
              265,
              id === 'front'
                ? time >= leadBrake && time < off
                : id === 'rear' && applied !== undefined && time >= applied,
            )
          : '';
      })
      .join('');
    $('road-stripes').setAttribute('transform', `translate(${-((rear[0] * 8.5) % 105)} 0)`);
    const serving = vec('ue[0].cellularNic.rrc.nrConnectionControl', 'servingCell')
      .filter((p) => p[0] <= time)
      .at(-1);
    $('cell').textContent = serving ? `Lead serving cell: gNB ${serving[1]}` : 'Serving cell not recorded';
    const sent = first('ue[0].app[0]', 'hazardSent'),
      received = first('ue[1].app[0]', 'hazardReceived');
    $('wave').innerHTML =
      sent !== undefined && time >= sent && received !== undefined && time < received
        ? '<path d="M1000 220 Q600 30 180 220" fill="none" stroke="#fff5b4" stroke-width="3" stroke-dasharray="9 8"/><circle cx="600" cy="112" r="8" fill="#f5a657"/>'
        : '';
    const accepted = first('rear.denm', 'denmReceived'),
      pc5 = first('pool', 'transmissionSlot');
    if (pc5 !== undefined && accepted !== undefined && time >= pc5 && time < accepted)
      $('wave').innerHTML =
        '<path d="M1000 238 Q575 160 150 238" fill="none" stroke="#fff5b4" stroke-width="3" stroke-dasharray="9 8"/><circle cx="575" cy="199" r="8" fill="#f5a657"/>';
    const stages = [
      ['Lead brakes', leadBrake, 'Brake event recorded'],
      [
        'Warning path',
        sent ?? first('pool', 'transmissionSlot') ?? (accepted !== undefined ? leadBrake : undefined),
        sent !== undefined
          ? 'NR send recorded'
          : first('pool', 'transmissionSlot') !== undefined
            ? 'PC5 transmission recorded'
            : accepted !== undefined
              ? 'Anchored to lead brake'
              : 'No send event in this trace',
      ],
      ['Rear receives', accepted, 'Warning accepted'],
      ['ECU & actuator', applied, 'Brake application recorded'],
    ];
    const lead = leadBrake ?? 0,
      ev = events(),
      extent = Math.max(0.02, ...ev.map((e) => e.t - lead)) * 1.08;
    $('timeline').innerHTML = ev
      .map((e) => {
        const x = Math.max(0, Math.min(100, ((e.t - lead) / extent) * 100));
        return `<div class="timeline-row"><span>${e.name}</span><div class="timeline-track"><i style="left:${x}%"></i><b style="left:${Math.max(0, Math.min(100, ((time - lead) / extent) * 100))}%;visibility:${time < lead || time > lead + extent ? 'hidden' : 'visible'}"></b></div><em>${((e.t - lead) * 1000).toFixed(3)} ms</em></div>`;
      })
      .join('');
    $('stages').innerHTML = stages
      .map(
        ([title, t, caption], i) =>
          `<div class="stage ${t !== undefined && time >= t ? 'active' : ''}"><strong>${title}</strong><small>${caption}<br>${t === undefined ? 'No event recorded' : time >= t ? `${t.toFixed(6)} s` : 'Waiting'}</small></div>`,
      )
      .join('');
  }
  runSelect.innerHTML = runs.map((r, i) => `<option value="${i}">${label(r)}</option>`).join('');
  runSelect.addEventListener('change', () => choose(+runSelect.value));
  slider.addEventListener('input', () => {
    time = +slider.value;
    render();
  });
  $('play').addEventListener('click', () => {
    if (time >= +slider.max) time = 0;
    playing = !playing;
    previous = undefined;
    render();
  });
  $('reset').addEventListener('click', () => {
    time = 0;
    playing = false;
    render();
  });
  function tick(now) {
    if (playing) {
      if (previous !== undefined)
        time = Math.min(+slider.max, time + ((now - previous) / 1000) * +$('rate').value);
      if (time >= +slider.max) playing = false;
      render();
    }
    previous = now;
    requestAnimationFrame(tick);
  }
  choose(
    Math.max(
      0,
      runs.findIndex((r) => r.summary.case === 'NrEdge'),
    ),
  );
  requestAnimationFrame(tick);
})();

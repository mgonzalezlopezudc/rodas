"use strict";

function lightState(state) {
  switch (state?.toLowerCase()) {
    case "g":
      return ["#4cfcad", "green"];
    case "y":
      return ["#ffcf55", "yellow"];
    case "r":
      return ["#ff7663", "red"];
    default:
      return ["#b2c5d0", "unknown"];
  }
}

// Orthographic projection in SUMO metres. The close camera includes the
// eastbound car throughout its approach. The wide view fits all road users.
function drawJunction(
  c,
  actors,
  lights,
  camera,
  braking,
  baseline,
  estimates,
  coverage,
) {
  const w = c.canvas.clientWidth,
    h = c.canvas.clientHeight;
  const wide = camera === "wide",
    top = camera === "top";
  const yaw = top ? 0 : wide ? 0.08 : 0.29;
  const pitch = top ? Math.PI / 2 : wide ? 0.52 : 0.73;
  const u = Math.cos(yaw),
    v = Math.sin(yaw),
    b = Math.sin(pitch),
    d = Math.cos(pitch);
  const project = ([x, y, z = 0]) => [
    x * u + y * v,
    (x * v - y * u) * b - z * d,
  ];
  const front = actors.car?.[0] ?? 55;
  const points = [
    [Math.min(front - 6, 43), 58],
    [73, 69],
    [55, 52],
    [64, 75],
  ];
  if (wide) {
    for (const [x, y, heading] of Object.values(actors)) {
      const angle = (heading * Math.PI) / 180;
      points.push([x, y], [x - 5 * Math.sin(angle), y - 5 * Math.cos(angle)]);
    }
  }
  const xs = points.map((p) => project(p)[0]),
    ys = points.map((p) => project(p)[1]);
  const cx = (Math.min(...xs) + Math.max(...xs)) / 2,
    cy = (Math.min(...ys) + Math.max(...ys)) / 2;
  const scale = Math.min(
    w / (Math.max(...xs) - Math.min(...xs) + 9),
    (wide ? h - 68 : h) / (Math.max(...ys) - Math.min(...ys) + 6),
  );
  function at(p) {
    const [x, y] = project(p);
    return [w / 2 + (x - cx) * scale, h / 2 + (y - cy) * scale];
  }
  const ink = "#122e45",
    cream = "#fff6dd",
    shadow = "#152e4c40";
  c.lineCap = c.lineJoin = "round";
  function path(nodes, fill, stroke, width = 0.08) {
    c.beginPath();
    for (const p of nodes) c.lineTo(...at(p));
    if (fill) {
      c.closePath();
      c.fillStyle = fill;
      c.fill();
    }
    if (stroke) {
      c.strokeStyle = stroke;
      c.lineWidth = Math.max(0.65, width * scale);
      c.stroke();
    }
  }
  function tile(x, y, a, l, color, z = 0) {
    path(
      [
        [x, y, z],
        [x + a, y, z],
        [x + a, y + l, z],
        [x, y + l, z],
      ],
      color,
    );
  }
  function block(x, y, z, a, l, height, roof, wall, side) {
    const X = x + a,
      Y = y + l,
      Z = z + height;
    path(
      [
        [x, y, z],
        [X, y, z],
        [X, y, Z],
        [x, y, Z],
      ],
      wall,
    );
    path(
      [
        [X, y, z],
        [X, Y, z],
        [X, Y, Z],
        [X, y, Z],
      ],
      side,
    );
    tile(x, y, a, l, roof, Z);
  }
  function dot(point, r, color, ratio = 1, angle = 0) {
    c.beginPath();
    c.ellipse(
      ...at(point),
      scale * r,
      scale * r * ratio,
      angle,
      0,
      Math.PI * 2,
    );
    c.fillStyle = color;
    c.fill();
  }
  function tree(x, y, r, flowering) {
    const tones = flowering
      ? ["#5d568b", "#8573bb", "#ac8adb", "#d4b8fa"]
      : ["#21685e", "#338372", "#5bab72", "#a0d773"];
    dot([x + 0.66 * r, y - 0.5 * r], 1.45 * r, shadow, 0.57, 0.45);
    block(
      x - 0.13,
      y - 0.13,
      0,
      0.26,
      0.26,
      r * 1.6,
      "#d4ab88",
      "#935c4c",
      "#75493b",
    );
    for (const [a, l, z, size] of [
      [0, 0, 1.7, 1],
      [0.48, 0, 1.64, 0.6],
      [-0.45, 0.12, 1.55, 0.64],
      [0, 0.03, 2.1, 0.75],
    ]) {
      const X = x + a * r,
        Y = y + l * r,
        Z = z * r,
        R = size * r;
      dot([X, Y, Z], R, tones[0]);
      dot([X - 0.11 * R, Y, Z + 0.12 * R], R * 0.9, tones[1]);
      dot([X - 0.24 * R, Y + 0.09 * R, Z + 0.24 * R], R * 0.7, tones[2]);
      dot([X - 0.41 * R, Y + 0.17 * R, Z + 0.37 * R], R * 0.4, tones[3]);
    }
  }
  function shop(x, y, color) {
    tile(x + 2, y - 2, 9, 8, shadow);
    block(x, y, 0, 9, 8, 4.6, cream, "#f8deb4", "#c69975");
    block(x + 0.4, y + 0.4, 4.6, 8.2, 7.2, 0.03, "#d2ba9b", cream, cream);
    block(x + 5, y + 4, 4.64, 2, 1.5, 0.65, "#eef1eb", "#b9c9c6", "#789491");
    for (let i = 0; i < 4; i++) {
      const a = x + 0.6 + i * 2;
      path(
        [
          [a, y, 0.28],
          [a + 1.65, y, 0.28],
          [a + 1.65, y, 2.55],
          [a, y, 2.55],
        ],
        "#254561",
      );
      path(
        [
          [a + 0.1, y, 0.38],
          [a + 1.55, y, 0.38],
          [a + 1.55, y, 2.45],
        ],
        "#37647c",
      );
    }
    for (let i = 0; i < 15; i++) {
      const a = x + 0.6 * i;
      path(
        [
          [a, y, 3.2],
          [a + 0.6, y, 3.2],
          [a + 0.6, y - 1.1, 2.52],
          [a, y - 1.1, 2.52],
        ],
        i % 2 ? cream : color,
      );
    }
  }

  // The five-link network adds an independent adjacent road and path.
  const complex = lights?.length === 5;
  // Lane axes, stop lines, bay and path follow junction.net.xml.
  c.fillStyle = "#99c681";
  c.fillRect(0, 0, w, h);
  for (let x = -40; x < 220; x += 10) tile(x, -100, 5, 320, "#d2ee9b40");
  for (const y of [51.8, 69.6]) {
    tile(-40, y, 280, 2.5, "#f1dfbf");
    for (let x = -40; x < 220; x += 1.25) tile(x, y, 0.04, 2.5, "#d0bea6");
  }
  for (const x of complex ? [54.2, 55.7, 59.8, 68.2] : [54.2, 59.8, 68.2]) {
    const width = x === 54.2 || x === 55.7 ? 1.6 : 2;
    tile(x, -50, width, 240, "#f7e4c1");
    for (let y = -10; y < 150; y += 1.25) tile(x, y, width, 0.04, "#d0bea6");
  }
  for (const y of complex ? [56.8, 60, 66.4] : [56.8, 66.4]) {
    tile(-40, y - 0.17, 280, 3.54, cream);
    tile(-40, y, 280, 3.2, "#485769");
    tile(-40, y + 0.14, 280, 2.92, "#546374");
    for (const edge of [0.12, 3]) tile(-40, y + edge, 280, 0.08, "#fff9e8");
    for (const x of complex ? [54.2, 55.7] : [54.2])
      for (let i = 0; i < 6; i++)
        tile(x, y + 0.23 + i * 0.48, 1.6, 0.25, cream);
    const dir = y === 66.4 ? -1 : 1;
    for (let x = 2; x < 195; x += 11) {
      if (x >= 50 && x <= 74) continue;
      const arrow = [
        [-1, -0.12],
        [0.2, -0.12],
        [0.2, -0.44],
        [1, 0],
        [0.2, 0.44],
        [0.2, 0.12],
        [-1, 0.12],
      ];
      path(
        arrow.map(([a, l]) => [x + dir * a, y + 1.6 + l]),
        "#d1dce0",
      );
    }
  }
  tile(44, 54.8, 10, 2, "#73838f");
  for (let i = 0; i < 12; i++) tile(44 + i * 0.83, 56.9, 0.45, 0.12, cream);
  tile(61.8, -60, 6.4, 260, "#536273");
  for (let y = -10; y < 150; y += 4) tile(64.93, y, 0.14, 2, cream);
  const corner = [
    [3.2, 10.4],
    [3.64, 8.18],
    [4.2, 7.4],
    [4.98, 6.84],
    [5.98, 6.51],
    [7.2, 6.4],
  ];
  const boundary = [
    [1, 1],
    [1, -1],
    [-1, -1],
    [-1, 1],
  ].flatMap(([a, l]) =>
    (a * l > 0 ? corner : [...corner].reverse()).map(([x, y]) => [
      65 + a * x,
      63.2 + l * y,
    ]),
  );
  path(boundary, "#536273");
  for (const [x, y, a, l] of [
    [57.55, 56.8, 0.25, 3.2],
    [72.2, 66.4, 0.25, 3.2],
    [61.8, 73.6, 3.2, 0.25],
    [65, 52.55, 3.2, 0.25],
  ])
    tile(x, y, a, l, cream);
  for (let x = 0; x < 195; x += 10) {
    if (x < 71 && x > 43) continue;
    shop(x, 78, x % 30 ? "#008b92" : "#e77052");
  }
  for (let x = 0; x < 200; x += 4) {
    if (x < 72 && x > 50) continue;
    tree(x, 74 + Math.sin(x) * 0.6, 1.6 + 0.27 * Math.cos(x), x % 12 === 0);
    tree(x, 47 + Math.cos(x) * 0.7, 1.4 + 0.22 * Math.sin(x), x % 12 === 4);
    if (x < 52 || x > 72) tree(x, complex ? 64.8 : 63.4, 1.04, x % 12 === 8);
  }

  if (baseline) {
    const [x, y] = baseline;
    const outline = [
      [x, y - 0.9],
      [x, y + 0.9],
      [x - 4.5, y + 0.9],
      [x - 4.5, y - 0.9],
      [x, y - 0.9],
    ];
    path(outline, "#dcfdff35", ink, 0.15);
    c.setLineDash([6, 4]);
    path(outline, null, "#d4fbff", 0.11);
    c.setLineDash([]);
  }

  // Range and occluder are geometric cues. The simulation's visibility
  // signal, displayed separately, remains authoritative for detection.
  if (coverage && actors.car) {
    const [x, y] = actors.car;
    const circle = (cx, cy, r) =>
      Array.from({ length: 97 }, (_, i) => [
        cx + r * Math.cos((i * Math.PI) / 48),
        cy + r * Math.sin((i * Math.PI) / 48),
        0.04,
      ]);
    c.save();
    c.setLineDash([6, 5]);
    path(circle(x, y, 70), "#60f4df0a", "#8bfff0", 0.1);
    const obstacle = actors.occluder || actors.van;
    if (obstacle) {
      const [ox, oy, heading] = obstacle,
        angle = (heading * Math.PI) / 180;
      path(
        circle(ox - 3 * Math.sin(angle), oy - 3 * Math.cos(angle), 3),
        "#ffc46a35",
        "#ffc46a",
        0.1,
      );
    }
    c.restore();
  }

  // Estimate is a recorded point and scalar uncertainty. The ring is a
  // visual indicator, not a sensor footprint or a confidence contour.
  for (const estimate of estimates) {
    if (!Number.isFinite(estimate[2]) || !Number.isFinite(estimate[3]))
      continue;
    const [, state, x, y, sigma] = estimate;
    const color = state === 2 ? "#ffc46a" : "#6ff1dc";
    path(
      [
        [x - 0.12, y, 0.06],
        [x, y - 0.12, 0.06],
        [x + 0.12, y, 0.06],
        [x, y + 0.12, 0.06],
      ],
      color,
    );
    if (!Number.isFinite(sigma)) continue;
    const radius = Math.max(0.25, sigma);
    const ring = Array.from({ length: 33 }, (_, i) => [
      x + radius * Math.cos((i * Math.PI) / 16),
      y + radius * Math.sin((i * Math.PI) / 16),
      0.05,
    ]);
    path(
      ring,
      state === 2 ? "#ffc46a33" : "#6ff1dc33",
      state === 2 ? "#ffc46a" : "#6ff1dc",
      0.12,
    );
  }

  // Depth-sort the moving road users and roadside equipment.
  const objects = [],
    labels = [];
  function add(x, y, draw) {
    objects.push([x * v - y * u, draw]);
  }
  function label(name, point, offsetX, offsetY, color = cream) {
    labels.push({ name, point, offsetX, offsetY, color });
  }
  const lamps = [
    [61.3, 73.6],
    [72.2, 70.1],
    [68.7, 52.8],
    [57.8, 56.3],
  ];
  lamps.forEach(([x, y], i) =>
    add(x, y, () => {
      block(x - 0.08, y - 0.08, 0, 0.16, 0.16, 3, ink, "#577083", ink);
      // The five-link junction inserts a left turn at index 2.
      const signal = lights?.[lights.length === 5 ? [0, 1, 3, 4][i] : i];
      const [color] = lightState(signal);
      block(x - 0.25, y - 0.18, 2.22, 0.5, 0.36, 1.25, ink, ink, ink);
      if (top) dot([x, y, 3.5], 0.24, color);
      else
        for (const [j, key] of ["r", "y", "g"].entries())
          dot(
            [x, y - 0.19, 3.25 - j * 0.4],
            0.15,
            signal?.toLowerCase() === key ? color : "#3e5362",
          );
    }),
  );
  add(60, 65, () => {
    block(59.6, 64.6, 0, 0.8, 0.8, 0.25, cream, "#bad2d9", "#88a7b9");
    block(59.9, 64.9, 0.25, 0.2, 0.2, 2.5, cream, "#64889a", ink);
    block(59.55, 64.7, 2.65, 0.9, 0.6, 0.7, cream, "#e1f1f3", "#7399b2");
    for (const dx of [-0.32, 0.32])
      block(60 + dx, 65, 3.35, 0.07, 0.07, 0.6, ink, ink, ink);
    dot([60, 64.65, 3], 0.115, "#009e8c");
    label("Roadside 100", [60, 65, 3.4], -52, -33, "#9aefde");
  });

  function vehicle(id, x, y, angle) {
    const van = id === "van" || id === "occluder",
      car = id === "car";
    const len = van ? 6 : 4.5,
      r = van ? 1 : 0.9;
    const sin = Math.sin(angle),
      cos = Math.cos(angle);
    const p = (a, l, z = 0) => [
      x + a * sin - l * cos,
      y + a * cos + l * sin,
      z,
    ];
    const [paint, wall, shade] = van
      ? [cream, "#efdfc3", "#bda98b"]
      : car
        ? ["#57e5ff", "#00a4d5", "#046f9e"]
        : id === "observer"
          ? ["#ff977d", "#e35643", "#ac4040"]
          : ["#e3d8ff", "#ad8de6", "#8169ad"];
    const sign = -cos * v - sin * u > 0 ? 1 : -1;
    const edge = sign * r,
      nearFront = sin * v - cos * u > 0;
    const z = van ? 1.1 : 0.86;
    const plate = (a, b, h, color) =>
      path([p(a, -r, h), p(b, -r, h), p(b, r, h), p(a, r, h)], color);
    const face = (a, b, h, k, color) =>
      path([p(a, edge, h), p(b, edge, h), p(b, edge, k), p(a, edge, k)], color);
    const end = (a, h, b, k, color) =>
      path([p(a, -r, h), p(a, r, h), p(b, r, k), p(b, -r, k)], color);
    plate(-len - 0.1, 0.08, 0, "#1123379c");
    face(-len, 0, 0.2, z, wall);
    end(nearFront ? 0 : -len, 0.2, nearFront ? 0 : -len, z, shade);
    plate(-len, 0, z, paint);
    const rear = van ? -len : -len + 0.22,
      roofRear = van ? -len : -len + 0.86;
    const front = van ? -0.12 : -0.76,
      roofFront = van ? -0.66 : -1.5,
      height = van ? 2.45 : 1.52;
    path(
      [
        p(rear, edge, z),
        p(front, edge, z),
        p(roofFront, edge, height),
        p(roofRear, edge, height),
      ],
      wall,
    );
    if (van) {
      face(-1.6, -0.83, 1.25, 2.25, ink);
      for (let i = 0; i < 3; i++) {
        const a = -5 + i * 0.53;
        path(
          [
            p(a, edge, 1),
            p(a + 0.4, edge, 1),
            p(a + 0.8, edge, 1.83),
            p(a + 0.4, edge, 1.83),
          ],
          i ? "#db714a" : "#047e87",
        );
      }
    } else {
      path(
        [
          p(rear + 0.24, edge, z + 0.09),
          p(front - 0.25, edge, z + 0.09),
          p(roofFront - 0.08, edge, height - 0.08),
          p(roofRear + 0.08, edge, height - 0.08),
        ],
        ink,
      );
      face(-2.6, -2.47, z, height, wall);
    }
    if (nearFront) end(front, z, roofFront, height, ink);
    else end(rear, z, roofRear, height, van ? shade : ink);
    plate(roofRear, roofFront, height, paint);
    if (van)
      for (const l of [-0.65, 0, 0.65])
        path([p(-5.65, l, height), p(-1.75, l, height)], null, "#deccb0");
    for (const l of [-0.63, 0.63]) {
      dot(p(-0.16, l, z), 0.16, "#fff8c5", 0.65);
      dot(p(-len + 0.1, l, z), 0.14, "#fe5946");
      if (car && braking) dot(p(-len, l, z), 0.41, "#ff433989");
    }
    if (!top)
      for (const a of [-len + 0.79, -0.76])
        for (const [radius, color] of [
          [0.36, "#122137"],
          [0.235, "#d9e3ec"],
          [0.11, "#54718a"],
        ])
          dot(p(a, edge, 0.35), radius, color, 0.8, 0.2);
    const text = {
      car: "Car 102",
      observer: "Observer 101",
      van: "Parked van",
      crossTraffic: "Traffic",
      turner: "Turning car",
      occluder: "Occluding vehicle",
      adjacent: "Adjacent vehicle",
    };
    label(
      text[id] ?? id,
      p(-len / 2, 0, height),
      van ? -43 : -22,
      van ? 55 : -36,
      car ? "#80eeff" : cream,
    );
  }
  function person(id, x, y, angle) {
    const cyclist = id.startsWith("cyclist");
    const p = (a, l, z) => [
      x + a * Math.sin(angle) - l * Math.cos(angle),
      y + a * Math.cos(angle) + l * Math.sin(angle),
      z,
    ];
    const color = cyclist
      ? "#cf5aff"
      : id === "walker2"
        ? "#ff568b"
        : "#ff9418";
    const a = cyclist ? -0.97 : 0;
    dot(p(a, 0, 0), cyclist ? 0.92 : 0.49, shadow, 0.52, 0.45);
    if (cyclist) {
      for (const axle of [-1.46, -0.34]) {
        const rim = Array.from({ length: 17 }, (_, j) =>
          p(
            axle + 0.34 * Math.cos((j * Math.PI) / 8),
            0,
            0.34 + 0.34 * Math.sin((j * Math.PI) / 8),
          ),
        );
        path(rim, null, ink, 0.09);
        path(
          [
            p(axle, 0, 0.34),
            p(-0.97, 0, 0.36),
            p(-1.14, 0, 0.86),
            p(axle, 0, 0.34),
          ],
          null,
          "#ffbd42",
          0.075,
        );
      }
      path([p(-0.34, 0, 0.34), p(-0.45, 0, 1.1)], null, ink);
    }
    const stride = 0.25 * Math.sin(y * 5);
    for (const side of [-1, 1]) {
      path(
        [
          p(a + stride * side, 0.13 * side, cyclist ? 0.3 : 0.09),
          p(a, 0.12 * side, 0.86),
        ],
        null,
        ink,
        0.18,
      );
      path(
        [
          p(cyclist ? -0.45 : -stride * side, 0.27 * side, 1),
          p(a, 0.18 * side, 1.3),
        ],
        null,
        "#873833",
        0.15,
      );
    }
    path([p(a, 0, 0.85), p(a, 0, 1.32)], null, color, 0.5);
    dot(p(a, 0, 1.55), 0.235, "#66372c");
    dot(p(a, 0, 1.68), 0.22, cyclist ? cream : color);
    const name = cyclist ? "Cyclist" : id === "walker2" ? "Walker 2" : "Walker";
    label(
      name,
      p(a, 0, 1.62),
      cyclist ? 46 : 54,
      id === "walker2" || (y < 60 && !wide) ? 32 : -30,
      cyclist ? "#e1c4ff" : "#ffce86",
    );
  }
  for (const [id, [x, y, heading]] of Object.entries(actors)) {
    const draw = /^(walker|cyclist)/.test(id) ? person : vehicle;
    add(x, y, () => draw(id, x, y, (heading * Math.PI) / 180));
  }
  objects.sort(([a], [b]) => a - b).forEach(([, draw]) => draw());

  // Reserve the controls and actor anchors before placing text. Omit
  // low-priority labels when a small viewport cannot accommodate them.
  const occupied = [
    [0, 0, 167, 59],
    [w - 155, 0, w, 59],
    [0, h - 51, 294, h],
  ];
  if (baseline)
    occupied.push(w <= 550 ? [0, h - 75, 190, h] : [w - 204, h - 51, w, h]);
  for (const [x, y] of lamps) {
    const [X, Y] = at([x, y, 2.85]);
    occupied.push([X - 8, Y - 13, X + 8, Y + 13]);
  }
  for (const { point } of labels) {
    const [x, y] = at(point);
    occupied.push([x - 9, y - 9, x + 9, y + 10]);
  }
  c.font = "650 " + (w < 550 ? 11 : 13) + "px system-ui";
  c.textAlign = "center";
  for (const { name, point, offsetX, offsetY, color } of labels) {
    const [x, y] = at(point);
    if (x < 0 || x > w || y < 0 || y > h) continue;
    const r = c.measureText(name).width / 2 + 8;
    for (const [dx, dy] of [
      [offsetX, offsetY],
      [-offsetX, offsetY],
      [offsetX, -offsetY],
      [-offsetX, -offsetY],
      [0, -60],
      [0, 60],
    ]) {
      const X = Math.max(r + 6, Math.min(w - r - 6, x + dx)),
        Y = y + dy;
      if (
        Y < 15 ||
        Y > h - 15 ||
        occupied.some(
          ([l, t, a, b]) => X + r > l && X - r < a && Y + 13 > t && Y - 13 < b,
        )
      )
        continue;
      occupied.push([X - r, Y - 12, X + r, Y + 12]);
      c.beginPath();
      c.moveTo(x, y);
      c.lineTo(X, Y);
      c.strokeStyle = ink;
      c.lineWidth = 1.5;
      c.stroke();
      c.beginPath();
      c.roundRect(X - r, Y - 12, 2 * r, 24, 5);
      c.fillStyle = ink;
      c.fill();
      c.fillStyle = color;
      c.fillText(name, X, Y + 4.5);
      break;
    }
  }
}

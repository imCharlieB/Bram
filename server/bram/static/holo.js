"use strict";
// BRAM's brain on Home, in 3D: a hologram of glowing points that assembles itself, with the
// home's systems orbiting it as small holograms of what they are, each linked to the brain.
// Drawn only when the deck asks, with three.js (MIT) and free models (see models.js).
// Without WebGL it is not used, and the deck draws its own threads of light instead.
const bramHolo = (() => {
  if (!window.THREE || !THREE.GLTFLoader || !document.getElementById("holo")) return null;
  try {
  // ---------- noise: 3D simplex, for the folds ----------
  const perm = new Uint8Array(512);
  { let s = 7; const p = [...Array(256).keys()];
    for (let i = 255; i > 0; i--) { s = (s * 16807) % 2147483647; const j = s % (i + 1); [p[i], p[j]] = [p[j], p[i]]; }
    for (let i = 0; i < 512; i++) perm[i] = p[i & 255]; }
  const G3 = [[1,1,0],[-1,1,0],[1,-1,0],[-1,-1,0],[1,0,1],[-1,0,1],[1,0,-1],[-1,0,-1],[0,1,1],[0,-1,1],[0,1,-1],[0,-1,-1]];
  function noise(x, y, z) {
    const F = 1 / 3, Gc = 1 / 6, s = (x + y + z) * F;
    const i = Math.floor(x + s), j = Math.floor(y + s), k = Math.floor(z + s), t = (i + j + k) * Gc;
    const x0 = x - i + t, y0 = y - j + t, z0 = z - k + t;
    let i1, j1, k1, i2, j2, k2;
    if (x0 >= y0) { if (y0 >= z0) { i1=1;j1=0;k1=0;i2=1;j2=1;k2=0; } else if (x0 >= z0) { i1=1;j1=0;k1=0;i2=1;j2=0;k2=1; } else { i1=0;j1=0;k1=1;i2=1;j2=0;k2=1; } }
    else { if (y0 < z0) { i1=0;j1=0;k1=1;i2=0;j2=1;k2=1; } else if (x0 < z0) { i1=0;j1=1;k1=0;i2=0;j2=1;k2=1; } else { i1=0;j1=1;k1=0;i2=1;j2=1;k2=0; } }
    const c = [[x0,y0,z0,0,0,0],[x0-i1+Gc,y0-j1+Gc,z0-k1+Gc,i1,j1,k1],[x0-i2+2*Gc,y0-j2+2*Gc,z0-k2+2*Gc,i2,j2,k2],[x0-.5,y0-.5,z0-.5,1,1,1]];
    let n = 0; const ii = i & 255, jj = j & 255, kk = k & 255;
    for (const [a,b,d,o1,o2,o3] of c) {
      let tt = .6 - a*a - b*b - d*d;
      if (tt > 0) { const gi = G3[perm[ii+o1+perm[jj+o2+perm[kk+o3]]] % 12]; tt *= tt; n += tt * tt * (gi[0]*a + gi[1]*b + gi[2]*d); }
    }
    return 32 * n;
  }
  // Ridged noise: sharp crests with grooves between them, like the folds of a brain.
  const ridged = (x, y, z) => {
    let sum = 0, amp = .6, f = 1;
    for (let o = 0; o < 3; o++) { sum += (1 - Math.abs(noise(x * f, y * f, z * f))) ** 2 * amp; amp *= .45; f *= 2.1; }
    return sum;
  };

  // ---------- the brain's surface, from a direction ----------
  // x: left/right, y: up, z: front. Each half is its own rounded shape, flat where they meet.
  function cortex(d, side) {
    let x = d[0] * .66, y = d[1] * .74, z = d[2] * 1.02;
    if (d[0] * side < 0) x *= .18;                        // the flat inner wall, along the groove
    if (y < -.22) y = -.22 + (y + .22) * .45;             // a flatter underside
    if (y < -.05 && d[2] > -.2 && d[0] * side > .2) {     // the temporal lobe, low on each side
      y -= .12 * (d[0] * side); z += .06;
    }
    const fold = ridged(d[0] * 3.1 + side * 9, d[1] * 3.1, d[2] * 3.1);
    const r = .93 + fold * .12;
    return { p: [x * r + side * .17, y * r + .12, z * r], fold };  // the halves nearly touch, a narrow groove
  }
  function cerebellum(d) {
    const folia = 1 + .035 * Math.sin(d[1] * 55);          // fine leaves, row on row
    // tucked up under the back of the brain, below sight, as in a person
    return { p: [d[0] * .58 * folia, -.3 + d[1] * .22 * folia, -.72 + d[2] * .3], fold: .5 + .5 * Math.sin(d[1] * 55) };
  }
  const fib = (n) => {  // directions spread evenly over a sphere
    const out = [], ga = Math.PI * (3 - Math.sqrt(5));
    for (let i = 0; i < n; i++) { const y = 1 - (i / (n - 1)) * 2, r = Math.sqrt(1 - y * y), a = i * ga; out.push([Math.cos(a) * r, y, Math.sin(a) * r]); }
    return out;
  };

  // ---------- points ----------
  const target = [], fold = [], region = [];
  for (const side of [-1, 1]) for (const d of fib(17000)) { const s = cortex(d, side); target.push(s.p); fold.push(s.fold); }
  for (const d of fib(4200)) { const s = cerebellum(d); if (s.p[1] < -.2 || s.p[2] < -.88) { target.push(s.p); fold.push(s.fold); } }
  for (let i = 0; i < 1400; i++) {  // the brainstem
    const k = Math.random(), a = Math.random() * Math.PI * 2;
    // from the middle of the underside, down and a little forward, in front of the cerebellum
    target.push([Math.cos(a) * .11, -.25 - k * .75, -.3 + k * .08 + Math.sin(a) * .1]); fold.push(.4);
  }
  const N = target.length;
  const pos = new Float32Array(N * 3), start = new Float32Array(N * 3), foldA = new Float32Array(N), delay = new Float32Array(N);
  for (let i = 0; i < N; i++) {
    pos.set(target[i], i * 3); foldA[i] = fold[i];
    const a = Math.random() * Math.PI * 2, b = Math.acos(2 * Math.random() - 1), r = 3 + Math.random() * 5;
    start.set([Math.sin(b) * Math.cos(a) * r, Math.cos(b) * r * .6, Math.sin(b) * Math.sin(a) * r], i * 3);
    delay[i] = Math.random() * .35 + (target[i][1] + 1.2) * .15;  // the bottom arrives first, building upward
  }

  const view = document.getElementById("holo"), names = document.getElementById("holo-names");
  const renderer = new THREE.WebGLRenderer({ canvas: view, antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 2));
  renderer.setClearColor(0x000000, 0);
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(38, 1, .1, 100);
  camera.position.set(0, .4, 7.6); camera.lookAt(0, .05, 0);
  const brain = new THREE.Group(); scene.add(brain);

  const PULSES = 8, STEADY = 8;
  const uniforms = {
    uTime: { value: 0 }, uBuild: { value: 0 }, uLevel: { value: 0 }, uScan: { value: 0 },
    uPulse: { value: Array.from({ length: PULSES }, () => new THREE.Vector4(0, 0, 0, -99)) },
    uPulseColor: { value: Array.from({ length: PULSES }, () => new THREE.Color(1, 1, 1)) },
    uLit: { value: new THREE.Vector4(0, 0, 0, 0) }, uLitColor: { value: new THREE.Color(1, 1, 1) },
    uMode: { value: new THREE.Vector4(0, 0, 0, 0) }, uModeColor: { value: new THREE.Color(1, 1, 1) },
    uSteady: { value: Array.from({ length: STEADY }, () => new THREE.Vector4(0, 0, 0, 0)) },
    uSteadyColor: { value: Array.from({ length: STEADY }, () => new THREE.Color(1, 1, 1)) },
    uPix: { value: renderer.getPixelRatio() }, uFlicker: { value: 1 },
  };
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
  geo.setAttribute("aStart", new THREE.BufferAttribute(start, 3));
  geo.setAttribute("aFold", new THREE.BufferAttribute(foldA, 1));
  geo.setAttribute("aDelay", new THREE.BufferAttribute(delay, 1));
  const points = new THREE.Points(geo, new THREE.ShaderMaterial({
    uniforms, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: `
      uniform float uTime, uBuild, uLevel, uScan, uPix, uFlicker;
      uniform vec4 uPulse[${PULSES}]; uniform vec3 uPulseColor[${PULSES}];
      uniform vec4 uLit; uniform vec3 uLitColor; uniform vec4 uMode; uniform vec3 uModeColor;
      uniform vec4 uSteady[${STEADY}]; uniform vec3 uSteadyColor[${STEADY}];
      attribute vec3 aStart; attribute float aFold, aDelay;
      varying vec3 vColor; varying float vAlpha;
      void main() {
        float k = clamp((uBuild - aDelay) / .65, 0., 1.);
        k = 1. - pow(1. - k, 3.);
        vec3 p = mix(aStart, position, k);
        p *= 1. + uLevel * .035 * sin(uTime * 18. + position.z * 6.);
        vec4 mv = modelViewMatrix * vec4(p, 1.);
        // crests bright, grooves dim: the folds read even as points
        float crest = smoothstep(.55, 1.05, aFold);
        vec3 base = mix(vec3(.05, .35, .55), vec3(.35, .95, 1.), crest);
        float glow = .25 + crest * .75;
        // the scan plane: points near it flare white
        float scan = exp(-pow((position.y - uScan) * 14., 2.));
        base = mix(base, vec3(.9, 1., 1.), scan * .8); glow += scan * 1.2;
        // signals: rings of light spreading over the surface
        for (int i = 0; i < ${PULSES}; i++) {
          float age = uTime - uPulse[i].w;
          if (age < 0. || age > 2.2) continue;
          float d = distance(position, uPulse[i].xyz);
          float wave = exp(-pow((d - age * .9) * 9., 2.)) * (1. - age / 2.2);
          base = mix(base, uPulseColor[i], clamp(wave * 1.4, 0., 1.)); glow += wave * 1.6;
        }
        // an event: one region glows in that system's color
        float lit = uLit.w * smoothstep(.75, .1, distance(position, uLit.xyz));
        // something going on: its part glows for as long as it lasts
        for (int i = 0; i < ${STEADY}; i++) {
          if (uSteady[i].w <= 0.) continue;
          float s = uSteady[i].w * smoothstep(.7, .1, distance(position, uSteady[i].xyz));
          base = mix(base, uSteadyColor[i], min(1., s * 1.2)); glow += s * 1.4; lit += s * .6;
        }
        base = mix(base, uLitColor, lit); glow += lit * 1.2;
        // what BRAM is doing: thinking in the front, speaking and hearing on the left, as people do
        float busy = uMode.w * smoothstep(.85, .1, distance(position, uMode.xyz));
        base = mix(base, uModeColor, min(1., busy * 1.3)); glow += busy * 2.; lit += busy;
        vColor = base; vAlpha = glow * (.35 + .65 * k) * (1. + uLevel * .6) * uFlicker;
        gl_PointSize = (1.4 + crest * 1.6 + scan * 2. + lit * 1.5) * uPix * (3.2 / -mv.z);
        gl_Position = projectionMatrix * mv;
      }`,
    fragmentShader: `
      varying vec3 vColor; varying float vAlpha;
      void main() {
        float r = length(gl_PointCoord - .5);
        if (r > .5) discard;
        gl_FragColor = vec4(vColor, vAlpha * smoothstep(.5, .1, r) * .55);
      }`,
  }));
  brain.add(points);

  // contour lines over the brain, drawing upward after it assembles
  const lineMat = new THREE.ShaderMaterial({
    uniforms: { uReveal: { value: -2 }, uTime: uniforms.uTime }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: `varying float vY; void main() { vY = position.y; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }`,
    fragmentShader: `uniform float uReveal, uTime; varying float vY;
      void main() { float on = smoothstep(uReveal, uReveal - .08, vY); gl_FragColor = vec4(.25, .9, 1., on * (.16 + .05 * sin(uTime * 2. + vY * 20.))); }`,
  });
  for (const side of [-1, 1]) {
    for (let row = 1; row < 14; row++) {
      const lat = -Math.PI / 2 + row * Math.PI / 14, ring = [];
      for (let s = 0; s <= 120; s++) {
        const lon = s / 120 * Math.PI * 2, d = [Math.cos(lat) * Math.cos(lon), Math.sin(lat), Math.cos(lat) * Math.sin(lon)];
        const p = cortex(d, side).p; ring.push(new THREE.Vector3(p[0] * 1.004, p[1] * 1.004, p[2] * 1.004));
      }
      brain.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(ring), lineMat));
    }
  }

  // a faint shell with a bright rim, like glass catching the light
  const shellMat = new THREE.ShaderMaterial({
    uniforms: { uBuild: uniforms.uBuild }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.FrontSide,
    vertexShader: `varying float vRim; void main() { vec3 n = normalize(normalMatrix * normal); vec4 mv = modelViewMatrix * vec4(position, 1.);
      vRim = pow(1. - abs(dot(n, normalize(-mv.xyz))), 3.); gl_Position = projectionMatrix * mv; }`,
    fragmentShader: `uniform float uBuild; varying float vRim; void main() { gl_FragColor = vec4(.2, .85, 1., vRim * .35 * clamp(uBuild - 1.2, 0., 1.)); }`,
  });
  for (const side of [-1, 1]) {
    const g = new THREE.SphereGeometry(1, 96, 64), a = g.attributes.position;
    for (let i = 0; i < a.count; i++) {
      const d = new THREE.Vector3(a.getX(i), a.getY(i), a.getZ(i)).normalize(), p = cortex([d.x, d.y, d.z], side).p;
      a.setXYZ(i, p[0], p[1], p[2]);
    }
    g.computeVertexNormals(); brain.add(new THREE.Mesh(g, shellMat));
  }

  // the projector: rings that spin up beneath it, with ticks
  const DECK = -1.6;  // the projector, low enough that the data has a way to climb
  const deck = new THREE.Group(); deck.position.y = DECK; scene.add(deck);
  const ringMat = (o) => new THREE.LineBasicMaterial({ color: 0x2fe6ff, transparent: true, opacity: o, blending: THREE.AdditiveBlending, depthWrite: false });
  const circle = (r, segs = 160) => new THREE.BufferGeometry().setFromPoints(Array.from({ length: segs + 1 }, (_, i) => new THREE.Vector3(Math.cos(i / segs * Math.PI * 2) * r, 0, Math.sin(i / segs * Math.PI * 2) * r)));
  const rings = [];
  for (const [r, o, speed] of [[1.15, .55, .25], [1.45, .3, -.15], [1.8, .18, .08]]) {
    const ring = new THREE.Line(circle(r), ringMat(o)); ring.userData.speed = speed; deck.add(ring); rings.push(ring);
  }
  { const tick = [];  // ticks round the outer ring
    for (let i = 0; i < 120; i++) { const a = i / 120 * Math.PI * 2, l = i % 10 ? .04 : .12;
      tick.push(new THREE.Vector3(Math.cos(a) * 1.8, 0, Math.sin(a) * 1.8), new THREE.Vector3(Math.cos(a) * (1.8 + l), 0, Math.sin(a) * (1.8 + l))); }
    const ticks = new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(tick), ringMat(.45)); ticks.userData.speed = .08; deck.add(ticks); rings.push(ticks); }
  { const beam = new THREE.Mesh(new THREE.CylinderGeometry(.9, 1.15, 2.4, 48, 1, true),  // a faint cone of light rising from it
      new THREE.ShaderMaterial({ transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide,
        vertexShader: `varying float vUp; void main() { vUp = uv.y; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }`,
        // brightest at the projector, thinning to nothing as it rises: no hard edge at the top
        fragmentShader: `varying float vUp; void main() { gl_FragColor = vec4(.18, .9, 1., .09 * pow(1. - vUp, 2.2)); }` }));
    beam.position.y = 1.2; deck.add(beam); }

  // ---------- data rising from the projector, spiraling into the base of the brain ----------
  const STREAM = 1600;
  const streamMat = new THREE.ShaderMaterial({
    uniforms: { uTime: uniforms.uTime, uSpeed: { value: 1 }, uOn: { value: 0 }, uPix: uniforms.uPix },
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: `uniform float uTime, uSpeed, uOn, uPix; attribute vec3 aSeed; varying float vA;
      void main() {
        float k = fract(aSeed.x + uTime * .16 * uSpeed);            // how far up it has risen
        float turn = aSeed.y * 6.2832 + k * 5.5;                     // spiraling as it climbs
        float r = mix(1.15, .12, smoothstep(.0, .85, k));             // from the projector's ring in to the stem
        vec3 p = vec3(cos(turn) * r, ${DECK.toFixed(2)} + k * ${(-.2 - DECK).toFixed(2)}, sin(turn) * r - .3 * smoothstep(.4, 1., k));  // up into the stem
        vec4 mv = modelViewMatrix * vec4(p, 1.);
        vA = uOn * smoothstep(0., .04, k) * (1. - .55 * k) * (1. - smoothstep(.9, 1., k)) * (.35 + aSeed.z * .65);  // bright as it leaves the ring
        gl_PointSize = (1. + aSeed.z * 2.2) * uPix * (3.2 / -mv.z);
        gl_Position = projectionMatrix * mv;
      }`,
    fragmentShader: `varying float vA; void main() { float r = length(gl_PointCoord - .5); if (r > .5) discard;
      gl_FragColor = vec4(.55, .95, 1., vA * smoothstep(.5, .1, r)); }`,
  });
  { const seeds = new Float32Array(STREAM * 3);
    for (let i = 0; i < STREAM; i++) seeds.set([Math.random(), Math.floor(Math.random() * 12) / 12 + Math.random() * .02, Math.random()], i * 3);
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(new Float32Array(STREAM * 3), 3));
    g.setAttribute("aSeed", new THREE.BufferAttribute(seeds, 3));
    const stream = new THREE.Points(g, streamMat); stream.frustumCulled = false; scene.add(stream); }

  // ---------- BRAM's systems, orbiting, each linked to the brain by a curved line of light ----------
  // Home's systems, by the name Home gives them: the model each is shown as, and the part of
  // the brain its line runs to.
  // Each system lights the part of a real brain that does that job: seeing at the back, faces on
  // the right, the body's thermostat deep in the middle, staying alive in the brainstem.
  const KINDS = { "Home Assistant": ["home", "sensing"], People: ["people", "faces"], Security: ["security", "threat"],
    Safety: ["safety", "stem"], Climate: ["climate", "thermostat"], Lights: ["lights", "motor"], Printers: ["printers", "motor"], Kitchen: ["kitchen", "motor"],
    Monitors: ["monitors", "sensing"], Router: ["router", "sensing"], Cameras: ["cameras", "seeing"], Model: ["model", "planning"],
    Messages: ["messages", "speech"], Learning: ["learning", "memory"] };
  const HOT = { warn: new THREE.Color(0xffb84d), bad: new THREE.Color(0xff4d63) };
  const linkMat = new THREE.ShaderMaterial({
    uniforms: { uTime: uniforms.uTime, uSpeed: streamMat.uniforms.uSpeed },
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, vertexColors: true,
    vertexShader: `attribute float aK; attribute float aPhase; varying float vK, vP; varying vec3 vC;
      void main() { vK = aK; vP = aPhase; vC = color; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }`,
    fragmentShader: `uniform float uTime, uSpeed; varying float vK, vP; varying vec3 vC;
      void main() { float packet = pow(fract(vK * 3. - uTime * .55 * uSpeed + vP), 18.);   // data flowing in
        gl_FragColor = vec4(vC, .16 + packet * .95); }`,
  });
  const SEG = 40;
  const at = (obj, x, y, z, rx = 0, rz = 0) => { obj.position.set(x, y, z); obj.rotation.x = rx; obj.rotation.z = rz; return obj; };
  // Real 3D models (free, see credits.json), shown as holograms like a glowing grid-mesh head:
  // rings round each one and lines up it, from its own shape, a bright edge, a see-through body.
  const holoMat = () => new THREE.ShaderMaterial({
    uniforms: { uColor: { value: new THREE.Color(0x2fe6ff) }, uOpacity: { value: 1 }, uDraw: { value: 0 } },
    extensions: { derivatives: true }, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
    vertexShader: `varying vec3 vP; varying float vRim;
      void main() { vP = position; vec3 n = normalize(normalMatrix * normal); vec4 mv = modelViewMatrix * vec4(position, 1.);
        vRim = pow(1. - abs(dot(n, normalize(-mv.xyz))), 2.); gl_Position = projectionMatrix * mv; }`,
    fragmentShader: `uniform vec3 uColor; uniform float uOpacity, uDraw; varying vec3 vP; varying float vRim;
      void main() {
        float cut = mix(-.17, .17, uDraw);
        if (vP.y > cut) discard;
        float burn = smoothstep(.014, 0., cut - vP.y) * step(uDraw, .999);
        vec2 g = vec2(vP.y * 26., atan(vP.z, vP.x) / 6.2832 * 40.);
        vec2 f = abs(fract(g - .5) - .5) / fwidth(g);
        float line = 1. - min(min(f.x, f.y), 1.);
        gl_FragColor = vec4(mix(uColor * (1. + vRim), vec3(1.), burn), (.06 + line * .6 + vRim * .6 + burn * 1.5) * uOpacity);
      }`,
  });
  const loader = new THREE.GLTFLoader();
  function loadModel(file, into) {
    const data = window.BRAM_MODELS && window.BRAM_MODELS[file];
    if (!data) return;
    const raw = Uint8Array.from(atob(data), (c) => c.charCodeAt(0));
    loader.parse(raw.buffer, "", (gltf) => {
      gltf.scene.updateMatrixWorld(true);
      const parts = [];
      gltf.scene.traverse((o) => { if (o.isMesh) { const g = o.geometry.clone(); g.applyMatrix4(o.matrixWorld); parts.push(g); } });
      const box = new THREE.Box3();
      for (const g of parts) { g.computeBoundingBox(); box.union(g.boundingBox); }
      const size = box.getSize(new THREE.Vector3()), center = box.getCenter(new THREE.Vector3());
      const k = .3 / Math.max(size.x, size.y, size.z);  // every model the same size
      for (const g of parts) {
        g.translate(-center.x, -center.y, -center.z); g.scale(k, k, k);
        if (!g.attributes.normal) g.computeVertexNormals();
        into.add(new THREE.Mesh(g, holoMat()));
      }
    });
  }
  let nodes = [];
  function makeNode(name) {
    const [file, part] = KINDS[name];
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.BufferAttribute(new Float32Array((SEG + 1) * 3), 3));
    geo.setAttribute("aK", new THREE.BufferAttribute(Float32Array.from({ length: SEG + 1 }, (_, k) => k / SEG), 1));
    geo.setAttribute("aPhase", new THREE.BufferAttribute(new Float32Array(SEG + 1).fill(Math.random()), 1));
    geo.setAttribute("color", new THREE.BufferAttribute(new Float32Array((SEG + 1) * 3).fill(.3), 3));
    const line = new THREE.Line(geo, linkMat); line.frustumCulled = false; scene.add(line);
    // the model, turning, on its own little projector disc with a cone of light up to it
    const dot = new THREE.Group(); loadModel(file, dot);
    const halo = new THREE.Group();
    halo.add(at(new THREE.Line(circle(.11, 40), ringMat(.6)), 0, -.2, 0));
    halo.add(at(new THREE.Line(circle(.07, 40), ringMat(.35)), 0, -.2, 0));
    const cone = new THREE.Mesh(new THREE.CylinderGeometry(.11, .02, .2, 24, 1, true),
      new THREE.ShaderMaterial({ uniforms: { uColor: { value: new THREE.Color(0x2fe6ff) }, uOpacity: { value: 1 } },
        transparent: true, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, depthWrite: false,
        vertexShader: `varying float vUp; void main() { vUp = uv.y; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }`,
        // bright at the disc, gone before it reaches the icon
        fragmentShader: `uniform vec3 uColor; uniform float uOpacity; varying float vUp;
          void main() { gl_FragColor = vec4(uColor, uOpacity * .25 * pow(vUp, 2.5)); }` }));
    cone.position.y = -.1; cone.rotation.x = Math.PI; halo.add(cone);
    const laser = new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(), new THREE.Vector3()]),
      new THREE.LineBasicMaterial({ color: 0xe8fdff, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false }));
    laser.frustumCulled = false; scene.add(laser);
    scene.add(dot, halo);
    const tag = document.createElement("div"); tag.className = "holo-node";
    tag.append(document.createElement("b"), document.createElement("span"));
    tag.firstChild.textContent = name.toUpperCase();
    names?.appendChild(tag);
    return { name, part, line, dot, halo, tag, laser, draw: 0, angle: 0, lift: 0, hot: "", parts: [line, dot, halo, laser] };
  }

  // ---------- speaking: a synth equalizer curving round the front of the brain ----------
  const BARS = 56, ARC = 2.2, EQ_R = 1.55, EQ_Y = DECK + .3;  // just above the projector
  const eqBars = new THREE.LineSegments(new THREE.BufferGeometry(),
    new THREE.LineBasicMaterial({ vertexColors: true, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false }));
  eqBars.geometry.setAttribute("position", new THREE.BufferAttribute(new Float32Array(BARS * 6), 3));
  eqBars.geometry.setAttribute("color", new THREE.BufferAttribute(new Float32Array(BARS * 6), 3));
  const eqWave = new THREE.Line(new THREE.BufferGeometry(),
    new THREE.LineBasicMaterial({ vertexColors: true, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false }));
  eqWave.geometry.setAttribute("position", new THREE.BufferAttribute(new Float32Array(BARS * 3 * 3), 3));
  eqWave.geometry.setAttribute("color", new THREE.BufferAttribute(new Float32Array(BARS * 3 * 3), 3));
  const eqGrid = new THREE.LineSegments(new THREE.BufferGeometry(), ringMat(.12));  // a faint neon floor grid
  { const g = [];
    for (let i = 0; i <= 8; i++) { const r = EQ_R - .25 + i * .06; for (let s = 0; s < 40; s++) {
      const a0 = -ARC / 2 + s / 40 * ARC, a1 = -ARC / 2 + (s + 1) / 40 * ARC;
      g.push(Math.sin(a0) * r, EQ_Y, Math.cos(a0) * r, Math.sin(a1) * r, EQ_Y, Math.cos(a1) * r); } }
    for (let s = 0; s <= 14; s++) { const a = -ARC / 2 + s / 14 * ARC;
      g.push(Math.sin(a) * (EQ_R - .25), EQ_Y, Math.cos(a) * (EQ_R - .25), Math.sin(a) * (EQ_R + .23), EQ_Y, Math.cos(a) * (EQ_R + .23)); }
    eqGrid.geometry.setAttribute("position", new THREE.Float32BufferAttribute(g, 3)); }
  const eq = new THREE.Group(); eq.add(eqBars, eqWave, eqGrid); scene.add(eq);
  const eqHeights = new Float32Array(BARS);
  const CYAN = new THREE.Color(0x2fe6ff), PINK = new THREE.Color(0xff4fd8), tmp = new THREE.Color();
  function equalizer(t, show) {
    const bp = eqBars.geometry.attributes.position, bc = eqBars.geometry.attributes.color;
    const wp = eqWave.geometry.attributes.position, wc = eqWave.geometry.attributes.color;
    for (let i = 0; i < BARS; i++) {
      const u = i / (BARS - 1), a = -ARC / 2 + u * ARC, x = Math.sin(a) * EQ_R, z = Math.cos(a) * EQ_R;
      // a voice-like spectrum: strong low and middle bands, moving with the words
      const want = level * (.25 + .75 * Math.abs(Math.sin(t * 7 + i * .55) * Math.sin(t * 3.1 + i * .23)))
        * (1 - Math.abs(u - .45) * .9) + .015;
      eqHeights[i] += (want - eqHeights[i]) * (want > eqHeights[i] ? .45 : .12);
      const top = EQ_Y + eqHeights[i] * .75 * show;
      bp.setXYZ(i * 2, x, EQ_Y, z); bp.setXYZ(i * 2 + 1, x, top, z);
      tmp.copy(CYAN).lerp(PINK, Math.min(1, eqHeights[i] * 1.6));
      bc.setXYZ(i * 2, CYAN.r * .4 * show, CYAN.g * .4 * show, CYAN.b * .4 * show);
      bc.setXYZ(i * 2 + 1, tmp.r * show, tmp.g * show, tmp.b * show);
    }
    for (let k = 0; k < BARS * 3; k++) {  // a glowing wave above the bars
      const u = k / (BARS * 3 - 1), a = -ARC / 2 + u * ARC;
      const y = EQ_Y + .5 + Math.sin(u * 40 - t * 9) * Math.sin(u * 7 + t * 2) * level * .16 * show;
      wp.setXYZ(k, Math.sin(a) * (EQ_R + .02), y, Math.cos(a) * (EQ_R + .02));
      tmp.copy(PINK).lerp(CYAN, u);
      wc.setXYZ(k, tmp.r * show * level, tmp.g * show * level, tmp.b * show * level);
    }
    bp.needsUpdate = bc.needsUpdate = wp.needsUpdate = wc.needsUpdate = true;
    eqGrid.material.opacity = .14 * show;
    eq.position.y = (1 - show) * -.4;  // rises out of the projector, sinks away after
    eq.visible = show > .01;  // gone, not a dark arc, while BRAM is quiet
  }
  let eqShow = 0;

  // drifting dust around it
  { const n = 900, d = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) d.set([(Math.random() - .5) * 9, (Math.random() - .5) * 5, (Math.random() - .5) * 6 - 1], i * 3);
    const dust = new THREE.Points(new THREE.BufferGeometry().setAttribute("position", new THREE.BufferAttribute(d, 3)),
      new THREE.PointsMaterial({ color: 0x2fe6ff, size: .012, transparent: true, opacity: .35, blending: THREE.AdditiveBlending, depthWrite: false }));
    scene.add(dust); }

  let w = 0, h = 0;
  let narrow = false;  // a phone: less room above the brain
  let spread = 2.2;  // how wide the systems circle: as wide as the space between the panels
  function fit() {
    const left = document.getElementById("hud-left")?.getBoundingClientRect();
    const right = document.getElementById("hud-right")?.getBoundingClientRect();
    const box = view.getBoundingClientRect(), middle = box.left + box.width / 2;
    if (narrow || !left?.width || !right?.width || right.left <= left.right) { spread = narrow ? 2.2 : 2.6; return; }
    const room = Math.min(middle - left.right, right.left - middle) - 70;  // half a name's width
    const scale = (box.height / 2) / Math.tan(camera.fov / 2 * Math.PI / 180), d = camera.position.z;
    let widest = 0;  // how far out a system at radius 1 is drawn, at its widest point of the orbit
    for (let a = 0; a < Math.PI / 2; a += .05) widest = Math.max(widest, Math.cos(a) * scale / (d - Math.sin(a) * 1.75));
    spread = Math.min(3.6, Math.max(2.6, room / widest));  // smaller screens: behind the panels is fine
  }
  setInterval(fit, 2000);  // the panels settle after the page loads
  function size() {
    const box = view.getBoundingClientRect();
    if (!box.width || (box.width === w && box.height === h)) return box.width > 0;
    w = box.width; h = box.height;
    renderer.setSize(w, h, false); camera.aspect = w / h;
    // A phone: further back and centred, so the whole brain and its ring fit the small space.
    narrow = w < 700 || w / h < .8;
    camera.position.set(0, .4, narrow ? 7.4 : 7.6);
    camera.lookAt(0, .05, 0);
    camera.updateProjectionMatrix();
    fit();
    return true;
  }

  // ---------- behavior ----------
  let mode = "idle", built = 0, level = 0, heard = null, next = 0, lit = null, slot = 0, alarm = "";
  // Where each job sits, on the brain itself (left is -x, the face is +z).
  const REGIONS = {
    planning: [0, .45, .8],        // the front: thinking ahead
    speech: [-.6, .05, .45],       // left, low in front: speaking
    hearing: [-.7, -.15, -.05],    // left side: hearing and understanding words
    motor: [0, .8, .1],            // the strip over the top: doing things
    sensing: [0, .72, -.35],       // just behind it: feeling what comes in
    seeing: [0, .25, -.85],        // the back: sight
    faces: [.7, -.15, .1],         // right side: knowing faces
    threat: [.45, -.25, .25],      // deep on the right: alarm
    memory: [-.35, -.2, -.15],     // deep inside: memory
    thermostat: [0, -.2, .2],      // the middle, underneath: the body's thermostat
    stem: [0, -.55, -.25],         // the brainstem: heart rate and breathing
  };
  // What BRAM is doing lights its own part, for as long as it lasts.
  const DOING = { think: ["planning", 0xbff6ff], speak: ["speech", 0xff4fd8], listen: ["hearing", 0x5dff9d] };
  let doing = 0;
  // Parts with something going on: [region, color, strength]; strengths ease in and out.
  let steady = [];
  const steadyNow = new Map();
  function busyParts(list) {
    const want = new Map();
    for (const s of list) {
      const part = KINDS[s.name]?.[1];
      if (!part || (!s.hot && !s.on)) continue;
      const strength = s.hot === "bad" ? 1 : s.hot === "warn" ? .7 : .45;
      // Two systems on one part: the more urgent one shows.
      if (!want.has(part) || want.get(part)[1] < strength) want.set(part, [s.hot ? HOT[s.hot] : new THREE.Color(s.hue || "#2fe6ff"), strength, s.hot === "bad"]);
    }
    steady = [...want].slice(0, STEADY);
  }
  function steadyFrame(t, dt) {
    const target = new Map(steady.map(([part, v]) => [part, v]));
    for (const part of new Set([...steadyNow.keys(), ...target.keys()])) {
      const was = steadyNow.get(part) || { k: 0, color: new THREE.Color(), bad: false };
      const goal = target.get(part);
      if (goal) { was.color.copy(goal[0]); was.bad = goal[2]; }
      was.k += ((goal ? goal[1] : 0) - was.k) * Math.min(1, dt * 2);
      if (!goal && was.k < .01) steadyNow.delete(part); else steadyNow.set(part, was);
    }
    let i = 0;
    for (const [part, s] of steadyNow) {
      if (i >= STEADY) break;
      const breathe = s.bad ? .75 + .25 * Math.sin(t * 3) : .85 + .15 * Math.sin(t * 1.2);
      uniforms.uSteady.value[i].set(...REGIONS[part], s.k * breathe);
      uniforms.uSteadyColor.value[i].copy(s.color); i++;
    }
    for (; i < STEADY; i++) uniforms.uSteady.value[i].w = 0;
  }
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  function pulseAt(at, color, t) {
    uniforms.uPulse.value[slot].set(at[0], at[1], at[2], t);
    uniforms.uPulseColor.value[slot].set(color); slot = (slot + 1) % PULSES;
  }
  function randomSurface() { return target[Math.floor(Math.random() * N)]; }
  const clock = new THREE.Clock();
  function frame() {
    if (!size()) return;
    const dt = Math.min(clock.getDelta(), .05), t = clock.elapsedTime;
    built = Math.min(3, built + dt * (still ? 3 : .55));
    uniforms.uTime.value = t; uniforms.uBuild.value = built;
    lineMat.uniforms.uReveal.value = built < 1.6 ? -2 : -1.2 + (built - 1.6) * 2.2;
    const speak = mode === "speak", think = mode === "think";
    const want = heard ?? (speak ? .5 + .5 * Math.abs(Math.sin(t * 9) * Math.sin(t * 3.3)) : 0);
    level += (want - level) * (want > level ? .3 : .08); uniforms.uLevel.value = level;
    uniforms.uScan.value = Math.sin(t * .6) * .9;
    if (!still) brain.rotation.y += dt * (think ? .32 : .16);
    brain.rotation.x = .08 + Math.sin(t * .3) * .05;
    const scale = Math.min(1, built / 1.2);
    const ringColor = HOT[alarm] || BLUE;  // the projector turns amber or red when something is wrong
    for (const r of rings) { r.rotation.y += dt * r.userData.speed * (think ? 3 : 1); r.scale.setScalar(.2 + .8 * scale); r.material.color.copy(ringColor); }
    if (built > 1.3 && t > next) {  // signals fire: more often while thinking or speaking
      pulseAt(randomSurface(), "#ffffff", t);
      next = t + (think ? .18 : speak ? .3 : .9) * (.5 + Math.random());
    }
    if (lit) {
      const k = Math.max(0, 1 - (t - lit.t) / 3);
      uniforms.uLit.value.set(lit.at[0], lit.at[1], lit.at[2], k);
      if (!k) lit = null;
    }
    steadyFrame(t, dt);
    const now = DOING[mode];
    doing += ((now ? 1 : 0) - doing) * .06;
    if (now) { uniforms.uMode.value.set(...REGIONS[now[0]], 0); uniforms.uModeColor.value.set(now[1]); }
    uniforms.uMode.value.w = doing * (mode === "think" ? .75 + .25 * Math.sin(t * 6) : 1);
    streamMat.uniforms.uOn.value = Math.min(1, Math.max(0, built - 1));
    streamMat.uniforms.uSpeed.value += ((think ? 2.6 : speak ? 1.6 : 1) - streamMat.uniforms.uSpeed.value) * .05;
    linkNodes(t, dt);
    eqShow += ((speak ? 1 : 0) - eqShow) * .06;
    equalizer(t, eqShow);
    renderer.render(scene, camera);
  }
  function flicker(t, seed) {
    const shimmer = .93 + .05 * Math.sin(t * 31 + seed) + .02 * Math.sin(t * 57 + seed * 3);
    const drop = Math.sin(t * 1.7 + seed * 5) * Math.sin(t * 2.9 + seed * 2);  // rare dips
    return shimmer * (drop > .93 ? .35 + Math.random() * .3 : 1);
  }
  // The nodes orbit; each line bends from its node to the part of the brain it stands for.
  const BLUE = new THREE.Color(0x2fe6ff);
  let drawFrom = null;  // when the brain finished, so the icons draw on in turn
  function linkNodes(t, dt) {
    const show = Math.min(1, Math.max(0, built - 1.8));
    brain.updateMatrixWorld();
    uniforms.uFlicker.value = flicker(t, 0);
    if (built < 1.9) drawFrom = null; else if (drawFrom === null) drawFrom = t;
    for (const n of nodes) {
      n.angle += dt * (mode === "think" ? .1 : .045);
      if (n.glitch === undefined || t > n.glitch + 1.4) { if (n.glitch === undefined || Math.random() < dt / 9) n.glitch = t; }
      const g = t - n.glitch;  // 0 to 1.4 seconds into a glitch
      const fade = g < .08 ? .3 : g < .5 ? Math.max(0, 1 - (g - .08) / .3) : g < .75 ? 0 : g < 1.4 ? Math.min(1, (g - .75) / .5) : 1;
      const jump = g < .08 || (g > .9 && g < .96) ? (Math.random() - .5) * .08 : 0;
      n.fade = (n.glitch === t ? 1 : g < .75 ? fade : 1) * flicker(t, n.angle * 7);
      const first = drawFrom === null ? 0 : (t - drawFrom - nodes.indexOf(n) * .3) / 1.3;  // in turn, after the brain
      n.draw = first < 1 ? Math.max(0, first) : (g >= .75 && g < 1.4 && n.glitch !== t) ? (g - .75) / .65 : 1;
      const at = new THREE.Vector3(Math.cos(n.angle) * spread, .05 + [-.4, narrow ? 1.1 : 1.55, .55][n.tier || 0] + Math.sin(t * .7 + n.angle * 3) * .05, Math.sin(n.angle) * 1.75);
      n.dot.position.copy(at).add(new THREE.Vector3(jump, Math.sin(t * 1.3 + n.angle) * .02, 0));
      n.halo.position.copy(at);
      n.dot.rotation.y = t * .8 + n.angle; n.halo.rotation.y = -t * 1.5;
      const end = new THREE.Vector3(...REGIONS[n.part]).multiplyScalar(.85).applyMatrix4(brain.matrixWorld);
      const mid = at.clone().lerp(end, .5).add(new THREE.Vector3(0, .45, 0));   // arcs up and over
      const curve = new THREE.QuadraticBezierCurve3(at.clone().add(new THREE.Vector3(0, .12, 0)), mid, end), pos = n.line.geometry.attributes.position;
      const hot = lit && lit.name === n.name ? Math.max(0, 1 - (clock.elapsedTime - lit.t) / 3) : 0;
      const color = hot ? new THREE.Color(lit.color) : HOT[n.hot] || BLUE, colors = n.line.geometry.attributes.color;
      for (let k = 0; k <= SEG; k++) {
        const p = curve.getPoint(k / SEG); pos.setXYZ(k, p.x, p.y, p.z);
        colors.setXYZ(k, color.r * show, color.g * show, color.b * show);
      }
      pos.needsUpdate = true; colors.needsUpdate = true;
      const near = (Math.sin(n.angle) + 1) / 2;  // front of the orbit: bigger and brighter
      n.dot.traverse((o) => { if (o.material && o.material.uniforms) { o.material.uniforms.uColor.value.copy(color); o.material.uniforms.uOpacity.value = show * (.6 + near * .4) * n.fade; o.material.uniforms.uDraw.value = n.draw; } });
      const drawing = n.draw > 0 && n.draw < 1, top = n.dot.position.clone().add(new THREE.Vector3(0, (n.draw - .5) * .34, 0));
      const beam = n.laser.geometry.attributes.position;
      beam.setXYZ(0, at.x, at.y - .2, at.z); beam.setXYZ(1, top.x + (Math.random() - .5) * .02, top.y, top.z);
      beam.needsUpdate = true; n.laser.material.opacity = drawing ? .8 * show : 0;
      n.halo.traverse((o) => {
        if (o.material && o.material.uniforms) { o.material.uniforms.uColor.value.copy(color); o.material.uniforms.uOpacity.value = show * (.5 + near * .5) * n.fade; }
        else if (o.material) { o.material.color.copy(color); o.material.opacity = show * (.3 + near * .35); }
      });
      n.dot.scale.setScalar(1 + hot * .4 + Math.sin(t * 3 + n.angle) * .03);
      // the name sits centred under its icon, so it stays clear of the panels at either side
      const v = at.clone().project(camera), x = (v.x + 1) / 2 * w, y = (1 - v.y) / 2 * h;
      n.tag.style.left = x + "px"; n.tag.style.top = (y + 14) + "px";
      n.tag.style.zIndex = String(Math.round(near * 10));
      n.tag.style.opacity = show * (.8 + near * .2) * Math.max(.8, n.fade) * Math.min(1, n.draw * 2);  // always readable
      n.near = near;
      n.tag.style.color = hot ? lit.color : n.hot ? `#${HOT[n.hot].getHexString()}` : "";
    }
    // Names never sit on each other: where two meet, the one further back fades out for now.
    const placed = [];
    for (const n of [...nodes].sort((a, b) => b.near - a.near)) {
      const box = n.tag.getBoundingClientRect();
      if (!box.width) continue;
      if (placed.some((o) => box.left < o.right && box.right > o.left && box.top < o.bottom && box.bottom > o.top)) {
        n.tag.style.opacity = String(Math.min(Number(n.tag.style.opacity) || 0, .08));
      } else placed.push(box);
    }
  }

    // --- what the deck tells it ---
    function orbit(list) {
      busyParts(list);
      const wanted = list.filter((s) => KINDS[s.name]);
      for (const n of nodes) if (!wanted.some((s) => s.name === n.name)) {
        scene.remove(...n.parts); n.tag.remove();
      }
      const before = new Map(nodes.map((n) => [n.name, n]));
      nodes = wanted.map((s, i) => {
        const n = before.get(s.name) || makeNode(s.name);
        n.tag.lastChild.textContent = s.value; n.hot = s.hot || "";
        n.home = i / wanted.length * Math.PI * 2; n.tier = i % 3;  // low, high, middle: neighbors never share a height
        if (!before.has(s.name)) n.angle = n.home;
        return n;
      });
    }
    function pulse(name, color) {
      const n = nodes.find((x) => x.name === name), t = clock.elapsedTime;
      const where = n ? REGIONS[n.part] : randomSurface();
      lit = n ? { at: where, t, name, color } : lit;
      if (n) uniforms.uLitColor.value.set(color);
      for (let i = 0; i < 3; i++) pulseAt(where, color, t + i * .25);
    }
    // The nodes keep their own spacing as systems come and go.
    function nodeAt(x, y) {
      let best = null, near = 40;
      for (const n of nodes) {
        const v = n.dot.position.clone().project(camera), px = (v.x + 1) / 2 * w, py = (1 - v.y) / 2 * h;
        const d = Math.hypot(px - x, py - y);
        if (d < near) { near = d; best = n.name; }
      }
      return best;
    }
    return {
      render: frame, orbit, pulse, at: nodeAt,
      mode(which) { mode = which; },
      voice(v) { heard = v; },  // the voice level the deck measured, or null when quiet
      alarm(which) { alarm = which; },
      again() { built = 0; },
      show(on) { view.hidden = !on; if (names) names.hidden = !on; },
    };
  } catch (err) {
    console.warn("The 3D brain could not start", err);
    return null;
  }
})();
window.bramHolo = bramHolo;

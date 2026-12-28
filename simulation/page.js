'use strict';
(async () => {
  const $ = s => document.querySelector(s), { G } = CarSim, n = fmt, PI = Math.PI;
  const prog = $('#prog');
  let THREE, OrbitControls, RoomEnvironment;
  try {
    THREE = await import('three');
    ({ OrbitControls } = await import('three/addons/controls/OrbitControls.js')); ({ RoomEnvironment } = await import('three/addons/environments/RoomEnvironment.js'));
  } catch (e) { $('#load').textContent = 'Nepodařilo se stáhnout knihovnu pro 3D. Zkontroluj připojení a načti stránku znovu.'; return; }
  prog.value = 30;
  await new Promise(r => setTimeout(r, 20));

  // ------------------------------------------------------------------ the car from Blender
  const M = window.MODEL, bin = atob(M.data), zip = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) zip[i] = bin.charCodeAt(i);
  M.data = null; let buf;
  try { buf = new Uint8Array(await new Response(new Blob([zip]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()); }
  catch (e) { $('#load').textContent = 'Tenhle prohlížeč neumí model rozbalit. Aktualizuj ho nebo zkus jiný.'; return; }
  const pos = new Uint16Array(buf.buffer, 0, M.nv * 3), idx = new Uint16Array(buf.buffer, M.nv * 6, M.ni), nor = new Int8Array(buf.buffer, M.nv * 6 + M.ni * 2, M.nv * 3), pal = new Uint8Array(buf.buffer, M.nv * 9 + M.ni * 2, M.nv);
  prog.value = 60;
  await new Promise(r => setTimeout(r, 20));

  const stage = $('#stage'), renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'high-performance' });
  renderer.domElement.className = 'gl';
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.15;
  stage.prepend(renderer.domElement);
  const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(36, 1, 0.02, 60);
  cam.up.set(0, 0, 1);
  const orbit = new OrbitControls(cam, renderer.domElement);
  orbit.enableDamping = true; orbit.minDistance = 0.12; orbit.maxDistance = 14; orbit.zoomToCursor = true;
  scene.add(new THREE.HemisphereLight(0xe8eefc, 0x4a4440, 2.1));
  for (const [x, y, z, i] of [[4, 5, 7, 2.6], [-6, -4, 4, 1.1], [2, -6, 2, .8]]) { const l = new THREE.DirectionalLight(0xffffff, i); l.position.set(x, y, z); scene.add(l); }

  { const g = new THREE.PMREMGenerator(renderer); scene.environment = g.fromScene(new RoomEnvironment(), .04).texture; scene.environmentIntensity = .35; g.dispose(); }     // something for metal to mirror

  const KIN = M.kin, BY = Object.fromEntries(M.parts.map(p => [p[0], p])), U = KIN.up, AX = KIN.axes;
  const box = nm => { const p = BY[nm]; return { lo: p[6], hi: p[6].map((v, k) => v + p[7][k]), c: p[6].map((v, k) => v + p[7][k] / 2) }; };
  const CASE = /^(Cylinder_block|Cylinder_head|Gasket_head|Cam_cover|Cover_timing|Oil_sump|Oil_filler|Oil_pump$|Cylinder_bore|Head_end|Main_bearing|Housing_|Plate_clutch|Intake_|Breather_block|Mount_engine|Bracket_(alt|ign|thr|can|imm|ECU)|Air_filter|Throttle_body|Exhaust_manifold|Manifold_outlet|Flange_manifold|Shield_exhaust|Hose|Pipe_to_pump|Bellows|Fuel_(rail|line|return|tank|filter)|Temperature_housing|Water_pump(_volute)?$|Radiator|Canister|Heater_hoses|Expansion_tank|Immobiliser_APS|Control_unit_ECU|ECU_lid|Console_|Duct_)/;
  const INSIDE = new Set(KIN.look_inside);                          // housings of brakes, starter, heater ...: seen through like the engine block
  const GHOST = /^(Body|Glass|Interior|Lighting)$/;
  const WHEEL = /^(?:Tyre|Wheel_rim|Wheel_bolts|Brake_disc|Brake_drum|Hub_front|Hub_rear|Hub_cap_rear|Flange_hub|Outer_joint)_(FL|FR|RL|RR|left|right)$/;
  // moving parts get their own mesh: name pattern -> key of the mover
  const MOVE = [[/^(Piston|Ring_set_piston|Piston_pin)_(\d)$/, m => 'pis' + m[2]], [/^Connecting_rod_(\d)$/, m => 'rod' + m[1]],
    [/^(Crankshaft|Flywheel|Pressure_plate_clutch|Pulley_crankshaft(_toothed)?|Oil_pump_gear_inner)$/, () => 'crank'], [/^(Camshaft|Pulley_camshaft)$/, () => 'cam'],
    [/^(?:Valves|Tappet|Shim)_(intake|exhaust)_(\d)$/, m => 'val' + m[1] + m[2]], [/^Springs_valve_(intake|exhaust)_(\d)$/, m => 'spr' + m[1] + m[2]],
    [/^Throttle_(plate|spindle)$/, () => 'plate'], [/^(Friction_disc_clutch|Gearbox_input_shaft)$/, () => 'input'], [/^Gearbox_output_shaft$/, () => 'output'],
    [/^Gearbox_gear_(\d)$/, m => 'gear' + m[1]], [/^Gearbox_sleeve_(.+)$/, m => 'slv' + m[1]], [/^Gearbox_reverse_idler$/, () => 'idler'],
    [/^Differential(_satellites|_side_gear_left|_side_gear_right)?$/, () => 'diff'], [/^Inner_joint_/, () => 'diff'], [/^Driveshaft_(left|right)$/, m => 'shaft' + m[1]],
    [/^Fan$/, () => 'fan'], [/^(Pulley_water_pump|Water_pump_impeller)$/, () => 'wp'], [/^Tensioner_timing_belt$/, () => 'tens'],
    [/^Oil_pump_gear_outer$/, () => 'oilp'], [/^Release_bearing_clutch$/, () => 'bear'], [/^Release_fork_(clutch|claws)$/, () => 'fork'], [/^Thermostat_valve$/, () => 'stat'],
    [/^Pedal_(accelerator|clutch)$/, m => 'ped' + m[1]]];      // brakes, steering, suspension, starter, wipers, heater: chassis.js
  // bonnet, doors, tailgate and what sits on them
  const OPEN = KIN.open, onDoor = Object.fromEntries(Object.entries(OPEN).flatMap(([k, o]) => [k, ...o.parts].map(q => [q, 'op' + k])));
  const moverKey = nm => { if (onDoor[nm]) return onDoor[nm]; for (const q of window.PLUGINS || []) { const k = q.key?.(nm, KIN); if (k) return k; } for (const [r, f] of MOVE) { const m = nm.match(r); if (m) return f(m); } const w = nm.match(WHEEL); if (w) { return 'wh' + ({ left: 'FL', right: 'FR' }[w[1]] || w[1]); } return null; };

  const groups = new Map(), parts = [];
  M.parts.forEach((r, k) => {
    const [name, sys, v0, vn, i0, inn, lo, size, mt] = r, mv = moverKey(name), kind = CASE.test(name) || INSIDE.has(name) ? 'case' : GHOST.test(sys) && !/^Pedal|^Steering_wheel|^Lever_handbrake|^Lugs_handbrake|^Shaft_steering|^Ignition_lock|^Gear_lever$|^Instrument_cl/.test(name) ? 'body' : 'rest';
    const metal = M.mats[mt][4] > .5 ? 1 : 0, glass = sys === 'Glass' && name.startsWith('Glass') ? 1 : 0;
    const p = { name, sys, v0, vn, i0, inn, lo, size, mt, kind, mv, c: [lo[0] + size[0] / 2, lo[1] + size[1] / 2, lo[2] + size[2] / 2] };
    parts.push(p);
    const key = [mv || '', kind, metal, glass].join('|');
    if (!groups.has(key)) groups.set(key, { mv, kind, metal, glass, list: [], v: 0, i: 0 });
    const g = groups.get(key); g.list.push(p); g.v += vn; g.i += inn;
  });
  const op = { body: .1, case: .14, rest: 1 }, matsBy = { body: [], case: [], rest: [] }, movers = {}, pick = [];
  const ground = new THREE.Group(), root = new THREE.Group(); scene.add(ground); ground.add(root); ground.matrixAutoUpdate = false;       // ground: the road with the car, tilted on a slope
  const col = new THREE.Color(), PAL = M.palette.map(c => { col.setRGB(c[0] / 255, c[1] / 255, c[2] / 255, THREE.SRGBColorSpace); return [col.r, col.g, col.b].map(v => v * 65535); }), GLASS = (col.set('#5d7480'), [col.r, col.g, col.b].map(v => v * 65535));
  function fill(g, P, N, C, I) {
    let v = 0, i = 0;
    for (const p of g) {
      const gl = /^Glass/.test(p.name);
      for (let k = 0; k < p.vn; k++) for (let a = 0; a < 3; a++) {
        P[(v + k) * 3 + a] = p.lo[a] + pos[(p.v0 + k) * 3 + a] / 65535 * p.size[a];
        N[(v + k) * 3 + a] = nor[(p.v0 + k) * 3 + a];
        if (C) C[(v + k) * 3 + a] = (gl ? GLASS : PAL[pal[p.v0 + k]])[a];
      }
      for (let k = 0; k < p.inn; k++) I[i + k] = idx[p.i0 + k] + v;
      p.f0 = i / 3; v += p.vn; i += p.inn;
    }
  }
  function geometry(list, colors) {
    const v = list.reduce((a, p) => a + p.vn, 0), i = list.reduce((a, p) => a + p.inn, 0), geo = new THREE.BufferGeometry();
    const P = new Float32Array(v * 3), N = new Int8Array(v * 3), C = colors ? new Uint16Array(v * 3) : null, I = new Uint32Array(i);
    fill(list, P, N, C, I);
    geo.setAttribute('position', new THREE.BufferAttribute(P, 3)); geo.setAttribute('normal', new THREE.BufferAttribute(N, 3, true));
    if (C) geo.setAttribute('color', new THREE.BufferAttribute(C, 3, true));
    geo.setIndex(new THREE.BufferAttribute(I, 1));
    return geo;
  }
  const mover = k => movers[k] ||= (() => { const o = new THREE.Group(); o.matrixAutoUpdate = false; root.add(o); return o; })();
  for (const g of groups.values()) {
    const mat = new THREE.MeshStandardMaterial({ vertexColors: true, side: g.kind === 'body' ? THREE.DoubleSide : THREE.FrontSide, metalness: g.metal ? .85 : .02, roughness: g.kind === 'body' ? .6 : g.metal ? .38 : .7 });
    const mesh = new THREE.Mesh(geometry(g.list, true), mat);
    mesh.userData = { list: g.list, kind: g.kind }; mat.userData.k = g.glass ? .45 : 1;
    matsBy[g.kind].push([mat, mesh]);
    pick.push(mesh); (g.mv ? mover(g.mv) : root).add(mesh);
  }
  function opacity(kind, o) {
    op[kind] = o; if (kind === 'body') pm.depthTest = beltMat.depthTest = o > .9;     // a closed body hides the flows
    for (const [m, mesh] of matsBy[kind]) {
      const a = o * m.userData.k, t = a < .97;
      if (m.transparent !== t) { m.transparent = t; m.needsUpdate = true; }
      m.opacity = a; m.depthWrite = !t || a > .6; mesh.visible = a > .015; mesh.renderOrder = t ? (kind === 'body' ? 6 : 4) : 0;
    }
  }
  prog.value = 85;

  // floor with stripes that run past as the car drives
  const floor = new THREE.Mesh(new THREE.CircleGeometry(9, 64), new THREE.MeshStandardMaterial({ color: 0x343434, roughness: .95, transparent: true, opacity: .9 })); floor.position.set(-1.3, 0, -.004);
  const stripes = new THREE.InstancedMesh(new THREE.PlaneGeometry(1.1, .1), new THREE.MeshBasicMaterial({ color: 0x8b8b88 }), 90), hump = new THREE.Mesh(new THREE.CylinderGeometry(1, 1, 2.6, 24, 1, false, 0, PI).rotateZ(PI / 2).rotateX(PI / 2).rotateZ(PI / 2), new THREE.MeshStandardMaterial({ color: 0xc9a227, roughness: .9 }));
  stripes.frustumCulled = false; hump.visible = false; ground.add(floor, stripes, hump);
  // marks lie on the road; the car drives and turns over them
  function road() {
    const c = Math.cos(car.psi), s = Math.sin(car.psi), m = new THREE.Matrix4(), cg = -CarSys.C.cgF; let k = 0;
    const ox = car.X, oy = car.Y, i0 = Math.round((ox - .3 * c) / 2), j0 = Math.round((oy - .3 * s - 1.6) / 3.2);
    for (let i = -4; i <= 4; i++) for (let j = -3; j <= 3; j++) { const wx = (i0 + i) * 2 - ox, wy = (j0 + j) * 3.2 + 1.6 - oy, x = wx * c + wy * s + cg, y = -wx * s + wy * c; if (Math.hypot(x + 1.3, y) < 8.6) stripes.setMatrixAt(k++, m.makeRotationZ(-car.psi).setPosition(x, y, .001)); }
    stripes.count = k; stripes.instanceMatrix.needsUpdate = true;
    const b = car.bumpX; hump.visible = b !== null && Math.abs(b - car.x) < 7; if (hump.visible) { hump.position.set(b - car.x + CarSys.C.bumpL / 2, 0, 0); hump.scale.set(CarSys.C.bumpL / 2, 1, CarSys.C.bump); }
    const a = Math.atan(car.amb.slope / 100); tilt += (a - tilt) * .15; ground.matrix.makeTranslation(-1.25, 0, 0).multiply(m.makeRotationY(-tilt)).multiply(t2.makeTranslation(1.25, 0, 0));
  }
  let tilt = 0;

  // ------------------------------------------------------------------ things that are not in the model: gas, flame, spark, spray
  const CYL = KIN.cylinders, CY = CYL.map(c => c.y), ccol = ['--c1', '--c2', '--c3', '--c4'].map(v => getComputedStyle(document.documentElement).getPropertyValue(v).trim());
  const LEAN = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 0, 1), new THREE.Vector3(...U)), GAP = G.stroke * 0 + Math.hypot(...[0, 1, 2].map(k => CYL[0].head_face[k] - CYL[0].crown_tdc[k]));
  const cylGeo = new THREE.CylinderGeometry(.0404, .0404, 1, 40).rotateX(PI / 2).translate(0, 0, -.5);
  const roof = new THREE.SphereGeometry(1, 32, 10, 0, 2 * PI, 0, PI / 2).rotateX(PI / 2).scale(.024, .0385, .009);
  const gas = CYL.map((cy, i) => {
    const frame = new THREE.Group(); frame.position.set(...cy.head_face); frame.quaternion.copy(LEAN); root.add(frame);      // here z runs along the cylinder
    const mt = new THREE.MeshBasicMaterial({ transparent: true, depthWrite: false, toneMapped: false }), g = new THREE.Mesh(cylGeo, mt), r = new THREE.Mesh(roof, mt);
    g.renderOrder = r.renderOrder = 2; frame.add(g, r);
    const sx = new THREE.Vector3(...cy.spark).sub(frame.position).applyQuaternion(LEAN.clone().invert());
    const fl = new THREE.Mesh(new THREE.SphereGeometry(1, 24, 16), new THREE.MeshBasicMaterial({ color: 0xffb347, transparent: true, depthWrite: false, toneMapped: false, blending: THREE.AdditiveBlending })); fl.renderOrder = 3; frame.add(fl);
    const sp = new THREE.Mesh(new THREE.IcosahedronGeometry(.004, 1), new THREE.MeshBasicMaterial({ color: 0xffffff, toneMapped: false })); sp.position.copy(sx); frame.add(sp);
    const inj = new THREE.Mesh(new THREE.ConeGeometry(.009, .045, 18, 1, true).translate(0, -.0225, 0), new THREE.MeshBasicMaterial({ color: 0xffd84a, transparent: true, opacity: .6, depthWrite: false, side: THREE.DoubleSide, toneMapped: false })); inj.renderOrder = 5; root.add(inj);
    const b = box('Injector_' + (i + 1)), p = KIN.ports['Port_intake_' + (i + 1)], a = [b.lo[0] + .006, b.c[1], b.lo[2] + .004], to = p[2]; inj.position.set(...a);
    inj.quaternion.setFromUnitVectors(new THREE.Vector3(0, -1, 0), new THREE.Vector3(to[0] - a[0], to[1] - a[1], to[2] - a[2]).normalize());
    return { g, r, fl, sp, inj, sx, tip: a };
  });

  // ------------------------------------------------------------------ flows inside the real pipes
  const LAYERS = { air: ['Vzduch', '#8fd0ff'], fuel: ['Palivo', '#ffd84a'], elec: ['Elektřina', '#c9a6ff'], exh: ['Spaliny', '#ff8d66'], cool: ['Chlazení', '#4fd6c4'], drive: ['Síla ke kolům', '#ff4b6e'], diag: ['Diagnostika', '#b6f26a'], brk: ['Brzdová kapalina', '#ff9d2e'] };
  const on = { air: 1, fuel: 1, elec: 1, exh: 1, cool: 0, drive: 1, diag: 0, brk: 1 };
  const P = M.paths, J = (...a) => a.flatMap(q => typeof q === 'string' ? P[q] || (console.warn('no centre line: ' + q), []) : q[0].length ? q : [q]), rev = k => [...(P[k] || [])].reverse(), near = (k, y) => Object.keys(P).filter(n => n.split('#')[0] === k).map(n => P[n]).sort((a, b) => Math.abs(a[0][1] - y) - Math.abs(b[0][1] - y))[0];
  const flows = [];
  const flow = (layer, pts, v, opt = {}) => {
    if (pts.length < 2) return;                        // v(car) = real speed in m/s along the points
    const V = pts.map(p => new THREE.Vector3(...p)), s = [0]; for (let i = 1; i < V.length; i++) s.push(s[i - 1] + V[i].distanceTo(V[i - 1]));
    const L = s.at(-1), N = Math.max(3, Math.min(150, Math.round(L / (opt.gap || .035))));
    flows.push({ layer, V, s, L, N, v, on: opt.lit, view: opt.view, ph: 0, r: opt.r || .006, sig: opt.sig, size: opt.size || 1, hue: opt.hue, jit: Array.from({ length: N }, () => [Math.random() - .5, Math.random() - .5, Math.random() - .5]) });
  };
  const rho = 1.2, A = { duct: 3.2e-3, tb: 1.6e-3, run: 1.0e-3 }, B = { maf: box('Sensor_flow_air').c, air: box('Air_filter_housing'), plen: box('Intake_resonator'), iac: box('Regulator_idle').c, tb: AX.throttle.origin, bd: AX.throttle.bore_dir, thermo: box('Temperature_housing_thermostat').c, rad: box('Radiator'), cat: box('Catalyst'), res: box('Resonator').c, sil: box('Rear_silencer'), pump: box('Fuel_pump'), reg: box('Regulator_pressure_fuel').c, rail: box('Fuel_rail'), bat: box('Battery') };
  const tb = d => B.tb.map((v, k) => v - B.bd[k] * d);                // point on the axis of the throttle bore, d metres behind the plate
  const px = B.plen.c[0], pz = B.plen.lo[2] + (B.plen.hi[2] - B.plen.lo[2]) * .42;
  flow('air', J(rev('Intake_inlet'), [B.air.c[0] + .06, B.air.c[1] + .03, B.air.lo[2] + .05], [B.air.c[0], B.air.c[1] - .02, B.air.c[2] + .02], B.maf, 'Bellows_air_intake', tb(-.03), tb(.03), [px, -.11, pz]), c => c.fThr / rho / A.duct, { r: .016 });
  flow('air', J(tb(-.045), [B.iac[0] + .01, tb(-.045)[1], B.iac[2] + .03], B.iac, [B.iac[0] + .01, B.iac[1] - .03, B.iac[2] + .02], [px, -.12, pz]), c => c.fIdle / rho / 1.2e-4, { r: .003, gap: .012 });
  CY.forEach((y, i) => {
    const q = c => c.cyl[i], a = P['Intake_runner_' + (i + 1)], pi = KIN.ports['Port_intake_' + (i + 1)], pe = [...KIN.ports['Port_exhaust_' + (i + 1)]].reverse(), dn = (p, d) => [p[0] - U[0] * d, p[1] + (y - p[1]) * d * 12, p[2] - U[2] * d];
    flow('air', J([px, -.11, pz], [px, a[0][1], pz], a), c => q(c).q / (c.pm / 287 / 300) / A.run, { r: .011 });
    flow('air', J(pi, dn(pi.at(-1), .02), dn(pi.at(-1), .045)), c => q(c).li > 1e-4 ? q(c).fi / 1.1 / A.run : 0, { r: .01, gap: .009 });
    flow('exh', J(dn(pe[0], .035), dn(pe[0], .015), pe), c => q(c).le > 1e-4 ? q(c).fe / .4 / 7e-4 : 0, { r: .009, gap: .009 });
    flow('exh', J(near('Exhaust_manifold', y), [-.045, -.162, .44]), c => q(c).le > 1e-4 ? q(c).fe / .4 / 1e-3 : 0, { r: .011 });
    // ignition: a pulse runs through the lead with each spark (the module fires pairs 1+4 and 2+3)
    flow('elec', J(rev('HT_lead_' + (i + 1)), box('Spark_plug_' + (i + 1)).c, KIN.cylinders[i].spark), null, { sig: 'spark' + i, r: .001, gap: .02, size: 1.3 });
    const h = P.Harness_injectors || [], k = h.reduce((b, p, j) => Math.abs(p[1] - y) < Math.abs(h[b][1] - y) ? j : b, 0);
    if (h.length) flow('elec', [...h.slice(0, k + 1), box('Injector_' + (i + 1)).hi.map((v, a) => a === 1 ? h[k][1] : v)], null, { sig: 'inj' + i, r: .001, gap: .015 });
    flow('fuel', [[B.rail.c[0], y, B.rail.c[2]], gas[i].tip], c => c.running && !c.cut ? .3 + c.fuelRate * 300 : 0, { r: .003, gap: .012 });
  });
  // petrol: the pump gives far more than the engine burns, the rest returns through the regulator to the tank
  const vf = c => c.pump ? .35 + c.fuelRate * 60 : 0, vb = c => c.pump ? .35 - Math.min(.2, c.fuelRate * 40) : 0;
  flow('fuel', J([B.pump.c[0], B.pump.c[1], B.pump.lo[2] + .03], [B.pump.c[0], B.pump.c[1], B.pump.hi[2]], 'Fuel_line', rev('Hose_fuel_supply'), [B.rail.c[0], .05, B.rail.c[2]], [B.rail.c[0], CY[0], B.rail.c[2]]), vf, { r: .003, gap: .045 });
  flow('fuel', J([B.rail.c[0], CY[3], B.rail.c[2]], B.reg, 'Hose_fuel_return', rev('Fuel_return_line'), [B.pump.c[0] + .05, B.pump.c[1] - .05, B.pump.lo[2] + .1]), vb, { r: .003, gap: .06 });
  flow('fuel', J('Hoses_canister#1', 'Hose_purge'), c => c.fPurge * 2.5e4, { r: .004, size: .8 });
  flow('fuel', rev('Hoses_canister'), c => c.fPurge > 0 ? .06 : 0, { r: .004, size: .8, gap: .06 });
  const vx = c => Math.max(c.fExh, 0) / .45 / 1.6e-3, ey = P.Middle_pipe_front[0][1], ez = P.Middle_pipe_front[0][2], tail = P.Tailpipe.at(-1);
  flow('exh', J([-.045, -.162, .44], 'Front_pipe_Y_pipe', [B.cat.hi[0] - .05, ey, ez], [B.cat.lo[0] + .05, ey, ez], 'Middle_pipe_front', B.res, 'Middle_pipe_rear', B.sil.c, 'Tailpipe'), vx, { r: .014 });
  flow('exh', [tail, [tail[0] - .25, tail[1], tail[2] - .01], [tail[0] - .6, tail[1], tail[2] + .03], [tail[0] - .95, tail[1] + .02, tail[2] + .13]], vx, { r: .05, gap: .03 });
  // coolant: radiator circuit only when the thermostat lets it, the small circuit and the heater always
  const wp = c => c.rpm / 3000, vr = c => wp(c) * c.stat, R = B.rad, pw = [AX.water_pump.origin[0], -.345, AX.water_pump.origin[2]];
  flow('cool', J(B.thermo, 'Hose_upper', [R.c[0], .27, R.hi[2] - .06], [R.c[0], -.27, R.hi[2] - .08], [R.c[0], -.27, R.lo[2] + .06], [R.c[0], .25, R.lo[2] + .05], rev('Hose_lower'), B.thermo), vr, { r: .011 });
  flow('cool', J(B.thermo, 'Pipe_to_pump', pw), wp, { r: .008 });
  for (const x of [.255, .15]) flow('cool', [pw, [x, -.33, .5], [x, -.2, .5], [x, -.05, .51], [x + .01, .03, .56], [x + .02, .03, .62], B.thermo], wp, { r: .01 });
  flow('cool', J('Hose_heater_supply', rev('Heater_hoses_bulkhead')), wp, { r: .006 });
  flow('cool', J('Heater_hoses_bulkhead#1', 'Hose_heater_return'), wp, { r: .006 });
  flow('cool', J('Hoses_expansion_tank#1', rev('Hose_expansion')), c => wp(c) * .3, { r: .005 });
  flow('cool', J(rev('Hose_throttle_heating_2'), 'Hose_throttle_heating_1'), c => wp(c) * .5, { r: .005 });
  // vacuum for the brakes: air is drawn out of the booster into the manifold
  flow('air', J(rev('Hose_brake_booster'), rev('Hose_booster_plenum_side')), c => c.running && c.amb.p - c.pm > c.vac - 1500 && c.vac < 95e3 && (c.brake || c.vac < c.amb.p - c.pm - 800) ? .8 : 0, { r: .004, gap: .03 });
  flow('air', J(rev('Hose_breather_front'), [.25, -.12, .79], 'Hose_breather_rear'), c => c.running ? .12 : 0, { r: .006, gap: .04, size: .8 });
  // electricity: speed stands for the current, a real electron is far slower
  const amp = a => Math.sign(a) * Math.min(3, Math.abs(a) / 40), plus = P.Battery_cable_plus, main = J(plus[0], [.1, .392, .68], rev('Main_harness'), rev('Main_harness#2'));
  flow('elec', plus, c => amp(c.I.start || 0), { r: .004 });
  flow('elec', J('Alternator', plus.at(-1), rev('Battery_cable_plus')), c => amp(c.I.alt || 0), { r: .004 });
  flow('elec', main, c => amp(c.key ? c.I.load : 0), { r: .004 });
  flow('elec', J('Harness_control_unit', 'Harness_control_unit#1', [-.3, .0, .72], rev('Connector_injector_harness#1'), 'Connector_injector_harness', 'Harness_injectors'), c => c.ecu ? .35 : 0, { r: .002, gap: .05 });
  flow('elec', J(B.maf, rev('Main_harness#3'), rev('Main_harness')), c => c.ecu ? .3 : 0, { r: .002, gap: .05, size: .8 });
  flow('elec', P.Wire_crankshaft_sensor, c => c.tach > 60 ? .3 : 0, { r: .001 });
  flow('elec', P.Lambda_probe, c => c.running ? .3 : 0, { r: .001 });
  // pedal: the pull of the throttle cable, no wire in between
  flow('drive', J(rev('Cable_throttle_front'), rev('Cable_throttle')), null, { sig: 'pedal', r: .001, gap: .03, size: 1.2 });
  // the diagnostic line: control unit -> pin 18 -> immobiliser -> pin 9 -> diagnostic socket
  { const a = rev('Wire_immo_18_K_to_ECU'), b = P.Wire_immo_09_K_to_OBD, o = { r: .001, gap: .02, size: 1.2 }, plug = c => c.cond.immo !== 'in';
    flow('diag', a, c => c.key ? .12 : 0, o); flow('diag', b, c => c.kline ? .12 : 0, o);
    flow('diag', J(a.at(-1), box('Immobiliser_APS').c, b[0]), c => c.kline && !plug(c) ? .12 : 0, o); flow('diag', [a.at(-1), b[0]], c => c.kline && plug(c) ? .12 : 0, { ...o, gap: .006 }); }
  // a torn vacuum hose: air that the air flow sensor never saw
  { const h = P.Hose_vacuum_regulator, d = q => Math.hypot(q[0] - B.plen.c[0], q[1] - B.plen.c[1], q[2] - B.plen.c[2]), e = d(h[0]) < d(h.at(-1)) ? h[0] : h.at(-1);
    flow('air', [[e[0] - .05, e[1] - .06, e[2] + .07], [e[0] - .02, e[1] - .025, e[2] + .03], e, [px, e[1] + (B.plen.c[1] - e[1]) * .3, pz]], c => c.cond.leak ? (c.fLeak || 0) / rho / (c.cond.leak / .7) : 0, { r: .006, gap: .005, size: 1.2 }); }
  // torque path
  const xz = k => [AX[k].origin[0], AX[k].origin[2]], [CX, CZ] = xz('crank'), OUT = xz('output'), DF = xz('diff'), IDL = xz('idler'), GR = KIN.gearbox.gears, vt = c => c.TC ? Math.sign(c.TC) * (.15 + Math.abs(c.TC) / 60) : 0;
  const WH = { FL: box('Tyre_FL').c, FR: box('Tyre_FR').c, RL: box('Tyre_RL').c, RR: box('Tyre_RR').c }, dy = KIN.gearbox.differential.centre[1], fy = box('Differential').c[1];
  const pt = (q, y) => [q[0], y, q[1]];
  flow('drive', [pt([CX, CZ], CY[0]), pt([CX, CZ], .09)], c => c.tq > 0 ? .1 + c.tq / 60 : c.tq / 60, { r: .012, size: 1.5 });
  GR.forEach((g, k) => flow('drive', [pt([CX, CZ], .09), pt([CX, CZ], g.y), pt(OUT, g.y), pt(OUT, fy + .02), pt(DF, fy + .02), pt(DF, dy)], c => c.gear === k + 1 ? vt(c) : 0, { r: .008, size: 1.5 }));
  { const y = KIN.gearbox.sleeves['1_2'].y; flow('drive', [pt([CX, CZ], .09), pt([CX, CZ], y), pt(IDL, y), pt(OUT, y), pt(OUT, fy + .02), pt(DF, fy + .02), pt(DF, dy)], c => c.gear < 0 ? vt(c) : 0, { r: .008, size: 1.5 }); }
  for (const w of [WH.FL, WH.FR]) { const e = Math.sign(w[1]); flow('drive', [pt(DF, dy), pt(DF, e > 0 ? .44 : -.03), [w[0], w[1] - e * .12, w[2]], [w[0], w[1], w[2]], [w[0], w[1], w[2] / 2], [w[0], w[1], .004]], vt, { r: .008, size: 1.5 }); }
  for (const q of window.PLUGINS || []) q.flows?.({ flow, box, P, J, rev, B });
  const NP = flows.reduce((a, f) => a + f.N, 0), pp = new Float32Array(NP * 3), pc = new Float32Array(NP * 3), ps = new Float32Array(NP);
  const pg = new THREE.BufferGeometry(); pg.setAttribute('position', new THREE.BufferAttribute(pp, 3)); pg.setAttribute('color', new THREE.BufferAttribute(pc, 3)); pg.setAttribute('size', new THREE.BufferAttribute(ps, 1));
  const pm = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, depthTest: false, uniforms: { h: { value: 600 } }, vertexShader: 'attribute float size;attribute vec3 color;varying vec3 c;uniform float h;void main(){c=color;vec4 p=modelViewMatrix*vec4(position,1.);gl_Position=projectionMatrix*p;gl_PointSize=size<.01?0.:clamp(size*.0085*h/-p.z,3.2,18.);if(size<.01)gl_Position=vec4(2.,2.,2.,1.);}', fragmentShader: 'varying vec3 c;void main(){float d=length(gl_PointCoord-.5)*2.;if(d>1.)discard;gl_FragColor=vec4(mix(vec3(1.),c,smoothstep(.0,.3,d)),1.-smoothstep(.75,1.,d));\n#include <colorspace_fragment>\n}' });
  const dots = new THREE.Points(pg, pm); dots.frustumCulled = false; dots.renderOrder = 9; root.add(dots);
  const lcol = Object.fromEntries(Object.entries(LAYERS).map(([k, v]) => [k, new THREE.Color(v[1])]));
  const pulse = {};                                                  // signals in wires: time since the event, in seconds of the screen
  function drawFlows(simDt, realDt) {
    let k = 0; const w = new THREE.Vector3(), slow = simDt / Math.max(realDt, 1e-6);
    for (const f of flows) {
      const act = on[f.layer]; let v = 0, lit = 0;
      if (f.sig) { const t = pulse[f.sig]; lit = t < .28 ? 1 - t / .28 : 0; f.ph = (f.ph + realDt * .8) % f.L; }
      else {
        v = act ? f.v(car) : 0; if (!isFinite(v)) v = 0;
        const vis = Math.sign(v) * Math.min(Math.abs(v) * slow, .25 + Math.min(1.1, Math.abs(v) * .03 * Math.min(1, slow * 30)));   // never faster than the eye can follow
        f.ph = ((f.ph + vis * realDt) % f.L + f.L) % f.L; f.lit = Math.max(Math.abs(v) > .03 ? 1 : 0, (f.lit || 0) - realDt * 5); lit = f.on ? Math.max(f.lit, f.on(car)) : f.lit;
      }
      const cc = lcol[f.layer];
      let j = 1;
      for (let i = 0; i < f.N; i++, k++) {
        if (!act || lit <= .02) { ps[k] = 0; continue; }
        const d = (i / f.N * f.L + f.ph) % f.L; if (d < f.s[j - 1]) j = 1; while (j < f.s.length - 1 && f.s[j] < d) j++;
        w.lerpVectors(f.V[j - 1], f.V[j], (d - f.s[j - 1]) / (f.s[j] - f.s[j - 1] || 1));
        if (hid === 'eng' && (w.x < -.12 || w.x > .5)) { ps[k] = 0; continue; }      // only what happens at the engine
        const q = f.jit[i]; pp[k * 3] = w.x + q[0] * 2 * f.r; pp[k * 3 + 1] = w.y + q[1] * 2 * f.r; pp[k * 3 + 2] = w.z + q[2] * 2 * f.r;
        pc[k * 3] = cc.r; pc[k * 3 + 1] = cc.g; pc[k * 3 + 2] = cc.b; ps[k] = f.size * lit;
      }
    }
    for (const a of ['position', 'color', 'size']) pg.attributes[a].needsUpdate = true;
  }

  // belts have no teeth in the model: light marks on their back show how they run
  const beltMat = new THREE.MeshBasicMaterial({ color: 0xe9e4d6, transparent: true });
  const belts = [['Belt_timing', 19 * KIN.belt.pitch / (2 * PI), .019, 37], ['Belt_alternator', .0577, .018, 24]].map(([k, rad, wide, N]) => {
    const p = P[k].map(q => new THREE.Vector3(...q)), s = [0]; for (let i = 1; i < p.length; i++) s.push(s[i - 1] + p[i].distanceTo(p[i - 1]));
    const im = new THREE.InstancedMesh(new THREE.BoxGeometry(.0028, wide, .0016), beltMat, N); im.frustumCulled = false; root.add(im);
    return { p, s, L: s.at(-1), N, im, rad };
  });
  function runBelts() {
    const q = new THREE.Quaternion(), one = new THREE.Vector3(1, 1, 1), a = new THREE.Vector3(), d = new THREE.Vector3(), m = new THREE.Matrix4(), Y = new THREE.Vector3(0, 1, 0);
    beltMat.opacity = rate * car.rpm > 150 ? .25 : 1;                   // at full speed the eye sees only a blur
    for (const b of belts) {
      b.im.visible = op.rest > .3 && !hiddenBelt;
      for (let i = 0; i < b.N; i++) { const u = (((b.rad > .057 ? car.th : car.th - car.camLag) * b.rad + i * b.L / b.N) % b.L + b.L) % b.L; let j = 1; while (j < b.s.length - 1 && b.s[j] < u) j++; d.subVectors(b.p[j], b.p[j - 1]); a.copy(b.p[j - 1]).addScaledVector(d, (u - b.s[j - 1]) / (b.s[j] - b.s[j - 1] || 1)); q.setFromAxisAngle(Y, Math.atan2(-d.z, d.x)); b.im.setMatrixAt(i, m.compose(a, q, one)); }
      b.im.instanceMatrix.needsUpdate = true;
    }
  }
  let hiddenBelt = false;

  // ------------------------------------------------------------------ moving the parts by the calculated state
  const m4 = new THREE.Matrix4(), t1 = new THREE.Matrix4(), t2 = new THREE.Matrix4(), v3 = (a, b, c) => new THREE.Vector3(a, b, c), AY = v3(0, 1, 0), AZ = v3(0, 0, 1);
  const spin = (k, x, y, z, a, ax = AY) => { const o = movers[k]; if (o) o.matrix.makeTranslation(x, y, z).multiply(t1.makeRotationAxis(ax, a)).multiply(t2.makeTranslation(-x, -y, -z)); };
  const along = (k, d) => movers[k].matrix.makeTranslation(-U[0] * d, -U[1] * d, -U[2] * d), QI = LEAN.clone().invert(), RQ = new THREE.Matrix4().makeRotationFromQuaternion(LEAN), RI = new THREE.Matrix4().makeRotationFromQuaternion(QI);
  const ang = { in: 0, diff: 0, fan: 0, wr: 0 }, RV = KIN.gearbox.reverse, FN = KIN.gearbox.final, SL = KIN.gearbox.sleeves, thrAx = v3(...AX.throttle.dir).normalize(), wpv = AX.water_pump.origin, tv = AX.tensioner.origin, ov = AX.oil_pump_outer.origin, fk = AX.release_fork, fanC = box('Fan').c;
  // the drive shafts lean a little from the gearbox to the wheel
  const SH = Object.fromEntries([['left', WH.FL], ['right', WH.FR]].map(([k, w]) => { const a = v3(DF[0], w[1] > 0 ? .44 : -.03, DF[1]), d = v3(w[0], w[1] * .85, w[2]).sub(a).normalize(); if (d.y < 0) d.negate(); return [k, [a, d]]; }));
  const pedal = k => { const b = box('Pedal_' + k); return [b.hi[0] - .02, b.hi[2] - .03]; }, PD = { accelerator: pedal('accelerator'), clutch: pedal('clutch') };
  let pedA = 0, pedC = 0, idl = 0;
  function pose(dt, real) {
    const th = car.th, tb = th - car.camLag; spin('crank', CX, 0, CZ, th); spin('cam', AX.cam.origin[0], 0, AX.cam.origin[2], tb / 2);     // tb: what the timing belt drives
    spin('wp', wpv[0], 0, wpv[2], tb * AX.water_pump.speed); spin('tens', tv[0], 0, tv[2], tb * AX.tensioner.speed); spin('oilp', ov[0], 0, ov[2], th * AX.oil_pump_outer.speed);
    car.cyl.forEach((c, i) => {
      const a = c.deg * PI / 180, d = CarSim.drop(a), k = i + 1, pin = CYL[i].pin_tdc;
      along('pis' + k, d);
      spin('rod' + k, pin[0], 0, pin[2], -Math.asin(G.stroke / 2 * Math.sin(a) / G.rod)); movers['rod' + k].matrix.premultiply(t1.makeTranslation(-U[0] * d, 0, -U[2] * d));
      for (const s of ['intake', 'exhaust']) {
        const l = s === 'intake' ? c.li : c.le, e = KIN.spring.seat[s][i]; along('val' + s + k, l);
        // squeezed along the leaning axis: a shear in car axes, so the matrix is set directly
        movers['spr' + s + k].matrix.makeTranslation(...e).multiply(RQ).multiply(t1.makeScale(1, 1, 1 - l / KIN.spring.length)).multiply(RI).multiply(t2.makeTranslation(-e[0], -e[1], -e[2]));
      }
      // gas: colour by temperature and content
      const o = gas[i], hgt = d + GAP; o.g.scale.z = hgt; const T = c.T, hot = Math.min(1, Math.max(0, (T - 700) / 1900)), mt = o.g.material;
      if (c.fired && c.x > 0 && c.deg < 200 || T > 1100) mt.color.setRGB(1, .28 + .62 * hot, .08 + .5 * hot * hot);
      else if (c.burnt > c.air) mt.color.setRGB(.75, .42, .3);
      else mt.color.setRGB(.45 + .3 * Math.min(1, c.fuel / 2.6e-5), .72, 1 - .45 * Math.min(1, c.fuel / 2.6e-5));
      mt.opacity = Math.min(.92, .2 + .45 * hot + .3 * Math.min(1, c.p / 2.5e6));
      const burn = c.fired && c.x > 0 && c.x < .995 && c.deg < 120; o.fl.visible = burn;      // the flame starts at the plug, beside the middle of the cylinder
      if (burn) { const q = Math.cbrt(c.x), r = .004 + .035 * q; o.fl.scale.set(r, r, Math.min(r, hgt / 2 + .006)); o.fl.position.set(o.sx.x * (1 - q), 0, .003 - Math.min(r, hgt / 2) * .7); o.fl.material.opacity = .9 - .55 * c.x; }
      const ts = pulse['spark' + i]; o.sp.visible = ts < .09; if (o.sp.visible) o.sp.scale.setScalar(1 + 1.6 * Math.random());
      o.inj.visible = (c.injT > 0 || pulse['inj' + i] < .06) && !!on.fuel;
    });
    // gearbox and wheels; every gear pair is always in mesh, the sleeve only joins one of them to the shaft
    const r = car.ratio(), wIn = r ? car.wi || 0 : car.w * (car.shift < .35 ? 0 : 1); ang.in = (ang.in + wIn * dt) % (2 * PI * 5e4);
    spin('input', CX, 0, CZ, ang.in);
    GR.forEach((g, i) => spin('gear' + (i + 1), OUT[0], 0, OUT[1], -ang.in * g.driving / g.driven));
    ang.diff += car.ww * dt; ang.wr += car.v / G.wheel * dt; const so = -ang.diff * FN.ring / FN.pinion, e = Math.min(1, real * 12);
    spin('output', OUT[0], 0, OUT[1], so); spin('diff', DF[0], 0, DF[1], ang.diff);
    for (const [k, [a, d]] of Object.entries(SH)) spin('shaft' + k, a.x, a.y, a.z, ang.diff, d);
    for (const k in SL) { const o = movers['slv' + k], y = SL[k].shift[car.gear] || 0; o.userData.y = (o.userData.y || 0) + (y - (o.userData.y || 0)) * e; spin('slv' + k, OUT[0], 0, OUT[1], so); o.matrix.premultiply(t1.makeTranslation(0, o.userData.y, 0)); }
    idl += ((car.gear < 0 ? RV.idler_travel : 0) - idl) * e; spin('idler', IDL[0], 0, IDL[1], car.gear < 0 ? -ang.in * RV.teeth[0] / RV.teeth[1] : 0); movers.idler.matrix.premultiply(t1.makeTranslation(0, idl, 0));
    for (const k in WH) spin('wh' + k, WH[k][0], 0, WH[k][2], k[0] === 'F' ? ang.diff : ang.wr);
    if (car.fanOn) ang.fan += 220 * dt; spin('fan', 0, 0, fanC[2], ang.fan, v3(1, 0, 0));
    spin('plate', ...AX.throttle.origin, car.thr / 100 * AX.throttle.open_deg * PI / 180, thrAx);
    along('stat', KIN.thermostat.lift * car.stat);
    const f = Math.min(1, real * 18); pedA += (car.pedal - pedA) * f; pedC += ((car.gear || car.wantGear ? 1 - (car.grip || 0) : 0) - pedC) * f;
    movers.bear.matrix.makeTranslation(0, KIN.clutch.bearing_travel * pedC, 0); spin('fork', ...fk.origin, -fk.press_deg * PI / 180 * pedC, AZ);
    for (const [k, v] of [['accelerator', .2 * pedA], ['clutch', .24 * pedC]]) spin('ped' + k, PD[k][0], 0, PD[k][1], -v);
    for (const k in OPEN) { const o = OPEN[k], w = opn[k] || 0, t = (o.at || 0) + (w - (o.at || 0)) * Math.min(1, real * 5); o.at = Math.abs(t - w) < .002 ? w : t; spin('op' + k, ...o.pivot, o.at * o.deg * PI / 180, o.axis === 'Y' ? AY : AZ); }
    for (const q of PLUG) q.pose?.(CTX, dt, real);
    runBelts(); road(); stripes.visible = floor.visible = cam.position.z > .02;
  }

  // ------------------------------------------------------------------ controls
  /* More systems (brakes, steering, lights ...) plug in without a change here: window.PLUGINS.push({ init(ctx), step(car, dt), pose(ctx, dt, real), texts(ctx) }).
     Their flows go in through ctx.flow in init, their faults through window.FAULT_LIST, their parts through ctx.movers. */
  const PLUG = window.PLUGINS || [], opn = {}, CTX = { THREE, KIN, movers, root, flow, box, spin, opn, op, keyOf: nm => moverKey(nm), say: t => say(t), gas: v => { floorOn = false; gasSet(v); }, showGas: v => { $('#gasR').value = v * 100; $('#gasV').textContent = `Plyn ${Math.round(v * 100)} %`; }, quit: () => { demo = null; if (!rate) setRate(1); }, get car() { return car; } };
  let car = new CarSim.Car(), rate = 1, dir = 0, floorOn = false, gasDown = false;
  car.setGear(0); car.shift = 1;
  const VIEWS = [
    ['Celé auto', [4.1, 3.7, 2.0], [-1.25, 0, .55], .1, .16, 1, {}], ['Zvenku', [4.2, 3.6, 1.55], [-1.3, 0, .6], 1, 1, 1, {}],
    ['Válce', [1.05, -.56, .72], [.21, -.15, .53], 0, .07, 1, { elec: 0, drive: 0 }, 'eng'], ['Ventily', [.78, -.62, .98], [.22, -.17, .66], 0, .07, 1, { elec: 0, drive: 0 }, 'eng'],
    ['Rozvodový řemen', [.95, -1.15, .8], [.2, -.3, .57], 0, .06, 1, { air: 0, exh: 0, fuel: 0, elec: 0, drive: 0 }, 'blt'],
    ['Sání', [-.5, .75, 1.5], [.14, .0, .76], 0, .22, 1, { exh: 0, elec: 0, drive: 0 }, 'air'], ['Zapalování', [1.2, -.35, .95], [.3, -.09, .6], 0, .1, 1, { air: 0, exh: 0, fuel: 0, drive: 0 }, 'ign'], ['Elektrika', [1.35, 1.35, 1.6], [.1, .15, .6], .04, .1, 1, { air: 0, exh: 0, fuel: 0, drive: 0 }, 'ele'],
    ['Spojka a převodovka', [.75, .95, .8], [.13, .2, .35], 0, .08, 1, { air: 0, exh: 0, fuel: 0, elec: 0 }, 'gbx'], ['Pohon kol', [1.7, 1.35, .8], [.05, .05, .33], .03, .1, 1, { air: 0, exh: 0, fuel: 0, elec: 0 }, 'drv'],
    ['Palivo', [-1.6, -2.7, 1.9], [-.95, 0, .4], .03, .3, 1, { air: 0, exh: 0, elec: 0, drive: 0 }, 'fue'], ['Výfuk', [-1.2, 2.7, -.75], [-1.5, .1, .25], .04, .2, 1, { air: 0, fuel: 0, elec: 0, drive: 0 }, 'exh'], ['Chlazení', [1.75, 1.35, 1.35], [.2, 0, .52], .03, .12, 1, { air: 0, exh: 0, fuel: 0, elec: 0, drive: 0, cool: 1 }, 'coo'],
    ['Pedály', [-1.75, 1.0, 1.0], [-.65, .38, .55], .04, .2, 1, { air: 0, exh: 0, fuel: 0, drive: 1, elec: 0 }], ['Imobilizér', [-1.55, -.5, 1.05], [-.72, -.02, .65], 0, .3, 1, { air: 0, exh: 0, fuel: 0, elec: 0, drive: 0, diag: 1 }, 'imm'],
    // where a person stands in front of the car; tangent of half the picture: width, height
    ['Otevřená kapota', [.763, -.046, 1.332], [.2838, -.0212, .6912], 1, 1, 1, { air: 0, exh: 0, fuel: 0, elec: 0, drive: 0 }, null, { open: { Bonnet: 1 }, w: .7055, h: .529 }],
    ['Brzdy', [.9, 3.1, 2.3], [-1.2, 0, .3], 0, .1, 1, { air: 1, exh: 0, fuel: 0, elec: 0, drive: 0 }, 'brk'], ['Řízení a pérování', [1.9, 1.9, 1.1], [-.35, 0, .4], .03, .1, 1, { air: 0, exh: 0, fuel: 0, elec: 0, drive: 0, brk: 0 }, 'sus'],
    ['Přední brzda', [.55, 1.35, .62], [0, .68, .3], 0, .16, 1, { air: 0, exh: 0, fuel: 0, elec: 0, drive: 0 }, 'brk'], ['Zadní brzda', [-1.95, 1.35, .75], [-2.35, .62, .32], 0, .13, 1, { air: 0, exh: 0, fuel: 0, elec: 0, drive: 0 }, 'brk']], VBAY = 15;
  const RUN = 'Brakes|Front_axle|Rear_axle|Steering|Wheels', CAB = 'Body|Glass|Interior|Lighting|Immobiliser', sysR = q => new RegExp(`^(${q})$`);
  // [systems left out, single parts left out, parts that stay although their system is out]
  const HIDE = {
    brk: [sysR('Body|Glass|Interior|Lighting|Immobiliser|Engine|Cooling|Clutch_Gearbox|Exhaust|Fuel_Intake|Ignition_Electrics|Steering|Wheels'), null, /^(Pedal_brake|Lever_handbrake|Lugs_handbrake_lever|Bracket_handbrake)$/],
    sus: [sysR('Body|Glass|Interior|Lighting|Immobiliser|Engine|Cooling|Clutch_Gearbox|Exhaust|Fuel_Intake|Ignition_Electrics'), null, /^(Steering_|Driveshaft|Outer_joint|Inner_joint|Shaft_steering|Yoke_steering|Cross_steering)/],
    eng: [sysR(`${RUN}|${CAB}|Cooling|Clutch_Gearbox`), /^(Alternator|Mount_|Bracket_|Breather|Hose|Holder|Cover_timing|Harness|Main_harness|Connector|Bellows|Cable_|Battery|Fuel_(line|return|tank|pump|filter)|Starter|Canister|Air_|Pipe_white|Sensor_(rough|flow|speed)|Switch_rev|Dipstick|Module|Intake_inlet|Filler|Cap_tank|Wiper|Middle|Resonator|Rear_sil|Tailpipe|Hanger|Catalyst|Flange_cat|Front_pipe|Lambda_probe_after|Oil_filter|HT_lead|Sensor_knock|Wire_crank)/],
    blt: [sysR(`${RUN}|${CAB}|Clutch_Gearbox|Exhaust|Fuel_Intake|Ignition_Electrics`), /^(Cover_timing$|Mount_|Hose|Fan|Radiator|Expansion|Heater|Bracket_(can|ign)|Temperature)/, /^Sensor_(crank|cam)shaft/],
    air: [sysR(`${RUN}|${CAB}|Clutch_Gearbox|Exhaust|Cooling`), /^(Battery|Main_harness|Harness_front|Fuel_(tank|pump|filter)|Filler|Cap_tank|Mount|Starter|Hose_loom|Wiper|HT_lead|Holder|Flywheel|Alternator|Lambda)/],
    ign: [sysR(`${RUN}|${CAB}|Clutch_Gearbox|Exhaust|Cooling|Fuel_Intake`), /^(Alternator|Mount_|Bracket_alt|Breather|Hose|Battery|Main_harness|Harness_front|Starter|Wiper|Sensor_(rough|flow|speed)|Switch_rev)/],
    ele: [sysR(`${RUN}|Cooling|Exhaust|Glass`), null], gbx: [sysR(`${RUN}|${CAB}|Cooling|Fuel_Intake|Ignition_Electrics|Exhaust`), /^(Mount_|Alternator|Bracket)/],
    drv: [sysR('Cooling|Ignition_Electrics|Fuel_Intake|Interior|Steering|Immobiliser|Exhaust'), null], exh: [sysR('Cooling|Ignition_Electrics|Brakes|Interior|Steering|Immobiliser'), /^Fuel_/],
    fue: [sysR('Cooling|Brakes|Interior|Steering|Immobiliser|Exhaust|Front_axle|Rear_axle|Clutch_Gearbox'), /^(Battery|Main_harness|Harness_front)/], coo: [sysR(`${RUN}|Exhaust|Ignition_Electrics|Immobiliser|Interior`), /^(Air_filter|Bellows|Canister|Mount_)/],
    imm: [sysR('Brakes|Front_axle|Rear_axle|Steering|Wheels|Engine|Fuel_Intake|Cooling|Clutch_Gearbox|Exhaust|Body|Glass|Lighting|Interior'), /^(Battery|Wiper|Main_harness|Harness_front)/] };
  // parts of hidden systems are dropped from the draw list of the merged mesh
  const meshes = pick.map(m => ({ m, full: m.geometry.index.array.slice() }));
  let hid = null;
  const rehide = () => hide(hid, true);
  function hide(k, again) {
    if (hid === k && !again) return; hid = k; const gone = car.cond.immo !== 'in' ? /^Immobiliser_APS$/ : null, r = HIDE[k]; hiddenBelt = !!r && r[0].test('Engine');
    for (const { m, full } of meshes) {
      const ix = m.geometry.index; ix.array.set(full);
      if (r || gone) for (const p of m.userData.list) if (gone && gone.test(p.name) || r && (r[0].test(p.sys) || r[1] && r[1].test(p.name)) && !(r[2] && r[2].test(p.name))) ix.array.fill(0, p.f0 * 3, p.f0 * 3 + p.inn);
      ix.needsUpdate = true;
    }
  }
  let fly = null, vNow = 0, fovTo = 36;
  function view(i, jump) {
    const [, a, b, bo, ca, re, lay, h, x] = VIEWS[i], was = VIEWS[vNow][8]; vNow = i; fovTo = x ? Math.atan(Math.max(x.h, x.w / cam.aspect)) * 360 / PI : 36; renderer.toneMappingExposure = x ? .62 : 1.0; stage.classList.toggle('clean', !!x);
    if (x && x.open) Object.assign(opn, x.open); else if (was && was.open) for (const q in was.open) opn[q] = 0; syncOpen(); const k = Math.max(1, .95 / Math.min(cam.aspect, 1.2) * (cam.aspect < 1 ? 1 : .8)), B = v3(...b), Q = v3(...a).sub(B).multiplyScalar(cam.aspect < 1.15 && !x ? Math.min(1.9, 1.15 / cam.aspect) : 1).add(B);
    hide(h || null); [['oBody', 'body', bo], ['oCase', 'case', ca], ['oRest', 'rest', re]].forEach(([id, kk, v]) => { $('#' + id).value = v; opacity(kk, v); });
    Object.assign(on, { air: 1, fuel: 1, elec: 1, exh: 1, cool: 0, drive: 1, diag: 0, brk: 1 }, lay); syncLayers();
    if (jump || matchMedia('(prefers-reduced-motion:reduce)').matches) { cam.position.copy(Q); orbit.target.copy(B); cam.fov = fovTo; cam.updateProjectionMatrix(); for (const q in OPEN) OPEN[q].at = opn[q] || 0; } else fly = { t: 0, a: cam.position.clone(), b: orbit.target.clone(), fov: cam.fov, Q, B };
    document.querySelectorAll('#views button').forEach(e => e.setAttribute('aria-pressed', i === +e.dataset.i));
  }
  $('#views').innerHTML = [0, VBAY, ...VIEWS.keys()].filter((v, i, a) => a.indexOf(v) === i).map(i => `<button data-i="${i}">${VIEWS[i][0]}</button>`).join('');
  $('#views').onclick = e => { const b = e.target.closest('button'); if (b) view(+b.dataset.i); };
  $('#layers').innerHTML = Object.entries(LAYERS).map(([k, v]) => `<label><input type="checkbox" id="l_${k}"><i style="background:${v[1]}"></i>${v[0]}</label>`).join('');
  const syncLayers = () => Object.keys(LAYERS).forEach(k => $('#l_' + k).checked = !!on[k]);
  $('#layers').onchange = e => { on[e.target.id.slice(2)] = e.target.checked ? 1 : 0; };
  for (const [id, k] of [['oBody', 'body'], ['oCase', 'case'], ['oRest', 'rest']]) $('#' + id).oninput = e => opacity(k, +e.target.value);
  const SP = [[1, 'Naživo'], [.1, '10× pomaleji'], [.02, '50×'], [.004, '250×'], [.002, '500×'], [0, 'Zastavit']];
  $('#speeds').innerHTML = SP.map(s => `<button data-r="${s[0]}">${s[1]}</button>`).join('');
  $('#speeds').onclick = e => { const b = e.target.closest('button'); if (b) setRate(+b.dataset.r); };
  const setRate = r => { rate = r; document.querySelectorAll('#speeds button').forEach(b => b.setAttribute('aria-pressed', +b.dataset.r === r)); };
  $('#bar').innerHTML = '<button id="toFaults">Závady</button><button data-o="Bonnet">Kapota</button><button data-o="Door_front_L Door_front_R Door_rear_L Door_rear_R">Dveře</button><button data-o="Door_fifth">Kufr</button><button id="reset">Od začátku</button>';
  function syncOpen() { document.querySelectorAll('#bar [data-o]').forEach(b => b.setAttribute('aria-pressed', !!opn[b.dataset.o.split(' ')[0]])); }
  $('#bar').addEventListener('click', e => { const b = e.target.closest('[data-o]'); if (!b) return; const k = b.dataset.o.split(' '), v = opn[k[0]] ? 0 : 1; k.forEach(q => opn[q] = v); syncOpen(); if (v && op.body < .3) { $('#oBody').value = .6; opacity('body', .6); } });
  $('#gears').innerHTML = [['a', 'Řadí samo'], [-1, 'R'], [0, 'N'], [1, '1'], [2, '2'], [3, '3'], [4, '4'], [5, '5']].map(g => `<button data-g="${g[0]}">${g[1]}</button>`).join('');
  $('#gears').onclick = e => { const g = e.target.closest('button')?.dataset.g; if (g === undefined) return; if (g === 'a') { car.autoShift = !car.autoShift; if (car.autoShift && car.wantGear < 1) car.setGear(1); } else if (g < 0 && car.kmh > 5 || g > 0 && car.kmh < -5) say('Nejdřív zastav, pak zařaď ' + (g < 0 ? 'zpátečku' : 'dopředu') + '.'); else { car.autoShift = false; car.setGear(+g); } };
  let sayT = 0; const say = t => { const e = $('#say'); e.textContent = t; e.hidden = !t; clearTimeout(sayT); sayT = setTimeout(() => e.hidden = true, 3500); };
  $('#key').onclick = () => { if (car.running || car.cranking) car.stop(); else { if (!rate) setRate(1); car.start(); } };
  let cold = false; $('#cold').onclick = () => { cold = !cold; restart(); };
  $('#reset').onclick = () => restart();
  const restart = () => { car = new CarSim.Car({ warm: !cold }); car.setGear(0); car.shift = 1; spk.fill(-1); chain0(); demo = null; for (const q of PLUG) q.reset?.(); refault(true); $('#cold').setAttribute('aria-pressed', cold); floorOn = false; gasSet(0); hist.length = 0; Object.values(scopeD).forEach(d => d.fill(NaN)); setRate(1); };
  function gasSet(v) { car.pedal = v; $('#gasR').value = v * 100; $('#gasV').textContent = `Plyn ${Math.round(v * 100)} %`; $('#gas').classList.toggle('on', v > .5); $('#floor').setAttribute('aria-pressed', floorOn); }
  const hold = (el, f) => { el.addEventListener('pointerdown', e => { e.preventDefault(); el.setPointerCapture(e.pointerId); f(1); }); for (const t of ['pointerup', 'pointercancel', 'lostpointercapture']) el.addEventListener(t, () => f(0)); el.addEventListener('keydown', e => { if (e.key === ' ' && !e.repeat) { e.preventDefault(); f(1); } }); el.addEventListener('keyup', e => { if (e.key === ' ') f(0); }); el.oncontextmenu = e => e.preventDefault(); };
  hold($('#gas'), v => { if (v) gasDown = true; else if (!gasDown) return; else gasDown = false; floorOn = false; gasSet(v); });
  hold($('#brake'), v => { car.brake = v * .6; $('#brake').classList.toggle('on', !!v); });
  $('#floor').onclick = () => { floorOn = !floorOn; gasSet(floorOn ? 1 : 0); };
  $('#gasR').oninput = e => { floorOn = false; gasSet(e.target.value / 100); };
  addEventListener('keydown', e => { if (e.target.closest('input,button,summary,select')) return; if (e.key === 'ArrowUp' && !e.repeat) { e.preventDefault(); floorOn = false; gasSet(1); } if (e.key === 'ArrowDown') { e.preventDefault(); car.brake = .6; $('#brake').classList.add('on'); } });
  addEventListener('keyup', e => { if (e.target.closest('input')) return; if (e.key === 'ArrowUp') gasSet(0); if (e.key === 'ArrowDown') { car.brake = 0; $('#brake').classList.remove('on'); } });

  // ------------------------------------------------------------------ faults: the texts are in faults.js, the effect comes from engine.js
  const active = {}, FL = window.FAULT_LIST, valOf = f => active[f.id] ?? f.sl?.val, rx = f => typeof f.parts === 'function' ? f.parts(valOf(f)) : f.parts;
  let demo = null, openF = null, marks = [];
  const refault = fresh => { applyFaults(car, CarSim, active, fresh); rehide(); };
  const say2 = f => [['Co se stalo', f.what], ['Co uvidíš, uslyšíš a ucítíš', f.feel], ['Jak to odlišit', f.tell], ['Co na autě zkontrolovat první', f.check]];
  function drawFaults() {
    let g = ''; $('#fList').innerHTML = FL.map(f => { const o = f.id in active, x = f.id === openF; let t = f.group !== g ? `<h3>${g = f.group}</h3>` : '';
      t += `<div class="flt" data-f="${f.id}"><button class="fh" aria-expanded="${x}" data-a="open"><i class="${o ? 'on' : ''}"></i>${f.name}${o ? '<b>zapnuto</b>' : ''}</button>`;
      if (x) t += `<div class="fb"><div class="row wrap"><button data-a="toggle" aria-pressed="${o}">${o ? 'Opravit' : 'Zapnout závadu'}</button><button data-a="demo">Předvést</button><button data-a="show">Ukázat na autě</button></div>`
        + (f.sl ? f.sl.opts ? `<div class="row wrap" role="group" aria-label="${f.sl.label}">${f.sl.opts.map(q => `<button data-a="opt" data-v="${q[0]}" aria-pressed="${valOf(f) === q[0]}">${q[1]}</button>`).join('')}</div>` : `<label class="fs"><span>${f.sl.label}: <b>${n(valOf(f), f.sl.step < 1 ? 1 : 0)} ${f.sl.unit}</b></span><input type="range" min="${f.sl.min}" max="${f.sl.max}" step="${f.sl.step}" value="${valOf(f)}"></label>` : '')
        + `<p class="fl" role="status">${o ? f.live(car) : 'Závada je vypnutá.'}</p>` + say2(f).map(q => `<h4>${q[0]}</h4><p>${q[1]}</p>`).join('') + (f.note ? `<p class="note">${f.note}</p>` : '') + '</div>';
      return t + '</div>'; }).join('');
    const c = Object.keys(active).length; $('#fNone').hidden = !c; $('#toFaults').textContent = c ? `Závady: ${c}` : 'Závady'; $('#toFaults').classList.toggle('warn', !!c);
  }
  function setFault(f, v) { active[f.id] = v; refault(f.id); }
  function repair(ids) {
    for (const i of ids) { if (!(i in active)) continue; delete active[i]; if (i === 'battery' || i === 'alternator') car.soc = .92; if (i === 'timing') { car.camLag = 0; car.stop(); } if (i === 'fan' || i === 'stat') { car.cool = 273 + 89; car.oil = 273 + 88; } }
    demo = null; refault(null); drawFaults();
  }
  function mark(re) { for (const m of marks) { m.parent.remove(m); m.geometry.dispose(); } marks = []; if (!re) return; for (const mesh of pick) for (const p of mesh.userData.list) if (re.test(p.name)) { const f0 = p.f0, m = new THREE.Mesh(geometry([p], false), new THREE.MeshBasicMaterial({ color: 0xff7a1a, transparent: true, opacity: .7, depthTest: false })); p.f0 = f0; m.renderOrder = 8; mesh.parent.add(m); marks.push(m); } setTimeout(() => mark(null), 6000); }
  $('#fList').onclick = e => {
    const b = e.target.closest('[data-a]'); if (!b) return; const f = FL.find(q => q.id === b.closest('[data-f]').dataset.f), a = b.dataset.a;
    if (a === 'open') openF = openF === f.id ? null : f.id;
    if (a === 'toggle') { if (f.id in active) return repair([f.id]); demo = null; setFault(f, f.sl?.val); if (!rate) setRate(1); }
    if (a === 'opt') setFault(f, b.dataset.v);
    if (a === 'show') { if (innerWidth <= 820) scrollTo({ top: 0, behavior: 'smooth' }); view(f.view); mark(rx(f)); }
    if (a === 'demo') startDemo(f);
    drawFaults(); if (a !== 'opt') $(`[data-f="${f.id}"] [data-a="${a}"]`)?.focus({ preventScroll: true });
  };
  $('#fList').oninput = e => { const f = FL.find(q => q.id === e.target.closest('[data-f]').dataset.f); active[f.id] = +e.target.value; refault(f.id); e.target.previousElementSibling.querySelector('b').textContent = `${n(e.target.value, f.sl.step < 1 ? 1 : 0)} ${f.sl.unit}`; const h = e.target.closest('.flt').querySelector('.fh'); if (!h.querySelector('b')) drawFaults(); };
  $('#fNone').onclick = () => repair(Object.keys(active)); $('#toFaults').onclick = () => $('#faults').scrollIntoView({ behavior: 'smooth', block: 'start' });
  // "Předvést": only the key, the pedals and the gear lever are worked, the rest is calculated
  function startDemo(f) {
    const v = valOf(f); if (f.late) { delete active[f.id]; car.camLag = 0; refault(null); } else setFault(f, v);
    for (const q of PLUG) q.reset?.(); const list = typeof f.demo === 'function' ? f.demo(v) : f.demo;
    if (f.stop) car.stop(); if (!rate) setRate(1); gasSet(0); car.brake = 0; car.autoShift = false; if (!list.some(q => q[1] === 'drive')) { car.setGear(0); car.v = car.ww = 0; }
    demo = { f, v, list, t0: car.t, i: 0, cruise: 0, I: .15 };
  }
  function runDemo(dt) {
    const d = demo; if (!d) return; const q = d.list[d.i];
    if (q && car.t - d.t0 >= q[0]) {
      d.i++; const x = q[2];
      if (q[1] === 'start') { if (!car.running) car.start(); } if (q[1] === 'run') { if (!car.running) car.start(); } if (q[1] === 'gas') { gasSet(x); d.cruise = 0; } if (q[1] === 'gear') car.setGear(x);
      if (q[1] === 'brake') { car.brake = x; if (x) { d.cruise = 0; gasSet(0); } } if (q[1] === 'set') for (const p of PLUG) p.set?.(x);
      if (q[1] === 'fault') { setFault(d.f, d.v); drawFaults(); }
      if (q[1] === 'drive') { car.gear = car.wantGear = x[0]; car.shift = 1; car.v = x[1] / 3.6; car.ww = car.v / G.wheel; car.w = car.ww * car.ratio(); }
      if (q[1] === 'cruise') d.cruise = x;
    }
    if (d.cruise) { const e = d.cruise - car.kmh; d.I = clamp(d.I + e * dt * .01, 0, .6); gasSet(clamp(d.I + e * .03, 0, 1)); } else if (d.i >= d.list.length) demo = null;
  }
  for (const i of ['#gas', '#brake', '#gasR', '#gears', '#key', '#floor']) $(i).addEventListener('pointerdown', () => { demo = null; for (const q of PLUG) q.stop?.(); }, true);

  // ------------------------------------------------------------------ clicking a part
  const ray = new THREE.Raycaster(), mouse = new THREE.Vector2(); let sel = null, glow = null, down = null;
  const info = p => { for (const r of PARTS) { const m = p.name.match(r[0]); if (m) return { t: r[1].replace('$1', m[1]), d: r[2], f: r[3], s: r[4], m, bad: FAULTS.find(q => q[0].test(p.name))?.[1] }; } const q = PLAIN.find(r => r[0].test(p.name)), w = p.name.match(/_(FL|FR|RL|RR|left|right|L|R)(?=_|$)/), W = { FL: ', vlevo vpředu', FR: ', vpravo vpředu', RL: ', vlevo vzadu', RR: ', vpravo vzadu', left: ', vlevo', right: ', vpravo', L: ', vlevo', R: ', vpravo' };
    return { t: (q ? q[1] : 'Drobný díl') + (w ? W[w[1]] : ''), d: `${q ? q[2] + ' ' : ''}Patří do systému: ${SYSTEM[p.sys] || p.sys}.`, f: null, s: 'V této simulaci nemá vlastní výpočet.', bad: FAULTS.find(q => q[0].test(p.name))?.[1] }; };
  // own ray test: first the boxes of all parts, then triangles only of the parts that were hit
  const inv = new THREE.Matrix4(), lr = new THREE.Ray(), bx = new THREE.Box3(), A3 = v3(), B3 = v3(), C3 = v3(), H3 = v3();
  function hit(e) {
    const b = renderer.domElement.getBoundingClientRect(); mouse.set((e.clientX - b.left) / b.width * 2 - 1, 1 - (e.clientY - b.top) / b.height * 2); ray.setFromCamera(mouse, cam);
    let best = null;
    for (const mesh of pick) {
      const o = op[mesh.userData.kind]; if (!mesh.visible || o < .05) continue;
      const rank = o > .5 ? 0 : mesh.userData.kind === 'case' ? 1 : 2; if (best && rank > best.rank) continue;
      lr.copy(ray.ray).applyMatrix4(inv.copy(mesh.matrixWorld).invert());
      const P = mesh.geometry.attributes.position.array, I = mesh.geometry.index.array;
      for (const p of mesh.userData.list) {
        bx.min.fromArray(p.lo); bx.max.set(p.lo[0] + p.size[0], p.lo[1] + p.size[1], p.lo[2] + p.size[2]);
        if (!lr.intersectBox(bx, H3)) continue;
        for (let i = p.f0 * 3, n2 = i + p.inn; i < n2; i += 3) {
          if (I[i] === I[i + 1]) continue;
          A3.fromArray(P, I[i] * 3); B3.fromArray(P, I[i + 1] * 3); C3.fromArray(P, I[i + 2] * 3);
          if (!lr.intersectTriangle(A3, B3, C3, false, H3)) continue;
          const d = H3.distanceTo(lr.origin); if (!best || rank < best.rank || d < best.d) best = { p, o: mesh, d, rank };
        }
      }
    }
    return best;
  }
  const drop = () => { if (glow) { glow.parent.remove(glow); glow.geometry.dispose(); glow = null; } sel = null; $('#part').hidden = true; };
  function choose(h) {
    drop(); if (!h || !h.p) return; const f0 = h.p.f0; sel = info(h.p); glow = new THREE.Mesh(geometry([h.p], false), new THREE.MeshBasicMaterial({ color: 0x35e0b0, transparent: true, opacity: .55, depthTest: false })); h.p.f0 = f0; glow.renderOrder = 8; h.o.parent.add(glow);
    $('#part').hidden = false; $('#pName').textContent = sel.t; $('#pText').textContent = sel.d; $('#pSrc').textContent = sel.s; $('#pBad').hidden = !sel.bad; $('#pBad').innerHTML = sel.bad ? '<b>Co se tu kazí:</b> ' + sel.bad : ''; $('#live').textContent = sel.f ? sel.f(car, sel.m) : ''; if (innerWidth > 820) $('aside').scrollTop = 0;
  }
  $('#pClose').onclick = drop;
  const el = renderer.domElement, tag = $('#tag'); let hv = 0;
  el.addEventListener('pointerdown', e => { down = [e.clientX, e.clientY]; fly = null; tag.style.display = 'none'; });
  el.addEventListener('pointerup', e => { if (down && Math.hypot(e.clientX - down[0], e.clientY - down[1]) < 6) choose(hit(e)); down = null; });
  el.addEventListener('pointermove', e => { if (e.pointerType !== 'mouse' || down || performance.now() - hv < 90) return; hv = performance.now(); const h = hit(e); tag.style.display = h && h.p ? 'block' : 'none'; if (h && h.p) { tag.textContent = info(h.p).t; const b = stage.getBoundingClientRect(), x = e.clientX - b.left; tag.style.left = Math.min(x + 14, b.width - 200) + 'px'; tag.style.top = e.clientY - b.top + 16 + 'px'; } });
  el.addEventListener('pointerleave', () => tag.style.display = 'none');

  // ------------------------------------------------------------------ dials, charts, texts
  const fit = c => { const r = Math.min(devicePixelRatio, 2), w = c.clientWidth, h = c.clientHeight; if (c.width !== Math.round(w * r) || c.height !== Math.round(h * r)) { c.width = w * r; c.height = h * r; } const x = c.getContext('2d'); x.setTransform(r, 0, 0, r, 0, 0); x.clearRect(0, 0, w, h); return [x, w, h]; };
  function dial(x, cx, cy, R, val, max, step, lab, unit, a0, a1, flat) {
    const g = x.createLinearGradient(cx - R, cy - R, cx + R, cy + R); g.addColorStop(0, '#3b3f40'); g.addColorStop(1, '#1b1d1e');
    x.fillStyle = g; x.beginPath(); x.arc(cx, cy, R, 0, 7); x.fill(); x.fillStyle = '#0c0c0d'; x.beginPath(); x.arc(cx, cy, R * .91, 0, 7); x.fill();
    if (max) {
      x.strokeStyle = x.fillStyle = '#f0efec'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.font = `500 ${R * .165}px Barlow,sans-serif`;
      const N = max / step * 2; for (let i = 0; i <= N; i++) { const a = a0 + (a1 - a0) * i / N, b = i % 2; x.lineWidth = b ? 1 : 1.8; x.beginPath(); x.moveTo(cx + Math.cos(a) * R * .85, cy + Math.sin(a) * R * .85); x.lineTo(cx + Math.cos(a) * R * (b ? .79 : .75), cy + Math.sin(a) * R * (b ? .79 : .75)); x.stroke(); if (!b && lab(i / 2 * step) !== '') x.fillText(lab(i / 2 * step), cx + Math.cos(a) * R * .59, cy + Math.sin(a) * R * .59); }
      x.font = `${R * .15}px Barlow,sans-serif`; x.fillText(unit, cx, cy - R * .28);
      const a = a0 + (a1 - a0) * clamp(val / max, 0, 1.03); x.strokeStyle = '#ff7a1a'; x.lineWidth = R * .05; x.lineCap = 'round'; x.beginPath(); x.moveTo(cx - Math.cos(a) * R * .15, cy - Math.sin(a) * R * .15); x.lineTo(cx + Math.cos(a) * R * .77, cy + Math.sin(a) * R * .77); x.stroke(); x.fillStyle = '#48484a'; x.beginPath(); x.arc(cx, cy, R * .12, 0, 7); x.fill();
    }
  }
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  let nR = 0, nV = 0;
  function dash() {
    const [x, w, h] = fit($('#dash')), R = h * .47, r = h * .27;
    nR += ((car.tach || 0) - nR) * .3; nV += (Math.abs(car.kmh) - nV) * .3;
    x.fillStyle = '#0a0b0b'; x.beginPath(); x.roundRect(0, 0, w, h, 16); x.fill();
    dial(x, R + 6, h / 2, R, nV, 200, 20, v => v % 40 ? '' : v, 'km/h', PI * .75, PI * 2.25);
    dial(x, w - R - 6, h / 2, R, nR / 1000, 8, 1, v => v, '×1000/min', PI * .75, PI * 2.25);
    dial(x, w / 2, r + 4, r, clamp(car.cool - 273 - 50, 0, 80), 80, 40, v => v + 50, '°C', PI * .85, PI * 2.15);
    x.fillStyle = '#0e2b22'; x.beginPath(); x.roundRect(w / 2 - r * 1.05, h * .64, r * 2.1, h * .3, 5); x.fill(); x.fillStyle = '#7dffcf'; x.textAlign = 'center'; x.textBaseline = 'middle';
    x.font = `600 ${h * .16}px "Barlow Semi Condensed",sans-serif`; x.fillText(car.shift < 1 ? '…' : car.gear < 0 ? 'R' : car.gear || 'N', w / 2, h * .73); x.font = `500 ${h * .1}px "Barlow Semi Condensed",sans-serif`; x.fillText(`${n(car.V, 1)} V`, w / 2, h * .87);
    const L = [[car.key && (!car.running || !car.cond.alternator), '#ff4b33'], [car.ecu && !car.running, '#ffb02e'], [car.key && car.hand, '#ff4b33'], [car.flash, '#35e07a']]; L.forEach(([o, c], i) => { const X = w / 2 + (i % 2 ? 1 : -1) * r * .8, Y = i > 1 ? h * .87 : h * .73; x.fillStyle = '#26292a'; x.beginPath(); x.arc(X, Y, 3.5, 0, 7); x.fill(); if (!o) return; x.globalAlpha = clamp((car.V - 3) / 7, .15, 1); x.fillStyle = c; x.beginPath(); x.arc(X, Y, 3.5, 0, 7); x.fill(); x.globalAlpha = 1; });
  }
  const scopeD = car.cyl.map(() => new Float32Array(361).fill(NaN)), hist = [];
  let top = 20;
  function scope() {
    const [x, w, h] = fit($('#scope')), L = 34, B = h - 22; let mx = 8; scopeD.forEach(d => d.forEach(v => { if (v > mx) mx = v; })); { const T = Math.max(10, Math.ceil(mx / 10) * 10); top = T > top ? T : top + (T - top) * .1; }
    x.font = '13px Barlow,sans-serif'; x.fillStyle = '#9c9c9c'; x.strokeStyle = '#303030'; x.lineWidth = 1; x.textAlign = 'right'; x.textBaseline = 'middle';
    const st = top > 50 ? 20 : top > 24 ? 10 : 5; for (let v = 0; v <= top; v += st) { const y = B - v / top * (B - 8); x.beginPath(); x.moveTo(L, y); x.lineTo(w, y); x.stroke(); x.fillText(v, L - 6, y); }
    x.textAlign = 'center'; [0, 180, 360, 540, 720].forEach((d, i) => x.fillText(d + '°', clamp(L + d / 720 * (w - L), L + 8, w - 14), h - 8));
    const now = (car.th * 180 / PI % 720 + 720) % 720;
    scopeD.forEach((d, c) => { x.strokeStyle = ccol[c]; x.lineWidth = 2; x.beginPath(); let up = 1; for (let i = 0; i <= 360; i++) { if (isNaN(d[i])) { up = 1; continue; } const X = L + i / 360 * (w - L), Y = B - d[i] / top * (B - 8); up ? x.moveTo(X, Y) : x.lineTo(X, Y); up = 0; } x.stroke(); });
    x.strokeStyle = '#f4f2ef'; x.lineWidth = 1; const X = L + now / 720 * (w - L); x.beginPath(); x.moveTo(X, 4); x.lineTo(X, B); x.stroke();
  }
  const TR = [['Plyn', '%', 100, c => c.pedal * 100], ['Vzduch', 'kg/h', 260, c => c.maf * 3600], ['Tlak v sání', 'kPa', 105, c => c.map], ['Moment motoru', 'Nm', 125, c => c.tq, -40], ['Otáčky', '/min', 6500, c => c.rpm]];
  function trend() {
    const [x, w, h] = fit($('#trend')), H = h / TR.length; if (!hist.length) return; const tn = hist.at(-1)[0];
    TR.forEach((r, i) => { const y0 = i * H + 21, y1 = (i + 1) * H - 5, lo = r[4] || 0, Y = v => y1 - (clamp(v, lo, r[2]) - lo) / (r[2] - lo) * (y1 - y0); x.strokeStyle = '#383838'; x.lineWidth = 1; x.beginPath(); x.moveTo(0, Y(0)); x.lineTo(w, Y(0)); x.stroke(); x.font = '14px Barlow,sans-serif'; x.textBaseline = 'alphabetic'; x.fillStyle = '#b9b5af'; x.textAlign = 'left'; x.fillText(r[0], 0, i * H + 14); x.fillStyle = '#f4f2ef'; x.textAlign = 'right'; x.fillText(`${n(hist.at(-1)[i + 1])} ${r[1]}`, w, i * H + 14); x.strokeStyle = '#f4f2ef'; x.lineWidth = 1.8; x.beginPath(); hist.forEach((q, k) => { const X = w - (tn - q[0]) / 10 * w; k ? x.lineTo(X, Y(q[i + 1])) : x.moveTo(X, Y(q[i + 1])); }); x.stroke(); });
  }
  const UP = [['shift', v => v ? `Nejdřív se dořadil ${v}. stupeň a sepnula spojka` : 'Nejdřív se dokončilo vyřazení'], ['pedal', () => 'Pedál jde dolů a lanko táhne škrticí klapku'], ['move', () => 'Klapka se začala otevírat, čistě mechanicky'], ['dose', () => 'Jednotka viděla víc vzduchu a poslala dávku benzinu navíc'], ['fire', v => `Válec ${v.cyl} zapálil první silnější náplň, má ${n(v.air, 1)}× víc vzduchu`], ['map', v => `Sání se zaplnilo vzduchem na ${n(v)} kPa`], ['open', v => `Klapka je otevřená tak, jak chce noha: ${n(v)} %`], ['torque', v => `Motor táhne momentem ${n(v)} Nm`], ['wheels', v => `Přední kola tlačí auto silou ${n(v)} N`], ['speed', v => car.gear ? `Auto zrychlilo o první km/h, na ${n(v)}` : `Motor se roztočil na ${n(v)} ot./min`]];
  const DN = [['pedal', () => 'Pedál puštěn'], ['cut', v => `Vstřik vypnut při ${n(v)} ot./min, motor nebere palivo`], ['brake', v => `Motor začal brzdit, ${n(v)} Nm`], ['vacuum', v => `V sání vznikl podtlak, ${n(v)} kPa`], ['close', () => 'Klapka se zavřela, vzduch jde už jen přes ventil volnoběhu']];
  let shown = null, cnt = -1; const chain0 = () => { shown = null; cnt = -1; };
  function chain() {
    const c = car.chain; if (c === shown && (!c || c.items.length === cnt)) return;
    const S = !c || c.up ? UP : DN; $('#chT').textContent = c && !c.up ? 'Co se stalo po puštění plynu' : 'Co se stane po sešlápnutí';
    if (!c) { $('#chain').innerHTML = '<li class="wait"><b></b><span>Nastartuj a sešlápni plyn. Tady uvidíš, co se stalo a za kolik tisícin sekundy.</span></li>'; }
    else { const T = Object.fromEntries(S), rest = S.filter(s => !c.done[s[0]] && s[0] !== 'pedal' && !(s[0] === 'wheels' && !car.gear)); $('#chain').innerHTML = c.items.map((i, k) => `<li class="${k >= cnt || c !== shown ? 'new' : ''}"><b>${n(i.ms)} ms</b><span>${T[i.id](i.v)}</span></li>`).join('') + (car.t - c.t0 < 3 ? rest.map(() => '').join('') : ''); }
    shown = c; cnt = c ? c.items.length : 0;
  }
  $('#cyls').innerHTML = [1, 2, 3, 4].map(i => `<div><b><i style="background:${ccol[i - 1]}"></i>${i}</b><span id="cy${i}"></span></div>`).join('');
  const VALS = [['Moment motoru', c => n(c.tq) + ' Nm'], ['Výkon', c => n(c.tq * c.w / 1000, 1) + ' kW'], ['Tlak v sání', c => n(c.map) + ' kPa'], ['Škrticí klapka', c => n(c.thr, 1) + ' %'], ['Vzduch podle váhy vzduchu', c => n(c.maf * 3600, 1) + ' kg/h'], ['Ventil volnoběhu', c => n(c.steps) + ' kroků z 255'], ['Tlak benzinu', c => n(c.railP, 2) + ' bar'], ['Doba vstřiku', c => c.cut || !c.running && !c.cranking ? 'vypnuto' : n(c.inj, 1) + ' ms'], ['Předstih zážehu', c => n(c.adv, 1) + '°'], ['Spotřeba', c => c.kmh > 8 && car.gear ? n(c.fuelRate / .745 / c.v * 1e5, 1) + ' l/100 km' : n(c.fuelRate / .745 * 3600, 1) + ' l/h'], ['Palivo podle lambda sondy', c => c.closed ? (c.trim > 0 ? '+' : '') + n(c.trim * 100, 1) + ' %' : 'neřídí se'], ['Přední lambda sonda', c => n(c.lamS, 2) + ' V'], ['Spaliny ve svodech', c => n(c.Te - 273) + ' °C'], ['Katalyzátor', c => n(c.Tcat - 273) + ' °C'], ['Spaliny před katalyzátorem', c => n(c.Tin - 273) + ' °C'], ['Napětí', c => n(c.V, 1) + ' V'], ['Baterie', c => (c.I.bat > 0 ? '+' : '') + n(c.I.bat || 0) + ' A'], ['Chladicí kapalina', c => n(c.cool - 273) + ' °C'], ['Tah předních kol', c => n(c.Fx || 0) + ' N'], ['Tlak oleje', c => n(c.oilP, 1) + ' bar'], ['Plyny kolem pístů', c => n(c.blow * 6e4 / 1.1, 1) + ' l/min'], ['Páry z nádrže ve filtru', c => n(c.can * 100) + ' %'], ['Otřes: zdvih předku a zadku', c => `${n((c.wh[0].u + c.wh[1].u) * 500)} a ${n((c.wh[2].u + c.wh[3].u) * 500)} mm`]];
  $('#vals').innerHTML = VALS.map((v, i) => `<tr><td>${v[0]}</td><td id="v${i}"></td></tr>`).join('');
  function texts() {
    VALS.forEach((v, i) => $('#v' + i).textContent = v[1](car)); car.cyl.forEach((c, i) => $('#cy' + (i + 1)).textContent = `${phase(c).split(' (')[0]} ${n(c.p / 1e5, c.p < 1e6 ? 1 : 0)} bar`);
    if (openF && openF in active) { const e = $('#fList .fl'); if (e) e.textContent = FL.find(f => f.id === openF).live(car); }
    for (const q of PLUG) q.texts?.(CTX);
    if (sel && sel.f) $('#live').textContent = sel.f(car, sel.m);
    const k = $('#key'); k.textContent = car.cranking ? 'Startuje' : car.running ? 'Vypnout motor' : car.key ? 'Zhasl, nastartovat' : 'Nastartovat'; k.setAttribute('aria-pressed', !!(car.running || car.cranking));
    document.querySelectorAll('#gears button').forEach(b => b.setAttribute('aria-pressed', b.dataset.g === 'a' ? !!car.autoShift : +b.dataset.g === car.wantGear)); chain();
  }

  // ------------------------------------------------------------------ main loop
  const size = () => { const w = stage.clientWidth, h = stage.clientHeight; renderer.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix(); pm.uniforms.h.value = h * renderer.getPixelRatio(); };
  new ResizeObserver(() => { const a = cam.aspect; size(); if (Math.abs(a - cam.aspect) > .25) view(vNow, true); }).observe(stage); size();
  const spk = car.cyl.map(() => -1), dose = car.cyl.map(() => 0); for (let i = 0; i < 4; i++) pulse['spark' + i] = pulse['inj' + i] = 9; pulse.pedal = 9;
  let last = performance.now(), fr = 0, fu = 0, lp = 0;
  function sim(dt) {
    const N = Math.max(1, Math.ceil(car.w * dt / (4 * PI / 180)));     // look at the state at least every 4 degrees
    for (let i = 0; i < N; i++) {
      const f = car.fuelUsed; car.step(dt / N); for (const q of PLUG) q.step?.(car, dt / N); fu += car.fuelUsed - f;
      const d = (car.th * 180 / PI % 720 + 720) % 720 / 2 | 0;
      car.cyl.forEach((c, k) => {
        const a = scopeD[k]; let j = c.sd ?? d; while (j !== d) { j = (j + 1) % 360; a[j] = c.p / 1e5; } c.sd = d; a[360] = a[0];
        if (c.spark > spk[k]) { if (car.ecu && car.tach && car.cond.spark[k] && c.spark > 0) { pulse['spark' + k] = 0; pulse['spark' + [3, 2, 1, 0][k]] = Math.min(pulse['spark' + [3, 2, 1, 0][k]], .1); } spk[k] = c.spark; } if (c.spark < spk[k]) spk[k] = c.spark;
        if (c.injT > 0) pulse['inj' + k] = 0;
      });
    }
    car.fuelRate += (fu / Math.max(dt, 1e-9) - car.fuelRate) * Math.min(1, dt * 5); fu = 0;
    if (!hist.length || car.t - hist.at(-1)[0] > .02 || car.t < hist.at(-1)[0]) { hist.push([car.t, ...TR.map(r => r[3](car))]); while (hist[0][0] < car.t - 10) hist.shift(); }
  }
  function frame(now) { requestAnimationFrame(frame); const real = Math.min(.05, (now - last) / 1000); last = now; tick(real); }
  function tick(real) {
    const dt = real * rate;
    for (const k in pulse) pulse[k] += real; if (Math.abs(car.pedal - lp) > .01) { pulse.pedal = 0; lp = car.pedal; }
    runDemo(dt); if (dt > 0) sim(dt);
    if (fly) { fly.t = Math.min(1, fly.t + real / .9); const e = fly.t * fly.t * (3 - 2 * fly.t); cam.position.lerpVectors(fly.a, fly.Q, e); orbit.target.lerpVectors(fly.b, fly.B, e); cam.fov = fly.fov + (fovTo - fly.fov) * e; cam.updateProjectionMatrix(); if (fly.t === 1) fly = null; }
    pose(dt, real); drawFlows(dt, real); orbit.update(); renderer.render(scene, cam); dash();
    if (++fr % 3 === 0) scope(); if (fr % 6 === 0) { texts(); trend(); }
  }
  for (const q of PLUG) q.init?.(CTX); refault(null); drawFaults(); setRate(1); view(0, true); texts(); pose(0, 0); $('#load').remove();
  window.LADA = { plug: PLUG[0], get car() { return car; }, view, setRate, gasSet, sim, tick, info, parts, op, renderer, pick, movers, opn, active, startDemo, setFault, repair, drawFaults, FL };
  requestAnimationFrame(frame);
})();

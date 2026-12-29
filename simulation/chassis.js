/* Page side of systems.js: moves brakes, steering and suspension in the 3D model, draws brake fluid and lamps, and holds the controls
   "Volant, brzdy a silnice" and the timed tests. The numbers come from systems.js; places of joints from KIN.mech (simulation/MECHANISMS.json). */
'use strict';
(() => {
  const $ = s => document.querySelector(s), S = CarSys, C = S.C, G = CarSim.G, W4 = ['FL', 'FR', 'RL', 'RR'], DEG = Math.PI / 180, clamp = (x, a, b) => x < a ? a : x > b ? b : x, n = window.fmt;
  const SPINS = /^(Tyre|Wheel_(rim|bolts)|Brake_(disc|drum)|Hub_|Flange_hub|Outer_joint|Driveshaft)_/;      // turn with the wheel, page.js does it; here only the axle that carries them
  let T, ctx, mech = null, M = {}, W = {}, want = {}, test = null, result = {}, lamps = [], seen = 0, sweep = [0, 0];
  const v3 = a => new T.Vector3(...a), I4 = () => new T.Matrix4();
  const turn = (p, a, ang) => I4().makeTranslation(...p).multiply(I4().makeRotationAxis(v3(a).normalize(), ang)).multiply(I4().makeTranslation(-p[0], -p[1], -p[2]));
  const shift = (a, d) => I4().makeTranslation(a[0] * d, a[1] * d, a[2] * d);
  /* a part drawn between a and b, moved so that it lies between a2 and b2; stretched along its length when long is set */
  function between(a, b, a2, b2, long) {
    const d = b.clone().sub(a), e = b2.clone().sub(a2), L = d.length(), k = long ? e.length() / L : 1; d.normalize(); e.normalize();
    const m = I4().makeTranslation(a2.x, a2.y, a2.z).multiply(I4().makeRotationFromQuaternion(new T.Quaternion().setFromUnitVectors(d, e)));
    if (long) { const q = k - 1, s = I4(); s.set(1 + q * d.x * d.x, q * d.x * d.y, q * d.x * d.z, 0, q * d.x * d.y, 1 + q * d.y * d.y, q * d.y * d.z, 0, q * d.x * d.z, q * d.y * d.z, 1 + q * d.z * d.z, 0, 0, 0, 0, 1); m.multiply(s); }
    return m.multiply(I4().makeTranslation(-a.x, -a.y, -a.z));
  }
  const travel = [0, 0, 0, 0]; let push = 0, hand = 0;
  // how far or by what angle each mover has moved; ctx.car holds the state
  const DRIVE = {
    column_shaft: c => c.sw, pinion: c => joint(c)[0], intermediate_shaft: c => joint(c)[0], rack: () => rackY(), handbrake_lever: () => -26 * DEG * hand, handbrake_equaliser: () => 0.026 * Math.sin(26 * DEG * hand),
    brake_pedal: () => -12 * DEG * push, regulator_lever: () => clamp(90 * travel[2], -0.8, 5) * DEG, regulator_piston: c => c.regShut ? 0.002 * clamp((c.pMC - c.regOpen) / 5e5, 0.3, 1) : 0,
    booster_plunger: () => plunger(), booster_body: () => body(), master_rear: () => body(), master_front: () => body() / 2,
    rear_beam: () => Math.asin(clamp((travel[2] + travel[3]) / 2 / 0.492, -0.5, 0.5)), arm_L: () => Math.asin(clamp(travel[2] / 0.492, -0.5, 0.5)), arm_R: () => Math.asin(clamp(travel[3] / 0.492, -0.5, 0.5)),
    anti_roll_bar: () => { const b = M.bar_link_FL; if (!b) return 0; const q = s => v3(M['bar_link_' + s].a).applyMatrix4(at('arm_front_' + s)).z - M['bar_link_' + s].a[2]; return -Math.asin(clamp((q('FL') + q('FR')) / 2 / 0.38, -0.5, 0.5)); },
  };
  for (const s of ['RL', 'RR']) {
    const p = () => clamp(ctx.car.wh[W4.indexOf(s)].p / 2e5, 0, 1), deg = () => Math.min(0.28 * p() + 0.2 * hand, 0.28) * DEG;
    DRIVE['shoe_front_' + s] = deg; DRIVE['shoe_rear_' + s] = () => -deg(); DRIVE['wheel_piston_front_' + s] = DRIVE['wheel_piston_rear_' + s] = () => 0.16 * Math.tan(0.28 * DEG * p());
    DRIVE['drum_lever_' + s] = () => -8 * DEG * hand; DRIVE['drum_strut_' + s] = () => 0.00046 * hand;
  }
  // --- oil, petrol, starter, wipers, heater
  const FORK = 14.74 * DEG, fork = () => 2 * FORK * relay; let relay = 0, starter = 0, fan = 0, rotor = 0;
  const curve = (t, x) => { let i = 1; while (i < t.length - 1 && t[i][0] < x) i++; const [a, b] = [t[i - 1], t[i]]; return a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]); }, phase = c => c.wipA / 2 / Math.PI;
  Object.assign(DRIVE, {
    oil_valve: c => 0.012 * clamp(c.oilBy * 2, 0, 1), oil_filter_bypass: c => clamp((c.oilDp - 1) * 0.003, 0, 0.004), fuel_pump_rotor: () => rotor, alternator: c => c.th * M.alternator.ratio, regulator_valve: c => Math.min(0.0014, DRIVE.regulator_piston(c)),
    starter_plunger: () => 0.0212 * (Math.tan(FORK) - Math.tan(FORK - fork())), starter_contact: () => 0.003 * clamp((relay - 0.75) / 0.25, 0, 1), starter_fork: fork, starter_drive: () => 0.01 - 0.038 * Math.tan(FORK - fork()),
    starter_shaft: () => starter, starter_armature: () => starter * M.starter_armature.ratio, wiper_crank: c => -c.wipA, wiper_armature: c => c.wipA * M.wiper_armature.ratio, blower: () => fan, heater_flap: c => -172 * DEG * c.heat,
    wiper_spindle_L: c => curve(M.wiper_spindle_L.table_phase_deg, phase(c)) * DEG, wiper_spindle_R: c => curve(M.wiper_spindle_R.table_phase_deg, phase(c)) * DEG,
  });
  for (const i of [1, 2, 3]) DRIVE['starter_planet_' + i] = () => starter * M['starter_planet_' + i].ratio;
  function machines(c, dt, real) {
    relay += ((c.cranking || c.sol ? 1 : 0) - relay) * Math.min(1, real * 25); if (c.cranking) starter = -129 / 9 * c.th + M.starter_drive.mesh_phase_deg * DEG;
    fan += c.key ? c.blower * 12 * dt : 0; rotor += c.pump ? 25 * dt : 0;                            // both far slower than they are
  }
  for (const s of ['FL', 'FR']) DRIVE['caliper_slide_' + s] = DRIVE['caliper_piston_' + s] = () => -0.0008 * (1 - clamp(ctx.car.wh[W4.indexOf(s)].p / 2e5, 0, 1));      // clearance drawn about five times larger than it is
  function plunger() { const r = M.brake_pushrod, p = M.brake_pedal; if (!r) return 0; const a = v3(r.a).applyMatrix4(turn(p.pivot, p.axis, DRIVE.brake_pedal())), L = v3(r.a).distanceTo(v3(r.b)); return a.x + Math.sqrt(L * L - (r.b[2] - a.z) ** 2 - (r.b[1] - a.y) ** 2) - r.b[0]; }
  const body = () => Math.max(0, plunger() - 0.0007 * Math.min(1, push * 4));
  function joint(c) {                                   // the universal joint makes the lower shaft run a little unevenly
    const q = M.intermediate_shaft; if (!q || !q.UD) return [c.sw];
    const U = v3(q.UD), D = v3(q.SHD), l = v3(q.cross_pin_lower), b = v3(q.cross_pin_upper).applyAxisAngle(U, c.sw), a = b.clone().cross(D).normalize(), e = D.clone().cross(l);
    let g = Math.atan2(a.dot(e), a.dot(l)); g += Math.PI * Math.round((c.sw - g) / Math.PI); return [g, l.clone().applyAxisAngle(D, g), b];
  }
  const rackY = () => M.rack ? -(M.rack.pitch_radius_m || C.rack / C.lock) * joint(ctx.car)[0] : -ctx.car.rack;
  // the rod lies across the engine bay; with the bonnet open it stands up and holds it. The rod of the model is too short for that, so it is drawn longer.
  const STAY = [[0.546, 0.456, 0.803], [0.566, -0.16, 0.814], [0.124, 0.406, 0.956]];
  function stay() {
    const o = ctx.KIN.open.Bonnet, t = o.at || 0, b = v3(STAY[1]); if (!t) return I4();
    const e = v3(STAY[2]).applyMatrix4(turn(o.pivot, [0, 1, 0], t * o.deg * DEG)), a = v3(STAY[0]); return between(a, b, a, b.clone().lerp(e, Math.min(1, t * 1.02)), true);
  }
  const at = k => k === 'stay' ? stay() : k && M[k] ? W[k] ||= world(k) : I4();
  function world(k) {
    const m = M[k], c = ctx.car, up = m.parent && M[m.parent] ? at(m.parent) : null, i = W4.indexOf(k.slice(-2)); let L;
    if (/^arm_front_/.test(k)) { const b = m.ball_joint, p = m.pivot, s = Math.sign(b[1]), r = Math.hypot(b[1] - p[1], b[2] - p[2]); L = turn(p, [1, 0, 0], s * (Math.asin(clamp((b[2] + travel[i] - p[2]) / r, -1, 1)) - Math.asin((b[2] - p[2]) / r))); }
    else if (/^upright_/.test(k)) { const b = v3(m.ball_joint), t = v3(m.top), b2 = b.clone().applyMatrix4(at('arm_front_' + W4[i])); L = I4().makeTranslation(b2.x, b2.y, b2.z).multiply(I4().makeRotationFromQuaternion(new T.Quaternion().setFromUnitVectors(b.clone().sub(t).normalize(), b2.clone().sub(t).normalize()))).multiply(I4().makeTranslation(-b.x, -b.y, -b.z)); }
    else if (/^steer_/.test(k)) L = turn(m.pivot, m.axis, steer(i, m));
    else if (k === 'cross') { const q = M.intermediate_shaft, [, a, b] = joint(c), l = v3(q.cross_pin_lower), u = v3(q.cross_pin_upper), f = (x, y) => I4().makeBasis(x, y, x.clone().cross(y)); L = I4().makeTranslation(...m.pivot).multiply(f(a, b)).multiply(f(l, u).invert()).multiply(I4().makeTranslation(-m.pivot[0], -m.pivot[1], -m.pivot[2])); }
    else if (k === 'regulator_shackle') { const p = v3(m.pin), q = p.clone().applyMatrix4(at('arm_L')).sub(p); L = I4().makeTranslation(q.x, q.y, q.z); }
    else if (k === 'brake_pushrod') { const a = v3(m.a), b = v3(m.b), a2 = a.clone().applyMatrix4(at('brake_pedal')); L = between(a, b, a2, b.clone().setX(b.x + plunger())); }
    else if (m.type === 'rotate') L = turn(m.pivot, m.axis, (DRIVE[k] || (() => 0))(c));
    else if (k === 'starter_drive') L = shift(m.axis, DRIVE[k](c)).multiply(turn(m.spin_pivot, m.spin_axis, starter));
    else if (m.type === 'slide') L = shift(m.axis, (DRIVE[k] || (() => 0))(c));
    else if (m.a && m.b) {
      const a = v3(m.a), b = v3(m.b), rel = up ? up.clone().invert() : null, go = (p, w) => { const q = p.clone(); if (w && M[w]) q.applyMatrix4(at(w)); if (w && rel) q.applyMatrix4(rel); return q; };
      let a2 = go(a, m.a_moves_with), b2 = go(b, m.b_moves_with); if (/^bar_link_/.test(k)) b2 = a2.clone().add(b).sub(a);
      L = between(a, b, a2, b2, m.type === 'stretch');
    } else L = I4();
    return up ? up.clone().multiply(L) : L;
  }
  /* angle of a front wheel so that the tie rod keeps its length, also when the wheel moves up and down */
  function steer(i, m) {
    const t = M['tie_rod_' + W4[i]]; if (!t) return ctx.car.dl[i];
    const j = v3(t.b), a = v3(t.a), L = j.distanceTo(a), up = at('upright_' + W4[i]), a2 = a.clone().setY(a.y + rackY()), f = x => j.clone().applyMatrix4(turn(m.pivot, m.axis, x)).applyMatrix4(up).distanceTo(a2) - L;
    let x = m.x || 0; for (let k = 0; k < 4; k++) { const y = f(x), e = (f(x + 1e-3) - y) / 1e-3; if (Math.abs(e) > 1e-6) x -= clamp(y / e, -0.2, 0.2); } return m.x = clamp(x, -0.75, 0.75);
  }
  // ------------------------------------------------------------------ controls
  const SEL = { slope: v => { ctx.car.amb.slope = +v; }, cargo: v => { ctx.car.cargo = +v; }, lamps: v => { ctx.car.lamps = +v; }, blink: v => { ctx.car.blink = +v; }, wip: v => { ctx.car.wip = +v; }, blower: v => { ctx.car.blower = +v; } };
  const steerTo = v => { ctx.car.steer = v; $('#steer').value = -v; }, handSet = v => { ctx.car.hand = v; $('#hand').setAttribute('aria-pressed', !!v); };
  function set(o) { for (const k in o) { if (k === 'hand') handSet(o[k]); else if (k === 'steer') steerTo(o[k]); else if (SEL[k]) { SEL[k](o[k]); $('#s_' + k).value = o[k]; } } }
  function stop() { if (test) { test.run?.stop(); test = null; ctx.gas(0); ctx.car.brake = 0; $('#test').textContent = 'Zkouška přerušena.'; } }
  function reset() { stop(); set({ slope: 0, cargo: 0, lamps: 0, blink: 0, wip: 0, blower: 0, hand: 0, steer: 0 }); ctx.car.lastStop = ctx.car.st = null; $('#heat').value = 50; ctx.car.heat = 0.5; }
  function begin(kind) { ctx.quit(); stop(); const c = ctx.car; set({ hand: 0, steer: 0, slope: 0 }); ctx.gas(0); c.brake = 0; c.autoShift = false; test = { kind, t: c.t }; c.v = c.ww = 0; c.setGear(0); if (!c.running) c.start(); $('#test').textContent = 'Připravuji se.'; }
  function step(c, dt) {
    for (let i = 0; i < 4; i++) { const q = c.wh[i], V = (i < 2 ? 0.38 : 0.12) * (1.6e-6 * Math.tanh(q.p / 3e5) + 0.5e-6 * q.p / 88e5); q.fl = (q.fl || 0) + ((V - (q.V0 ?? V)) / Math.max(dt, 1e-9) / 7e-6 - (q.fl || 0)) * Math.min(1, dt * 60); q.V0 = V; }
    // length of the last stop
    if (c.brake > 0.05 && c.v > 5 && !c.st) c.st = { v: c.kmh, x: c.x, t: c.t };
    if (c.st) { if (c.v < 0.05) { c.lastStop = { ok: 1, v: c.st.v, x: c.x - c.st.x, t: c.t - c.st.t }; c.st = null; } else if (c.brake < 0.05) { if (c.t - c.st.t > 3) c.lastStop = { ok: 0 }; c.st = null; } }
    if (test) trial(c);
  }
  function trial(c) {
    const q = test, el = $('#test'), done = s => { test = null; ctx.gas(0); c.brake = s ? 0.4 : 0; table(); el.textContent = s || 'Zkouška se nepovedla, motor zhasl.'; if (s) setTimeout(() => { if (ctx.car === c && !test) { c.brake = 0; c.setGear(0); } }, 9000); };
    if (!c.running) { if (c.t - q.t > 8) done(); return; } if (c.t - q.t < 2 && !q.run && !q.on) return;
    if (q.kind === 'stop') {
      if (!q.on) { q.on = 1; c.gear = c.wantGear = 4; c.shift = 1; c.v = 105 / 3.6; c.ww = c.v / G.wheel; c.w = c.ww * c.ratio(); q.x = null; c.lastStop = null; el.textContent = 'Auto jede 105 km/h, při stovce začne brzdit.'; return; }
      if (q.x === null) { if (c.kmh <= 100) { q.x = c.x; q.t0 = c.t; c.setGear(0); c.brake = 0.6; } return; }
      if (c.v < 0.05) { result.stop = c.x - q.x; done(`Ze 100 km/h zastavilo za ${n(result.stop, 1)} m a ${n(c.t - q.t0, 1)} s.`); } else if (c.t - q.t0 > 25) { result.stop = NaN; done('Ani za 25 sekund nezastavilo.'); } return;
    }
    if (!q.run) { q.run = S.launch(c, G, q.kind === 'brisk'); el.textContent = 'Rozjíždí se.'; }
    const r = q.run.step(); ctx.showGas(c.pedal); if (r === null) return; if (r) result[q.kind] = r; done(r ? `Na 100 km/h za ${n(r, 1)} s.` : '');
  }
  const table = () => { const f = (v, u) => v === undefined ? 'zatím nezkoušeno' : isFinite(v) ? n(v, 1) + u : 'nezastavilo'; $('#tests').innerHTML = [['Klidný rozjezd na 100', f(result.calm, ' s')], ['Ostrý rozjezd na 100', f(result.brisk, ' s')], ['Katalogy uvádějí', '12,5 a 14 s'], ['Zastavení ze 100', f(result.stop, ' m')]].map(r => `<tr><td>${r[0]}</td><td>${r[1]}</td></tr>`).join(''); };

  // ------------------------------------------------------------------ hooks that page.js calls
  const plug = {
    key(nm, KIN) {
      if (!plug.map) {
        mech = KIN.mech || null; M = mech || {}; plug.map = {};
        for (const k in M) for (const p of M[k].parts) if (!SPINS.test(p)) plug.map[p] = 'm:' + k;
        for (const p of KIN.mech ? ['upper', 'lower'] : []) { plug.map[`Spring_brake_shoe_${p}_RL`] = 'm:arm_L'; plug.map[`Spring_brake_shoe_${p}_RR`] = 'm:arm_R'; }      // stretch by less than a millimetre, drawn stiff
        if (!mech) { plug.map.Steering_wheel = 'm:column_shaft'; plug.map.Lever_handbrake = 'm:handbrake_lever'; M = { column_shaft: { type: 'rotate', pivot: [-1.02, 0.325, 0.93], axis: [-0.865, 0, 0.502] }, handbrake_lever: { type: 'rotate', pivot: [-1.5, 0, 0.44], axis: [0, 1, 0] } }; }
      }
      return nm === 'Bonnet_stay_rod' ? 'm:stay' : plug.map[nm] || null;
    },
    flows({ flow, box, P, J, rev }) {
      const o = i => ({ r: 0.0015, gap: 0.03, size: 1.1, lit: c => clamp(c.wh[i].p / 4e5, 0, 1) }), mc = box('Brake_master_cylinder').c, reg = box('Regulator_pressure_rear_brake').c;
      const line = (i, ...a) => flow('brk', J(...a), c => c.wh[i].fl || 0, o(i));
      line(0, [-0.07, mc[1], mc[2]], 'Brake_piping_FL', rev('Brake_hose_FL'), box('Piston_caliper_FL').c); line(1, [0, mc[1], mc[2]], 'Brake_piping_FR', rev('Brake_hose_FR'), box('Piston_caliper_FR').c);
      line(2, [0, mc[1], mc[2]], 'Brake_piping_rear_1', reg, 'Brake_piping_rear_L', 'Brake_hose_RL', 'Brake_piping_rear_L#1', box('Brake_wheel_cylinder_RL').c); line(3, [-0.07, mc[1], mc[2]], 'Brake_piping_rear_2', reg, 'Brake_piping_rear_R', 'Brake_hose_RR', 'Brake_piping_rear_R#1', box('Brake_wheel_cylinder_RR').c);
    },
    init(c) {
      ctx = c; T = c.THREE; c.root.matrixAutoUpdate = false;
      const tx = (() => { const k = document.createElement('canvas'); k.width = k.height = 64; const g = k.getContext('2d'), r = g.createRadialGradient(32, 32, 0, 32, 32, 32); r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(0.25, 'rgba(255,255,255,.75)'); r.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = r; g.fillRect(0, 0, 64, 64); return new T.CanvasTexture(k); })();
      const lamp = (part, p, color, size, on) => { const s = new T.Sprite(new T.SpriteMaterial({ map: tx, color, transparent: true, depthWrite: false, blending: T.AdditiveBlending, toneMapped: false })); s.position.set(...p); s.scale.setScalar(size); s.renderOrder = 10; const o = c.movers[c.keyOf(part)] || c.root; o.add(s); lamps.push([s, on, size]); };
      const mid = (b, x, y = 0.5, z = 0.5) => [x, b.lo[1] + (b.hi[1] - b.lo[1]) * y, b.lo[2] + (b.hi[2] - b.lo[2]) * z];
      for (const [s, k] of [['L', 1], ['R', 2]]) {
        const h = c.box('Headlamp_' + s), i = c.box('Indicator_front_' + s), r = c.box('Light_rear_' + s), e = c.box('Light_rear_inner_' + s), q = c.box('Side_repeater_indicator_' + s), out = s === 'L' ? 1 : 0, bl = c => c.flash && (c.blink === 3 || c.blink === k) ? 1 : 0;
        lamp('Headlamp_' + s, mid(h, h.hi[0] + 0.01), 0xfff1cf, 0.42, c => c.lamps > 1 && c.key ? c.lamps > 2 ? 1 : 0.65 : c.lamps ? 0.15 : 0);
        lamp('Indicator_front_' + s, mid(i, i.hi[0] - 0.02), 0xff9a1f, 0.24, bl); lamp('Side_repeater_indicator_' + s, [q.c[0], s === 'L' ? q.hi[1] + 0.01 : q.lo[1] - 0.01, q.c[2]], 0xff9a1f, 0.12, bl);
        lamp('Light_rear_' + s, mid(r, r.lo[0] - 0.005, out ? 0.62 : 0.38, 0.78), 0xff9a1f, 0.24, bl); lamp('Light_rear_' + s, mid(r, r.lo[0] - 0.005, 0.5, 0.3), 0xff2a18, 0.26, c => S.lamp.brake(c) ? 1 : c.lamps ? 0.25 : 0);
        lamp('Light_rear_inner_' + s, mid(e, e.lo[0] - 0.005), 0xffffff, 0.22, c => S.lamp.reverse(c) ? 0.9 : 0);
      }
      const t3 = c.box('Light_brake_third'); lamp('Light_brake_third', mid(t3, t3.lo[0] - 0.005), 0xff2a18, 0.24, c => S.lamp.brake(c) ? 1 : 0);
      $('#steer').oninput = e => { c.car.steer = -e.target.value; }; $('#straight').onclick = () => steerTo(0); $('#hand').onclick = () => handSet(c.car.hand ? 0 : 1);
      for (const k in SEL) $('#s_' + k).onchange = e => SEL[k](e.target.value);
      $('#bump').onclick = () => { const q = c.car; if (Math.abs(q.kmh) < 3) return c.say('Nejdřív se rozjeď, aspoň krokem.'); q.bumpX = q.x + Math.max(1.5, q.v * 0.8); };
      $('#heat').oninput = e => { c.car.heat = e.target.value / 100; };
      $('#tCalm').onclick = () => begin('calm'); $('#tBrisk').onclick = () => begin('brisk'); $('#tStop').onclick = () => begin('stop'); $('#tEnd').onclick = stop; table();
      addEventListener('keydown', e => { if (e.target.closest('input,select,button,summary') || e.repeat) return; if (e.key === 'ArrowLeft') steerTo(1); if (e.key === 'ArrowRight') steerTo(-1); }); addEventListener('keyup', e => { if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') steerTo(0); });
    },
    step, stop, reset, set,
    pose(q, dt, real) {
      const c = q.car, f = Math.min(1, real * 18), r0 = (G.mass * C.cgF) / C.base, sF = (c.Nf - (G.mass - r0) * 9.81 / 2) / C.k[0], sR = (c.Nr - r0 * 9.81 / 2) / C.k[1];
      push += (clamp(c.brake * 0.55 + c.stroke / C.stroke * 0.6, 0, 1) - push) * f; hand = c.handA;
      let zf = c.zb + c.pit * C.cgF - sF, zr = c.zb - c.pit * C.cgR - sR; const up = i => c.wh[i].zw - (i < 2 ? zf : zr) - c.rol * S.Y[i];
      zf += Math.max(0, up(0) - 0.03, up(1) - 0.03); zr += Math.max(0, up(2) - 0.02, up(3) - 0.02); const pit = (zf - zr) / C.base;      // the model has no more room above the wheels: the body is drawn a little higher, the calculation does not change
      for (let i = 0; i < 4; i++) travel[i] = clamp(up(i), -0.06, 0.03);
      q.root.matrix.makeTranslation(0, 0, zf).multiply(I4().makeRotationY(-pit)).multiply(I4().makeRotationX(c.rol));
      W = {}; if (mech) machines(c, dt, real);
      for (const k in q.movers) if (k.startsWith('m:')) q.movers[k].matrix.copy(at(k.slice(2)));
      for (let i = 0; i < 4; i++) { const o = q.movers['wh' + W4[i]], s = i < 2 ? 1 - 2 * i : 0; if (o) o.matrix.premultiply(mech ? at(i < 2 ? 'steer_' + W4[i] : 'arm_' + 'LR'[i - 2]) : i < 2 ? I4().makeTranslation(0, 0, travel[i]).multiply(turn([0, s * C.king, 0], [0, 0, 1], c.dl[i])) : I4().makeTranslation(0, 0, travel[i])); }
      for (const [s, i] of [['left', 0], ['right', 1]]) { const o = q.movers['shaft' + s], m = M['driveshaft_' + W4[i]]; if (o && m) o.matrix.premultiply(at('driveshaft_' + W4[i])); }
      for (const [s, on, z] of lamps) { const v = q.op.body < 0.03 ? 0 : on(c) * clamp((c.V - 4) / 8, 0, 1); s.visible = v > 0.02; s.material.opacity = v; s.scale.setScalar(z * (0.7 + 0.3 * v)); }
      if (c.locked && c.locked !== seen) q.say(`${c.locked & 3 ? 'Přední' : 'Zadní'} kolo se zablokovalo a smýká se. Auto nemá ABS.`); seen = c.locked;
    },
    /* compares the movers with the points that Blender calculated: LADA.plug.check(await (await fetch('MECHANISMS.json')).json()) -> [mover, metres off] */
    check(J) {
      const keep = ctx, s = J.test.state, p = { p: 9e6 }, out = []; push = s.brake; hand = s.hand; travel.splice(0, 4, s.FL, s.FR, s.RL, s.RR); relay = s.start; starter = 0;
      ctx = { car: { sw: s.steer * DEG, wh: [p, p, p, p], pMC: 9e6, regOpen: 2e6, regShut: 1, wipA: s.wipe * 2 * Math.PI, heat: s.flap, oilBy: 0, oilDp: 0, th: 0 } }; for (const k in M) delete M[k].x; for (let i = 0; i < 6; i++) W = {}, at('steer_FL'), at('steer_FR'); W = {};
      for (const k in J.test.points) { const q = J.test.points[k]; if (M[k]) out.push([k, +v3(q.from).applyMatrix4(at(k)).distanceTo(v3(q.to)).toFixed(5)]); } ctx = keep; W = {}; return out.sort((a, b) => b[1] - a[1]);
    },
    texts(q) {
      const c = q.car, a = Math.round(c.sw / 2 / Math.PI * 360); $('#steerV').textContent = Math.abs(a) < 3 ? 'Volant rovně' : `Volant ${n(Math.abs(a))}° ${a > 0 ? 'vlevo' : 'vpravo'}, na věnci ${n(c.swT)} N`;
      const s = c.lastStop; $('#brV').textContent = c.pMC > 2e5 ? `Vpředu ${n(c.wh[0].p / 1e5)} bar, vzadu ${n(c.wh[2].p / 1e5)} bar${c.soft ? ', pedál je na podlaze' : ''}` : s && s.ok ? `Poslední zastavení: ze ${n(s.v)} km/h za ${n(s.x, 1)} m` : 'Brzdy jsou bez tlaku';
      $('#heatV').textContent = c.blower && !c.key ? 'Větrák běží jen se zapnutým klíčkem' : c.blower ? `Z topení jde vzduch ${n(c.Tout - 273)} °C, ${n(c.Qheat / 1000, 1)} kW` : 'Větrák topení stojí';
      if (test && test.run?.t) $('#test').textContent = `Rozjíždí se: ${n(test.run.t, 1)} s, ${n(c.kmh)} km/h`;
    },
  };
  (window.PLUGINS ||= []).push(plug);
})();

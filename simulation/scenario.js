/* Whole-car check: cold start, warm idle, full throttle, 0-100 km/h, cruising, overrun, reverse.  node simulation/scenario.js [name] */
const { CarSim } = require('./engine.js');
const f = (c) => `t ${c.t.toFixed(2)} rpm ${c.rpm.toFixed(0)} map ${c.map.toFixed(0)} thr ${c.thr.toFixed(1)} step ${c.steps.toFixed(0)} air ${(c.maf * 3600).toFixed(1)} kg/h v ${c.kmh.toFixed(0)} g${c.gear} M ${c.tq.toFixed(0)} V ${c.V.toFixed(2)} Ib ${c.I.bat?.toFixed(0)} inj ${c.inj.toFixed(1)} rail ${c.railP.toFixed(2)} adv ${c.adv.toFixed(1)} clt ${(c.cool - 273).toFixed(0)} trim ${(c.trim * 100).toFixed(1)} lam ${c.cyl.map(q => (q.lam || 0).toFixed(2)).join('/')} res ${(c.cyl[0].res * 100 || 0).toFixed(0)}% cat ${(c.Tcat - 273).toFixed(0)}`;
const run = (c, s, n = 1, fn) => { for (let i = 0; i < n; i++) { for (let k = 0; k < 20; k++) { fn && fn(c); c.step(s / n / 20); } console.log(f(c)); } };
const warm = () => { const c = new CarSim.Car(); c.start(); while (c.t < 3) c.step(0.02); return c; };
const S = {
  cold() { const c = new CarSim.Car({ warm: false }); c.key = 1; run(c, 1); c.start(); run(c, 2, 8); run(c, 120, 12); },
  idle() { const c = new CarSim.Car(); c.start(); run(c, 1, 5); run(c, 12, 12); c.pedal = 1; run(c, 1, 3); c.pedal = 0; run(c, 9, 12); },
  accel() { const c = warm(); c.autoShift = true; c.setGear(1); run(c, 1); c.pedal = 1; let t0 = c.t, d = 0; while (c.kmh < 100 && c.t < t0 + 40) { c.step(0.02); if (c.t - t0 > d) { d += 1; console.log(f(c)); } } console.log('0-100 km/h, changing gear at 5500', (c.t - t0).toFixed(1), 's'); },
  cruise() {
    const c = warm(); c.gear = c.wantGear = 5; c.v = 25; c.ww = c.v / CarSim.G.wheel; c.w = c.ww * c.ratio(); c.pedal = 0.15; let I = 0.12;
    const cc = c => { I += (90 - c.kmh) * 0.0002; c.pedal = Math.min(1, Math.max(0.02, I + (90 - c.kmh) * 0.03)); }; run(c, 15, 5, cc);
    c.pedal = 0; run(c, 4, 4); c.brake = 1; run(c, 5, 5);
  },
  reverse() { const c = warm(); c.setGear(-1); run(c, 1); c.pedal = 0.15; run(c, 4, 4); c.pedal = 0; c.brake = 0.5; run(c, 2, 2); },
  town() { const c = warm(); c.autoShift = true; c.setGear(1); run(c, 1); c.pedal = 0.2; run(c, 12, 6); c.pedal = 0; run(c, 8, 4); c.brake = 0.5; run(c, 4, 4); c.brake = 0; run(c, 6, 3); },
};
/* One test per fault: the faulty car against the healthy one, difference in the expected direction.   node simulation/scenario.js faults */
const { FAULT_LIST, applyFaults } = require('./faults.js');
function faults() {
  let bad = 0; const seen = new Set();
  const mean = (c, s, f) => { let a = 0, n = 0; for (const e = c.t + s; c.t < e; n++) { c.step(0.01); a += f(c); } return a / n; };
  const go = (c, s) => { for (const e = c.t + s; c.t < e;) c.step(0.02); };
  const mk = (id, v, o = {}) => { const c = new CarSim.Car(o.car); if (!o.off) { c.start(); while (c.t < 4) c.step(0.02); } if (id) applyFaults(c, CarSim, { [id]: v }, id); return c; };
  const drive = (c, g, kmh, pedal) => { c.gear = c.wantGear = g; c.v = kmh / 3.6; c.ww = c.v / CarSim.G.wheel; c.w = c.ww * c.ratio(); c.pedal = pedal; return c; };
  const blip = c => { c.pedal = 0.5; c.step(0.8); c.pedal = 0; c.step(5); return c.running; };
  const t = (id, what, h, f, ok) => { seen.add(id); if (!ok) bad++; const n = x => typeof x === 'number' ? +x.toFixed(2) : x; console.log(`${ok ? 'ok  ' : 'FAIL'} ${id}: ${what}: healthy ${n(h)}, faulty ${n(f)}`); };
  const pair = (id, v, what, run, ok, o) => { const h = run(mk(null, 0, o)), f = run(mk(id, v, o)); t(id, what, h, f, ok(h, f)); };
  pair('leak', 2, 'fuel correction % after 15 s', c => { c.step(12); return mean(c, 3, q => q.trim * 100); }, (h, f) => f > h + 6);
  pair('leak', 3.5, 'spread of idle speed', c => { c.step(3); let lo = 9e9, hi = 0; mean(c, 12, q => { lo = Math.min(lo, q.rpm); hi = Math.max(hi, q.rpm); return 0; }); return hi - lo; }, (h, f) => f > h * 1.3);
  pair('leak', 6, 'still running after the throttle closes', blip, (h, f) => h && !f);
  pair('leak', 3.5, 'torque at full throttle, 3rd gear', c => { drive(c, 3, 60, 1); c.step(1); return mean(c, 2, q => q.tq); }, (h, f) => f > h * 0.9);
  pair('iac', 10, 'idles without the pedal', blip, (h, f) => h && !f);
  pair('iac', 10, 'runs with a little pedal', c => { c.pedal = 0.12; c.step(6); return c.running; }, (h, f) => h && f);
  pair('iac', 75, 'idle speed when stuck open', c => { c.step(6); return mean(c, 3, q => q.rpm); }, (h, f) => f > h + 300);
  const crank = c => { c.start(); let lo = 99; for (let i = 0; i < 400 && !c.running; i++) { c.step(0.01); lo = Math.min(lo, c.V); } return [c.running, c.clicks, +c.t.toFixed(1), +lo.toFixed(1)]; };
  { const h = crank(mk(null, 0, { off: 1 })), s = crank(mk('battery', 35, { off: 1 })), f = crank(mk('battery', 80, { off: 1 }));
    t('battery', 'weak: starts later, lower voltage [runs, clicks, s, V]', h.join(' '), s.join(' '), h[0] && s[0] && s[2] > h[2] && s[3] < h[3] - 1); t('battery', 'flat: only clicks', h.join(' '), f.join(' '), !f[0] && f[1] > 5); }
  pair('alternator', null, 'runs after 100 s with an empty battery', c => { c.soc = 0.008; go(c, 100); return c.running; }, (h, f) => h && !f);
  for (const id of ['crank', 'relay']) {
    pair(id, null, 'idles through the gaps', c => { c.step(12); return c.running; }, (h, f) => h && !f);
    pair(id, null, 'lowest torque while driving', c => { drive(c, 4, 65, 0.3); c.step(1); let lo = 999; mean(c, 10, q => { lo = Math.min(lo, q.tq); return 0; }); return lo; }, (h, f) => h > 0 && f < -5);
  }
  { const gap = (id, k) => { const c = mk(id); let a = null; for (let i = 0; i < 1000; i++) { c.step(0.01); if (c.tach === 0 && a === null) a = c[k]; } return !!a; };
    t('crank', 'control unit and pump keep their current in the gap', '-', gap('crank', 'ecu'), gap('crank', 'ecu')); t('relay', 'control unit loses its current', '-', !gap('relay', 'ecu'), !gap('relay', 'ecu')); }
  pair('pump', 30, 'torque at full throttle', c => { drive(c, 3, 50, 1); c.step(3); return mean(c, 3, q => q.tq); }, (h, f) => f < h * 0.8);
  pair('pump', 30, 'idles', c => { c.step(8); return c.running; }, (h, f) => h && f);
  for (const v of ['14', '23']) pair('coil', v, 'torque at full throttle, dead pair ' + v, c => { drive(c, 3, 50, 1); c.step(1); return mean(c, 3, q => q.tq); }, (h, f) => f < h * 0.6);
  pair('coil', '14', 'catalyst degrees warmer after 30 s', c => { const a = c.Tcat; drive(c, 3, 50, 0.3); c.step(20); return c.Tcat - a; }, (h, f) => f > h + 20);
  pair('lead', '2', 'torque at full throttle', c => { drive(c, 3, 50, 1); c.step(1); return mean(c, 3, q => q.tq); }, (h, f) => f < h * 0.85 && f > h * 0.55);
  pair('clutch', 45, 'engine rpm above the clutch disc', c => { drive(c, 4, 65, 1); c.step(6); return c.rpm - c.wi * 9.549; }, (h, f) => h < 100 && f > 800);
  pair('timing', null, 'runs', c => { c.step(3); return c.running; }, (h, f) => h && !f);
  pair('timing', null, 'lowest cylinder peak while cranking, bar', c => { c.stop(); c.step(2); c.start(); c.step(0.6); const k = c.cond; k.spark = [0, 0, 0, 0]; c.step(2); return Math.min(...c.cyl.map(q => q.lastPeak)) / 1e5; }, (h, f) => h > 8 && f < 4);
  pair('fan', null, 'coolant after 20 min of standing', c => { c.cond.heatX = 20; go(c, 60); return c.cool - 273; }, (h, f) => h < 106 && f > h + 3);
  pair('stat', 'open', 'coolant after 13 min of driving from cold', c => { c.cond.heatX = 20; c.cool = 293; drive(c, 4, 60, 0.12); go(c, 40); return c.cool - 273; }, (h, f) => f < h - 15);
  pair('stat', 'shut', 'coolant after 13 min of driving', c => { c.cond.heatX = 20; drive(c, 4, 60, 0.12); go(c, 40); return c.cool - 273; }, (h, f) => f > h + 8);
  pair('immo', 'out', 'diagnostic line', c => { c.step(3); return c.running && c.kline; }, (h, f) => h && !f); pair('immo', 'out', 'engine runs', c => { c.step(3); return c.running; }, (h, f) => h && f); pair('immo', 'bridge', 'diagnostic line', c => { c.step(1); return c.kline; }, (h, f) => h && f);
  // --- brakes: stop from v km/h with the pedal at b; metres, first locked wheels, turn of the car in degrees, highest pressures
  const halt = (v, b, cargo = 0) => c => { c.setGear(0); c.shift = 1; c.gear = c.wantGear = 0; c.cargo = cargo; c.step(1); c.v = v / 3.6; c.ww = c.v / CarSim.G.wheel; c.step(0.5); const x = c.x, r = { lock: 0, psi: 0, pr: 0, pf: 0 };
    c.brake = b; for (let i = 0; i < 1200 && c.v > 0.05; i++) { c.step(0.01); if (c.v > 5) r.lock ||= c.locked; r.psi = Math.max(r.psi, Math.abs(c.psi) * 57.3); r.pf = Math.max(r.pf, c.wh[0].p / 1e5); r.pr = Math.max(r.pr, c.wh[2].p / 1e5); } r.m = c.x - x; r.stroke = c.stroke * 1000; return r; };
  const js = r => Object.entries(r).map(([k, v]) => k + ' ' + (+v.toFixed(1))).join(', ');
  const brk = (id, v, what, run, ok) => { const h = run(mk()), f = run(mk(id, v)); t(id, what, js(h), js(f), ok(h, f)); };
  brk('air', 5, 'a little air: only the pedal goes deeper', halt(80, 0.6), (h, f) => f.stroke > h.stroke * 2 && f.m < h.m * 1.03);
  brk('air', 9, 'more air: pedal on the floor, longer stop', halt(80, 0.6), (h, f) => f.m > h.m * 1.2);
  brk('reg', 'raised', 'raised rear, loaded: less pressure at the rear, longer stop', halt(80, 0.6, 300), (h, f) => f.pr < h.pr - 5 && f.m > h.m * 1.05);
  brk('reg', 'raised', 'raised rear, empty: hardly a difference', halt(80, 0.6), (h, f) => f.m < h.m * 1.02);
  brk('reg', 'late', 'large gap, loaded: longer stop', halt(80, 0.6, 300), (h, f) => f.m > h.m * 1.05);
  brk('reg', 'early', 'small gap, empty, hard braking: a rear wheel locks first', halt(100, 0.65), (h, f) => !(h.lock & 12) && !!(f.lock & 12));
  brk('caliper', 'dead', 'dead caliper: longer stop, the car turns', halt(80, 0.35), (h, f) => f.m > h.m * 1.15 && f.psi > h.psi + 3);
  pair('caliper', 'drag', 'degrees of the left disc above the right one after a minute at 80 km/h', c => { drive(c, 4, 80, 0.3); c.brake = 0.3; c.step(1); c.brake = 0; for (let i = 0; i < 3000; i++) { c.pedal = Math.max(0.05, Math.min(1, 0.25 + (80 - c.kmh) * 0.05)); c.step(0.02); } return c.wh[0].T - c.wh[1].T; }, (h, f) => Math.abs(h) < 5 && f > 60);
  for (const v of ['FL', 'FR']) brk('hose', v, 'one diagonal circuit left: stops, but much later ' + v, halt(80, 0.6), (h, f) => f.m > h.m * 1.6 && f.m < 200);
  const hill = s => c => { c.setGear(0); c.gear = c.wantGear = 0; c.shift = 1; c.stop(); c.hand = 1; c.step(1); c.amb.slope = s; const x = c.x; c.step(4); return Math.abs(c.x - x); };
  pair('hand', 'loose', 'metres rolled in 4 s on 8 %', hill(8), (h, f) => h < 0.02 && f > 0.5); pair('hand', 'one', 'metres rolled in 4 s on 16 %', hill(16), (h, f) => h < 0.02 && f > 0.5);
  for (const f of FAULT_LIST) if (!seen.has(f.id)) { bad++; console.log('FAIL no test: ' + f.id); }
  console.log(bad ? bad + ' FAILED' : 'ALL FAULT TESTS OK'); if (bad) process.exitCode = 1;
}
S.faults = faults;
/* Brakes, steering, suspension and the other systems of the healthy car. */
S.systems = () => {
  const { CarSys } = require('./systems.js'), G = CarSim.G; let bad = 0; const t = (w, v, ok) => { if (!ok) bad++; console.log(`${ok ? 'ok  ' : 'FAIL'} ${w}: ${typeof v === 'number' ? +v.toFixed(3) : v}`); };
  const roll = (kmh, o = {}) => { const c = warm(); Object.assign(c, o); c.gear = c.wantGear = 0; c.shift = 1; c.step(1); c.v = kmh / 3.6; c.ww = c.v / G.wheel; c.step(0.5); return c; };
  { const c = roll(100), x = c.x; c.brake = 0.6; c.step(1.5); const w = c.wh, r = w[2].p / w[0].p; t('deceleration at 60 % of the pedal, m/s2', -c.acc, -c.acc > 6 && -c.acc < 8.4); t('rear pressure / front pressure, empty car', r, r < 0.75); t('no wheel locks', c.locked, !c.locked); t('nose dives, degrees', -c.pit * 57.3, c.pit < -0.004); while (c.v > 0.05) c.step(0.01); t('stops from 100 km/h in m', c.x - x, c.x - x > 45 && c.x - x < 65);
    const d = roll(100, { cargo: 300 }); d.brake = 0.6; d.step(1.5); t('rear / front pressure with 300 kg in the boot', d.wh[2].p / d.wh[0].p, d.wh[2].p / d.wh[0].p > r + 0.15); }
  { const c = roll(100); c.brake = 1; c.step(1.5); t('full pedal: front wheels lock before the rear', c.locked, (c.locked & 3) && !(c.locked & 12)); }
  { const c = roll(60); c.stop(); c.step(1); const p = []; for (let i = 0; i < 6; i++) { c.v = 10; c.ww = c.v / G.wheel; c.brake = 0.5; c.step(0.6); p.push(c.pMC / 1e5); c.brake = 0; c.step(0.6); } t('engine off: vacuum for a few pushes, pressure ' + p.map(q => q.toFixed(0)).join(' '), p[5], p[5] < p[0] * 0.7); }
  for (const s of [8, 16]) { const c = roll(0); c.hand = 1; c.step(1); c.amb.slope = s; const x = c.x; c.step(4); t(`handbrake on ${s} %, metres`, c.x - x, Math.abs(c.x - x) < 0.02); }
  { const c = roll(0); c.amb.slope = 8; c.step(3); t('nothing pulled on 8 %: rolls back, m/s', c.v, c.v < -1); }
  { const c = roll(30); c.steer = 0.5; c.step(3); t('turn to the left: yaw rate', c.yaw, c.yaw > 0.1); t('leans outwards, degrees', c.rol * 57.3, c.rol > 0.01); t('inner wheel turns more', (c.dl[0] - c.dl[1]) * 57.3, c.dl[0] > c.dl[1]); t('inner front wheel is slower', c.wh[0].w - c.wh[1].w, c.wh[0].w < c.wh[1].w); }
  { const c = roll(0); c.steer = 1; let f = 0; for (let i = 0; i < 400; i++) { c.step(0.01); f = Math.max(f, c.swT); } t('parking, N at the rim', f, f > 25); t('steering wheel to the left stop, turns', c.sw / 2 / Math.PI, c.sw > 12); const d = roll(60); d.steer = 0.3; d.step(2); t('at 60 km/h it is lighter, N', d.swT, d.swT < f); }
  { const c = roll(30); c.bumpX = c.x + 1; let u = 0, e = 0; for (let i = 0; i < 300; i++) { c.step(0.01); u = Math.max(u, c.wh[0].u); } e = Math.abs(c.zb); t('bump of 5 cm: front spring pressed by, mm', u * 1000, u > 0.02 && u < 0.09); t('settled 3 s later, mm', e * 1000, e < 0.003); }
  { const c = warm(); c.step(2); const V = c.V, s = c.sysA; c.lamps = 2; c.wip = 1; c.blower = 3; c.heat = 1; c.step(5); t('lights, wipers and blower take A', c.sysA, c.sysA > s + 25); t('voltage drops by', V - c.V, V - c.V > 0.1); t('heater gives kW', c.Qheat / 1000, c.Qheat > 1500); c.wip = 0; c.step(3); t('wipers are parked', c.wipA, c.wipA === 0); }
  { const c = warm(); c.step(2); t('oil pressure, warm idle, bar', c.oilP, c.oilP > 0.8 && c.oilP < 2.5); t('crankcase below atmosphere, Pa', c.pc - c.amb.p, c.pc < c.amb.p); c.gear = 0; c.pedal = 0.5; c.step(2); t('oil pressure limited by the valve', c.oilP, c.oilP > 3.5 && c.oilP <= 4.6); }
  console.log(bad ? bad + ' FAILED' : 'ALL SYSTEM TESTS OK'); if (bad) process.exitCode = 1;
};
/* Gas and catalyst temperature when it has settled. */
S.catalyst = () => {
  for (const [name, g, v, full] of [['idle', 0, 0], ['60 km/h', 4, 60], ['90 km/h', 5, 90], ['130 km/h', 5, 130], ['160 km/h', 5, 160], ['full throttle, 5th', 5, 165, 1], ['full throttle, 4000 rpm in 3rd (held)', 3, 91, 1]]) {
    const c = warm(); c.Tcat = v ? 900 : 700; let I = v / 220;
    if (g) { c.gear = c.wantGear = g; c.v = v / 3.6; c.ww = c.v / CarSim.G.wheel; c.w = c.ww * c.ratio(); }
    if (g === 3) c.hold = { rpm: 4000 };
    for (let i = 0; i < 5000; i++) { if (g === 3) c.v = v / 3.6; if (g) { if (full) c.pedal = 1; else { I += (v - c.kmh) * 0.0002; c.pedal = Math.min(1, Math.max(0.02, I + (v - c.kmh) * 0.03)); } } c.step(0.02); }
    console.log(`${name}: ${c.kmh.toFixed(0)} km/h, gas ${(c.Te - 273).toFixed(0)}, in front of the catalyst ${(c.Tin - 273).toFixed(0)}, catalyst ${(c.Tcat - 273).toFixed(0)} C, lambda ${c.lamC.toFixed(2)}, reaction ${(c.heatC / 1000).toFixed(1)} kW, gas ${(c.fExh * 3600).toFixed(0)} kg/h`);
  }
};
for (const k of process.argv[2] ? [process.argv[2]] : Object.keys(S)) { console.log('== ' + k); const t = Date.now(); S[k](); console.log('computed in', Date.now() - t, 'ms'); }

/* Test bench: checks engine.js against the catalogue and the repair manuals (SOURCES.md). There is no recorded drive of this car.
   node simulation/calibrate.js full | idle | throttle      (tuned to these)
   node simulation/calibrate.js road                        (independent check: top speed, 0-100 km/h, consumption; never used for tuning) */
const { CarSim } = require('./engine.js');
const { CarSys } = require('./systems.js');
const { Car, T, G, VD } = CarSim;
function hold(rpm, o = {}) {                         // the crank is held at a speed, the torque it could give is averaged
  const c = new Car({ cond: o.cond }); c.key = 1; c.running = true; c.sync = 2; c.runT = 60; c.hold = { rpm, map: o.map, adv: o.adv }; c.pedal = c.thr = o.pedal ?? 1; c.thr *= 100;
  if (o.clt) c.cool = c.oil = o.clt + 273; c.railP = 3.5; c.soc = 0.9; c.w = rpm * Math.PI / 30;
  const cyc = 120 / rpm; c.step(cyc * (o.n || 40));
  let w = 0, n = 0, m = 0, pk = 0, air = 0, lam = 0; const f0 = c.fuelUsed, h = cyc / 720;
  for (let i = 0; i < 720 * 4; i++) { c.micro(h); w += c.Mnow; m += c.pm; n++; air += c.maf; pk = Math.max(pk, c.pMax); }
  for (const q of c.cyl) lam += q.lam / 4;
  const trapped = c.cyl.reduce((a, q) => a + q.trapped, 0), M = w / n, kW = M * rpm * Math.PI / 30000;
  return { rpm, M, kW, map: m / n / 1000, ve: trapped / (4 * VD * c.amb.p / (287 * c.amb.T)), airkgh: air / n * 3600, pk, res: c.cyl[0].res * 100, adv: c.adv, Te: c.Te - 273, inj: c.inj, duty: c.inj / (cyc * 1000) * 100, bsfc: (c.fuelUsed - f0) / (4 * cyc) * 3.6e6 / kW, lam };
}
const show = o => console.log(Object.entries(o).map(([k, v]) => k + ' ' + (+v).toFixed(k === 'lam' || k === 've' ? 2 : 1)).join('  '));
module.exports = { hold };
if (require.main === module) {
  const part = process.argv[2] || 'full';
  if (part === 'full') {
    console.log('FULL LOAD (catalogue 115.7 Nm at 3000, 57.2 kW at 5400; Euro 2 version 56.4 kW)');
    for (const r of [1000, 1500, 2000, 2500, 3000, 3500, 4000, 4500, 5000, 5400, 5800, 6200]) show(hold(r));
  }
  if (part === 'idle') {
    console.log('WARM IDLE (typical values: 760-840 rpm, air 6.5-11.5 kg/h, idle valve 20-55 steps, spark 8-15 deg, rail 2.8-3.2 bar)');
    const c = new Car(); c.start(); while (c.t < 40) c.step(0.02);
    let s = { rpm: 0, airkgh: 0, map: 0, steps: 0, adv: 0, inj: 0, rail: 0, trim: 0, res: 0 }, lo = 9e9, hi = 0; const N = 2000, f = c.fuelUsed;
    for (let i = 0; i < N; i++) { c.step(0.005); lo = Math.min(lo, c.rpm); hi = Math.max(hi, c.rpm); for (const [k, v] of Object.entries({ rpm: c.rpm, airkgh: c.maf * 3600, map: c.map, steps: c.steps, adv: c.adv, inj: c.inj, rail: c.railP, trim: c.trim * 100, res: c.cyl[0].res * 100 })) s[k] += v / N; }
    show(s); console.log(`speed between ${lo.toFixed(0)} and ${hi.toFixed(0)}, petrol ${((c.fuelUsed - f) / 0.745 / (N * 0.005) * 3600).toFixed(2)} l/h`);
  }
  if (part === 'throttle') for (const p of [5, 10, 20, 30, 50, 75, 100]) for (const r of [1500, 3000, 5000]) { const o = hold(r, { pedal: p / 100 }); console.log('pedal ' + p, `rpm ${r} map ${o.map.toFixed(0)} M ${o.M.toFixed(0)} lam ${o.lam.toFixed(2)} adv ${o.adv.toFixed(0)}`); }
  if (part === 'road') {
    const warm = v => { const c = new Car(); c.start(); while (c.t < 3) c.step(0.02); if (v) { c.gear = c.wantGear = v[0]; c.v = v[1] / 3.6; c.ww = c.v / G.wheel; c.w = c.ww * c.ratio(); } return c; };
    // 0-100 as in a test: clutch dropped in at speed, changes at 6000
    let c; const M0 = G.mass;
    for (const [m, who] of [[M0, 'two people'], [1040 + 75, 'driver alone']]) {
      G.mass = m; c = warm(); c.setGear(1); c.step(1); c.pedal = 1; const t0 = c.t; while (c.kmh < 100 && c.t < t0 + 40) { c.step(0.01); if (c.rpm > 5900 && c.shift === 1 && c.grip > 0.9) c.setGear(c.gear + 1); }
      console.log(`0-100 km/h with ${who} (${m} kg): ${(c.t - t0).toFixed(1)} s (factory 12.5, another catalogue 14)`);
    }
    // the same car with a test driver (systems.js, launch)
    for (const [m, who] of [[M0, 'two people'], [1040 + 75, 'driver alone']]) { G.mass = m; c = warm(); const l = CarSys.launch(c, G, true); let q = null; while (q === null) { c.step(0.01); q = l.step(); } console.log(`0-100 km/h, test driver, ${who} (${m} kg): ${q.toFixed(1)} s`); }
    // free of launch and gear changes: a magazine measured 14.2 and 14.4 s for 60-100 km/h in 4th with an 8-valve 2110 (SOURCES.md)
    for (const m of [1040 + 75, M0]) { G.mass = m; c = warm([4, 58]); c.pedal = 1; let t0 = 0; while (c.kmh < 100) { c.step(0.01); if (!t0 && c.kmh >= 60) t0 = c.t; } console.log(`60-100 km/h in 4th (${m} kg): ${(c.t - t0).toFixed(1)} s (measured 14.2-14.4)`); }
    G.mass = M0;
    for (const g of [4, 5]) { c = warm([g, 155]); c.pedal = 1; for (let i = 0; i < 90; i++) c.step(1); console.log(`top speed in gear ${g}: ${c.kmh.toFixed(0)} km/h at ${c.rpm.toFixed(0)} rpm (factory 167)`); }
    for (const [v, g] of [[60, 4], [90, 5], [120, 5]]) {
      c = warm([g, v]); let I = 0.15; const cc = () => { I += (v - c.kmh) * 0.0002; c.pedal = Math.min(1, Math.max(0.02, I + (v - c.kmh) * 0.03)); };
      for (let i = 0; i < 1500; i++) { cc(); c.step(0.02); } const u = c.fuelUsed, x = c.x; for (let i = 0; i < 500; i++) { cc(); c.step(0.02); }
      console.log(`${v} km/h in gear ${g}: ${((c.fuelUsed - u) / 0.745 / (c.x - x) * 1e5).toFixed(1)} l/100 km, ${c.rpm.toFixed(0)} rpm, manifold ${c.map.toFixed(0)} kPa, throttle ${c.thr.toFixed(0)} %`);
    }
    for (const [n, cyc] of Object.entries({ 'town (ECE)': [[0, 11], [15, 4, 1], [15, 8], [0, 5], [0, 21], [32, 12, 2], [32, 24], [0, 11], [0, 21], [50, 26, 3], [50, 12], [35, 8], [35, 13], [0, 12], [0, 7]], 'outside town (EUDC)': [[0, 20], [70, 41], [70, 50], [50, 8], [50, 69], [70, 13], [70, 50], [100, 35], [100, 30], [120, 20], [120, 10], [80, 16], [80, 8], [0, 10], [0, 20]] })) {
      c = warm(); c.setGear(0); let v0 = 0, I = 0.05; const u = c.fuelUsed, x = c.x;
      for (const [v, s] of cyc) {
        for (let t = 0; t < s; t += 0.02) {
          const w = v0 + (v - v0) * Math.min(1, t / s), a = (v - v0) / s, e = w - c.kmh, go = w > 1 || a > 0;
          const g = !go ? 0 : w < 15 ? 1 : w < 35 ? 2 : w < 50 ? 3 : w < 70 ? 4 : 5; if (g !== c.wantGear && c.shift === 1 && !(g < c.wantGear && g && c.rpm > 1300)) c.setGear(g);
          I = Math.min(0.6, Math.max(0, I + e * 0.0006)); c.pedal = go ? Math.min(0.8, Math.max(0, I + e * 0.06 + a * 0.03)) : 0; c.brake = e < -1.5 || !go ? Math.min(0.6, -(e + 1) * 0.08 + (go ? 0 : 0.2)) : 0; if (c.brake < 0) c.brake = 0; c.step(0.02);
        }
        v0 = v;
      }
      console.log(`${n}: ${((c.fuelUsed - u) / 0.745 / (c.x - x) * 1e5).toFixed(1)} l/100 km over ${(c.x - x).toFixed(0)} m (catalogue town 10, outside 5.7, mixed 7.3-7.4)`);
    }
  }
}

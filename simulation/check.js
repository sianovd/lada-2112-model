/* Checks the exported car against the page: every mover must find its parts, every centre line the page asks for must exist,
   every part needs a text, both sets of gear ratios must agree, and the brakes must hold.   node simulation/check.js  (run after each export) */
const fs = require('fs'), dir = __dirname + '/'; global.window = {};
require('./model.js'); require('./parts.js'); const { CarSim } = require('./engine.js'), M = window.MODEL, page = fs.readFileSync(dir + 'page.js', 'utf8');
const names = M.parts.map(p => p[0]), bad = [], ok = (c, t) => { if (!c) bad.push(t); };
const body = page.slice(page.indexOf('MOVE = [') + 7), MOVE = eval(body.slice(0, body.indexOf(']];') + 2)), WHEEL = eval(page.match(/WHEEL = (\/.*?\/)[,;]/)[1]);
const key = n => { for (const [r, f] of MOVE) { const m = n.match(r); if (m) return f(m); } const w = n.match(WHEEL); return w ? 'wh' + ({ left: 'FL', right: 'FR' }[w[1]] || w[1]) : null; };
const has = {}; for (const n of names) { const k = key(n); if (k) (has[k] ||= []).push(n); }
for (const [r] of MOVE) ok(names.some(n => r.test(n)), 'mover rule matches no part: ' + r);
const want = { crank: 'Crankshaft Flywheel Pressure_plate_clutch Pulley_crankshaft Pulley_crankshaft_toothed Oil_pump_gear_inner', cam: 'Camshaft Pulley_camshaft', plate: 'Throttle_plate Throttle_spindle', input: 'Friction_disc_clutch Gearbox_input_shaft',
  output: 'Gearbox_output_shaft', idler: 'Gearbox_reverse_idler', diff: 'Differential Differential_satellites Inner_joint_left Inner_joint_right', shaftleft: 'Driveshaft_left', shaftright: 'Driveshaft_right', fan: 'Fan', 
  wp: 'Pulley_water_pump Water_pump_impeller', tens: 'Tensioner_timing_belt', oilp: 'Oil_pump_gear_outer', bear: 'Release_bearing_clutch', fork: 'Release_fork_clutch', stat: 'Thermostat_valve',
  pedaccelerator: 'Pedal_accelerator', pedclutch: 'Pedal_clutch', slv1_2: 'Gearbox_sleeve_1_2', slv3_4: 'Gearbox_sleeve_3_4', slv5: 'Gearbox_sleeve_5' };
for (const i of [1, 2, 3, 4, 5]) want['gear' + i] = 'Gearbox_gear_' + i;
for (const w of ['FL', 'FR', 'RL', 'RR']) want['wh' + w] = `Tyre_${w} Wheel_rim_${w}`;
for (const s of ['intake', 'exhaust']) for (const i of [1, 2, 3, 4]) { want['val' + s + i] = `Valves_${s}_${i} Tappet_${s}_${i} Shim_${s}_${i}`; want['spr' + s + i] = `Springs_valve_${s}_${i}`; }
for (const k in want) for (const n of want[k].split(' ')) ok((has[k] || []).includes(n), `mover ${k} misses ${n}`);
for (const i of [1, 2, 3, 4]) for (const n of [`Piston_${i}`, `Connecting_rod_${i}`, `Piston_pin_${i}`, `Ring_set_piston_${i}`]) ok(names.includes(n) && key(n), 'does not move: ' + n);
for (const m of page.matchAll(/(?:rev\(|J\(|, )'([A-Z]\w+(?:#\d)?)'/g)) if (/_/.test(m[1]) && !/_$/.test(m[1])) ok(M.paths[m[1]] || names.includes(m[1]), 'no centre line: ' + m[1]);
for (const m of page.matchAll(/box\('(\w+)'\)/g)) ok(names.includes(m[1]), 'no part for a flow point: ' + m[1]);
for (const n of names) ok([...PARTS_(), ...window.PLAIN].some(r => r[0].test(n)), 'no text: ' + n); function PARTS_() { return window.PARTS; }
for (const f of require('./faults.js').FAULT_LIST) { for (const v of f.sl?.opts?.map(q => q[0]) || [f.sl?.val]) ok(names.some(n => (typeof f.parts === 'function' ? f.parts(v) : f.parts).test(n)), 'fault points at no part: ' + f.id); for (const k of ['what', 'feel', 'tell', 'check', 'live', 'demo', 'group']) ok(f[k], `fault ${f.id} has no ${k}`); }
for (const k in M.kin.open) for (const n of [k, ...M.kin.open[k].parts]) ok(names.includes(n), 'door part missing: ' + n); ok(M.kin.open.Bonnet && M.kin.open.Door_fifth && M.kin.open.Door_front_L, 'bonnet or doors cannot be opened');
for (const k in M.kin.mech) { const m = M.kin.mech[k]; ok(!m.parts.length || m.parts.some(n => names.includes(n) || /^Axis_/.test(n)), 'mechanism has no part: ' + k); for (const q of [m.parent, m.a_moves_with, m.b_moves_with]) ok(!q || M.kin.mech[q], `mechanism ${k} hangs on a missing one: ${q}`); }
for (const m of fs.readFileSync(dir + 'chassis.js', 'utf8').matchAll(/box\('(\w+)'\)|'(Brake_(?:piping|hose)_[\w#]+)'/g)) ok(names.includes(m[1]) || M.paths[m[2]], 'chassis.js asks for a missing part or line: ' + (m[1] || m[2]));
const G = CarSim.G, g = M.kin.gearbox; g.gears.forEach(x => ok(Math.abs(x.ratio - G.gears[x.gear]) < .001, 'gear ratio differs: ' + x.gear)); ok(Math.abs(g.final.ratio - G.final) < .001 && Math.abs(g.reverse.ratio - G.reverse) < .001, 'final drive or reverse differs');
const c = new CarSim.Car(); c.start(); while (c.t < 3) c.step(.02); c.setGear(1); for (let i = 0; i < 50; i++) c.step(.02); c.pedal = .3; for (let i = 0; i < 100; i++) c.step(.02); const v = c.kmh; c.pedal = 0; c.brake = 1; for (let i = 0; i < 250; i++) c.step(.02);
ok(v > 5 && Math.abs(c.kmh) < .1 && c.running, `brakes do not hold: ${c.kmh} km/h, running ${c.running}`);
const s = fs.statSync(dir + 'model.js').size / 1e6; ok(s < 9, 'model.js too big: ' + s);
console.log(`${names.length} parts, ${Object.keys(has).length} movers, ${s.toFixed(2)} MB`); console.log(bad.length ? bad.join('\n') : 'ALL OK'); process.exit(bad.length ? 1 : 0);

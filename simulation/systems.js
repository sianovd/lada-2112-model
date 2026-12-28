/* Everything around the engine: tyres, brakes, steering, suspension, oil, crankcase and tank vapours, heater, lights, wipers.
   engine.js calls it (browser and Node). What the car does not have is not here: no ABS, no power steering, no air conditioning.

   KNOWN: bore of the master and wheel cylinders 20.64 mm, front piston 48 mm, disc 239 mm, drum 200 mm, diagonal circuits, rear pressure
   regulator worked by the left rear arm, 4 turns of the steering wheel, wheelbase, weight. Places of joints: scripts/Mechanisms_L3.py.
   ESTIMATE: everything else (spring rates, damping, tyre grip, pedal ratio, booster, regulator pressures, currents). Sources: SOURCES.md. */
(function (root) {
  'use strict';
  const PI = Math.PI, g = 9.81, clamp = (x, a, b) => x < a ? a : x > b ? b : x, near = (x, y, k) => x + (y - x) * Math.min(1, k), DEG = PI / 180;
  const C = {
    base: 2.492, cgR: 1.495, cgF: 0.997, cgH: 0.523, kerb: 1040, cargoX: 2.15, tw: [0.705, 0.690], unsprung: 140, Iz: 1700, Ix: 400, Iy: 1500,
    mu: 0.85, kx: 14, ky: 11, Jw: 1.0, k: [18e3, 19e3], c: [1450, 1400], bar: 8e3, kt: 190e3, mw: 33, stop: [0.060, 0.060],
    foot: 250, pedal: 3.6, gain: 3.5, boostA: 0.0316,                    // N of a full push, pedal ratio, booster: help per N, effective area
    master: PI / 4 * 0.02064 ** 2, stroke: 0.032,                       // m2; m the pistons can travel
    front: 2 * 0.38 * PI / 4 * 0.048 ** 2 * 0.098, rear: 2.0 * PI / 4 * 0.02064 ** 2 * 0.1,          // Nm per Pa: two pads of 0.38; drum factor 2.0
    regP: 20e5, regK: 40e5 / 0.05, regS: 0.35,                          // regulator: opening pressure of the empty car, rise per metre of spring travel, slope above it
    hand: 480,                                                          // Nm on each rear wheel, lever fully up
    lock: 4 * PI, rack: 0.0625, king: 0.612, arm: [-0.148, -0.020], inner: [-0.190, 0.030], bump: 0.05, bumpL: 0.45,
  };
  C.scrub = 0.015 / 3000;                                                // rad per N: offset of 15 mm against the springiness of the steering
  C.rod = Math.hypot(C.arm[0] - C.inner[0], C.king + C.arm[1] - C.inner[1]);
  const X = [C.cgF, C.cgF, -C.cgR, -C.cgR], Y = [C.tw[0], -C.tw[0], C.tw[1], -C.tw[1]];      // FL FR RL RR, left is +
  const HEALTHY = {
    brakeAir: 0,                                    // ml of air in the brake fluid
    circuit: 0,                                     // burst brake hose: 1 = front right + rear left, 2 = front left + rear right
    regShift: 0,                                    // m the lever of the regulator is wrongly set: + presses too early, - too late
    rise: 0,                                        // m the rear was raised with other springs or spacers
    caliper: null,                                  // { i: 0 left | 1 right, mode: 'drag' | 'dead' }: front piston stays pressed on | does not move
    hand: [1, 1],                                   // share of the pull that reaches the left and right rear brake
  };
  const load = (c, G) => { const m = G.mass + c.cargo, r = (G.mass * C.cgF + c.cargo * C.cargoX) / C.base; c.m = m; c.Nr = r * g / 2; c.Nf = (m - r) * g / 2; };

  function init(c, G, warm) {
    Object.assign(c, {
      cargo: 0, steer: 0, sw: 0, dsw: 0, swT: 0, rack: 0, dl: [0, 0], give: 0, hand: 0, handA: 0, bumpX: null, zb: 0, vb: 0, pit: 0, vpit: 0, rol: 0, vrol: 0,
      vy: 0, yaw: 0, psi: 0, X: 0, Y: 0, ay: 0, pb: c.amb.p - (warm ? 60000 : 0), assist: 0, pMC: 0, stroke: 0, footF: 0, regOpen: C.regP, regShut: 0,
      oilFill: warm ? 0.6 : 0, oilQ: 0, oilDp: 0, oilBy: 0, pc: c.amb.p, blow: 0, pcvM: 0, pcvA: 0, can: 0.35, Qheat: 0, Tout: c.amb.T,
      heat: 0.5, blower: 0, Tcab: c.amb.T, lamps: 0, blink: 0, flash: 0, wip: 0, wipA: 0, sysA: 0, sysT: 0, locked: 0, drums: 0,
    });
    load(c, G);
    c.wh = [0, 1, 2, 3].map(i => ({ w: 0, N: i < 2 ? c.Nf : c.Nr, Fx: 0, Fy: 0, sx: 0, p: 0, B: 0, T: c.amb.T, zw: 0, vz: 0, u: 0, road: 0, R: 0 }));
  }

  /* Tyres, wheel speeds, differential and the movement of the car; every step of the engine calculation.
     Dt = torque on the crown wheel, Jc = inertia of the engine side seen by the wheels. */
  function drive(c, h, Dt, Jc, G) {
    if (c.ww !== c.wwS) { const d = c.ww - (c.wwS || 0); c.wh[0].w += d; c.wh[1].w += d; if (Math.abs(d) > 5) for (const q of [c.wh[2], c.wh[3]]) q.w = c.v / G.wheel; }      // the speed was set from outside
    const v = c.v, W = c.wh, rw = G.wheel; let Fx = 0, Fy = 0, Mz = 0, hold = 0;
    for (let i = 0; i < 4; i++) {
      const q = W[i], d = i < 2 ? c.dl[i] + c.give : 0, cd = d ? Math.cos(d) : 1, sd = d ? Math.sin(d) : 0;
      const ux = v - c.yaw * Y[i], uy = c.vy + c.yaw * X[i], vl = ux * cd + uy * sd, vs = uy * cd - ux * sd, wr = q.w * rw;
      const den = Math.max(Math.abs(vl), Math.abs(wr), 2.5), sx = (wr - vl) / den, sy = -vs / den, ky = C.ky * clamp(3000 / Math.max(q.N, 500), 0.5, 2) ** 0.45, k = Math.hypot(C.kx * sx, ky * sy);      // a loaded tyre holds sideways less than in proportion
      const mu = C.mu * (1 - 0.15 * clamp((Math.hypot(sx, sy) - 0.2) / 0.8, 0, 1)), F = mu * q.N * (k > 1e-6 ? Math.tanh(k) / k : 1);      // a locked wheel grips less
      const fl = F * C.kx * sx, fs = F * ky * sy, a = fl * cd - fs * sd, b = fl * sd + fs * cd;
      q.sx = sx; q.Fx = fl; q.Fy = fs; Fx += a; Fy += b; Mz += X[i] * b - Y[i] * a; hold += Math.min(q.B / rw, C.mu * q.N);
      q.R = fl * rw + q.B * Math.tanh(q.w / 0.6);
    }
    // the bevel gears of the differential share the torque equally and let the speeds differ
    const ac = (Dt - W[0].R - W[1].R) / (2 * C.Jw + Jc), df = (W[1].R - W[0].R) / (2 * C.Jw);
    W[0].w += (ac + df) * h; W[1].w += (ac - df) * h; W[2].w -= W[2].R / C.Jw * h; W[3].w -= W[3].R / C.Jw * h;
    const N = c.m * g, down = N * Math.sin(Math.atan(c.amb.slope / 100)), acc = (Fx - 0.6 * G.CdA * v * Math.abs(v) - N * G.roll * Math.tanh(v / 0.08) - down) / c.m;
    c.v += (acc + c.yaw * c.vy) * h; c.vy += (Fy / c.m - c.yaw * v) * h; c.yaw += Mz / C.Iz * h;
    const still = hold > 0 && Math.abs(c.v) < 0.15 && Math.abs(Dt / rw - down) < 0.95 * hold;
    if (still) { c.v = c.vy = c.yaw = 0; for (const q of W) q.w = 0; }                       // brakes hold the standing car
    c.acc += ((still ? 0 : acc) - c.acc) * Math.min(1, h * 60); c.ay += ((still ? 0 : Fy / c.m) - c.ay) * Math.min(1, h * 60);
    c.ww = c.wwS = (W[0].w + W[1].w) / 2; c.Fx = W[0].Fx + W[1].Fx; c.slip = Math.abs(W[0].sx) > Math.abs(W[1].sx) ? W[0].sx : W[1].sx;
    c.x += c.v * h; c.psi += c.yaw * h; const cs = Math.cos(c.psi), sn = Math.sin(c.psi); c.X += (c.v * cs - c.vy * sn) * h; c.Y += (c.v * sn + c.vy * cs) * h;
    c.sysT += h; if (c.sysT >= 0.001) { slow(c, c.sysT, G); c.sysT = 0; }
  }

  /* Angle of one front wheel from the rack: steering arm, tie rod and its joint on the rack form a triangle. s = +1 left, -1 right */
  function wheelAngle(s, shift, d) {
    const ax = C.arm[0], ay = s * C.arm[1], ix = C.inner[0], iy = s * C.inner[1] + shift - s * C.king;
    const f = q => Math.hypot(ax * Math.cos(q) - ay * Math.sin(q) - ix, ax * Math.sin(q) + ay * Math.cos(q) - iy) - C.rod;
    for (let k = 0; k < 4; k++) { const y = f(d), e = (f(d + 1e-4) - y) / 1e-4; d -= clamp(y / e, -0.2, 0.2); }
    return clamp(d, -0.75, 0.75);
  }

  // fluid the brakes swallow at the pressure p, m3: clearances, stretching of hoses and calipers, air
  const swallow = (p, air, part) => part * (1.6e-6 * Math.tanh(p / 3e5) + 0.5e-6 * p / 88e5) + air * 1e-6 * (1 - 1.013e5 / (1.013e5 + p));
  function slow(c, H, G) {                           // everything slower than a millisecond
    const amb = c.amb, on = c.key > 0, W = c.wh, spd = Math.abs(c.v), cond = c.cond; load(c, G);
    // ---------------------------------------------------------------- brakes: foot, booster, master cylinder
    if (c.pm < c.pb - 1500) c.pb = near(c.pb, c.pm + 1500, H * 5);                // one-way valve: the engine sucks the booster empty
    c.vac = amb.p - c.pb;
    const rod = c.brake * C.foot * C.pedal, as0 = c.assist, top = C.boostA * Math.max(0, amb.p - c.pb);
    c.footF = c.brake * C.foot; c.assist = near(as0, Math.min(C.gain * rod, top), H / 0.03);
    if (c.assist < as0) c.pb = Math.min(amb.p, c.pb + 15000 * (as0 - c.assist) / 2000);        // each release of the pedal uses up some vacuum
    // two pistons in one bore feed two diagonal circuits. The pressure cannot rise above what fits into the stroke of the pistons.
    const want = Math.max(0, (rod + c.assist - 60) / C.master), full = C.master * C.stroke, dead = cond.circuit ? 1 : 0, part = dead ? 0.5 : 1, room = full * (dead ? 0.55 : 1);
    let p = want; if (swallow(p, cond.brakeAir, part) > room) { let a = 0, b = p; for (let k = 0; k < 24; k++) { p = (a + b) / 2; if (swallow(p, cond.brakeAir, part) > room) b = p; else a = p; } }
    c.pMC = near(c.pMC, p, H / 0.025); c.stroke = swallow(c.pMC, cond.brakeAir, part) / C.master + (dead ? Math.min(1, c.pMC / 3e5) * 0.45 * C.stroke : 0);
    c.soft = c.stroke > 0.98 * C.stroke && c.brake > 0.05 ? 1 : 0;                 // pedal on the floor
    // regulator: up to p_open the rear brakes get the full pressure, above it only a part; the load on the rear axle sets p_open
    const sag = W[2].u + (c.Nr - C.kerb * 0.39 * g / 2) / C.k[1] + cond.regShift;      // how far the left rear arm stands above the place it has on the empty car
    c.regU = sag; c.regOpen = C.regP + C.regK * clamp(sag, 0, 0.05);
    const pr = Math.min(c.pMC, c.regOpen + C.regS * Math.max(0, c.pMC - c.regOpen)); c.regShut = c.pMC > c.regOpen ? 1 : 0;
    c.handA = near(c.handA, c.hand, H * 8); let lock = 0;
    for (let i = 0; i < 4; i++) {
      const q = W[i], mine = i === 1 || i === 2 ? 1 : 2; let t = cond.circuit === mine ? 0 : i < 2 ? c.pMC : pr;
      const s = cond.caliper; if (s && i === s.i) t = s.mode === 'dead' ? 0 : Math.max(t, Math.min(6e5, q.p));
      q.p = near(q.p, t, H / 0.03);
      const fade = 1 - 0.45 * clamp((q.T - 673) / 300, 0, 1);                       // very hot linings grip less
      q.B = Math.max(0, q.p - 0.5e5) * (i < 2 ? C.front : C.rear) * fade + (i > 1 ? c.handA * C.hand * cond.hand[i - 2] : 0);
      const P = Math.min(q.B, 1500) * Math.abs(q.w); q.T += (P - (q.T - amb.T) * (5 + 1.5 * spd)) * H / (i < 2 ? 2300 : 2700);
      if (spd > 2 && Math.abs(q.w) * G.wheel < 0.15 * spd && q.B > 50) lock |= 1 << i;
    }
    if (lock && !c.locked) c.say('lock', 'Kolo se zablokovalo a smýká se, ABS tu není'); c.locked = lock;

    // ---------------------------------------------------------------- steering: rack without help
    const max = Math.min(C.lock, C.lock / 0.45 * Math.atan(C.base * 6 / Math.max(spd * spd, 1))), sw0 = c.sw, wantS = clamp(c.steer, -1, 1) * max, rate = 3 + 5 * clamp(spd / 5, 0, 1);
    c.sw += clamp((wantS - c.sw) * H * 9, -rate * H, rate * H); c.dsw = near(c.dsw, (c.sw - sw0) / H, 0.05); c.rack = c.sw / C.lock * C.rack;
    for (let i = 0; i < 2; i++) c.dl[i] = Math.abs(c.rack) < 1e-5 ? 0 : wheelAngle(i ? -1 : 1, -c.rack, c.dl[i]);
    // the steering axis meets the road outside the middle of the tyre: the wheel that brakes harder steers against the pull
    c.give = near(c.give, clamp((W[0].Fx - W[1].Fx) * C.scrub, -0.02, 0.02), H * 20);
    // pull on the rim: tyre forces with their lever (20 mm) and, on a standing car, scrubbing of the tyre on the road
    const scrub = (W[0].N + W[1].N) * 0.030 * Math.max(0, 1 - spd / 2) * Math.tanh(c.dsw * 3), ret = (W[0].Fy + W[1].Fy) * 0.020;
    c.swT = near(c.swT, (scrub + ret) * (C.rack / C.lock / 0.148) / 0.75 / 0.185, H * 15);      // N at the hand

    // ---------------------------------------------------------------- suspension: body on four springs, wheels on tyres
    const ax = c.acc + g * Math.sin(Math.atan(amb.slope / 100)), u = [], du = [], sp = c.m - C.unsprung;
    for (let i = 0; i < 4; i++) {
      const q = W[i], xw = c.x + (i < 2 ? 0 : -C.base); let r = 0;
      if (c.bumpX !== null) { const e = (xw - c.bumpX) / C.bumpL; if (e > 0 && e < 1) r = C.bump * Math.sin(PI * e) ** 2; }
      q.road = r; u[i] = q.zw - (c.zb + c.pit * X[i] + c.rol * Y[i]); du[i] = q.vz - (c.vb + c.vpit * X[i] + c.vrol * Y[i]); q.u = u[i];
    }
    if (c.bumpX !== null && c.x - C.base - 1 > c.bumpX) c.bumpX = null;
    let Fz = 0, Mp = 0, Mr = 0;
    for (let i = 0; i < 4; i++) {
      const q = W[i], a = i < 2 ? 0 : 1, N0 = a ? c.Nr : c.Nf, e = u[i] + (a ? cond.rise : 0), over = Math.max(0, Math.abs(e) - C.stop[a]) * Math.sign(e);     // rubber stops at the ends of the travel
      const F = C.k[a] * e + C.c[a] * du[i] + 150e3 * over + (i < 2 ? C.bar * (u[i] - u[1 - i]) : 0), Ft = Math.max(C.kt * (q.road - q.zw), -N0);
      q.N = N0 + Ft; q.vz += (Ft - F) / C.mw * H; q.zw += q.vz * H; Fz += F; Mp += F * X[i]; Mr += F * Y[i];
    }
    c.vb += Fz / sp * H; c.vpit += (Mp + sp * ax * C.cgH) / C.Iy * H; c.vrol += (Mr + sp * c.ay * C.cgH) / C.Ix * H;
    c.zb += c.vb * H; c.pit += c.vpit * H; c.rol += c.vrol * H;

    // ---------------------------------------------------------------- oil: the pump fills the channels, a valve returns the surplus
    const visc = 1 + 9 * Math.exp(-(c.oil - 273) / 26), q = 9e-6 * c.w / (2 * PI);          // m3/s
    c.oilFill = clamp(c.oilFill + (c.w > 3 ? q / 1.1e-4 * H : -H / 900), 0, 1);
    const free = 0.3 + c.rpm * 0.00121 * (visc / 1.32) ** 0.6; c.oilP = near(c.oilP || 0, c.w > 1 ? c.oilFill ** 6 * Math.min(free, 4.5) : 0, H * 12);
    c.oilQ = q; c.oilDp = c.oilFill > 0.9 ? 0.15 * q / 1.2e-4 * visc / 1.32 : 0; c.oilBy = c.w > 1 ? clamp(1 - 4.5 / free, 0, 1) : 0;

    // ---------------------------------------------------------------- gas past the piston rings and its way back to the intake
    let b = 0; for (const y of c.cyl) b += 1.0e-7 * Math.max(0, y.p - c.pc) / Math.sqrt(287 * y.T) * 0.68;
    c.blow = near(c.blow, b, H * 5); const dm = Math.max(0, c.pc - c.pm);
    c.pcvM = near(c.pcvM, 1.5e-6 * 0.68 * (dm > 45000 ? c.pc : Math.sqrt(dm * c.pc)) / 290, H * 10);      // small hose behind the throttle
    c.pcvA = c.blow - c.pcvM; c.pc = near(c.pc, amb.p - 300 + 2e6 * Math.max(0, c.pcvA), H * 10);         // large hose in front of it
    c.can = clamp(c.can + 1.5e-5 * H - (c.fPurge || 0) * 0.3 * H / 0.03, 0, 1);                            // vapour waiting in the charcoal

    // ---------------------------------------------------------------- heater, lights, wipers
    const air = on ? [0, 0.022, 0.038, 0.060][c.blower] * clamp(c.V / 13.5, 0, 1.1) : 0; c.Tout = amb.T + c.heat * 0.7 * (c.cool - amb.T); c.Qheat = air * 1005 * (c.Tout - amb.T);
    c.Tcab += ((c.Tout - c.Tcab) * air * 1005 + (amb.T - c.Tcab) * 45) * H / 26000;
    c.flash = c.blink && (on || c.blink === 3) ? (c.t * 1.5 % 1 < 0.5 ? 1 : 0) : 0;
    const move = (a, s) => { const k = s && on && c.V > 7 ? 2 * PI / (s === 2 ? 0.92 : 1.33) * clamp(c.V / 13.5, 0, 1.1) : 0; if (k) return (a + k * H) % (2 * PI); return a > 0.02 && on ? (a + 4.5 * H > 2 * PI ? 0 : a + 4.5 * H) : a > 0.02 ? a : 0; };     // finish the stroke, then park
    c.wipA = move(c.wipA, c.wip);
    c.sysA = (c.lamps ? 4 : 0) + (c.lamps > 1 && on ? 9.5 : 0) + (c.lamps > 2 && on ? 10 : 0) + (lamp.brake(c) ? 3.5 : 0) + (lamp.reverse(c) ? 1.8 : 0) + c.flash * (c.blink === 3 ? 7 : 3.6)
      + (on ? (c.wipA > 0.02 ? 6 : 0) + [0, 4, 8, 14][c.blower] : 0);
  }
  const lamp = { brake: c => c.brake > 0.02, reverse: c => c.key > 0 && c.gear < 0 };
  /* A start as in a road test: clutch let in from 3500 rpm, 0.35 s for a gear change. A choice of the driver, nothing in the car changes.
     Call step(c) at least 50 times a second until it returns the seconds from 0 to 100 km/h. */
  function launch(c, G, brisk) {
    const s0 = G.shift; let P = 0.2, bite = 0.62, t0 = null, w0 = c.t, t = c.t; c.autoShift = false; c.steer = 0; c.hand = 0; c.brake = 0;
    if (brisk) { c.auto = false; c.clutchPedal = 1; c.gear = c.wantGear = 1; c.shift = 1; } else c.setGear(1);
    const end = v => { G.shift = s0; c.auto = true; c.clutchPedal = 0; c.pedal = 0; return v; };
    return { stop: () => end(null), get t() { return t0 === null ? 0 : c.t - t0; }, step() {
      const H = Math.min(0.05, c.t - t), k = H / 0.01; t = c.t;
      if (t0 === null) {
        if (brisk) { P = clamp(P + (3500 - c.rpm) * 2e-6 * k, 0, 1); c.pedal = clamp(P + (3500 - c.rpm) * 2e-4, 0, 1); }
        if (c.t - w0 < (brisk ? 3 : 1)) return null; t0 = c.t; if (brisk) G.shift = 0.35;
      }
      c.pedal = 1;
      if (brisk) { bite = c.rpm < 3000 && c.kmh < 25 ? Math.min(0.7, bite + 0.005 * k) : Math.max(0, bite - 0.01 * k); c.clutchPedal = bite; }
      if (c.rpm > 5900 && c.shift === 1 && c.gear < 5 && (brisk || c.grip > 0.9)) c.setGear(c.gear + 1);
      return c.kmh >= 100 ? end(c.t - t0) : !c.running || c.t - t0 > 60 ? end(NaN) : null;
    } };
  }
  root.CarSys = { C, X, Y, HEALTHY, init, drive, lamp, launch, wheelAngle };
})(typeof module !== 'undefined' ? module.exports : window);

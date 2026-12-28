/* Simulation of one car: VAZ-21122, engine VAZ-2111 1.5 8V, Bosch MP7.0 (Euro 3), five-speed gearbox. Browser and Node.

   The engine is solved by crank angle (steps of at most 1 degree): gas in each cylinder has mass, temperature and
   composition; it flows through the valves, burns and pushes the piston. Torque, manifold pressure, revolutions and
   speed are results, they are not read from a table.

   NOTHING here was measured on the real car: there is no recorded drive of it. Sources: SOURCES.md.
   CATALOGUE: bore, stroke, compression, power, torque, idle speed, gear ratios, mass, tyres, battery voltage range.
   MANUALS: idle air flow, idle valve steps, idle spark advance, fuel pressure, thermostat, injector flow.
   ESTIMATE: ignition map, throttle flow, exact cam shape, heat loss, friction, inertia, clutch, tyres, starter, warm-up. */
(function (root) {
  'use strict';
  const SYS = typeof module !== 'undefined' ? require('./systems.js').CarSys : root.CarSys;      // brakes, steering, suspension and the rest of the car
  const PI = Math.PI, DEG = PI / 180, RG = 287, PREF = 101325;
  const clamp = (x, a, b) => x < a ? a : x > b ? b : x;
  const lerp = (xs, ys, x) => {
    if (x <= xs[0]) return ys[0];
    for (let i = 1; i < xs.length; i++) if (x <= xs[i]) return ys[i - 1] + (ys[i] - ys[i - 1]) * (x - xs[i - 1]) / (xs[i] - xs[i - 1]);
    return ys[ys.length - 1];
  };
  const G = {
    bore: 0.082, stroke: 0.071, rod: 0.121, chamber: 42.13e-6,         // compression ratio 9.9; same numbers as scripts/Internals_L3.py
    offset: [0, 540, 180, 360],                     // firing TDC of cylinders 1-4, order 1-3-4-2; cylinder 1 is at the belt
    // one valve of each kind per cylinder, opened by the cam through a bucket tappet with a shim
    // Angles after firing TDC; opening 33 before / 79 after and 47 before / 17 after the dead centres (2108 family), lift of the 2110 cam.
    intake: { peak: 473, lift: 0.0096, r: 0.0185, n: 1, accel: 0.5286, nose: 0.64815, half: 1.27409, v: 0.014, curve: 0.0216 },
    exhaust: { peak: 255, lift: 0.0093, r: 0.01575, n: 1, accel: 0.16579, nose: 0.68075, half: 1.06465, v: 0.0145, curve: 0.0213 },
    gears: [0, 40 / 11, 39 / 20, 38 / 28, 32 / 34, 29 / 37], reverse: 42 / 12, final: 63 / 17,
    shift: 0.55,                                    // s for one gear change of an ordinary driver (estimate)
    wheel: 0.2815, mass: 1190,                      // kerb 1040 kg + two people, the usual load of a factory test
    CdA: 0.335 * 2.03, roll: 0.0120, belt: 2.4,     // belt: alternator turns per crank turn
  };
  /* Everything that can later be made faulty, in one place. These are the values of a healthy car;
     new Car({ cond: { leak: 8e-6 } }) or car.cond.leak = 8e-6 changes one of them. */
  const HEALTHY = {
    leak: 0,                                        // m2, hole between the air flow sensor and the engine (torn vacuum hose)
    maf: 1,                                         // air flow sensor reading / real flow
    injector: [1, 1, 1, 1],                         // flow of each injector
    spark: [1, 1, 1, 1],                            // 0 = no spark in this cylinder
    railDiff: 3.5,                                  // bar the regulator keeps between the rail and the manifold
    regHose: 1,                                     // the regulator feels the manifold vacuum; 0 = its hose is off
    pump: 1,                                        // fuel pump strength: highest pressure and flow (weak pump or clogged filter)
    iacStuck: null,                                 // steps at which the idle valve is stuck
    tps: 0,                                         // % added to the throttle position reading
    crankSensor: 1, lambda: 1, coolantSensor: 0,    // signal present; signal present; degrees added to the reading
    crankDrop: null, relayDrop: null,               // { every, for }: seconds between losses of the signal or of the current, and their length
    since: 0,                                       // time at which these gaps started to count
    batR: 0.0062,                                   // ohm inside the battery; an old one has several times more
    alternator: 1, thermostat: 87, clutch: 1,       // output; opening temperature; torque capacity
    statStuck: null, fan: 1, heatX: 1,              // opening at which the thermostat is stuck; fan works; how much faster the heat runs
    timing: 1,                                      // timing belt; 0 = snapped, the camshaft and the water pump stand
    immo: 'in',                                     // immobiliser unit: in | out | bridge (unplugged, pins 9 and 18 joined)
    ...SYS.HEALTHY,
  };
  // four manifold runners of cast iron, then the front pipe up to the catalyst
  const PIPE = [{ d: 0.034, len: 0.27, n: 4, wall: 0.005, wind: 0.3 }, { d: 0.045, len: 0.50, n: 1, wall: 0.002, wind: 0.8 }];
  const AP = PI * G.bore ** 2 / 4, CR = G.stroke / 2, VD = AP * G.stroke;
  const T = {                                      // ESTIMATED tables of the control unit, tuned to the catalogue
    advRpm: [1000, 1500, 2000, 2500, 3000, 4000, 5000, 6000],
    advMap: [20, 40, 50, 60, 70, 80, 90, 100],
    adv: [[20, 20, 18, 16, 13, 11, 8, 6], [28, 28, 26, 24, 20, 16, 12, 9], [34, 34, 31, 28, 24, 20, 16, 12.5],
      [38, 37, 33, 30, 27, 23, 19, 15.5], [40, 38, 34, 32, 29, 25, 21, 18], [40, 39, 36, 34, 31, 28, 25, 22],
      [40, 40, 37, 35, 33, 30, 27, 25], [40, 40, 38, 36, 34, 31, 29, 27]],
    idleT: [-10, 20, 40, 60, 80], idleN: [1350, 1200, 1080, 920, 800], idleStep: [115, 88, 68, 50, 38],
    // effective flow area (mm2) of the 46 mm throttle against its opening (%); 0 % still leaks a little
    thr: [0, 3, 6, 10, 15, 20, 30, 40, 50, 60, 75, 100],
    area: [1.5, 6, 14, 31, 62, 102, 210, 345, 500, 660, 880, 1120],
    step: 0.235e-6,                                 // m2 of bypass per step of the idle valve
    inj: 1.63e-3, dead: 0.0009,                     // kg/s at 3 bar; seconds before the needle lifts
  };
  function advance(rpm, map) {
    const i = T.advRpm.map((_, k) => lerp(T.advMap, T.adv[k], map));
    return lerp(T.advRpm, i, rpm);
  }
  const drop = a => { const s = CR * Math.sin(a); return CR + G.rod - CR * Math.cos(a) - Math.sqrt(G.rod ** 2 - s * s); };
  const dDrop = a => { const s = Math.sin(a), c = Math.cos(a); return CR * s + CR * CR * s * c / Math.sqrt(G.rod ** 2 - (CR * s) ** 2); };
  function lift(v, deg) {                          // flat tappet: nose, constant speed, ramp; x in cam radians from the peak
    const x = Math.abs((deg - v.peak + 1080) % 720 - 360) * PI / 360;
    if (x >= v.half) return 0;
    if (x <= v.nose) return v.lift - v.curve * x * x / 2;
    if (x <= v.half - v.accel) return v.lift - v.v * v.nose / 2 - v.v * (x - v.nose);
    return v.v / v.accel * (v.half - x) ** 2 / 2;
  }
  const valveArea = (v, l) => v.n * TUNE.cd * Math.min(2 * PI * v.r * 0.94 * l, PI * v.r ** 2 * 0.80);
  const u = t => 690 * t + 0.08 * t * t, uInv = e => (-690 + Math.sqrt(690 * 690 + 0.32 * e)) / 0.16;
  const GAM = 1.36, CRIT = (2 / (GAM + 1)) ** (GAM / (GAM - 1)), CHOKE = Math.sqrt(GAM) * (2 / (GAM + 1)) ** ((GAM + 1) / (2 * (GAM - 1)));
  function orifice(A, pu, tu, pd) {                // mass flow, pu >= pd
    const r = pd / pu;
    let f;
    if (r <= CRIT) f = CHOKE;
    else if (r > 0.985) f = 0.1723 * (1 - r) / 0.015;
    else f = Math.sqrt(2 * GAM / (GAM - 1) * (r ** (2 / GAM) - r ** ((GAM + 1) / GAM)));
    return A * pu / Math.sqrt(RG * tu) * f;
  }

  // Tuned until the full load curve met the catalogue (calibrate.js full): intake runner area, length, loss and port
  // volume, valve flow, warming of the air in the manifold, burn length, burnt share, wall heat, friction.
  const TUNE = { A: 1.0e-3, L: 0.428, loss: 3500, V: 2.7e-4, cd: 0.70, warm: 24, burn: 54, eta: 0.84, wall: 1.48, fric: 0.28, plenum: 3.0e-3, tail: 6.1e-4 };

  class Car {
    constructor(o = {}) {
      const amb = this.amb = { p: 101325, T: 293, slope: 0 };
      this.pedal = 0; this.brake = 0; this.clutchPedal = 0; this.gear = 0; this.wantGear = 0; this.shift = 1; this.auto = true;
      this.key = 0; this.cranking = false; this.cond = { ...structuredClone(HEALTHY), ...o.cond };
      this.t = 0; this.th = (o.start ?? 95) * DEG; this.w = 0; this.thr = 0; this.steps = 85; this.idleI = 0;
      this.maf = 0; this.seg = 0; this.load = 1.2e-4; this.purge = 0; this.vac = 0; this.extraFuel = 0;
      this.cool = o.warm === false ? 293 : 363; this.oil = this.cool; this.fan = 0; this.stat = 0; this.rad = 300;
      this.pm = amb.p; this.pe = amb.p; this.Te = 500; this.Tcat = o.warm === false ? 285 : 620; this.wall = o.warm === false ? [293, 293] : [600, 520]; this.lamC = 1; this.Tin = 500; this.o2 = 0.5;
      this.soc = 0.92; this.V = 12.6; this.camLag = 0; this.sol = 0; this.solT = 0; this.clicks = 0; this.dem = 0; this.fq = 0; this.fanOn = 0; this.I = {}; this.railP = 0; this.sync = 0;
      this.lamS = 0.45; this.lamR = 0.7; this.trim = 0; this.lamE = 1; this.lamQ = [];
      this.v = 0; this.ww = 0; this.x = 0; this.acc = 0;
      this.hold = null; this.log = []; this.fuelUsed = 0; this.fuelRate = 0; this.torque = 0; this.tq = 0; this.airRate = 0;
      this.adv = 5; this.inj = 0; this.cut = false; this.running = false; this.heat = 0; this.pMax = 0;
      this.cyl = G.offset.map((off, i) => ({
        i, off, T: 300, air: 0, burnt: 0, fuel: 0, p: amb.p, V: 0, pp: amb.p, q: 0, pf: 0, sprayed: 0, target: 0, injT: 0, todo: 0,
        fired: false, sparked: false, x: 0, m0: 0, dur: 55, li: 0, le: 0, fi: 0, fe: 0, spark: -1, last: 0, trapped: 0, ve: 0, peak: 0, lastPeak: 0, dq: 0, lam: 1,
      }));
      for (const c of this.cyl) { c.V = this.vol(c); c.air = c.p * c.V / (RG * c.T); c.deg = this.local(c); }
      SYS.init(this, G, o.warm !== false);
    }
    local(c) { return ((this.th / DEG - c.off) % 720 + 720) % 720; }      // 0 = firing TDC, 180-360 exhaust, 360-540 intake
    vol(c) { return G.chamber + AP * drop(this.th - c.off * DEG); }
    get rpm() { return this.w * 30 / PI; }
    get map() { return this.pm / 1000; }
    get kmh() { return this.v * 3.6; }
    say(k, s) { this.log.push({ t: this.t, k, s }); if (this.log.length > 60) this.log.shift(); }
    /* Gas through a hot pipe: turbulent flow inside, wind and radiation outside, the wall as a store of heat.
       Lengths from the 3D model; inner diameters, wall thickness, emissivity and the share of the wind are estimates. */
    wallT(k, T, m, h) {
      const p = PIPE[k], A = PI * p.d * p.len * p.n, W = this.wall[k];
      if (m < 1e-5) { this.wall[k] += (this.amb.T - W) * h * 0.002; return W; }
      const hi = 1.5 * 0.0207 * (4 * m / p.n / (PI * p.d * 4.3e-5)) ** 0.8 * 0.075 / p.d;      // 1.5: bends and pulses
      const ho = 8 + p.wind * 14 * Math.sqrt(Math.max(this.v, 0)), k1 = 1 - Math.exp(-hi * A / (m * 1150)), Qi = m * 1150 * k1 * (T - W);
      this.wall[k] += (Qi - A * (ho * (W - this.amb.T) + 0.8 * 5.67e-8 * (W ** 4 - this.amb.T ** 4))) * h / (A * p.wall * 7800 * 550);
      return T - k1 * (T - W);
    }
    ratio() { return this.gear === 0 ? 0 : this.gear < 0 ? -G.reverse * G.final : G.gears[this.gear] * G.final; }
    start() { if (!this.running) { this.key = 1; this.cranking = true; this.crankT = 0; this.say('start', 'Startér zabral, baterie dodává velký proud'); } }
    stop() { this.key = 0; this.cranking = false; }
    setGear(g) { if (g !== this.wantGear) { this.wantGear = g; this.shift = 0; } }

    step(dt) {                                      // advance by dt seconds
      let left = dt, n = 0;
      while (left > 1e-12 && n++ < 60000) {
        const h = Math.min(left, 0.0004, 1.0 * DEG / Math.max(this.w, 1));
        this.micro(h); left -= h;
      }
    }

    // Air one cylinder gets, as the control unit knows it: air counted by the flow sensor during half a crank turn.
    // While the throttle moves, that air also fills the plenum, so the unit limits the reading by throttle and speed.
    airEst() { return this.running || this.hold ? clamp(this.load, 2e-5, 6.2e-4) : 3.9e-4; }
    micro(h) {
      const amb = this.amb, rpm = this.rpm, ign = this.key > 0;
      this.t += h;
      const gap = q => !!q && (this.t - this.cond.since) % q.every > q.every - q.for;
      // the control unit, the pump, the coils and the injectors live behind the main relay and need about 6.3 V (estimate)
      const on = this.ecu = ign && !gap(this.cond.relayDrop) && (this.V > 6.3 || this.t < 0.01);
      const crankOk = !!this.cond.crankSensor && !gap(this.cond.crankDrop);
      this.tach = on && crankOk ? rpm : 0;             // the needle gets its signal from the control unit
      this.kline = ign && this.cond.immo !== 'out';    // the diagnostic line runs through the plug of the immobiliser
      // ---------------------------------------------------------------- electrics
      const cond = this.cond, nA = rpm * G.belt, aMax = Math.max(0, 80 * cond.alternator * (1 - Math.exp(-(nA - 1000) / 1500)));
      let IS = 0, TS = 0;
      if (this.cranking && ign) {
        // the magnetic switch pulls in above 8 V and lets go below 5.5 V (estimates): a flat battery makes it click
        if (!this.sol && this.V > 8 && this.t > this.solT) this.sol = 1;
        if (this.sol && this.V < 5.5) { this.sol = 0; this.solT = this.t + 0.12; this.clicks++; }
        const K = 0.40, R = 0.027;
        if (this.sol) { IS = Math.max(0, (this.V - K * this.w) / R); TS = 0.8 * K * IS; }
        this.crankT += h;
        if (rpm > 480 && this.crankT > 0.3 && this.lastFire > this.t - 0.3) { this.cranking = false; this.running = true; this.say('run', 'Motor chytil a běží sám, startér odpojen'); }
        if (this.crankT > 8) { this.cranking = false; }
      } else this.sol = 0;
      const load = on ? 9 + 6 + (this.fanOn ? 13 : 0) + 6 + this.sysA : (ign ? 4 : 0.03) + this.sysA;
      const voc = 11.85 + 1.05 * this.soc - 7 * Math.exp(-this.soc / 0.004), set = 14.1;      // the voltage of an empty battery collapses
      this.surf = Math.max(0, (this.surf || 0) + (this.cranking ? h * 1.2 : -(this.surf || 0) * h / 50)); if (this.surf > 1) this.surf = 1;
      const need = load + (set - voc) / 0.3 + 26 * this.surf,        // after a start the battery takes back what the starter used
        IA = this.running && ign ? Math.min(aMax, Math.max(need, 0)) : 0;
      const IB = IA - load - IS;                     // + charging
      const V = IB >= 0 ? Math.min(set, voc + 0.3 * IB) : voc + cond.batR * IB;
      this.V += (V - this.V) * Math.min(1, h * 400);
      this.soc = clamp(this.soc + IB * h / (55 * 3600), 0, 1);
      this.I = { bat: IB, alt: IA, load, start: IS };
      const TA = this.w > 20 ? this.V * IA / 0.62 / this.w : 0;
      const pumpOn = on && (rpm > 60 || this.t - (this.keyT ?? -9) < 2);
      if (on && this.keyT === undefined) this.keyT = this.t;
      if (!on) this.keyT = undefined;
      this.pump = pumpOn;
      // the regulator keeps the pressure above that in the manifold, the rest of the petrol returns to the tank
      // but only as far as the pump can: its pressure falls with the petrol taken out (6.5 bar with no flow, 23 g/s with no pressure, estimates)
      this.fq += (this.dem / h - this.fq) * Math.min(1, h / 0.15); this.dem = 0;
      const pumpS = cond.pump * Math.min(1, this.V / 12), pumpP = pumpS > 0 ? Math.max(0, 6.5 * pumpS * (1 - this.fq / (0.023 * pumpS))) : 0;
      const railSet = Math.min(Math.max(0, cond.railDiff - (amb.p - this.pm) / 1e5 * cond.regHose), pumpP);
      this.railP += ((pumpOn ? railSet : 0) - this.railP) * h * (pumpOn ? 8 : this.running ? 3 : 0.02);
      const injRate = T.inj * Math.sqrt(Math.max(0, this.railP + (amb.p - this.pm) / 1e5) / 3);
      const injNom = T.inj * Math.sqrt(3.5 / 3);      // the control unit counts with a right pressure, it does not measure it

      // ---------------------------------------------------------------- control unit
      const clt = this.cool - 273;
      const seen = clt + cond.coolantSensor;
      // after a cold start: slightly later spark warms the catalyst (estimate)
      const heat = this.catHeat = this.running && clt < 60 ? clamp((60 - this.runT) / 20, 0, 1) : 0;
      const target = lerp(T.idleT, T.idleN, seen) + (this.fan ? 20 : 0);
      if (this.t >= (this.tick || 0)) { this.tick = this.t + 0.01; this.tps = clamp(this.thr + cond.tps, 0, 100); }
      this.idleN = target;
      // the pedal pulls the throttle by a cable: the plate follows the foot, no computer in between
      const foot = this.auto && this.shift < 1 ? 0 : this.pedal;      // the driver lifts while changing gear
      this.thrWant = 100 * foot;
      this.thr += clamp((this.thrWant - this.thr) * Math.min(1, h / 0.025), -h * 900, h * 900);
      const tps = this.tps, idleMode = tps < 1.5;
      this.dTps = (this.dTps || 0) + ((tps - (this.tpsWas ?? tps)) / h - (this.dTps || 0)) * Math.min(1, h / 0.03); this.tpsWas = tps;
      // idle valve: a stepper motor opens the bypass round the closed throttle
      const eI = clamp((target - rpm) / 100, -2, 3);
      if (this.running && idleMode && !this.cut && rpm - target < (Math.abs(this.kmh) < 3 && this.runT > 3 ? 1500 : 700)) this.idleI = clamp(this.idleI + eI * h * (rpm - target < 150 ? 14 : this.runT > 1.5 && Math.abs(this.kmh) < 3 ? 4 : 0), -45, 70);
      if (this.running) this.runT = (this.runT || 0) + h; else this.runT = 0;
      const over = rpm - target;                    // more air at higher speed, so that the engine does not choke when the foot leaves the pedal
      let wantS = this.cranking ? lerp([-10, 20, 80], [170, 135, 85], seen) : !on ? 85
        : lerp(T.idleT, T.idleStep, seen) + this.idleI + (this.fan ? 3 : 0) + (idleMode ? (eI > 0 ? 12 : 5) * eI : 12) + lerp([0, 100, 400, 1500, 3000], [0, 2, 15, 36, 44], over) + 40 * Math.exp(-this.runT / 0.7);
      if (this.cond.iacStuck !== null) wantS = this.cond.iacStuck;
      this.steps += clamp(clamp(wantS, 0, 255) - this.steps, -h * 170, h * 170);
      const limit = rpm > 6200;
      const cutWas = this.cut;
      this.cut = !on || limit || (this.runT > 2 && idleMode && rpm > target + (cutWas ? 600 : 1000));
      if (this.cut && !cutWas && on && !limit) this.say('cut', 'Plyn puštěný v otáčkách: vstřik vypnutý, auto brzdí motorem');
      if (this.running && rpm < 250) { this.running = false; this.say('stall', 'Motor zhasl'); }
      // load: air counted since the last half turn
      const half = Math.floor(this.th / PI);
      this.seg += this.maf * h;
      if (this.cranking) this.load = 3.9e-4;         // too slow for the flow sensor: a fixed starting dose
      if (half !== this.half) {
        if (this.half !== undefined && this.w > 20) {
          const top = 1.1 * Math.min((lerp(T.thr, T.area, tps) * 1e-6 + this.steps * T.step) * 240 * PI / this.w, 4.3e-4);
          this.load += (Math.min(this.seg, top) - this.load) * 0.45;
        }
        this.half = half; this.seg = 0;
      }
      const mapK = this.map;
      const mapAdv = advance(rpm, mapK);
      if (idleMode) {                                 // at idle the spark reacts faster than the throttle and keeps the speed
        this.rf = (this.rf ?? rpm) + (rpm - (this.rf ?? rpm)) * Math.min(1, h / 0.25);
        const a = 11 - 5 * heat, b = clamp(a + (target - rpm) * 0.05 - (rpm - this.rf) * 0.12, a - 9, a + 12), k = this.runT > 2 ? clamp((rpm - target - 250) / 400, 0, 1) : 0;
        this.adv = b + (mapAdv - b) * k;
      } else { this.adv = mapAdv; this.rf = rpm; }
      if (this.cranking) this.adv = 6;
      if (this.hold && this.hold.adv !== undefined) this.adv = this.hold.adv;
      const rich = tps > 70 ? 0.88 : 1;
      this.closed = rich === 1 && this.running && !this.cut && seen > 25 && this.runT > 20 * clamp((60 - clt) / 40, 0, 1) && !!cond.lambda;
      const cold = this.cranking ? 1 + 1.2 * clamp((60 - seen) / 60, 0, 1) + 0.15 : 1 + 0.12 * clamp((50 - seen) / 50, 0, 1) * (this.closed ? 0 : 1);
      if (this.closed) this.trim = clamp(this.trim + (this.lamS > 0.45 ? -1 : 1) * h * (0.03 + 0.1 * clamp(rpm / 3000, 0, 1)), -0.2, 0.2);
      else this.trim += (0 - this.trim) * Math.min(1, h * 3);
      const AFR = 14.6, LHV = 43.2e6;
      // canister purge: when warm and off idle, the engine drinks the petrol vapour from the canister
      this.purge += ((this.closed && clt > 60 ? clamp((this.load - 1.0e-4) / 2e-4, 0.05, 0.6) : 0) - this.purge) * Math.min(1, h);
      const fP = this.purge * 1.6e-6 * (this.pm < amb.p ? orifice(1, amb.p, amb.T, this.pm) : 0); this.fPurge = fP;

      // ---------------------------------------------------------------- crank rotation and cylinders
      const dth = this.w * h, Up = 2 * G.stroke * this.w / (2 * PI), Tman = amb.T + TUNE.warm + (this.cool - amb.T) * 0.12;
      let Mg = 0, raw = 0, dmMan = 0, dmExh = 0, heExh = 0, wall = 0;
      this.th += dth; if (!cond.timing) this.camLag += dth;
      for (const c of this.cyl) {
        const was = c.deg, deg = c.deg = this.local(c), a = deg * DEG, V = G.chamber + AP * drop(a), dV = V - c.V;
        const cam = ((deg - this.camLag / DEG) % 720 + 720) % 720, li = c.li = lift(G.intake, cam), le = c.le = lift(G.exhaust, cam);
        const pass = d => was <= d ? deg > d && deg - was < 90 : deg > d && deg < was - 600;
        let m = c.air + c.burnt + c.fuel, E = m * u(c.T) - c.p * dV;
        // runner: a column of air with inertia feeding a small port volume in front of the valve
        c.q += ((this.pm - c.pp) * TUNE.A / TUNE.L - c.q * Math.abs(c.q) * TUNE.loss - c.q * 30) * h;
        let fi = 0, fe = 0;
        if (li > 1e-5) {
          const A = valveArea(G.intake, li);
          fi = c.pp > c.p ? orifice(A, c.pp, Tman, c.p) : -orifice(A, c.p, c.T, c.pp) * 0.8;
          // never move more gas in one step than would level both pressures, otherwise the solution chatters
          const eq = 0.6 * Math.abs(c.pp - c.p) / (1.35 * RG * (c.T / V + Tman / TUNE.V)) / h;
          fi = clamp(fi, -eq, eq);
          let d = fi * h;
          if (d >= 0) {
            const k = Math.min(1, d / (c.pp * TUNE.V / (RG * Tman)));
            const fu = c.pf * k; c.pf -= fu;
            // exhaust gas pushed back into the port returns first
            const b = Math.min(d, c.back || 0); c.back = (c.back || 0) - b;
            c.air += Math.max(d - b, 0); c.burnt += b; c.fuel += fu;
            E += d * (u(Tman + (b ? 250 : 0)) + RG * Tman) - fu * 330e3 * 0.55;
          } else {
            const f = -d / m; c.back = (c.back || 0) + c.burnt * f; c.pf += c.fuel * f;
            c.air *= 1 - f; c.burnt *= 1 - f; c.fuel *= 1 - f; E += d * (u(c.T) + RG * c.T);
          }
        }
        c.pp = Math.max(8000, c.pp + (c.q - fi) * h * 1.3 * RG * Tman / TUNE.V);
        dmMan -= c.q * h;
        if (le > 1e-5) {
          const A = valveArea(G.exhaust, le);
          fe = c.p > this.pe ? orifice(A, c.p, c.T, this.pe) : -orifice(A, this.pe, this.Te, c.p) * 0.8;
          const eq = 0.6 * Math.abs(c.p - this.pe) / (1.35 * RG * (c.T / V + this.Te / 2.2e-3)) / h;
          fe = clamp(fe, -eq, eq);
          const d = fe * h;
          if (d >= 0) {
            const f = Math.min(0.5, d / m); if (!c.fired) raw += c.fuel * f; c.air *= 1 - f; c.burnt *= 1 - f; c.fuel *= 1 - f;
            E -= f * m * (u(c.T) + RG * c.T); dmExh += f * m; heExh += f * m * c.T;
          } else { c.burnt -= d; E -= d * (u(this.Te) + RG * this.Te); dmExh += d; heExh += d * this.Te; }
        }
        c.fi = fi; c.fe = fe;
        // injection: computed while the previous exhaust stroke runs, sprayed onto the closed intake valve
        if (pass(200)) {
          c.target = 0; c.sprayed = 0;
          if (this.sync > 1.2 && !this.cut && on && this.railP > 0.8 && crankOk)
            c.target = this.airEst() / AFR / rich * cold * (1 + this.trim) * (1 + clamp(this.dTps, 0, 400) * 0.0006);
          c.todo = c.target;
        }
        if (c.target > 0 && deg > 200 && deg < 560) {      // pedal pressed after the main dose was computed: add an extra one
          const need = this.airEst() / AFR / rich * cold * (1 + this.trim);
          if (need > c.target * 1.08) { c.todo += need - c.target; c.target = need; this.extra = this.t; }
        }
        if (c.target) this.inj = (c.target / injNom + T.dead) * 1000;      // ms, with the time before the needle lifts
        else if (this.cut) this.inj = 0;
        c.injT = c.todo > 0 ? 1 : 0;
        if (c.injT) { const k = Math.min(c.todo, injNom * h); c.todo -= k; const w = k * injRate / injNom * cond.injector[c.i]; c.pf += w; c.sprayed += w; this.fuelUsed += w; this.dem += w; }
        c.pf += fP * h / 4 / AFR;                    // vapour from the canister
        // intake valve closed: what is trapped decides the work of this cycle
        if (pass(604)) {
          c.trapped = c.air; c.ve = clamp(c.air * RG * Tman / (VD * this.pm), 0.2, 1.3); c.vm = this.pm; c.lam = c.fuel > 1e-8 ? c.air / c.fuel / AFR : 9;
          c.res = c.burnt / (c.air + c.burnt); c.sparked = false; c.fired = false; this.airCycle = c.air;
        }
        if (pass(180)) { c.lastPeak = c.peak; c.peak = 0; this.lamQ.push({ t: this.t + 0.05 + 4 / Math.max(rpm, 200) * 60 / 4, l: c.fired ? c.lam : 9 }); }
        // spark and burning
        const sp = 720 - this.adv;
        if (!c.sparked && deg > 604 && deg >= sp || (!c.sparked && deg < 40 && c.trapped > 0)) {
          c.sparked = true; c.spark = this.t;
          if (on && this.sync > 1 && crankOk && cond.spark[c.i] && c.lam > 0.55 && c.lam < 1.55 && c.res < 0.50) {
            c.fired = true; this.lastFire = this.t; c.x = 0; c.a0 = deg; c.f0 = c.fuel; c.air0 = c.air; c.b0 = c.burnt;
            c.dur = (TUNE.burn + 9 * Math.sqrt(rpm / 2500) + 75 * Math.max(0, c.res - 0.06) + 60 * Math.max(0, c.lam - 1.05)) * (this.cranking ? 0.8 : 1) * (1 + 0.35 * clamp((345 - this.cool) / 60, 0, 1));
          }
        }
        c.dq = 0;
        if (c.fired && c.x < 1) {
          const y = ((deg - c.a0 + 720) % 720) / c.dur, x = y >= 1 ? 1 : 1 - Math.exp(-5.2 * y ** 2.9), dx = Math.max(0, x - c.x);
          const use = Math.min(c.f0, c.air0 / AFR);
          c.dq = use * dx * LHV * TUNE.eta * (1 - 0.12 * clamp((345 - this.cool) / 60, 0, 1)); E += c.dq; c.x = x;
          const ox = Math.min(c.air, use * AFR * dx), fu = Math.min(c.fuel, c.f0 * dx);
          c.air -= ox; c.fuel -= fu; c.burnt += ox + fu;
        }
        // heat to the walls (Woschni)
        const pk = c.p / 1000, ws = 2.28 * Up + 0.5 + (c.fired && c.x > 0 && deg < 180 ? 3.24e-3 * 0.6 * 350 * Math.min(1, pk / 2500) * 6 : 0);
        const hc = 3.26 * G.bore ** -0.2 * pk ** 0.8 * c.T ** -0.55 * ws ** 0.8;
        const Q = hc * (2 * AP + PI * G.bore * (V - G.chamber) / AP + 0.002) * (c.T - (this.cool + 60)) * h * TUNE.wall;
        E -= Q; wall += Q;
        m = c.air + c.burnt + c.fuel;
        c.T = clamp(uInv(E / m), 200, 3400); c.V = V; c.p = m * RG * c.T / V;
        if (c.p > c.peak) c.peak = c.p;
        c.M = (c.p - amb.p) * AP * dDrop(a); Mg += c.M;
      }
      // ---------------------------------------------------------------- intake plenum and exhaust
      const Ath = lerp(T.thr, T.area, this.thr) * 1e-6 + this.steps * T.step;
      const jet = A => this.pm < amb.p ? orifice(A, amb.p, amb.T, this.pm) : -orifice(A, this.pm, Tman, amb.p);
      const fT = jet(Ath), fL = cond.leak ? jet(cond.leak) : 0;
      this.fThr = fT; this.fIdle = fT * this.steps * T.step / Ath; this.fLeak = fL;
      const fM = this.hold && this.hold.map ? -dmMan / h : fT;      // on the test bench the pressure is held, so the air is counted at the runners
      this.maf += (Math.max(fM, 0) * cond.maf - this.maf) * Math.min(1, h / 0.012);      // hot film sensor, answers in about 12 ms
      if (this.hold && this.hold.map) this.pm = this.hold.map * 1000;
      else this.pm = Math.max(9000, this.pm + ((fT + fL + fP) * h + dmMan) * 1.25 * RG * Tman / TUNE.plenum);
      this.airRate += (fT - this.airRate) * Math.min(1, h * 12);
      const mE = this.pe * 2.2e-3 / (RG * this.Te);
      const out = this.pe > amb.p ? orifice(TUNE.tail, this.pe, this.Te, amb.p) : -orifice(TUNE.tail, amb.p, 500, this.pe);
      this.fExh = out;
      let tE = (mE * this.Te + heExh) / Math.max(mE + dmExh, 1e-6);
      tE -= (tE - 380) * h * (0.9 + 25 * Math.abs(out));
      this.pe = clamp((mE + dmExh - out * h) * RG * tE / 2.2e-3, 60000, 300000); this.Te = clamp(tE, 285, 1400);
      const o = Math.max(out, 0);
      // On the way to the catalyst the gas warms the manifold and the front pipe, those give heat to the air and by radiation.
      const Tm = this.wallT(0, this.Te, o, h), Tin = this.Tin = this.wallT(1, Tm, o, h);
      // In the catalyst CO, HC and hydrogen burn with the oxygen that is left: 17.7 MJ for each kg of oxygen. Near lambda 1 both are there,
      // rich gas has little oxygen, lean gas little to burn. Shares of the gas after a petrol engine: estimate.
      this.lamC += (clamp(this.lamE, 0.6, 1.6) - this.lamC) * Math.min(1, h * 3);
      const e1 = Math.exp(-Math.abs(this.lamC - 1) / 0.1), o2 = this.lamC < 1 ? 0.0077 * e1 : 0.0077 + 0.2 * (this.lamC - 1), burn = this.lamC < 1 ? 0.0077 + 0.3 * (1 - this.lamC) : 0.0035 + 0.0042 * e1;
      const lit = clamp((this.Tcat - 520) / 120, 0, 1);    // it starts to work at about 250-370 degrees C
      this.heatC = (this.running && !this.cut ? o * 17.7e6 * Math.min(o2, burn) : 0) * lit + (raw / h) * 43.2e6 * 0.5 * lit;      // W; petrol of a dead cylinder burns here too (half of it, estimate)
      this.Tcat += (o * 1150 * (Tin - this.Tcat) + this.heatC - (this.Tcat - amb.T) * 1.9) * h / 1500;

      // oxygen sensors: gas reaches them late, the catalyst stores oxygen
      while (this.lamQ.length && this.lamQ[0].t < this.t) this.lamE = this.lamQ.shift().l;
      const sLam = this.lamE < 1 ? 0.86 : 0.08;
      this.lamS += (sLam - this.lamS) * Math.min(1, h * 22);
      if (this.running) this.o2 = clamp(this.o2 + (Math.min(this.lamE, 3) - 1) * o * h * 220, 0, 1);
      this.lamR += ((this.o2 > 0.97 ? 0.05 : 0.74 - 0.05 * this.o2) - this.lamR) * Math.min(1, h * 4);

      // ---------------------------------------------------------------- torque, clutch, gearbox, wheels, car
      const pk = Math.max(...this.cyl.map(c => c.lastPeak)) / 1e5;
      const visc = 1 + 5 * Math.exp(-(this.oil - 263) / 30);
      const fmep = ((TUNE.fric + 0.0045 * pk + 0.055 * Up) * visc + 0.0016 * Up * Up + 0.10) * 1e5;
      const TF = fmep * 4 * VD / (4 * PI) * Math.tanh(this.w / 1.5);
      const Me = Mg - TF - TA + TS;
      this.Mnow = Mg - TF - TA;
      this.tq += ((this.w < 3 ? 0 : this.Mnow) - this.tq) * Math.min(1, h * Math.max(this.w, 5) / 12);
      if (this.hold && this.hold.rpm) { this.w = this.hold.rpm * PI / 30; }
      else {
        if (this.shift < 1) {
          this.shift = Math.min(1, this.shift + h / G.shift);
          if (this.shift > 0.35 && this.gear !== this.wantGear) { this.gear = this.wantGear; this.say('gear', this.gear ? `Zařazeno: ${this.gear < 0 ? 'zpátečka' : this.gear + '. stupeň'}` : 'Neutrál'); }
        }
        const r = this.ratio();
        let grip = this.shift < 1 ? clamp((this.shift - 0.5) / 0.5, 0, 1) : 1;
        const wi = this.ww * r;                      // clutch disc speed
        if (this.auto) { const sl = Math.abs(wi) < this.w - 3 || wi < 85 ? clamp((rpm - 830 - 250 * (1 - this.pedal)) / 1000, 0, 1) : 1; grip *= wi * 30 / PI > 1000 ? 1 : Math.min(1, sl * 0.9); }
        else grip *= 1 - clamp((this.clutchPedal - 0.25) / 0.5, 0, 1);
        this.grip = r ? grip : 0; this.wi = wi;
        const cap = 190 * cond.clutch * this.grip, TC = r ? clamp(160 * (this.w - wi), -cap, cap) : 0;
        this.TC = TC; this.slipP = Math.abs(TC * (this.w - wi));      // W, heat in the clutch
        this.w += (Me - TC) * h / 0.115;
        if (this.w < 0) this.w = 0;
        if (this.w > 1 && !this.cranking && !this.running && on && cond.timing && this.lastFire > this.t - 0.3 && rpm > 420) this.running = true;
        const eff = 0.93;
        SYS.drive(this, h, TC * r * (TC * this.ww >= 0 ? eff : 1 / eff), r ? 0.012 * r * r : 0, G);
      }
      if (this.w > 5 && on && crankOk) this.sync = Math.min(2, this.sync + dth / (2 * PI)); else this.sync = 0;
      if (this.auto && this.autoShift && this.shift === 1 && this.gear > 0) this.shiftLogic(rpm);
      this.pMax = pk;
      this.follow(h);

      // ---------------------------------------------------------------- heat
      const Qw = wall / h + TF * this.w * 0.6;
      this.stat = cond.statStuck ?? clamp((this.cool - 273 - cond.thermostat) / 15, 0, 1);
      if (seen > 104) this.fan = 1; else if (seen < 99) this.fan = 0;
      if (!on) this.fan = 0; this.fanOn = this.fan && cond.fan ? 1 : 0;
      const air = 5 + 95 * Math.sqrt(Math.max(this.v, 0)) + this.fanOn * 420, Qr = this.stat * air * (this.cool - amb.T) * 1.6;
      this.cool += (Qw - Qr - (this.cool - amb.T) * (6 + 3 * Math.sqrt(Math.max(this.v, 0))) - this.Qheat) * h * cond.heatX / 72e3;
      this.rad += (Qr / (air * 1.6 + 1) + amb.T - this.rad) * h * 0.2;
      this.oil += (this.cool + 6 + rpm * 0.002 - this.oil) * h * cond.heatX / 160;
    }
    /* What follows a quick pedal movement, in the order it really happens; times are results of the calculation. */
    follow(h) {
      const c = this.chain, p = this.pedal, map = this.map;
      this.pSlow = (this.pSlow ?? p) + (p - (this.pSlow ?? p)) * Math.min(1, h / 0.12);
      if (this.running && Math.abs(p - this.pSlow) > 0.2 && (!c || c.up !== p > this.pSlow || this.t - c.t0 > 1.5)) {
        const up = p > this.pSlow;
        this.pSlow = p;
        this.chain = { t0: this.t, up, map0: map, thr0: this.thr, tq0: this.tq, rpm0: this.rpm, v0: this.v, air0: Math.max(...this.cyl.map(q => q.trapped)), done: {}, items: [] };
        this.chain.items.push({ id: 'pedal', ms: 0, v: p });
        return;
      }
      if (!c || this.t - c.t0 > 3) return;
      const hit = (id, ok, v) => { if (ok && !c.done[id]) { c.done[id] = 1; c.items.push({ id, ms: (this.t - c.t0) * 1000, v }); } };
      if (c.up) {
        if (this.shift < 1 && c.items.length === 1) c.wait = 1;          // the automatic clutch is still busy with a gear
        if (c.wait && this.shift >= 1) hit('shift', true, this.gear);
        hit('move', this.thr > c.thr0 + 1, this.thr);
        hit('open', this.thr > c.thr0 + 0.9 * (this.thrWant - c.thr0) && this.thrWant > c.thr0 + 3, this.thr);
        hit('map', map > c.map0 + 0.8 * (this.amb.p / 1000 - c.map0) && this.amb.p / 1000 - c.map0 > 8, map);
        hit('dose', this.extra > c.t0, this.inj);
        const q = this.cyl.find(q => q.fired && q.spark > c.t0 && q.trapped > c.air0 * 1.25);
        hit('fire', !!q, q ? { cyl: q.i + 1, air: q.trapped / c.air0 } : 0);
        hit('torque', c.done.fire && this.tq > Math.max(c.tq0 + 25, 50), this.tq);
        hit('wheels', this.gear && this.Fx > 600 && this.tq > c.tq0 + 20, this.Fx);
        hit('speed', this.gear ? this.v > c.v0 + 0.278 : this.rpm > c.rpm0 * 1.5, this.gear ? this.kmh : this.rpm);
      } else {
        hit('close', this.thrWant < c.thr0 - 3 && this.thr < this.thrWant + 1.5, this.thr);
        hit('cut', this.cut, this.rpm);
        hit('vacuum', map < c.map0 - 0.7 * (c.map0 - 24) && c.map0 > 35, map);
        hit('brake', this.tq < -5, this.tq);
      }
    }
    shiftLogic(rpm) {
      const up = 1900 + 3600 * this.pedal ** 1.6, dn = 1150 + 1500 * this.pedal ** 2;
      if (this.t - (this.lastS || 0) < 1.2) return;
      if (rpm > up && this.gear < 5 && this.grip > 0.9) { this.setGear(this.gear + 1); this.lastS = this.t; }
      else if (rpm < dn && this.gear > 1) { this.setGear(this.gear - 1); this.lastS = this.t; }
    }
  }
  root.CarSim = { Car, G, T, TUNE, HEALTHY, lift, drop, advance, lerp, VD };
})(typeof module !== 'undefined' ? module.exports : window);

/* Светлячок · роль 9 · звук и музыка. Синтез на Web Audio, внешних файлов нет.
   Музыка адаптивная: слои включаются по уровню угрозы 0..1 (его считает движок).
   Один и тот же код играет вживую и рендерится офлайн (art/../audio/*.wav) — см. tools/render_audio.py.
   Все числа — в SVAudio.cfg (можно переопределить блоком "AUDIO" в balance.json). */
(function () {
'use strict';
const cfg = {
  master: .66, music: .7, sfx: .9, bpm: 84,
  attack: 1.5, release: 4,            // сглаживание угрозы: растёт за ~1,5 с, спадает за ~4 с
  dawnTime: 3,                         // за сколько музыка «светлеет» к мажору на рассвете
  duckLP: 900, duckGain: .55,          // на паузе выбора улучшения музыка приглушается
  layers: { arp: [.12, .3], bass: [.3, .5], strings: [.55, .75], tension: [.8, .95] }, // порог включения слоя по угрозе
  limit: { shoot: .05, hit: .06, kill: .07, gem: .045, hurt: .25, fade: .15, flash: .2 } // мин. интервал между одинаковыми звуками, с
};
const mtof = m => 440 * Math.pow(2, (m - 69) / 12);
const sm = (x, a, b) => { x = Math.max(0, Math.min(1, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
const rnd = Math.random;

/* ---------- узлы ---------- */
const NB = new WeakMap();
function nbuf(c) { let b = NB.get(c); if (!b) { b = c.createBuffer(1, c.sampleRate * 2, c.sampleRate); const d = b.getChannelData(0); let s = 12345; for (let i = 0; i < d.length; i++) { s = (s * 1664525 + 1013904223) >>> 0; d[i] = s / 2147483648 - 1; } NB.set(c, b); } return b; }

function makeGraph(c) {
  const m = c.createGain(); m.gain.value = cfg.master;
  const comp = c.createDynamicsCompressor(); comp.threshold.value = -14; comp.knee.value = 12; comp.ratio.value = 3.5; comp.attack.value = .01; comp.release.value = .25;
  const lim = c.createDynamicsCompressor(); lim.threshold.value = -6; lim.knee.value = 0; lim.ratio.value = 20; lim.attack.value = .002; lim.release.value = .1; // страховка от клиппинга
  m.connect(comp); comp.connect(lim); lim.connect(c.destination);
  const an = c.createAnalyser(); an.fftSize = 2048; lim.connect(an);
  const mus = c.createGain(); mus.gain.value = cfg.music;
  const lp = c.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 18000; mus.connect(lp); lp.connect(m);
  const sfx = c.createGain(); sfx.gain.value = cfg.sfx; sfx.connect(m);
  const echo = (time, fb, cut, to) => { const d = c.createDelay(1), f = c.createGain(), l = c.createBiquadFilter(), s = c.createGain();
    d.delayTime.value = time; f.gain.value = fb; l.type = 'lowpass'; l.frequency.value = cut; s.gain.value = 1;
    s.connect(d); d.connect(l); l.connect(f); f.connect(d); l.connect(to); return s; };
  const send = echo(60 / cfg.bpm * .75, .38, 2400, mus);   // эхо музыки (пунктирная восьмая)
  const send2 = echo(.27, .3, 3200, sfx);                    // короткое эхо звонов
  return { ctx: c, m, comp, an, mus, lp, sfx, send, send2 };
}

function voice(G, o) {
  const c = G.ctx, t = o.t, a = o.a == null ? .004 : o.a, d = o.d == null ? .2 : o.d, h = o.hold || 0, dest = o.dest || G.sfx;
  const os = c.createOscillator(); os.type = o.type || 'sine'; os.frequency.setValueAtTime(o.f, t);
  if (o.f2) os.frequency.exponentialRampToValueAtTime(o.f2, t + a + h + d);
  if (o.det) os.detune.value = o.det;
  const g = c.createGain(), v = Math.max(.0002, o.vol);
  if (o.lin) { g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(v, t + a); if (h) g.gain.setValueAtTime(v, t + a + h); g.gain.linearRampToValueAtTime(0, t + a + h + d); }
  else { g.gain.setValueAtTime(.0001, t); g.gain.exponentialRampToValueAtTime(v, t + a); if (h) g.gain.setValueAtTime(v, t + a + h); g.gain.exponentialRampToValueAtTime(.0001, t + a + h + d); }
  let n = os;
  if (o.lp) { const f = c.createBiquadFilter(); f.type = 'lowpass'; f.frequency.setValueAtTime(o.lp, t); if (o.lp2) f.frequency.exponentialRampToValueAtTime(o.lp2, t + a + h + d); f.Q.value = o.q || .7; os.connect(f); n = f; }
  n.connect(g); g.connect(dest);
  if (o.send) { const s = c.createGain(); s.gain.value = o.send; g.connect(s); s.connect(o.sendTo || G.send2); }
  os.start(t); os.stop(t + a + h + d + .05);
}
function nz(G, o) {
  const c = G.ctx, t = o.t, d = o.d, a = o.a == null ? .003 : o.a, s = c.createBufferSource(); s.buffer = nbuf(c); s.loop = true;
  const f = c.createBiquadFilter(); f.type = o.ft || 'bandpass'; f.frequency.setValueAtTime(o.f, t); if (o.f2) f.frequency.exponentialRampToValueAtTime(o.f2, t + a + d); f.Q.value = o.q || 1;
  const g = c.createGain(); g.gain.setValueAtTime(.0001, t); g.gain.exponentialRampToValueAtTime(Math.max(.0002, o.vol), t + a); g.gain.exponentialRampToValueAtTime(.0001, t + a + d);
  s.connect(f); f.connect(g); g.connect(o.dest || G.sfx); s.start(t, (o.off == null ? rnd() : o.off) * 1.5); s.stop(t + a + d + .05);
}

/* ---------- звуки (G — граф, t — время) ---------- */
const PENTA = [69, 72, 74, 76, 79, 81, 84, 86];   // ля-минорная пентатоника для цепочки кристаллов
const SFX = {
  shoot(G, t) { const p = 1 + (rnd() - .5) * .06; voice(G, { t, f: 900 * p, f2: 620 * p, a: .002, d: .09, vol: .05 }); voice(G, { t, type: 'triangle', f: 1800 * p, a: .002, d: .05, vol: .014 }); },
  hit(G, t) { nz(G, { t, f: 2400, q: 1.2, d: .02, vol: .035 }); },
  kill(G, t, r) { const k = r <= 7 ? 0 : r <= 12 ? 1 : 2, f = [680, 500, 340][k]; // S тоньше, L ниже (роль 7)
    voice(G, { t, f, f2: f * .5, a: .002, d: .12, vol: .07 }); nz(G, { t, ft: 'lowpass', f: 900, d: .05, vol: .02 }); voice(G, { t: t + .01, f: f * 3, a: .002, d: .08, vol: .018 }); },
  gem(G, t, step) { const n = PENTA[Math.min(7, step | 0)], f = mtof(n); voice(G, { t, f, a: .003, d: .35, vol: .055, send: .3 }); voice(G, { t, type: 'triangle', f: f * 2, a: .003, d: .2, vol: .012 }); },
  hurt(G, t) { voice(G, { t, f: 150, f2: 80, a: .004, d: .22, vol: .16 }); nz(G, { t, ft: 'lowpass', f: 500, d: .15, vol: .08 }); voice(G, { t, type: 'triangle', f: 98, a: .01, d: .3, vol: .04, lp: 400 }); },
  levelUp(G, t) { [69, 72, 76, 81].forEach((n, i) => { voice(G, { t: t + i * .09, f: mtof(n), a: .005, d: .6, vol: .085, send: .4 }); voice(G, { t: t + i * .09, type: 'triangle', f: mtof(n) * 2, a: .005, d: .3, vol: .02 }); }); },
  pick(G, t, rar) {
    if (rar === 'dawn') { [81, 85, 88].forEach((n, i) => voice(G, { t: t + i * .05, f: mtof(n), a: .01, d: 1.4, vol: .07, send: .5 })); [57, 61, 64].forEach(n => voice(G, { t, type: 'triangle', f: mtof(n), a: .3, d: 1.6, vol: .05, lin: true, lp: 1200 })); nz(G, { t, ft: 'highpass', f: 6000, a: .6, d: .9, vol: .012 }); }
    else if (rar === 'fire') { voice(G, { t, f: mtof(76), a: .005, d: .5, vol: .08, send: .35 }); voice(G, { t: t + .07, f: mtof(83), a: .005, d: .55, vol: .07, send: .35 }); }
    else voice(G, { t, f: mtof(76), a: .005, d: .4, vol: .08, send: .3 }); },
  click(G, t) { nz(G, { t, f: 1800, q: 2, d: .015, vol: .03 }); },
  flash(G, t) { nz(G, { t, f: 200, f2: 900, q: .8, a: .01, d: .35, vol: .12 }); voice(G, { t, f: 220, f2: 70, a: .005, d: .3, vol: .15 }); },
  heal(G, t) { voice(G, { t, f: 1100, f2: 1700, a: .005, d: .25, vol: .07, send: .4 }); voice(G, { t: t + .12, f: 1500, f2: 2200, a: .005, d: .2, vol: .04, send: .4 }); },
  bossWarn(G, t) { // длинная низкая нота за 5 с до босса
    voice(G, { t, type: 'sawtooth', f: 55, a: 3.2, hold: 1.4, d: .5, vol: .066, lp: 220, lp2: 420, lin: true });
    voice(G, { t, f: 55, a: 3.2, hold: 1.4, d: .5, vol: .078, lin: true }); voice(G, { t: t + .5, f: 82.4, a: 3, hold: 1.1, d: .5, vol: .033, lp: 260, lin: true }); },
  bossAppear(G, t) { voice(G, { t, f: 70, f2: 35, a: .01, d: 1.4, vol: .34 }); nz(G, { t, ft: 'lowpass', f: 300, d: .8, vol: .14 }); voice(G, { t, type: 'sawtooth', f: 55, a: .02, d: 1.2, vol: .08, lp: 200 }); },
  bossSplit(G, t) { nz(G, { t, ft: 'lowpass', f: 250, a: .05, d: .6, vol: .12 }); for (let i = 0; i < 6; i++) voice(G, { t: t + .12 + i * .04, f: 900 + i * 110, f2: 600 + i * 70, a: .003, d: .12, vol: .028 }); },
  bossMelt(G, t) { for (let i = 0; i < 10; i++) voice(G, { t: t + i * .15, f: mtof(PENTA[7 - (i % 8)] + 12), a: .004, d: .6, vol: .05 * (1 - i * .07), send: .5 });
    voice(G, { t, type: 'triangle', f: mtof(45), a: .6, hold: 1, d: 1.2, vol: .07, lin: true, lp: 500 }); },
  fade(G, t) { voice(G, { t, f: 520, f2: 300, a: .003, d: .12, vol: .02 }); },
  win(G, t) { // тихий рассвет: тёплый мажор + далёкие колокольчики
    [57, 61, 64, 69, 71].forEach((n, i) => { voice(G, { t: t + i * .12, type: 'triangle', f: mtof(n), a: 1.6, hold: 1.2, d: 2.6, vol: .03, lin: true, lp: 1400 }); voice(G, { t: t + i * .12, f: mtof(n), a: 1.6, hold: 1.2, d: 2.6, vol: .016, lin: true }); });
    [76, 81, 85].forEach((n, i) => voice(G, { t: t + .6 + i * .65, f: mtof(n), a: .008, d: 2.4, vol: .035, send: .55 }));
    nz(G, { t, ft: 'highpass', f: 5000, a: 2, d: 2.5, vol: .008 }); },
  lose(G, t) { // свет гаснет: плавный спуск и тишина, в конце одна искра
    voice(G, { t, f: 330, f2: 147, a: .02, d: 1.4, vol: .12, lp: 1400, lp2: 200, send: .35 }); nz(G, { t, ft: 'lowpass', f: 600, f2: 120, d: .8, vol: .05 });
    voice(G, { t: t + 1.7, f: mtof(88), a: .004, d: .6, vol: .02, send: .5 }); }
};

/* ---------- музыка ---------- */
const PM = [ // минор: Am F C G | Am F Dm E  (a — арпеджио, n — пад, r — бас)
  { n: [57, 60, 64], a: [69, 72, 76, 81], r: 45 }, { n: [53, 57, 60], a: [65, 69, 72, 77], r: 41 },
  { n: [55, 60, 64], a: [67, 72, 76, 79], r: 48 }, { n: [55, 59, 62], a: [67, 71, 74, 79], r: 43 },
  { n: [57, 60, 64], a: [69, 72, 76, 81], r: 45 }, { n: [53, 57, 60], a: [65, 69, 72, 77], r: 41 },
  { n: [50, 53, 57], a: [62, 65, 69, 74], r: 38 }, { n: [52, 56, 59], a: [64, 68, 71, 76], r: 40 }];
const PD = [ // рассвет: ля мажор A D E A | A D E A
  { n: [57, 61, 64, 69], a: [69, 73, 76, 81], r: 45 }, { n: [50, 54, 57, 61], a: [66, 69, 73, 78], r: 38 },
  { n: [52, 56, 59, 64], a: [64, 68, 71, 76], r: 40 }, { n: [57, 61, 64, 69], a: [69, 73, 76, 81], r: 45 }];

function stepDur() { return 60 / cfg.bpm / 4; }
function scheduleStep(G, i, t, st) {
  const sd = stepDur(), bar = (i >> 4) & 7, s = i & 15, th = st.th, da = st.dawn || 0, major = da > .5;
  const ch = major ? PD[bar & 3] : PM[bar], L = cfg.layers, barLen = sd * 16;
  const g1 = sm(th, L.arp[0], L.arp[1]), g2 = sm(th, L.bass[0], L.bass[1]);
  const g3 = sm(th, L.strings[0], L.strings[1]) * (1 - da), g4 = sm(th, L.tension[0], L.tension[1]) * (1 - da);
  const M = G.mus;
  if (s === 0) { // пад: всегда, ярче с угрозой и на рассвете
    const cut = 500 + th * 1100 + da * 500;
    ch.n.forEach(n => { voice(G, { t, type: 'triangle', f: mtof(n), a: 1, hold: barLen - 1, d: 1.4, vol: .04, lin: true, lp: cut, dest: M });
                        voice(G, { t, type: 'sawtooth', f: mtof(n), det: 7, a: 1, hold: barLen - 1, d: 1.4, vol: .013, lin: true, lp: cut, dest: M }); });
    voice(G, { t, f: mtof(ch.r), a: 1, hold: barLen - 1, d: 1.4, vol: .045, lin: true, dest: M });
    if (st.boss) { voice(G, { t, type: 'sawtooth', f: 55, a: .6, hold: barLen - .6, d: 1, vol: .1, lp: 180, lin: true, dest: M }); voice(G, { t, f: 82.4, a: .6, hold: barLen - .6, d: 1, vol: .05, lin: true, dest: M }); }
  }
  if (g1 > .02) { // слой 1: «музыкальная шкатулка»
    const pat = [0, 1, 2, 3, 2, 1, 2, 1];
    if (s % 2 === 0 && !(s === 6 && th < .5)) { const n = ch.a[pat[s >> 1]]; voice(G, { t, type: 'triangle', f: mtof(n), a: .004, d: .45, vol: .05 * g1, lp: 3200, send: .5, sendTo: G.send, dest: M }); }
    else if (s % 2 === 1 && g4 > .3) voice(G, { t, type: 'triangle', f: mtof(ch.a[(s * 3) % 4] + 12), a: .003, d: .22, vol: .022 * g4, lp: 4000, send: .3, sendTo: G.send, dest: M });
  }
  if (g2 > .02) { // слой 2: бас и «сердцебиение»
    if (s === 0) voice(G, { t, f: mtof(ch.r), a: .01, hold: .45, d: .55, vol: .18 * g2, lp: 320, dest: M });
    if (s === 8) voice(G, { t, f: mtof(ch.r), a: .01, hold: .25, d: .45, vol: .14 * g2, lp: 320, dest: M });
    if (g3 > .1 && (s === 4 || s === 12)) voice(G, { t, f: mtof(ch.r + 12), a: .01, d: .25, vol: .07 * g3, lp: 400, dest: M });
    if (s % 4 === 0) voice(G, { t, f: 62, f2: 36, a: .004, d: .14, vol: .13 * g2, lp: 140, dest: M });
    if (s % 8 === 3) voice(G, { t, f: 58, f2: 36, a: .004, d: .12, vol: .1 * g2, lp: 140, dest: M });
  }
  if (g3 > .02) { // слой 3: струнный остинато и шейкер
    if (s % 2 === 0) { const off = [12, 12, 19, 12, 12, 19, 15, 19][s >> 1]; voice(G, { t, type: 'sawtooth', f: mtof(ch.r + off), a: .008, d: .16, vol: .07 * g3, lp: 900 + g3 * 700, q: 2, dest: M }); }
    nz(G, { t, ft: 'highpass', f: 7000, d: .03, vol: (s % 4 === 2 ? .045 : .022) * g3, dest: M, off: (i % 7) / 7 });
  }
  if (g4 > .02 && s === 0 && (bar & 1) === 0) { // слой 4: тревожный гул, малая секунда
    voice(G, { t, type: 'sawtooth', f: mtof(ch.r + 36), a: 1.5, hold: barLen * 2 - 1.5, d: 1.4, vol: .035 * g4, lp: 1600, lin: true, dest: M });
    voice(G, { t, type: 'sawtooth', f: mtof(ch.r + 37), a: 1.5, hold: barLen * 2 - 1.5, d: 1.4, vol: .035 * g4, lp: 1600, lin: true, dest: M });
  }
}

/* ---------- живой режим ---------- */
const SV = { cfg, ctx: null, G: null, th: 0, tg: 0, dawn: 0, dg: 0, boss: false, playing: false, muted: /[?&]mute=1/.test(location.search), combo: 0 };
let timer = 0, nextT = 0, stepI = 0, lastP = 0, lastGem = -9; const last = {};
function pump() {
  const c = SV.ctx; if (!c || !SV.playing) return; const now = c.currentTime, dt = Math.min(.25, Math.max(0, now - lastP)); lastP = now;
  SV.th += (SV.tg - SV.th) * (1 - Math.exp(-dt / (SV.tg > SV.th ? cfg.attack : cfg.release)));
  SV.dawn += (SV.dg - SV.dawn) * (1 - Math.exp(-dt / cfg.dawnTime));
  const sd = stepDur(); while (nextT < now + .4) { scheduleStep(SV.G, stepI++, nextT, { th: SV.th, dawn: SV.dawn, boss: SV.boss }); nextT += sd; }
}
function startMusic(fade) {
  const c = SV.ctx, G = SV.G, now = c.currentTime; SV.th = SV.tg = SV.dawn = SV.dg = 0; SV.boss = false; stepI = 0; nextT = now + .15; lastP = now; SV.playing = true;
  G.mus.gain.cancelScheduledValues(now); G.mus.gain.setValueAtTime(fade ? 0 : cfg.music, now); if (fade) G.mus.gain.linearRampToValueAtTime(cfg.music, now + 1.2);
  G.lp.frequency.cancelScheduledValues(now); G.lp.frequency.setValueAtTime(18000, now);
  if (!timer) timer = setInterval(pump, 60);
}
function fire(name, key, ...a) {
  const c = SV.ctx; if (!c || SV.muted || c.state !== 'running') return; const now = c.currentTime, lim = cfg.limit[key || name];
  if (lim && now - (last[name] || -9) < lim) return; last[name] = now; SFX[name](SV.G, now, ...a);
}
Object.assign(SV, {
  unlock() { if (SV.ctx) { if (SV.ctx.state === 'suspended') SV.ctx.resume(); return; }
    const AC = window.AudioContext || window.webkitAudioContext; if (!AC) return;
    SV.ctx = new AC({ latencyHint: 'interactive' }); SV.G = makeGraph(SV.ctx); if (SV.muted) SV.G.m.gain.value = 0; startMusic(true);
    document.addEventListener('visibilitychange', () => { if (SV.ctx) document.hidden ? SV.ctx.suspend() : SV.ctx.resume(); }); },
  reset() { if (SV.ctx) startMusic(true); },
  setThreat(x) { SV.tg = Math.max(0, Math.min(1, x)); }, setBoss(b) { SV.boss = !!b; }, setDawn(v) { SV.dg = v ? 1 : 0; },
  duck(on) { const G = SV.G; if (!G) return; const n = SV.ctx.currentTime; G.lp.frequency.setTargetAtTime(on ? cfg.duckLP : 18000, n, .08); G.mus.gain.setTargetAtTime(cfg.music * (on ? cfg.duckGain : 1), n, .1); },
  toggleMute() { SV.muted = !SV.muted; if (SV.G) SV.G.m.gain.setTargetAtTime(SV.muted ? 0 : cfg.master, SV.ctx.currentTime, .05); return SV.muted; },
  setVolume(bus, v) { if (!SV.G) return; cfg[bus] = v; (bus === 'music' ? SV.G.mus : bus === 'sfx' ? SV.G.sfx : SV.G.m).gain.value = v; },
  level() { const G = SV.G; if (!G) return -Infinity; const b = new Float32Array(G.an.fftSize); G.an.getFloatTimeDomainData(b); let s = 0; for (const x of b) s += x * x; return 10 * Math.log10(s / b.length + 1e-12); },
  shoot: () => fire('shoot'), hit: () => fire('hit'), kill: r => fire('kill', 'kill', r), hurt: () => fire('hurt'), flash: () => fire('flash'), heal: () => fire('heal'),
  gem() { const c = SV.ctx; if (!c) return; const now = c.currentTime; SV.combo = now - lastGem < .45 ? SV.combo + 1 : 0; lastGem = now; fire('gem', 'gem', SV.combo); },
  levelUp() { fire('levelUp'); SV.duck(true); }, pick(rar, type) { SV.duck(false); fire(type === 'h' ? 'heal' : 'pick', 'pick', rar); },
  bossWarn: () => fire('bossWarn'), bossAppear: () => fire('bossAppear'), bossSplit: () => fire('bossSplit'), bossMelt: () => fire('bossMelt'), fade: () => fire('fade'),
  dawn() { SV.setDawn(true); },
  win() { const G = SV.G; if (!G) return; SV.playing = false; G.mus.gain.cancelScheduledValues(SV.ctx.currentTime); G.mus.gain.setTargetAtTime(0, SV.ctx.currentTime, 1.2); fire('win'); },
  lose() { const G = SV.G; if (!G) return; SV.playing = false; G.mus.gain.cancelScheduledValues(SV.ctx.currentTime); G.mus.gain.setTargetAtTime(0, SV.ctx.currentTime, .25); fire('lose'); },
  makeGraph, scheduleStep, stepDur, SFX, PM, PD
});
window.SVAudio = SV;
})();

#!/usr/bin/env python3
"""Офлайн-рендер звука Светлячка (роль 9): тот же audio.js, что играет в игре, через OfflineAudioContext.
python3 render_audio.py <папка_вывода>   → music_*.wav, sfx_*.wav, run_mix.wav, report.txt, spectrogram.png"""
import base64, json, os, subprocess, sys, wave
import numpy as np
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1] if len(sys.argv) > 1 else HERE + "/audio"; os.makedirs(OUT, exist_ok=True)
SR = 44100
JS = open(f"{HERE}/audio.js", encoding="utf-8").read()
RENDER = """async ([dur, music, events, sr]) => {
  const c = new OfflineAudioContext(1, Math.ceil(dur * sr), sr), S = SVAudio, G = S.makeGraph(c), sd = S.stepDur();
  const at = (kf, t, k) => { if (t <= kf[0][0]) return kf[0][k]; for (let i = 1; i < kf.length; i++) if (t <= kf[i][0]) { const a = kf[i-1], b = kf[i]; return a[k] + (b[k]-a[k]) * (t-a[0]) / (b[0]-a[0]); } return kf[kf.length-1][k]; };
  if (music) { const end = music.end || dur; for (let i = 0; i * sd < end; i++) { const t = i * sd; S.scheduleStep(G, i, t, { th: at(music.kf, t, 1), dawn: at(music.kf, t, 2), boss: at(music.kf, t, 3) > .5 }); }
    if (music.fadeAt) { G.mus.gain.setValueAtTime(S.cfg.music, music.fadeAt); G.mus.gain.setTargetAtTime(0, music.fadeAt, 1.2); } }
  for (const [t, name, ...a] of events) S.SFX[name](G, t, ...a);
  const buf = await c.startRendering(), d = buf.getChannelData(0), i16 = new Int16Array(d.length);
  for (let i = 0; i < d.length; i++) i16[i] = Math.max(-32768, Math.min(32767, Math.round(d[i] * 32767)));
  let s = ''; const u = new Uint8Array(i16.buffer); for (let i = 0; i < u.length; i += 8192) s += String.fromCharCode.apply(null, u.subarray(i, i + 8192)); return btoa(s); }"""

def save(name, b64):
    pcm = np.frombuffer(base64.b64decode(b64), dtype="<i2"); p = f"{OUT}/{name}.wav"
    with wave.open(p, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
    return pcm.astype(np.float32) / 32768, p

def loud(p):
    r = subprocess.run(["ffmpeg", "-nostats", "-i", p, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    I = TP = None
    for ln in r.splitlines()[-25:]:
        ln = ln.strip()
        if ln.startswith("I:"): I = float(ln.split()[1])
        if ln.startswith("Peak:"): TP = float(ln.split()[1])
    return I, TP

rep = []
with sync_playwright() as pw:
    b = pw.chromium.launch(); pg = b.new_page(); pg.set_content("<html></html>"); pg.add_script_tag(content=JS)
    R = lambda *a: pg.evaluate(RENDER, list(a))
    # 1) музыка: один круг (8 тактов ≈ 22,9 с) на пяти уровнях угрозы
    loop = 8 * 16 * 60 / 84 / 4
    for nm, th in (("t00_calm", 0.0), ("t35_rising", .35), ("t60_dark", .6), ("t90_peak", .9)):
        x, p = save("music_" + nm, R(loop + 2, {"kf": [[0, th, 0, 0]], "end": loop}, [], SR)); rep.append((f"music_{nm}", x, p))
    x, p = save("music_dawn_major", R(loop + 2, {"kf": [[0, .1, 1, 0]], "end": loop}, [], SR)); rep.append(("music_dawn_major", x, p))
    # 2) звуки по одному
    one = {"shoot": [], "hit": [], "kill_S": [6], "kill_M": [10], "kill_L": [15], "hurt": [], "levelUp": [], "pick_spark": ["spark"], "pick_fire": ["fire"], "pick_dawn": ["dawn"],
           "click": [], "flash": [], "heal": [], "bossWarn": [], "bossAppear": [], "bossSplit": [], "bossMelt": [], "fade": [], "win": [], "lose": []}
    dur = {"bossWarn": 6, "bossMelt": 3, "win": 8, "lose": 3, "bossAppear": 2, "pick_dawn": 3}
    for nm, a in one.items():
        fn = nm.split("_")[0] if nm.startswith(("kill", "pick")) else nm
        x, p = save("sfx_" + nm, R(dur.get(nm, 1.5), None, [[.05, fn] + a], SR)); rep.append(("sfx_" + nm, x, p))
    x, p = save("sfx_gem_chain", R(2.5, None, [[.05 + i * .14, "gem", i] for i in range(8)], SR)); rep.append(("sfx_gem_chain", x, p))
    # 3) полный забег: музыка + звуки по таймлайну (с теми же ограничениями частоты, что в игре)
    kf = [[0, .08, 0, 0], [30, .2, 0, 0], [55, .4, 0, 0], [60, .58, 0, 1], [75, .62, 0, 1], [90, .82, 0, 1], [105, .86, 0, 1], [110, .6, 0, 1], [113, .35, 1, 1], [115, .22, 1, 0], [120, .1, 1, 0]]
    rng = np.random.default_rng(1); ev = []; lim = {"shoot": .05, "hit": .06, "kill": .07, "gem": .045, "hurt": .25, "fade": .15}; lastt = {}
    def add(t, n, *a):
        if t - lastt.get(n, -9) >= lim.get(n, 0): lastt[n] = t; ev.append([float(t), n, *a])
    t = .6
    while t < 120: add(t, "shoot"); t += .6
    dens = lambda t: .6 + 5 * min(1, t / 90)       # убийств в секунду растёт к 1:30
    t = 1.0
    while t < 120:
        if t < 110: add(t, "kill", [6, 10, 10, 10, 15][rng.integers(5)]); add(t - .05, "hit")
        t += rng.exponential(1 / dens(t))
    t = 3.0; combo = 0
    while t < 118:
        n = rng.integers(1, 5)
        for i in range(n): add(t + i * .12, "gem", min(7, combo + i))
        t += rng.uniform(1.2, 3.5)
    for tt in (9, 22, 36, 52, 70, 88, 104): ev.append([tt, "levelUp"]); ev.append([tt + 3.5, "pick", "spark" if tt < 70 else "fire"])
    for tt in np.arange(60, 108, 3.7) + rng.uniform(0, 1, 13): add(float(tt), "hurt")
    ev += [[55, "bossWarn"], [60, "bossAppear"], [64, "bossSplit"], [115, "bossMelt"]]
    for i, tt in enumerate(np.arange(110, 120, .2)): add(float(tt), "fade")
    ev.append([120, "win"])
    x, p = save("run_mix_full", R(129, {"kf": kf, "end": 120, "fadeAt": 120}, ev, SR)); rep.append(("run_mix_full", x, p))
    # 4) стресс-микс: пик угрозы, все звуки с максимальной плотностью
    ev2 = []; lastt = {}
    ev = ev2; t = 0
    for t in np.arange(0, 20, .05): add(float(t), "shoot")
    for t in np.arange(0, 20, .07): add(float(t), "kill", 10); add(float(t), "hit"); add(float(t), "gem", int(t * 9) % 8)
    for t in np.arange(0, 20, .25): add(float(t), "hurt")
    ev += [[5, "levelUp"], [5.2, "flash"], [8, "bossAppear"], [8.1, "hurt"], [12, "pick", "dawn"], [13, "bossSplit"]]
    x, p = save("stress_mix", R(22, {"kf": [[0, .95, 0, 1]], "end": 20}, ev, SR)); rep.append(("stress_mix", x, p))
    b.close()

lines = ["Файл | пиковый уровень, dBFS | RMS, dBFS | громкость, LUFS | true peak, dBFS"]
for nm, x, p in rep:
    pk = 20 * np.log10(np.abs(x).max() + 1e-9); rms = 20 * np.log10(np.sqrt((x**2).mean()) + 1e-9); I, TP = loud(p)
    lines.append(f"{nm} | {pk:.1f} | {rms:.1f} | {I if I is not None else '—'} | {TP if TP is not None else '—'}")
open(f"{OUT}/report.txt", "w", encoding="utf-8").write("\n".join(lines)); print("\n".join(lines))

from scipy.signal import spectrogram
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
x = [r for r in rep if r[0] == "run_mix_full"][0][1]
f, tt, Sx = spectrogram(x, SR, nperseg=2048, noverlap=1024)
fig, ax = plt.subplots(2, 1, figsize=(12, 6), gridspec_kw=dict(height_ratios=[3, 1])); fig.patch.set_facecolor("#14151a")
ax[0].pcolormesh(tt, f, 10 * np.log10(Sx + 1e-12), vmin=-120, vmax=-60, cmap="magma", shading="auto"); ax[0].set_ylim(0, 8000); ax[0].set_ylabel("Гц")
ax[1].plot(np.arange(len(x)) / SR, x, lw=.3, color="#f3d79a"); ax[1].set_xlim(0, tt[-1]); ax[1].set_ylabel("амплитуда"); ax[1].set_xlabel("секунды (0:55 босс, 1:00 появление, 1:50 рассвет, 2:00 победа)")
for a in ax: a.set_facecolor("#14151a"); a.tick_params(colors="#cfc7d6"); a.yaxis.label.set_color("#cfc7d6"); a.xaxis.label.set_color("#cfc7d6")
plt.tight_layout(); plt.savefig(f"{OUT}/spectrogram_run.png", dpi=90, facecolor=fig.get_facecolor())

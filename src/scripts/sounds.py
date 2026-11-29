"""synthesized sounds for the NightGlyders build (mono 44.1 kHz -> mp3)"""
import numpy as np, subprocess, os
from scipy import signal

SR = 44100
OUT = "/home/claude/ng/snd/"
rng = np.random.default_rng(5)


def t_(d):
    return np.arange(int(SR * d)) / SR


def env(n, a=0.005, d=1.0, curve=4.0):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-t * curve / d)
    return e


def reverb(x, wet=0.35, size=1.6):
    ir_t = t_(size)
    ir = rng.standard_normal(len(ir_t)) * np.exp(-ir_t * 4.5 / size)
    ir = signal.lfilter([1], [1, -0.7], ir)        # darker tail
    ir /= np.abs(ir).sum() ** 0.5 * 6
    y = signal.fftconvolve(x, ir)[: len(x) + len(ir_t)]
    out = np.zeros(len(y)); out[: len(x)] += x * (1 - wet)
    return out + y * wet


def save(x, name, vol=0.9):
    x = x / (np.abs(x).max() + 1e-9) * vol
    fade = int(SR * 0.02); x[-fade:] *= np.linspace(1, 0, fade)
    wav = OUT + name + ".wav"
    import wave
    with wave.open(wav, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-codec:a", "libmp3lame", "-b:a", "96k", OUT + name + ".mp3"], check=True)
    os.remove(wav)


def bell(f, d=2.6, bright=1.0):
    """a soft glassy bell / kalimba note"""
    t = t_(d)
    parts = [(1, 1.0, 1.0), (2.0, 0.45 * bright, 1.6), (3.01, 0.22 * bright, 2.4), (4.16, 0.12 * bright, 3.5), (5.43, 0.06 * bright, 5)]
    x = sum(a * np.sin(2 * np.pi * f * m * t + rng.uniform(0, 6)) * np.exp(-t * dk * 2.2 / d) for m, a, dk in parts)
    x *= np.minimum(1, t / 0.004)
    return x


# --- the landing notes: a pentatonic scale climbing two octaves (C major pentatonic from D4)
PENTA = [293.66, 329.63, 392.0, 440.0, 523.25, 587.33, 659.26, 783.99, 880.0, 1046.5, 1174.66, 1318.5, 1567.98]
for k, f in enumerate(PENTA):
    x = bell(f, 2.6); x2 = bell(f * 2, 1.4, 0.5); x[: len(x2)] += 0.35 * x2
    save(reverb(x, 0.4, 1.8), "ng_note%d" % (k + 1), 0.7)

# --- the moon bell: deep, long, shimmering
f = 196.0
t = t_(7)
x = sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t * k_) for m, a, k_ in [(0.5, 0.6, 0.35), (1, 1, 0.45), (2.4, 0.5, 0.8), (2.98, 0.35, 1.1), (4.2, 0.25, 1.6), (5.4, 0.15, 2.2)])
x *= (1 + 0.15 * np.sin(2 * np.pi * 3.2 * t)) * np.minimum(1, t / 0.005)
save(reverb(x, 0.45, 3.0), "ng_bell", 0.8)

# --- whoosh up (blossom lift) / whoosh down (drop)
def whoosh(d, up=True):
    t = t_(d); n = rng.standard_normal(len(t))
    out = np.zeros(len(t)); blk = 2048
    for i in range(0, len(t), blk):
        u = i / len(t)
        fc = 300 + 2600 * (u if up else 1 - u)
        b, a = signal.butter(2, [max(60, fc * 0.6) / (SR / 2), min(0.99, fc * 1.5 / (SR / 2))], "band")
        out[i:i + blk] = signal.lfilter(b, a, n[i:i + blk])
    e = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 1.5
    tone = 0.25 * np.sin(2 * np.pi * np.cumsum(220 + 440 * (t / d if up else 1 - t / d)) / SR) * e
    return out * e + tone


save(reverb(whoosh(3.2, True), 0.3), "ng_whoosh", 0.7)
save(reverb(whoosh(2.0, False), 0.3), "ng_drop", 0.8)

# --- elevator: a soft breathing hum (loops cleanly: whole number of cycles) + arrival chime
t = t_(4.0)
x = 0.5 * np.sin(2 * np.pi * 110 * t) + 0.3 * np.sin(2 * np.pi * 165 * t) + 0.15 * np.sin(2 * np.pi * 220.5 * t)
x *= 0.75 + 0.25 * np.sin(2 * np.pi * 0.5 * t)
save(x, "ng_lift_hum", 0.45)
x = np.concatenate([bell(659.26, 1.2), np.zeros(1)])
x2 = bell(880, 2.0); y = np.zeros(int(SR * 2.4)); y[: len(x)] += x; y[int(SR * 0.22): int(SR * 0.22) + len(x2)] += x2[: len(y) - int(SR * 0.22)]
save(reverb(y, 0.35), "ng_lift_chime", 0.7)

# --- egg: a rising sparkle arpeggio
y = np.zeros(int(SR * 2.6))
for i, f in enumerate([1046.5, 1318.5, 1567.98, 2093.0, 2637.0]):
    s = bell(f, 1.2, 0.6); o = int(SR * 0.07 * i); y[o:o + len(s)] += s[: len(y) - o] * 0.6
save(reverb(y, 0.4), "ng_sparkle", 0.6)

# --- night ambience loop (crickets + wind + a low pad), 24 s
D = 24.0; t = t_(D)
amb = np.zeros(len(t))
n = rng.standard_normal(len(t)); b, a = signal.butter(2, [150 / (SR / 2), 900 / (SR / 2)], "band")
wind = signal.lfilter(b, a, n) * (0.5 + 0.5 * np.sin(2 * np.pi * t / D * 3) ** 2) * 0.5
amb += wind
for c in range(6):                         # crickets: trains of short chirps
    f = rng.uniform(3800, 5200); period = rng.uniform(0.6, 1.4); ph = rng.uniform(0, period)
    gate = ((t + ph) % period) < 0.12
    trill = (np.sin(2 * np.pi * 28 * t) > 0) * gate
    amb += 0.06 * np.sin(2 * np.pi * f * t) * signal.lfilter([1], [1, -0.995], trill.astype(float)) * 0.005 * (0.5 + 0.5 * np.sin(2 * np.pi * t / D * (c + 1)))
pad = sum(np.sin(2 * np.pi * f * t) for f in (110, 164.81, 220, 277.18)) * 0.05 * (0.6 + 0.4 * np.sin(2 * np.pi * t / D))
amb += pad
w = int(SR * 1.0); amb[:w] = amb[:w] * np.linspace(0, 1, w) + amb[-w:] * np.linspace(1, 0, w); amb = amb[:-w]   # seamless loop
save(amb, "ng_ambience", 0.5)

# --- ROOST RUSH music: a bright 112 bpm loop (kick, hats, plucked pentatonic arps, bass) - 16 bars, ~34 s
BPM = 112; beat = 60 / BPM; bars = 16; D = bars * 4 * beat
t = t_(D); mus = np.zeros(len(t))
def put(x, at, g=1.0):
    i = int(at * SR); j = min(len(mus), i + len(x)); mus[i:j] += x[: j - i] * g
kick_t = t_(0.35); kick = np.sin(2 * np.pi * np.cumsum(50 + 120 * np.exp(-kick_t * 30)) / SR) * np.exp(-kick_t * 9)
hat_t = t_(0.06); hat = signal.lfilter(*signal.butter(2, 7000 / (SR / 2), "high"), rng.standard_normal(len(hat_t))) * np.exp(-hat_t * 70)
clap_t = t_(0.2); clap = signal.lfilter(*signal.butter(2, [900 / (SR / 2), 3000 / (SR / 2)], "band"), rng.standard_normal(len(clap_t))) * np.exp(-clap_t * 25)
prog = [(293.66, 369.99, 440.0), (246.94, 293.66, 369.99), (196.0, 246.94, 293.66), (220.0, 277.18, 329.63)]   # D  Bm  G  A
scale = [293.66, 329.63, 369.99, 440.0, 493.88, 587.33, 659.26, 739.99, 880.0]
for bar in range(bars):
    ch = prog[bar % 4]
    for b_ in range(4):
        at = (bar * 4 + b_) * beat
        put(kick, at, 0.9)
        if b_ % 2: put(clap, at, 0.35)
        for h in range(2): put(hat, at + h * beat / 2 + beat / 4, 0.25)
        # bass
        bt = t_(beat * 0.9); put(np.sin(2 * np.pi * ch[0] / 2 * bt) * np.exp(-bt * 3) * 0.5, at)
    for s in range(8):                       # plucked arpeggio (eighth notes)
        at = (bar * 4) * beat + s * beat / 2
        f = [ch[0], ch[1], ch[2], ch[1] * 2, ch[2], ch[0] * 2, ch[1], ch[2]][s]
        pt = t_(0.5); put((np.sin(2 * np.pi * f * 2 * pt) + 0.4 * np.sin(2 * np.pi * f * 4 * pt)) * np.exp(-pt * 9) * 0.22, at)
    if bar >= 4:                             # a melody on top after 4 bars
        for s in range(4):
            if rng.random() < 0.75:
                f = scale[int(rng.integers(0, len(scale)))] * 2
                put(bell(f, 0.8, 0.5) * 0.18, (bar * 4 + s) * beat)
save(reverb(mus, 0.18, 1.0)[: len(mus)], "ng_rr_music", 0.85)

# --- stingers: ready (3 soft drums), go, win fanfare, out
y = np.zeros(int(SR * 0.6)); kt = t_(0.5); y[: len(kt)] += np.sin(2 * np.pi * np.cumsum(80 + 160 * np.exp(-kt * 20)) / SR) * np.exp(-kt * 7)
save(reverb(y, 0.25), "ng_tick", 0.8)
y = np.zeros(int(SR * 3.5))
for i, f in enumerate([587.33, 739.99, 880.0, 1174.66]):
    s = bell(f, 2.5); o = int(SR * 0.12 * i); y[o:o + len(s)] += s[: len(y) - o]
save(reverb(y, 0.35, 2.2), "ng_win", 0.8)
y = np.zeros(int(SR * 1.8)); s = bell(880, 1.2); s[: int(SR * 1.0)] += bell(1318.5, 1.0, 0.5); y[: len(s)] += s
save(reverb(y, 0.3), "ng_safe", 0.6)
print("sounds:", sorted(os.listdir(OUT)))

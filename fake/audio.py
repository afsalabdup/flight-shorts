"""Cheerful soundtrack for a cartoon episode: plucked ukulele-style chords (Karplus-Strong), bass, shaker,
glockenspiel sparkles, the episode's comic sound effects, and the voices on top with ducking."""
import numpy as np
import soundfile as sf
from scipy import signal
from scipy.io import wavfile

SR = 48000
PROGS = [  # (chords, bass) per episode, rotating
    ([[60, 64, 67, 72], [59, 62, 67, 71], [57, 60, 64, 69], [57, 60, 65, 69]], [36, 43, 45, 41]),   # C G Am F
    ([[62, 65, 69, 74], [60, 64, 67, 72], [58, 62, 65, 70], [60, 64, 67, 72]], [38, 36, 34, 36]),   # Dm C Bb C
    ([[55, 59, 62, 67], [57, 60, 64, 69], [60, 64, 67, 72], [62, 66, 69, 74]], [43, 45, 48, 50]),   # G Am C D
    ([[57, 61, 64, 69], [54, 57, 61, 66], [59, 62, 66, 71], [52, 56, 59, 64]], [45, 42, 47, 40]),   # A F#m Bm E
]


class Kit:
    def __init__(self, n, dur):
        self.N = int(SR * dur); self.L = np.zeros(self.N); self.R = np.zeros(self.N)
        self.rng = np.random.default_rng(7 + n); self.cache = {}

    def put(self, x, at, g=1.0, pan=0.0):
        a = int(at * SR)
        if a >= self.N or a + len(x) <= 0: return
        if a < 0: x = x[-a:]; a = 0
        x = x[:self.N - a]
        self.L[a:a + len(x)] += x * g * (1 - max(0, pan)); self.R[a:a + len(x)] += x * g * (1 + min(0, pan))

    def take(self):
        out = np.stack([self.L.copy(), self.R.copy()]); self.L[:] = 0; self.R[:] = 0; return out

    # ---- sounds
    @staticmethod
    def hz(m): return 440 * 2 ** ((m - 69) / 12)

    @staticmethod
    def env(n, a=0.005, r=0.1):
        e = np.ones(n); ai = max(1, int(a * SR)); ri = max(1, int(r * SR))
        e[:ai] = np.linspace(0, 1, ai); e[-ri:] = np.linspace(1, 0, ri); return e

    def pluck(self, m, dur=1.0, bright=0.55):
        if m in self.cache: return self.cache[m]
        f = self.hz(m); n = int(SR * dur); p = int(SR / f)
        buf = signal.lfilter([bright, 1 - bright], [1], self.rng.uniform(-1, 1, p)); out = np.zeros(n)
        for i in range(n):
            j = i % p; out[i] = buf[j]; buf[j] = 0.5 * (buf[j] + buf[(i + 1) % p]) * 0.996
        out *= np.exp(-np.arange(n) / SR * 2.2); self.cache[m] = out; return out

    def thump(self):
        tt = np.arange(int(0.25 * SR)) / SR; f = 70 * np.exp(-tt * 6) + 40
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 18)

    def boing(self, f0=220, f1=520, d=0.5):
        n = int(d * SR); tt = np.arange(n) / SR; f = f0 + (f1 - f0) * (tt / d) + 25 * np.sin(2 * np.pi * 14 * tt)
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 4) * self.env(n)

    def pop(self, f=900):
        tt = np.arange(int(0.09 * SR)) / SR
        return np.sin(2 * np.pi * np.cumsum(f * (1 + 2 * np.exp(-tt * 60))) / SR) * np.exp(-tt * 40)

    def whoosh(self, d=0.5):
        n = int(d * SR); e = np.sin(np.pi * np.arange(n) / n) ** 2
        return signal.sosfilt(signal.butter(2, [400, 3000], "band", fs=SR, output="sos"), self.rng.standard_normal(n)) * e

    def slide(self, f0, f1, d):
        n = int(d * SR); tt = np.arange(n) / SR; f = f0 * (f1 / f0) ** (tt / d) * (1 + 0.02 * np.sin(2 * np.pi * 6 * tt))
        ph = np.cumsum(f) / SR
        return (np.sin(2 * np.pi * ph) + 0.2 * np.sin(4 * np.pi * ph)) * self.env(n, 0.02, 0.05)

    def ding(self, f=1320):
        tt = np.arange(int(0.8 * SR)) / SR
        return (np.sin(2 * np.pi * f * tt) + 0.4 * np.sin(4 * np.pi * f * tt)) * np.exp(-tt * 5)

    def beep(self, d, f=1000):
        n = int(d * SR); tt = np.arange(n) / SR
        return np.sign(np.sin(2 * np.pi * f * tt)) * 0.3 * self.env(n, 0.005, 0.02)

    def bubbles(self, d=0.6):
        out = np.zeros(int(d * SR))
        for _ in range(9):
            x = self.pop(self.rng.uniform(500, 1400)); a = int(self.rng.uniform(0, d - 0.1) * SR)
            out[a:a + len(x)] += x * self.rng.uniform(0.4, 1)
        return out

    def shiver(self, d=1.0):
        n = int(d * SR); tt = np.arange(n) / SR
        return np.sin(2 * np.pi * 300 * tt + 3 * np.sin(2 * np.pi * 18 * tt)) * self.env(n, 0.05, 0.2) * 0.5

    def buzz(self, d=1.0, f=190):
        n = int(d * SR); tt = np.arange(n) / SR
        x = signal.sawtooth(2 * np.pi * (f + 12 * np.sin(2 * np.pi * 7 * tt)) * tt)
        return signal.sosfilt(signal.butter(2, [200, 2500], "band", fs=SR, output="sos"), x) * self.env(n, 0.05, 0.1) * 0.5

    def clicks(self, d=1.0, rate=12):
        out = np.zeros(int(d * SR))
        for _ in range(int(d * rate)):
            a = int(self.rng.uniform(0, d - 0.01) * SR); n = int(0.004 * SR)
            out[a:a + n] += self.rng.standard_normal(n) * np.exp(-np.arange(n) / n * 4)
        return out

    def creak(self, d=1.0):
        n = int(d * SR); tt = np.arange(n) / SR
        f = 90 + 40 * np.sin(2 * np.pi * 1.3 * tt)
        x = signal.sawtooth(2 * np.pi * np.cumsum(f) / SR) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 23 * tt)))
        return signal.sosfilt(signal.butter(2, [300, 1800], "band", fs=SR, output="sos"), x) * self.env(n, 0.05, 0.2) * 0.4

    def thunder(self, d=2.0):
        n = int(d * SR); tt = np.arange(n) / SR; x = self.rng.standard_normal(n)
        crack = signal.sosfilt(signal.butter(2, [300, 4000], "band", fs=SR, output="sos"), x) * np.exp(-tt * 14)
        roll = signal.sosfilt(signal.butter(2, 180, "low", fs=SR, output="sos"), x) * 6 * np.exp(-tt * 2) * (0.7 + 0.3 * np.sin(2 * np.pi * 5 * tt))
        return np.tanh(crack + roll) * self.env(n, 0.003, 0.3)

    def rain(self, d=2.0):
        n = int(d * SR)
        return signal.sosfilt(signal.butter(2, [1500, 8000], "band", fs=SR, output="sos"), self.rng.standard_normal(n)) * self.env(n, 0.3, 0.4) * 0.5

    def sparkle(self):
        out = np.zeros(int(0.9 * SR))
        for k, m in enumerate((84, 88, 91, 96)):
            tt = np.arange(int(0.5 * SR)) / SR; x = np.sin(2 * np.pi * self.hz(m) * tt) * np.exp(-tt * 8)
            a = int(k * 0.07 * SR); out[a:a + len(x)] += x
        return out * 0.6


def mix(n, mod, S, workdir):
    dur = S.dur; kit = Kit(n, dur)
    chords, bass = PROGS[(n - 1) % len(PROGS)]
    beat = 60 / 116; t = 0.0; bar = 0
    while t < dur:
        ch = chords[bar % 4]
        for b in (0, 1, 1.5, 2.5, 3):
            up = (b % 1) != 0
            for j, m in enumerate(ch[::-1] if up else ch):
                kit.put(kit.pluck(m), t + b * beat + j * 0.012, 0.11 * (0.7 if up else 1.0), pan=-0.2 + 0.1 * j)
        for b in (0, 2):
            tt = np.arange(int(SR * beat * 1.6)) / SR; f = kit.hz(bass[bar % 4])
            kit.put(np.sin(2 * np.pi * f * tt) * np.exp(-tt * 3) + 0.3 * np.sin(4 * np.pi * f * tt) * np.exp(-tt * 5), t + b * beat, 0.22)
        for k in range(8):
            m_ = int(0.05 * SR)
            x = signal.lfilter([1, -0.95], [1], kit.rng.standard_normal(m_)) * np.exp(-np.arange(m_) / SR * 70)
            kit.put(x, t + k * beat / 2, 0.025 if k % 2 else 0.04, pan=0.3)
        if bar % 2 == 1:
            for k, m in enumerate([ch[3] + 12, ch[2] + 12, ch[1] + 12, ch[3] + 12]):
                tt = np.arange(int(SR * 0.6)) / SR
                kit.put((np.sin(2 * np.pi * kit.hz(m) * tt) + 0.3 * np.sin(2 * np.pi * kit.hz(m) * 2.76 * tt)) * np.exp(-tt * 6), t + k * beat, 0.05, pan=0.25)
        t += 4 * beat; bar += 1
    music = kit.take()
    for tc in mod.transitions(S):
        kit.put(kit.bubbles(0.6), tc - 0.3, 0.3); kit.put(kit.whoosh(0.6), tc - 0.3, 0.25)
    kit.put(kit.whoosh(0.5), 0.0, 0.3); kit.put(kit.pop(1100), 0.05, 0.25)   # opening hit
    mod.sfx(S, kit)
    q = S.d.get("quiz")
    if q:   # countdown ticks, then a reveal ding
        for i in range(q["count"]): kit.put(kit.beep(0.07, 1200 if i < q["count"] - 1 else 1500), q["count_at"] + i, 0.25)
        tr = next((g["start"] for g in S.seg if g["start"] > q["start"]), dur)
        kit.put(kit.ding(1760), tr - 0.05, 0.3); kit.put(kit.sparkle(), tr, 0.25)
    sfx = kit.take()
    vo = np.zeros(kit.N)
    for g in S.seg + ([q] if q else []):
        v, sr = sf.read(workdir / g["file"])
        if sr != SR: v = signal.resample_poly(v, SR, sr)
        v = signal.sosfilt(signal.butter(2, 80, "high", fs=SR, output="sos"), v)
        a = int(g["start"] * SR); v = v[:kit.N - a]
        vo[a:a + len(v)] += v / (np.max(np.abs(v)) + 1e-9) * 0.85
    w = int(0.15 * SR); ve = np.convolve(np.abs(vo), np.ones(w) / w, "same")
    duck = 1 - 0.65 * np.clip(ve / 0.08, 0, 1)
    if q: duck[int(q["count_at"] * SR):int(tr * SR)] *= 0.3   # hush the music during the countdown
    out = np.tanh((music * duck * 0.8 + sfx + np.stack([vo, vo])) * 1.1) * 0.9
    p = workdir / "mix.wav"; wavfile.write(p, SR, (out.T * 32767).astype(np.int16)); return p

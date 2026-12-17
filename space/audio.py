"""Soundtrack for a Space Facts episode: original synthesized choir ("aah/ooh" voices on a slow
chord progression, cathedral reverb), space ambience, whooshes and pings, and the dry narration
on top with ducking. Writes WORKDIR/mix.wav."""
import numpy as np
import soundfile as sf
from scipy import signal
from scipy.io import wavfile

from .common import panel_events, scene_order

SR = 48000
# MIDI chords (bass + 3 voices): Am F C G / Dm Bb F C / Em C G D / Cm Ab Eb Bb
PROGRESSIONS = [
    [[45, 57, 60, 64], [41, 57, 60, 65], [48, 55, 60, 64], [43, 55, 59, 62]],
    [[38, 57, 62, 65], [46, 58, 62, 65], [41, 57, 60, 65], [48, 55, 60, 64]],
    [[40, 55, 59, 64], [36, 55, 60, 64], [43, 55, 59, 62], [38, 54, 57, 62]],
    [[36, 55, 60, 63], [44, 56, 60, 63], [39, 55, 58, 63], [46, 58, 62, 65]],
]


def lp(x, f, o=4): return signal.sosfilt(signal.butter(o, f, "low", fs=SR, output="sos"), x)
def hp(x, f, o=2): return signal.sosfilt(signal.butter(o, f, "high", fs=SR, output="sos"), x)
def bp(x, a, b, o=2): return signal.sosfilt(signal.butter(o, [a, b], "band", fs=SR, output="sos"), x)
def nrm(x): return x / (np.max(np.abs(x)) + 1e-9)


def mix(ep, script, workdir):
    out = workdir / "mix.wav"
    DUR = script["dur"]; SEGS = script["segments"]
    def first(scene): return next(g for g in SEGS if g["scene"] == scene)
    N = int(SR * DUR); t = np.arange(N) / SR
    rng = np.random.default_rng(4 + ep["n"])
    L = np.zeros(N); R = np.zeros(N)
    # ---- original synthesized choir: layered "aah/ooh" voices on a slow cinematic progression
    def note_hz(n): return 440.0 * 2 ** ((n - 69) / 12)
    CHORDS = PROGRESSIONS[(ep["n"] - 1) % len(PROGRESSIONS)]
    CH_LEN = 4.4
    def voice_tone(f0, n, vib_rate, vib_depth, seed):
        g = np.random.default_rng(seed)
        tt = np.arange(n) / SR
        vib = 1 + vib_depth * np.sin(2 * np.pi * vib_rate * tt + g.uniform(0, 6)) + 0.002 * lp(g.standard_normal(n), 3, 2) * 20
        ph = 2 * np.pi * np.cumsum(f0 * vib) / SR
        out = np.zeros(n)
        for h in range(1, int(4200 // f0) + 1):
            out += np.sin(h * ph + g.uniform(0, 6)) / h ** 1.15
        return out
    def formants(x, fs):
        y = np.zeros_like(x)
        for f, gdb in fs:
            y += bp(x, f / 1.12, f * 1.12, 2) * 10 ** (gdb / 20)
        return y
    AH = [(730, 0), (1090, -5), (2440, -14), (3400, -24)]
    OO = [(330, 0), (870, -8), (2250, -20), (3000, -30)]
    ch_l = np.zeros(N); ch_r = np.zeros(N)
    ci = 0; t0 = 0.0
    while t0 < DUR:
        n = int((CH_LEN + 1.6) * SR); s0 = int(t0 * SR)
        seg = np.zeros(n); seg2 = np.zeros(n)
        for j, m in enumerate(CHORDS[ci % 4]):
            for v, det in enumerate((-0.006, 0.0, 0.007)):
                tone = voice_tone(note_hz(m) * (1 + det), n, 5.0 + 0.4 * v, 0.004, 100 * ci + 10 * j + v)
                (seg if (j + v) % 2 == 0 else seg2)[:] += tone * (0.8 if j == 0 else 0.55)
        tt = np.arange(n) / SR
        env = np.minimum(tt / 1.3, 1) * np.clip((CH_LEN + 1.6 - tt) / 1.6, 0, 1)
        vowel = 0.5 + 0.5 * np.sin(2 * np.pi * tt / (CH_LEN * 2) + ci)          # slow aah <-> ooh morph
        for src, dst in ((seg, ch_l), (seg2, ch_r)):
            y = formants(src, AH) * (1 - vowel) + formants(src, OO) * vowel
            y += formants(lp(rng.standard_normal(n), 6000), AH) * 0.02             # breath
            e = min(N, s0 + n); dst[s0:e] += (y * env)[:e - s0]
        ci += 1; t0 += CH_LEN
    # high "ooh" soprano phrases at scene changes
    MOTIFS = [[76, 74], [76, 79], [74, 72], [79, 76], [76, 74, 72]]
    scenes = scene_order(script)[1:]
    for si, sc in enumerate(scenes):
        at = first(sc)["start"] - (0.4 if sc == "end" else 0.7)
        notes = [m + CHORDS[0][0] - 45 for m in (MOTIFS[-1] if sc == "end" else MOTIFS[si % 4])]
        for k2, m in enumerate(notes):
            n = int(1.9 * SR); tt = np.arange(n) / SR
            tone = formants(voice_tone(note_hz(m), n, 5.4, 0.006, 900 + k2 + int(at * 10)), OO)
            env = np.minimum(tt / 0.35, 1) * np.clip((1.9 - tt) / 0.9, 0, 1)
            s0 = int((at + k2 * 1.25) * SR); e = min(N, s0 + n)
            if s0 < N:
                ch_l[s0:e] += (tone * env)[:e - s0] * 0.5; ch_r[s0:e] += (tone * env)[:e - s0] * 0.5
    # cathedral-style reverb on the choir only
    def reverb(x, seed, secs=3.2):
        g = np.random.default_rng(seed); n = int(secs * SR)
        ir = g.standard_normal(n) * np.exp(-np.arange(n) / SR * (6.9 / secs)); ir = lp(ir, 5000); ir[0] = 0
        return signal.fftconvolve(x, ir)[:len(x)] * 0.06 + x * 0.35
    ch_l = reverb(ch_l, 1); ch_r = reverb(ch_r, 2)
    swell = np.clip(t / 2.5, 0, 1) * np.clip((DUR - t) / 2.0, 0, 1)
    L += nrm(ch_l) * 0.20 * swell; R += nrm(ch_r) * 0.20 * swell
    # shimmering high texture
    shim = bp(rng.standard_normal(N), 3000, 9000) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.07 * t))
    L += nrm(shim) * 0.012 * swell; R += nrm(np.roll(shim, 3000)) * 0.012 * swell
    # deep space rumble
    rum = lp(rng.standard_normal(N), 60, 2)
    L += nrm(rum) * 0.08 * swell; R += nrm(rum) * 0.08 * swell

    def put(x, at, g, pan=0.0):
        s = int(at * SR); e = min(N, s + len(x))
        if e <= s: return
        L[s:e] += x[:e - s] * g * np.sqrt(0.5 * (1 - pan)); R[s:e] += x[:e - s] * g * np.sqrt(0.5 * (1 + pan))

    def whoosh(d=1.0, up=True):
        n = int(SR * d); tt = np.arange(n) / SR
        x = rng.standard_normal(n); out = np.zeros(n)
        for k in range(0, n, 1200):
            u = k / n; fc = (300 + 4000 * u) if up else (4300 - 4000 * u)
            seg = x[k:k + 1200]; out[k:k + len(seg)] = bp(seg, fc * 0.6, min(fc * 1.6, 20000))[:len(seg)]
        return nrm(out) * np.sin(np.pi * tt / d) ** 2

    def impact():
        n = int(SR * 2.5); tt = np.arange(n) / SR
        boom = np.sin(2 * np.pi * 42 * tt * (1 - 0.15 * tt)) * np.exp(-tt * 1.8)
        return boom + lp(rng.standard_normal(n), 200) * np.exp(-tt * 3) * 0.6

    def ping(f):
        n = int(SR * 1.2); tt = np.arange(n) / SR
        return (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * 2.01 * f * tt)) * np.exp(-tt * 4) * np.minimum(tt / 0.005, 1)

    put(impact(), 0.25, 0.45)
    put(whoosh(0.7), 0.0, 0.16)             # opening hit so the first second isn't quiet
    for sc in scenes:
        put(whoosh(0.9), first(sc)["start"] - 0.7, 0.07, pan=-0.3)
    for i, at in enumerate(panel_events(ep, script) + [first("end")["start"] - 0.2]):
        put(ping((880, 988, 1175, 1318)[i % 4]), at, 0.05)

    # ---- narration (clean, slight warmth + short room)
    import soundfile as sf
    def low_shelf(x, f0, gain_db, q=0.7):
        A = 10 ** (gain_db / 40); w = 2 * np.pi * f0 / SR; al = np.sin(w) / (2 * q); cw = np.cos(w)
        b = [A * ((A + 1) - (A - 1) * cw + 2 * np.sqrt(A) * al), 2 * A * ((A - 1) - (A + 1) * cw), A * ((A + 1) - (A - 1) * cw - 2 * np.sqrt(A) * al)]
        a = [(A + 1) + (A - 1) * cw + 2 * np.sqrt(A) * al, -2 * ((A - 1) + (A + 1) * cw), (A + 1) + (A - 1) * cw - 2 * np.sqrt(A) * al]
        return signal.lfilter(np.array(b) / a[0], np.array(a) / a[0], x)
    def peak(x, f0, gain_db, q=1.0):
        A = 10 ** (gain_db / 40); w = 2 * np.pi * f0 / SR; al = np.sin(w) / (2 * q)
        b = [1 + al * A, -2 * np.cos(w), 1 - al * A]; a = [1 + al / A, -2 * np.cos(w), 1 - al / A]
        return signal.lfilter(np.array(b) / a[0], np.array(a) / a[0], x)
    q = script.get("quiz")
    if q:   # countdown ticks, reveal impact
        for i in range(q["count"]):
            put(ping(1318 if i < q["count"] - 1 else 1760), q["count_at"] + i, 0.09)
        put(impact(), q["reveal"] - 0.05, 0.35); put(whoosh(0.6), q["reveal"] - 0.5, 0.12)
    voice = np.zeros(N)
    for g in SEGS + ([q] if q else []):
        v, sr = sf.read(workdir / g["file"])
        v = signal.resample_poly(v.astype(np.float64), SR, sr)
        a = int(g["start"] * SR); e = min(N, a + len(v)); voice[a:e] += v[:e - a]
    # dry, close-mic voice: no reverb; clean lows, add chest warmth and a little presence
    voice = hp(voice, 70)
    voice = low_shelf(voice, 160, 3.5)
    voice = peak(voice, 350, -2.0, 1.2)      # remove boxiness
    voice = peak(voice, 3200, 1.5, 0.9)      # clarity
    voice = nrm(voice)
    voice = np.tanh(voice * 1.4) / np.tanh(1.4)   # gentle compression
    # duck music under voice
    env = np.abs(voice); env = signal.savgol_filter(np.convolve(env, np.ones(4800) / 4800, "same"), 4801, 2)
    duck = 1 - 0.5 * np.clip(env / (env.max() + 1e-9) * 4, 0, 1)
    if q: duck[int(q["count_at"] * SR):int(q["reveal"] * SR)] *= 0.35   # hush the choir during the countdown
    L *= duck; R *= duck
    L += voice * 0.75; R += voice * 0.75
    fade = np.clip(t / 0.3, 0, 1) * np.clip((DUR - t) / 0.8, 0, 1)
    st = np.stack([L, R], 1) * fade[:, None]
    st = st / np.max(np.abs(st)) * 0.9
    wavfile.write(out, SR, (st * 32767).astype(np.int16))
    return out
    # print("levels", " ".join(f"{20*np.log10(np.sqrt(np.mean(st[i*SR:(i+1)*SR,0]**2))+1e-9):.0f}" for i in range(int(DUR))))

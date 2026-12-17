"""Cabin soundtrack: synthesized engine and cabin ambience, PA chimes, and captain/crew
announcements spoken by Piper neural voices and filtered to sound like a cabin speaker."""
import json
import subprocess
import sys
import urllib.request
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile

from . import variety as V
from .common import CACHE, spoken_feet, spoken_time

SR = 48000
# which Piper model speaks each role; set per route by build() (see variety.voices_for)
VOICES = dict(V.voices_for(0))
HF = "https://huggingface.co/rhasspy/piper-voices/resolve/main/"


def voice_model(role):
    rel = VOICES[role]
    d = CACHE / "voices"; d.mkdir(parents=True, exist_ok=True)
    model = d / (Path(rel).name + ".onnx")
    for suffix in (".onnx", ".onnx.json"):
        f = d / (Path(rel).name + suffix)
        if not f.exists():
            print(f"  downloading voice {f.name}", flush=True)
            tmp = f.with_suffix(f.suffix + ".part")
            urllib.request.urlretrieve(HF + rel + suffix, tmp)
            tmp.rename(f)
    return model


def speak(role, text, out, length_scale=1.0):
    subprocess.run([sys.executable, "-m", "piper", "-m", str(voice_model(role)), "--length-scale", str(length_scale), "-f", str(out)],
                   input=text.encode(), check=True, capture_output=True)
    sr, v = wavfile.read(out)
    return len(v) / sr


def speak_fit(role, texts, out, max_len, scale=0.95):
    """Speak the first text that fits in max_len seconds, speeding up slightly if needed."""
    for text in texts:
        ls = scale
        while ls >= 0.8:
            if speak(role, text, out, ls) <= max_len: return True
            ls -= 0.04
    return False


def write_announcements(cfg, timeline, workdir):
    workdir = Path(workdir)
    dest = cfg["dest"]["name"]
    feet = spoken_feet(cfg["cruise_ft"])
    tm = spoken_time(cfg["flight_min"])
    voices = []
    # spoken hook right at the start (the first second decides whether people keep watching)
    orig = cfg["orig"]["name"]; secs = {"flat": "twenty four", "globe": "thirty"}.get(timeline.get("kind"), "thirty")
    if cfg.get("quiz"):   # never say the destination before touchdown
        speak_fit("crew", [f"Welcome aboard this mystery flight from {orig}. Guess where we land!",
                           "Welcome aboard this mystery flight. Guess where we land!"], workdir / "v1.wav", 4.4)
        voices.append(["v1.wav", 0.45])
        if speak_fit("captain", [f"{V.greeting(cfg)}, this is your captain speaking. We are cruising at {feet} feet. "
                                 f"Flight time is about {tm}. Any guesses where we're going?",
                                 f"This is your captain. We are cruising at {feet} feet. Any guesses where we're going?"],
                     workdir / "v2.wav", timeline["captain_max"]):
            voices.append(["v2.wav", 5.9])
        speak_fit("crew", ["We have started our descent. Last chance to guess!", "Last chance to guess!"], workdir / "v3.wav",
                  timeline["descent_max"])
        voices.append(["v3.wav", timeline["descent_at"]])
        speak_fit("crew", [f"Welcome to {dest}! Did you guess right?", f"Welcome to {dest}!"], workdir / "v4.wav", timeline["welcome_max"])
        voices.append(["v4.wav", timeline["welcome_at"]])
        return voices
    speak_fit("crew", [f"Welcome aboard! {orig} to {dest}, in just {secs} seconds. Buckle up!",
                       f"{orig} to {dest}, in {secs} seconds. Buckle up!", "Welcome aboard. Buckle up!"], workdir / "v1.wav", 4.4)
    voices.append(["v1.wav", 0.45])
    hello = V.greeting(cfg)
    cap = [f"{hello}, this is your captain speaking. We are now cruising at {feet} feet, "
           f"with a flight time to {dest} of about {tm}.",
           f"This is your captain speaking. We are cruising at {feet} feet, and our flight time to {dest} is about {tm}.",
           f"This is your captain. Flight time to {dest} is about {tm}."]
    if speak_fit("captain", cap, workdir / "v2.wav", timeline["captain_max"]):
        voices.append(["v2.wav", 5.9])
    if timeline.get("pole_at"):
        if speak_fit("captain", ["Ladies and gentlemen, we are now flying over the North Pole."], workdir / "vp.wav", 3.4):
            voices.append(["vp.wav", timeline["pole_at"]])
    speak_fit("crew", [f"Ladies and gentlemen, we have started our descent into {dest}.",
                       f"We have started our descent into {dest}."], workdir / "v3.wav", timeline["descent_max"])
    voices.append(["v3.wav", timeline["descent_at"]])
    speak_fit("crew", [f"Welcome to {dest}. Thank you for flying with us.", f"Welcome to {dest}."], workdir / "v4.wav", timeline["welcome_max"])
    voices.append(["v4.wav", timeline["welcome_at"]])
    return voices


def timeline_for(kind, pole_t=None):
    if kind == "flat":
        return dict(kind="flat", dur=24.0, touchdown=19.0, chimes=[0.02, 5.2, 14.7], captain_max=8.5,
                    descent_at=15.3, descent_max=3.9, welcome_at=21.2, welcome_max=2.6)
    tl = dict(kind="globe", dur=30.0, touchdown=25.0, chimes=[0.02, 5.2, 19.6], captain_max=12.5,
              descent_at=20.2, descent_max=4.3, welcome_at=26.0, welcome_max=3.0)
    if pole_t is not None:
        cap_max = (pole_t - 1.5) - 5.9 - 0.2
        if cap_max >= 6.5 and pole_t + 2.6 < 19.4:
            tl["captain_max"] = min(12.5, cap_max)
            tl["chimes"].append(pole_t - 1.35)
            tl["pole_at"] = pole_t - 0.8
    return tl


def mix(timeline, voices, workdir, out_wav, n=0, engine="narrow"):
    workdir = Path(workdir)
    DUR = timeline["dur"]; TD = timeline["touchdown"]
    N = int(SR * DUR); t = np.arange(N) / SR
    rng = np.random.default_rng(3 + n)
    wide = engine == "wide"

    def env(points):
        ts, vs = zip(*points)
        return signal.savgol_filter(np.interp(t, ts, vs), 4801, 2)

    def lp(x, f, o=4): return signal.sosfilt(signal.butter(o, f, "low", fs=SR, output="sos"), x)
    def bp(x, a, b, o=4): return signal.sosfilt(signal.butter(o, [a, b], "band", fs=SR, output="sos"), x)
    def norm(x): return x / (np.max(np.abs(x)) + 1e-9)

    throttle = env([(0, .22), (3.0, .25), (4.2, .75), (5.5, 1.0), (8.5, .8), (10, .6), (TD - 4, .6), (TD - 2.5, .45),
                    (TD - .1, .42), (TD + .05, .5), (TD + .6, .95), (TD + 1.6, .9), (TD + 3.0, .3), (DUR, .25)])
    white = rng.standard_normal(N)
    brown = norm(lp(np.cumsum(white) - np.convolve(np.cumsum(white), np.ones(4800) / 4800, "same"), 400))
    rumble = norm(lp(white, 180, 2)) * 0.6 + brown * 0.8
    air = norm(bp(white, 300, 2500, 2))
    roar = norm(bp(white, 120, 1400, 2))
    wob = 1 + 0.004 * np.sin(2 * np.pi * 0.31 * t)
    f0 = 74 if wide else 92                     # big twin-aisle engines hum lower than narrow-bodies
    hum = sum(a * np.sin(2 * np.pi * f * np.cumsum(wob * (0.85 + 0.25 * throttle)) / SR) for f, a in ((f0, 1), (2 * f0, .45), (3 * f0, .2)))
    wf = (1500 + 1800 * throttle) if wide else (1800 + 2200 * throttle)
    whine = np.sin(2 * np.pi * np.cumsum(wf) / SR) * 0.5 + np.sin(2 * np.pi * np.cumsum(wf * 1.5) / SR) * 0.25
    amb = (rumble * ((0.45 if wide else 0.35) + 0.45 * throttle) + air * (0.13 if wide else 0.10) + roar * (0.05 + 0.55 * np.clip(throttle - 0.35, 0, 1) ** 1.3)
           + hum * 0.07 * (0.5 + throttle) + whine * 0.025 * np.clip(throttle - 0.3, 0, 1) ** 1.5)
    roll = env([(0, 0), (3.2, 0), (3.8, .8), (5.4, .9), (5.9, 0), (TD, 0), (TD + .1, 1), (TD + 2.0, .7), (TD + 3.5, .1), (DUR, 0)])
    bumps = lp(rng.standard_normal(N) * (rng.random(N) < 0.0009) * 6, 90, 2)
    amb += (norm(lp(white, 110, 2)) * 0.5 + bumps * 2.5) * roll
    k = (t >= TD) & (t < TD + 0.6); tt = t[k] - TD
    amb[k] += 1.4 * np.sin(2 * np.pi * 55 * tt) * np.exp(-tt * 9) + 0.6 * lp(white, 150, 2)[k] * np.exp(-tt * 6)
    c = TD - 1.6
    k = (t >= c) & (t < c + 0.4); tt = t[k] - c
    amb[k] += 0.5 * np.sin(2 * np.pi * 70 * tt) * np.exp(-tt * 14)

    def tone(f, d, decay):
        tt = np.arange(int(SR * d)) / SR
        x = np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(2 * np.pi * 2 * f * tt) + 0.12 * np.sin(2 * np.pi * 3 * f * tt)
        return x * np.minimum(tt / 0.006, 1) * np.exp(-tt * decay)

    style = V.chime_style(n)

    def chime():
        out = np.zeros(int(SR * 2.8))
        if style == 1:                                   # single soft ding
            x = tone(987.8, 2.2, 2.0); out[:len(x)] += x * 1.1
        elif style == 2:                                 # three-tone descending
            for i, f in enumerate((1174.7, 987.8, 784.0)):
                x = tone(f, 1.6, 2.8); s = int(i * 0.42 * SR); out[s:s + len(x)] += x * 0.9
        else:                                            # classic hi-lo
            hi = tone(1046.5, 1.6, 2.6); lo = tone(830.6, 2.0, 2.3)
            out[:len(hi)] += hi; s = int(0.55 * SR); out[s:s + len(lo)] += lo
        return out * 0.32

    def pa(path):
        sr, v = wavfile.read(path)
        v = signal.resample_poly(v.astype(np.float64) / 32768, SR, sr)
        v = bp(v, 280, 3600, 3)
        v = np.tanh(v * 2.2) / np.tanh(2.2)
        ir = rng.standard_normal(int(0.35 * SR)) * np.exp(-np.arange(int(0.35 * SR)) / SR * 14) * 0.05; ir[0] = 1
        v = signal.fftconvolve(v, ir)[:len(v) + int(0.3 * SR)]
        return norm(v) * 0.8

    mixv = np.zeros(N); duck = np.zeros(N)

    def place(x, at, d=True):
        s = int(at * SR); e = min(N, s + len(x))
        if e <= s: return
        mixv[s:e] += x[:e - s]
        if d: duck[s:e] = 1

    for at in timeline["chimes"]: place(chime(), at, False)
    for f, at in voices: place(pa(workdir / f), at)
    duck = signal.savgol_filter(np.convolve(duck, np.ones(int(0.25 * SR)) / int(0.25 * SR), "same"), 2401, 2)
    amb = amb / np.sqrt(np.mean(amb ** 2)) * 0.13 * (1 - 0.5 * np.clip(duck, 0, 1))
    m = amb + mixv * 0.9
    m *= np.clip(t / 0.6, 0, 1) * np.clip((DUR - t) / 0.8, 0, 1)
    m = np.tanh(m * 1.1) / np.tanh(1.1); m = norm(m) * 0.89
    st = np.stack([m, np.roll(m, 12) * 0.98], 1)
    wavfile.write(out_wav, SR, (st * 32767).astype(np.int16))
    return out_wav


def build(cfg, kind, workdir, pole_t=None):
    workdir = Path(workdir); workdir.mkdir(parents=True, exist_ok=True)
    VOICES.update(V.voices_for(cfg.get("n", 0)))
    tl = timeline_for(kind, pole_t)
    voices = write_announcements(cfg, tl, workdir)
    (workdir / "timeline.json").write_text(json.dumps(dict(tl, voices=voices), indent=1))
    return mix(tl, voices, workdir, workdir / "mix.wav", cfg.get("n", 0), V.engine_style(cfg))

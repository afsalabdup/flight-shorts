"""Narration with Kokoro (ONNX): a blend of two deep male voices, one clip per short line,
with deliberate pauses. Writes WORKDIR/segNN.wav and WORKDIR/script.json."""
import json
import urllib.request

import numpy as np
import soundfile as sf

from .common import CACHE

MODEL_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
FILES = ("kokoro-v1.0.onnx", "voices-v1.0.bin")


def model_files():
    d = CACHE / "kokoro"; d.mkdir(parents=True, exist_ok=True)
    for f in FILES:
        p = d / f
        if not p.exists():
            print(f"Downloading {f} ...", flush=True)
            urllib.request.urlretrieve(MODEL_URL + f, p.with_suffix(".part"))
            p.with_suffix(".part").rename(p)
    return [d / f for f in FILES]


def trim(x, sr, thr=0.01):
    idx = np.nonzero(np.abs(x) > thr)[0]
    if len(idx) == 0: return x
    a = max(0, idx[0] - int(0.03 * sr)); b = min(len(x), idx[-1] + int(0.08 * sr))
    return x[a:b]


def narrate(ep, workdir):
    from kokoro_onnx import Kokoro
    onnx, voices = model_files()
    k = Kokoro(str(onnx), str(voices))
    voice = 0.6 * k.get_voice_style("am_michael") + 0.4 * k.get_voice_style("am_onyx")
    t = 0.15; segs = []; quiz = ep.get("quiz"); extra = None
    for i, line in enumerate(ep["lines"]):
        scene, say, cap, pause, speed = line
        s, sr = k.create(say, voice=voice, speed=speed, lang="en-us")
        s = trim(np.asarray(s, np.float32), sr)
        f = workdir / f"seg{i:02d}.wav"
        sf.write(f, s, sr)
        d = len(s) / sr
        segs.append(dict(i=i, scene=scene, text=cap or say, file=f.name, start=round(t, 3), dur=round(d, 3)))
        t += d + pause
        if quiz and i == quiz["after"]:
            # "Which planet is it?" + a silent countdown; kept out of `segments` so line numbers don't move
            q, sr = k.create(quiz.get("say", "Which planet is it? Comment your guess!"), voice=voice, speed=1.0, lang="en-us")
            q = trim(np.asarray(q, np.float32), sr); sf.write(workdir / "quiz.wav", q, sr)
            n = int(quiz.get("count", 3)); qd = len(q) / sr
            extra = dict(start=round(t, 3), dur=round(qd, 3), file="quiz.wav", count=n, count_at=round(t + qd + 0.25, 3),
                         answer=quiz["answer"])
            t += qd + 0.25 + n + 0.35
    script = dict(episode=ep["n"], dur=round(t + 2.6, 2), segments=segs)
    if extra:
        extra["reveal"] = next((g["start"] for g in segs if g["start"] > extra["start"]), t)
        script["quiz"] = extra
    (workdir / "script.json").write_text(json.dumps(script, indent=1), encoding="utf-8")
    return script

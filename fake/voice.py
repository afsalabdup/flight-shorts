"""Record an episode's lines with Kokoro: a warm narrator plus pitched-up cartoon character voices."""
import json

import numpy as np
import soundfile as sf
from scipy import signal

from space.narrate import model_files

NARRATOR = ("af_heart", 1.0)
QUIZ_SAY = "Real, or fake? Comment your guess before the answer!"


def _style(k, spec):
    if isinstance(spec, str): return k.get_voice_style(spec)
    return sum(w * k.get_voice_style(v) for v, w in spec)


def trim(x, sr, thr=0.01):
    i = np.nonzero(np.abs(x) > thr)[0]
    return x[max(0, i[0] - int(.03 * sr)):i[-1] + int(.08 * sr)] if len(i) else x


def record(mod, workdir, start=0.2):
    from kokoro_onnx import Kokoro
    onnx, voices = model_files()
    k = Kokoro(str(onnx), str(voices))
    cast = {"N": NARRATOR, **getattr(mod, "VOICES", {})}
    styles = {w: _style(k, v[0]) for w, v in cast.items()}
    t = getattr(mod, "START", start); segs = []
    quiz = getattr(mod, "QUIZ", None); extra = None
    for i, (sc, who, say, cap, pause, sp) in enumerate(mod.LINES):
        s, sr = k.create(say, voice=styles[who], speed=sp, lang="en-us")
        s = trim(np.asarray(s, np.float32), sr)
        p = cast[who][1]
        if p != 1.0: s = signal.resample(s, int(len(s) / p)).astype(np.float32)
        f = workdir / f"seg{i:02d}.wav"; sf.write(f, s, sr)
        hop = sr // 30
        env = [float(np.sqrt(np.mean(s[j:j + hop] ** 2))) for j in range(0, len(s), hop)]
        m = max(env) or 1
        segs.append(dict(i=i, scene=sc, who=who, text=cap or say, file=f.name, start=round(t, 3),
                         dur=round(len(s) / sr, 3), env=[round(min(1, e / m * 1.4), 3) for e in env]))
        t += len(s) / sr + pause
        if quiz and i == quiz["after"]:
            # "Real or fake?" question + a silent countdown; kept out of `segments` so episode line numbers don't move
            q, sr = k.create(quiz.get("say", QUIZ_SAY), voice=styles["N"], speed=1.0, lang="en-us")
            q = trim(np.asarray(q, np.float32), sr); f = workdir / "quiz.wav"; sf.write(f, q, sr)
            n = int(quiz.get("count", 3)); qd = len(q) / sr
            extra = dict(start=round(t, 3), dur=round(qd, 3), file=f.name, count=n, count_at=round(t + qd + 0.25, 3),
                         answer=quiz.get("answer", "REAL"))
            t += qd + 0.25 + n + 0.35
    data = dict(dur=round(t + 2.2, 2), segments=segs)
    if extra: data["quiz"] = extra
    (workdir / "script.json").write_text(json.dumps(data), encoding="utf-8")
    return data

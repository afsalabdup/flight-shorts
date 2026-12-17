"""Render a cartoon episode: the episode module draws the scenes; this adds the series badge,
pop-in captions, bubble transitions and fades.  python -m fake.render WORKDIR SEG NSEG | stills t..."""
import json
import math
import subprocess
import sys
from pathlib import Path

import cairo

from . import toon as T
from .common import FPS, H, W, Script, module


def captions(c, t, S, mod):
    hl = {w.lower() for w in getattr(mod, "HILITE", [])}
    cols = {"N": None, **{k: T.hexc(v) for k, v in getattr(mod, "WHO_COLORS", {}).items()}}
    last = len(S.seg) - 1
    for g in S.seg:
        if g["i"] == last: continue          # the follow card shows the last line
        s0, e = g["start"], g["start"] + g["dur"]
        if not (s0 - 0.05 <= t <= e + 0.3): continue
        words = g["text"].split()
        shown = math.ceil(T.clamp((t - s0) / max(g["dur"] - 0.1, 0.1)) * len(words) + 1e-6)
        a = T.smooth((t - s0 + 0.05) / 0.12) * (1 - T.smooth((t - e - 0.05) / 0.25))
        size = 66; lines, cur = [], []
        for w in words:
            if cur and T.text_width(c, " ".join(cur + [w]), size) > 840: lines.append(cur); cur = [w]
            else: cur.append(w)
        lines.append(cur)
        y = 1420 - (len(lines) - 1) * 40; idx = 0
        for ln in lines:
            x = 540 - T.text_width(c, " ".join(ln), size) / 2
            for w in ln:
                idx += 1
                ww = T.text_width(c, w, size)
                if idx <= shown:
                    col = T.hexc("#ffe066") if (w.lower().strip(",.") in hl or w.lower() in hl or any(ch.isdigit() for ch in w)) \
                        else (cols.get(g["who"]) or (1, 1, 1, 1))
                    k = T.ease_out_back((t - (s0 + g["dur"] * (idx - 1) / len(words))) / 0.18)
                    c.save(); c.translate(x + ww / 2, y); c.scale(k, k)
                    T.text(c, w, 0, 0, size, col, anchor="mm", stroke=12, alpha=a); c.restore()
                x += T.text_width(c, w + " ", size)
            y += 80


def reveal_time(S):
    q = S.quiz
    return None if not q else next((g["start"] for g in S.seg if g["start"] > q["start"]), S.dur)


def badge(c, t, S=None):
    a = 1.0; txt = "SOUNDS FAKE, BUT IT'S REAL"
    if S is not None and S.quiz and t < reveal_time(S): txt = "REAL OR FAKE?"
    w = T.text_width(c, txt, 34) + 60
    T.rounded(c, 540 - w / 2, 165, w, 64, 32); T.fill_stroke(c, T.hexc("#ffe066"), 5, alpha=a)
    T.text(c, txt, 540, 197, 34, T.INK, alpha=a)


def hook(c, t, mod):
    """Big title on the first frames (and the cover): the episode's claim as a question."""
    lines = getattr(mod, "HOOK", None)
    end = getattr(mod, "HOOK_UNTIL", 1.8)
    if not lines or t > end + 0.3: return
    a = 1 - T.smooth((t - end) / 0.3); k = 1 + 0.12 * (1 - T.smooth(t / 0.4))
    for i, (txt, col) in enumerate(lines):
        size = 84
        while size > 44 and T.text_width(c, txt, size) > 900: size -= 2
        c.save(); c.translate(540, 330 + i * 98); c.scale(k, k)
        T.text(c, txt, 0, 0, size, T.hexc(col), stroke=14, alpha=a); c.restore()


def quiz(c, t, S):
    """Real-or-fake question: two answer buttons, a 3-2-1 countdown, then the answer stamp."""
    q = S.quiz
    if not q: return
    t0, ca, n, tr = q["start"], q["count_at"], q["count"], reveal_time(S)
    ans = q.get("answer", "REAL")
    if t < t0 - 0.1 or t > tr + 1.8: return
    a = T.smooth((t - t0 + 0.1) / 0.3) * (1 - T.smooth((t - tr - 0.7) / 0.3))
    dim = 0.45 * T.smooth((t - t0) / 0.3) * (1 - T.smooth((t - tr) / 0.3))
    if dim > 0: c.set_source_rgba(0, 0, 0, dim); c.rectangle(0, 0, W, H); c.fill()
    # question
    k = T.ease_out_back((t - t0) / 0.4)
    c.save(); c.translate(540, 560); c.scale(k, k)
    T.text(c, "REAL OR FAKE?", 0, 0, 96, T.hexc("#ffe066"), stroke=16, alpha=a); c.restore()
    # buttons
    won = T.smooth((t - tr) / 0.25)
    for i, (lab, col, x) in enumerate((("REAL", "#2fbf71", 300), ("FAKE", "#ff4d5e", 780))):
        kb = T.ease_out_back((t - t0 - 0.15 - 0.1 * i) / 0.4)
        if kb <= 0: continue
        right = lab == ans
        sc = kb * (1 + (0.18 * won if right else -0.25 * won)) * (1 + 0.05 * math.sin(t * 9) * (1 - won) * (t > ca))
        al = a * ((1 - won) if not right else 1)
        c.save(); c.translate(x, 740); c.scale(sc, sc)
        T.rounded(c, -190, -80, 380, 160, 50); T.fill_stroke(c, T.hexc(col), 8, alpha=al)
        T.text(c, lab, 0, 4, 82, (1, 1, 1, 1), stroke=10, alpha=al); c.restore()
    # countdown
    if ca <= t < tr:
        u = t - ca; d = n - int(u)
        if d >= 1:
            f = u % 1; kc = T.ease_out_back(f / 0.3) * (1 - 0.3 * T.smooth((f - 0.7) / 0.3))
            c.save(); c.translate(540, 960); c.scale(kc, kc)
            T.ellipse(c, 0, 0, 120, 120); T.fill_stroke(c, (1, 1, 1, 0.95), 8)
            T.text(c, str(d), 0, 6, 150, T.INK); c.restore()
    if t0 <= t < tr:
        T.text(c, "Comment your guess!", 540, 1180, 58, (1, 1, 1, 1), stroke=12, alpha=a * T.smooth((t - t0 - 0.4) / 0.3))
    # answer stamp
    if t >= tr:
        ks = T.ease_out_back((t - tr) / 0.35); al = 1 - T.smooth((t - tr - 1.4) / 0.35)
        c.save(); c.translate(540, 960); c.rotate(-0.12); c.scale(ks, ks)
        T.rounded(c, -330, -95, 660, 190, 40); T.fill_stroke(c, T.hexc("#2fbf71" if ans == "REAL" else "#ff4d5e"), 10, alpha=al)
        T.text(c, f"IT'S {ans}!", 0, 6, 104, (1, 1, 1, 1), stroke=12, alpha=al); c.restore()


def follow_card(c, t, S):
    a = T.smooth((t - S.st(len(S.seg) - 1) + 0.1) / 0.4)
    if a <= 0: return
    y0 = 1200 + 40 * (1 - a)
    T.rounded(c, 100, y0, 840, 250, 40); T.fill_stroke(c, T.hexc("#ffffff", 0.95), 6, alpha=a)
    T.text(c, "FOLLOW FOR MORE", 520, y0 + 70, 58, T.hexc("#ff4d6d"), alpha=a)
    if S.quiz:
        T.text(c, "Did you guess right?", 520, y0 + 140, 48, T.INK, alpha=a)
        T.text(c, "Tell us in the comments", 520, y0 + 195, 44, T.INK, alpha=a)
    else:
        T.text(c, "facts that sound fake,", 520, y0 + 140, 44, T.INK, alpha=a)
        T.text(c, "but are actually real!", 520, y0 + 195, 44, T.INK, alpha=a)


def frame(t, S, mod):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    z = 1 + 0.28 * (1 - T.smooth(t / 1.3))          # opening punch-in: bigger characters on the cover
    if z > 1.001:
        c.save(); c.translate(540, 980); c.scale(z, z); c.translate(-540, -980)
        mod.draw(c, t, S); c.restore()
    else:
        mod.draw(c, t, S)
    for k, tc in enumerate(mod.transitions(S)):
        u = 1 - abs(t - tc) / 0.3
        if u > 0: T.bubble_wipe(c, T.smooth(u), k + 1)
    badge(c, t, S); hook(c, t, mod); quiz(c, t, S); captions(c, t, S, mod); follow_card(c, t, S)
    f = T.smooth((S.dur - t) / 0.5)
    if f < 1: c.set_source_rgba(0, 0, 0, 1 - f); c.paint()
    return surf


def main():
    wd = Path(sys.argv[1]); data = json.loads((wd / "script.json").read_text())
    S = Script(data); mod, _ = module(data["episode"]); mod.setup(S)
    if sys.argv[2] == "stills":
        for t in map(float, sys.argv[3:]): frame(t, S, mod).write_to_png(str(wd / f"still_{t:05.1f}.png"))
        return
    seg, nseg = int(sys.argv[2]), int(sys.argv[3])
    N = int(S.dur * FPS); a, b = N * seg // nseg, N * (seg + 1) // nseg
    out = wd / f"seg{seg}.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS),
                           "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", str(out)], stdin=subprocess.PIPE)
    for i in range(a, b):
        ff.stdin.write(bytes(frame(i / FPS, S, mod).get_data()))
    ff.stdin.close()
    if ff.wait() != 0: raise SystemExit("ffmpeg failed")


if __name__ == "__main__":
    main()

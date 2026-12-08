"""Make one 'Sounds Fake, But It's Real' episode.  python -m fake.make 1 -> out/fake_01_<slug>.mp4 (+ .json)"""
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from .audio import mix
from .common import ROOT, Script, module
from .voice import record


def make(n, outdir):
    mod, e = module(n)
    outdir = Path(outdir); outdir.mkdir(parents=True, exist_ok=True)
    work = outdir / f"work_fake_{n:02d}"; shutil.rmtree(work, ignore_errors=True); work.mkdir(parents=True)
    t0 = time.time()
    print(f"[fake {n}] voices", flush=True)
    data = record(mod, work); data["episode"] = n
    (work / "script.json").write_text(json.dumps(data), encoding="utf-8")
    S = Script(data); mod.setup(S)
    print(f"[fake {n}] soundtrack ({S.dur:.1f}s)", flush=True)
    mix(n, mod, S, work)
    nseg = int(os.environ.get("RENDER_PROCS") or os.cpu_count() or 2)
    print(f"[fake {n}] rendering in {nseg} parts", flush=True)
    procs = [subprocess.Popen([sys.executable, "-m", "fake.render", str(work), str(i), str(nseg)], cwd=ROOT) for i in range(nseg)]
    if any(p.wait() != 0 for p in procs): raise SystemExit("render failed")
    (work / "list.txt").write_text("".join(f"file 'seg{i}.mp4'\n" for i in range(nseg)))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(work / "list.txt"), "-c", "copy",
                    str(work / "video.mp4")], check=True)
    mp4 = outdir / f"fake_{n:02d}_{e['slug']}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(work / "video.mp4"), "-i", str(work / "mix.wav"), "-map", "0:v",
                    "-map", "1:a", "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", "-movflags", "+faststart", str(mp4)], check=True)
    meta = dict(title=e["title"], description=e["description"], tags=e["tags"], category="27")
    mp4.with_suffix(".json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    if not os.environ.get("KEEP_WORK"): shutil.rmtree(work, ignore_errors=True)
    print(f"[fake {n}] done in {time.time() - t0:.0f}s -> {mp4}", flush=True)
    return mp4, meta


if __name__ == "__main__":
    make(int(sys.argv[1]), ROOT / "out")

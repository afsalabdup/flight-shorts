"""Make one Space Facts episode end to end.

    python -m space.make 3            -> out/space_03_<slug>.mp4 (+ .json with title/description/tags)
"""
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from .audio import mix
from .common import ROOT, episode
from .narrate import narrate


def make(n, outdir):
    ep = episode(n)
    outdir = Path(outdir); outdir.mkdir(parents=True, exist_ok=True)
    work = outdir / f"work_space_{n:02d}"
    shutil.rmtree(work, ignore_errors=True); work.mkdir(parents=True)
    t0 = time.time()
    print(f"[{n}] narration", flush=True)
    script = narrate(ep, work)
    print(f"[{n}] soundtrack ({script['dur']:.1f}s)", flush=True)
    mix(ep, script, work)
    # build the texture once before forking renders
    subprocess.run([sys.executable, "-c", f"from space.bodies import texture; texture({ep['body']!r})"], cwd=ROOT, check=True)
    nseg = int(os.environ.get("RENDER_PROCS") or os.cpu_count() or 2)
    print(f"[{n}] rendering in {nseg} parts", flush=True)
    procs = [subprocess.Popen([sys.executable, "-m", "space.render", str(work), str(i), str(nseg)], cwd=ROOT) for i in range(nseg)]
    if any(p.wait() != 0 for p in procs): raise SystemExit("render failed")
    (work / "list.txt").write_text("".join(f"file 'seg{i}.mp4'\n" for i in range(nseg)))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(work / "list.txt"), "-c", "copy",
                    str(work / "video.mp4")], check=True)
    mp4 = outdir / f"space_{n:02d}_{ep['slug']}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(work / "video.mp4"), "-i", str(work / "mix.wav"), "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-shortest",
                    "-movflags", "+faststart", str(mp4)], check=True)
    meta = dict(title=ep["title"], description=ep["description"], tags=ep["tags"], category="28")
    mp4.with_suffix(".json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    if not os.environ.get("KEEP_WORK"): shutil.rmtree(work, ignore_errors=True)
    print(f"[{n}] done in {time.time() - t0:.0f}s -> {mp4}", flush=True)
    return mp4, meta


if __name__ == "__main__":
    make(int(sys.argv[1]), ROOT / "out")

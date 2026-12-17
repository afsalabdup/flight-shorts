"""Shared bits for the 'Sounds Fake, But It's Real' cartoon series."""
import importlib
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIST = ROOT / "fake_episodes.json"
W, H, FPS = 1080, 1920, 30


def load_list(): return json.loads(LIST.read_text(encoding="utf-8"))
def save_list(d): LIST.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def module(n):
    e = next(x for x in load_list() if x["n"] == n)
    return importlib.import_module(f"fake.episodes.{e['module']}"), e


class Script:
    """Timing helpers over WORKDIR/script.json, handed to each episode's scene code."""
    def __init__(self, data):
        self.d = data; self.seg = data["segments"]; self.dur = data["dur"]; self.quiz = data.get("quiz")

    def st(self, i): return self.seg[i]["start"]
    def en(self, i): return self.seg[i]["start"] + self.seg[i]["dur"]

    def word(self, i, k):
        n = len(self.seg[i]["text"].split()); return self.st(i) + self.seg[i]["dur"] * (k / n)

    def talking(self, who, t):
        for g in self.seg:
            if g["who"] == who and g["start"] <= t <= g["start"] + g["dur"]:
                k = int((t - g["start"]) * 30)
                return g["env"][min(k, len(g["env"]) - 1)]
        return 0.0

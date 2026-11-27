#!/usr/bin/env python3
"""Verify news-image-20261127 v1: size, determinism, overlap, content gates.
Run: DRAW_LOG=1 python3 draw.py && python3 verify.py
"""
import hashlib
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PNG = os.path.join(HERE, "entry.png")
BOX = os.path.join(HERE, "boxes.json")
STORIES = os.path.join(HERE, "stories.json")

fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (" — " + detail if detail else ""))
    if not ok:
        fails.append(name)


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def overlaps(a, b):
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


def main():
    from PIL import Image
    import numpy as np

    check("png exists", os.path.exists(PNG))
    check("size <= 1 MiB", os.path.getsize(PNG) <= 1048576,
          "%d bytes" % os.path.getsize(PNG))
    im = Image.open(PNG)
    check("1024x1024", im.size == (1024, 1024), str(im.size))
    gray = np.asarray(im.convert("L"), dtype=float)
    check("mean in band", 120 <= gray.mean() <= 245, "mean %.1f" % gray.mean())
    check("dark fraction <= 0.30", (gray < 40).mean() <= 0.30,
          "dark %.3f" % (gray < 40).mean())
    check("std > 25 (not flat)", gray.std() > 25, "std %.1f" % gray.std())
    small = im.resize((300, 300))
    sg = np.asarray(small.convert("L"), dtype=float)
    check("300px still signals", sg.std() > 20, "std %.1f" % sg.std())

    # determinism: render twice, byte-identical
    subprocess.run([sys.executable, "draw.py"], cwd=HERE, check=True,
                   capture_output=True)
    h1 = sha(PNG)
    subprocess.run([sys.executable, "draw.py"], cwd=HERE, check=True,
                   capture_output=True)
    h2 = sha(PNG)
    check("deterministic 2x", h1 == h2, h1[:12])

    # boxes: text-vs-text and text-vs-art overlap
    data = json.load(open(BOX))
    texts = [tuple(b[1:]) for b in data["text"]]
    arts = [tuple(a) for a in data["art"]]
    bad_tt = sum(1 for i in range(len(texts)) for j in range(i + 1, len(texts))
                 if overlaps(texts[i], texts[j]))
    bad_ta = sum(1 for t in texts for a in arts if overlaps(t, a))
    check("0 text-text overlaps", bad_tt == 0, "%d pairs" % bad_tt)
    check("0 text-art overlaps", bad_ta == 0, "%d pairs" % bad_ta)

    # content gates
    stories = json.load(open(STORIES))
    n = 3 + len(stories["minis"]) + len(stories["briefs"])
    regions = [r["n"] for r in stories["regions"]]
    check("21 stories", n == 21, str(n))
    check("6 regions", sum(1 for r in regions if r > 0) == 6)
    check("max region <= 7", max(regions) <= 7, "max %d" % max(regions))
    check("masthead date", stories["dateline"] == "Friday, 27 November 2026")
    nums = sorted(set([h["n"] for h in stories["heroes"]] +
                      [m["n"] for m in stories["minis"]] +
                      [b["n"] for b in stories["briefs"]]))
    check("stories numbered 1..21", nums == list(range(1, 22)), str(nums))
    check("no 26-Nov headline",
          "Bangkok" not in json.dumps(stories["heroes"] + stories["minis"]))
    print()
    print("RESULT: %d fail(s)" % len(fails))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())

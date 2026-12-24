"""Evaluate traditional enhancement and cropping methods on the validation splits."""
from pathlib import Path
from time import perf_counter
import csv
import json
import sys
import random

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from photoelevate.baselines import enhance, quality, ranking, crop_scores

OUT = ROOT / "results/baselines"


def manifest(name):
    with (ROOT / f"data/splits/{name}_val.csv").open(newline="") as f:
        return list(csv.DictReader(f))


def image(path):
    with Image.open(path) as im:
        return np.array(im.convert("RGB"))


def save(name, rows):
    with (OUT / f"{name}.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    table = {}
    for method in dict.fromkeys(r["method"] for r in rows):
        part = [r for r in rows if r["method"] == method]
        table[method] = {k: float(np.nanmean([r[k] for r in part]))
                         for k in rows[0] if k not in ("id", "method")}
        if "srcc" in part[0]:
            table[method]["undefined"] = sum(not np.isfinite(r["srcc"]) for r in part)
    print(name, table, flush=True)
    return table


def preview(key, method, rgb):
    name = f"{key}_{method.replace(' ', '_')}.png"
    Image.fromarray(rgb).save(OUT / name)
    return name


def fivek(gallery):
    stats = json.loads((ROOT / "data/processed/fivek.json").read_text())["train"]
    shift = round(stats["expertC_Y"] - stats["input_Y"])
    data = manifest("fivek")
    assert len(data) == len({r["id"] for r in data}) == 500
    examples = random.Random(5910).sample(range(len(data)), 6)
    rows = []
    methods = ["Original", "Brightness", "Gamma", "CLAHE"]
    for i, row in enumerate(data):
        key = row["id"]
        rgb, ref = image(ROOT / row["input"]), image(ROOT / row["expertC"])
        pics = {}
        for method in methods:
            if i == 0:
                enhance(rgb, method, shift)
            start = perf_counter()
            pred = enhance(rgb, method, shift)
            ms = (perf_counter()-start)*1000
            scores = quality(pred, ref)
            rows.append(dict(id=key, method=method, **scores, ms=ms))
            if i in examples:
                pics[method] = [preview(key, method, pred), f"{scores['psnr']:.2f} dB"]
        if pics:
            pics["Expert C"] = [preview(key, "reference", ref), "Reference"]
            gallery[key] = pics
        if (i+1)%100 == 0:
            print("FiveK", i+1, flush=True)
    return save("fivek", rows)


def gaic(gallery):
    groups = {}
    for row in manifest("gaic"):
        groups.setdefault(row["id"], []).append(row)
    assert len(groups) == 200 and sum(map(len, groups.values())) == 17164
    rng = random.Random(5910)
    examples = rng.sample(sorted(groups), 6)
    rows = []
    for key, candidates in groups.items():
        rgb = image(ROOT / f"data/raw/gaic/GAIC/images/val/{key}.jpg")
        boxes = np.array([[int(r[k]) for k in ("x1","y1","x2","y2")] for r in candidates])
        mos = np.array([float(r["mos"]) for r in candidates])
        predictions = crop_scores(rgb, boxes)
        for method, scores in predictions.items():
            rows.append(dict(id=key, method=method, **ranking(mos, scores)))
        if key in examples:
            pics = {"Source": [preview(key, "source", rgb), "Full frame"]}
            for method, scores in {**predictions, "Best MOS": mos}.items():
                j = rng.randrange(len(mos)) if scores is None else int(rng.choice(np.flatnonzero(scores == scores.max())))
                x, y, r, b = boxes[j]
                pics[method] = [preview(key, method, rgb[y:b, x:r]), f"MOS {mos[j]:.2f}"]
            gallery[key] = pics
    return save("gaic", rows)


if __name__ == "__main__":
    cv2.setNumThreads(1)
    OUT.mkdir(exist_ok=True, parents=True)
    gallery = {}
    summary = {"gaic": gaic(gallery), "fivek": fivek(gallery)}
    for name, obj in [("summary", summary), ("gallery", gallery)]:
        (OUT / f"{name}.json").write_text(json.dumps(obj, indent=2, allow_nan=False))


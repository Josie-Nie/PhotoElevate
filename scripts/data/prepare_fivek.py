"""Validate source pairs and build reproducible local manifests and previews."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import csv
import json
import random
import re

from PIL import Image, ImageStat

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data/raw/fivek"


def ids(name):
    text = (RAW / f"{name}.txt").read_text(encoding="utf-8-sig")
    names = [line.strip() for line in text.splitlines() if line.strip()]
    if len(names) != len(set(names)) or not all(re.fullmatch("a[0-9]{4}", n) for n in names):
        raise ValueError(name)
    return set(names)


def inspect(name):
    stats = {}
    sizes = []
    for kind in ("input", "expertC"):
        path = RAW / kind / "JPG/480p" / (name + ".jpg")
        with Image.open(path) as im:
            im.load()
            if im.mode != "RGB" or im.format != "JPEG":
                raise ValueError(path)
            sizes.append(im.size)
            stats[kind] = path.relative_to(ROOT).as_posix()
            for ch, mean in zip("RGBY", ImageStat.Stat(im).mean + ImageStat.Stat(im.convert("L")).mean):
                stats[kind + "_" + ch] = round(mean, 4)
    if sizes[0] != sizes[1]:
        print("Mismatch", name, sizes)
        return None
    return dict(id=name, width=sizes[0][0], height=sizes[0][1], **stats)


def main():
    train = ids("train_input") | ids("train_label")
    test = ids("test")
    print("Source split sizes", len(train), len(test), flush=True)
    all_ids = {p.stem for p in (RAW / "input/JPG/480p").glob("*.jpg")}
    labels = {p.stem for p in (RAW / "expertC/JPG/480p").glob("*.jpg")}
    if train & test or len(all_ids) != 5000 or labels != all_ids or not (train | test) <= all_ids:
        raise ValueError("Overlapping or incomplete split")
    val = set(random.Random(5910).sample(sorted(train), 500))
    splits = {"train": train - val, "val": val, "test": test, "unassigned": all_ids - train - test}
    with ThreadPoolExecutor(6) as pool:
        rows = list(pool.map(inspect, sorted(all_ids)))
    if None in rows:
        raise ValueError("Size mismatch")
    summary = {}
    for split, names in splits.items():
        if not names:
            continue
        subset = [r for r in rows if r["id"] in names]
        with (ROOT / f"data/splits/fivek_{split}.csv").open("w", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(subset)
        summary[split] = {"count": len(subset)}
        for col in rows[0]:
            if "_" in col:
                summary[split][col] = round(sum(r[col] for r in subset)/len(subset), 2)
    print(summary)
    (ROOT / "data/processed/fivek.json").write_text(json.dumps(summary, indent=2))
    html = ['<meta charset="utf-8"><title>FiveK pairs</title><style>body{background:#18191b;color:white;font:16px system-ui;margin:4%}img{width:49%}</style><h1>FiveK · Input / Expert C</h1>']
    for r in random.Random(5910).sample([r for r in rows if r["id"] in val], 8):
        html.append(f'<p>{r["id"]} · Mean luma {r["input_Y"]:.1f} → {r["expertC_Y"]:.1f}</p>')
        for key in ("input", "expertC"):
            html.append(f'<img alt="{key}" src="../{r[key]}">')
    (ROOT / "results/fivek.html").write_text("\n".join(html), encoding="utf-8")


if __name__ == "__main__":
    main()

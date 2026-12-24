"""Build per-candidate manifests and an offline validation gallery."""
from pathlib import Path
import csv
import hashlib
import json
import math
from statistics import mean, pstdev
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data/raw/gaic/GAIC"


def panel(path, w, h, row):
    x, y, right, bottom, score = row
    url = "../" + path.relative_to(ROOT).as_posix()
    return (f'<figure><svg viewBox="{x} {y} {right-x} {bottom-y}" overflow="hidden">'
            f'<image href="{url}" width="{w}" height="{h}"/></svg>'
            f'<figcaption>MOS {score:.2f} · ({x}, {y}, {right}, {bottom})</figcaption></figure>')


def main():
    ids, hashes, summary = set(), {}, {}
    html = ['<meta charset="utf-8"><title>GAIC</title><style>body{background:#17191d;color:white;font:16px system-ui;margin:4%}section{display:flex;align-items:center}figure{width:32%;margin:1%}svg,img{width:100%}</style><h1>GAIC · Validation</h1><p>Source / Highest rated / Lowest rated</p>']
    for split in ("train", "val", "test"):
        images = RAW / "images" / split
        labels = RAW / "annotations" / split
        paths = sorted(images.glob("*.jpg"))
        if not paths or {p.stem for p in paths} != {p.stem for p in labels.glob("*.txt")}:
            raise ValueError(split)
        scores, counts, skipped = [], [], 0
        with (ROOT / f"data/splits/gaic_{split}.csv").open("w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow("id width height x1 y1 x2 y2 mos".split())
            for i, path in enumerate(paths):
                key = path.stem
                with Image.open(path) as im:
                    im.load()
                    w, h = im.size
                    digest = hashlib.sha256(im.tobytes()).digest()
                if key in ids or hashes.setdefault(digest, split) != split:
                    raise ValueError(f"Duplicate or cross-split image: {path}")
                ids.add(key)
                rows = []
                for line in (labels / f"{key}.txt").read_text().splitlines():
                    if not line.strip():
                        continue
                    top, left, bottom, right, score = map(float, line.split())
                    if score == -2:
                        skipped += 1
                        continue
                    box = (int(left), int(top), int(right), int(bottom))
                    if not (0 <= left < right <= w and 0 <= top < bottom <= h
                            and box == (left, top, right, bottom) and math.isfinite(score)):
                        raise ValueError((key, line, w, h))
                    rows.append((*box, score))
                    scores.append(score)
                    writer.writerow((key, w, h, *box, score))
                if not rows:
                    raise ValueError(key)
                counts.append(len(rows))
                if split == "val" and i % 25 == 0:
                    rows.sort(key=lambda r: r[-1])
                    html.append(f'<h2>{key}</h2><section><figure><img src="../{path.relative_to(ROOT).as_posix()}"></figure>'
                                + panel(path, w, h, rows[-1]) + panel(path, w, h, rows[0]) + "</section>")
        summary[split] = dict(images=len(paths), candidates=len(scores), skipped=skipped,
                              below_one=sum(s < 1 for s in scores), minimum=min(scores), maximum=max(scores),
                              mean=mean(scores), std=pstdev(scores), min_count=min(counts), max_count=max(counts),
                              bins=[sum(i <= s < i+1 for s in scores) for i in range(4)] + [sum(s >= 4 for s in scores)])
        print(split, summary[split], flush=True)
    (ROOT / "data/processed/gaic.json").write_text(json.dumps(summary, indent=2))
    (ROOT / "results/gaic.html").write_text("\n".join(html), encoding="utf-8")


if __name__ == "__main__":
    main()

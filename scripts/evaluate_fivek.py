"""Frozen FiveK test protocol. Run from PyCharm without arguments."""
import csv
import hashlib
import json
from pathlib import Path
import sys
from time import perf_counter
import cv2
import numpy as np
from PIL import Image
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from photoelevate.inference import Enhancer, WEIGHTS
from photoelevate.baselines import enhance, quality

OUT = ROOT / "results/fivek_test"
METHODS = ["Original", "Brightness", "Gamma", "CLAHE", "L1", "L1+SSIM"]


def read(path):
    with Image.open(ROOT / path) as im:
        return np.array(im.convert("RGB"))


def setup():
    hashes, data, seen = {}, {}, set()
    for split, count in (("train", 4000), ("val", 500), ("test", 498)):
        file = ROOT / f"data/splits/fivek_{split}.csv"
        hashes[split] = hashlib.sha256(file.read_bytes()).hexdigest()
        with file.open(newline="") as f:
            rows = list(csv.DictReader(f))
        if len(rows) != count:
            raise ValueError(split)
        for row in rows:
            key = row["id"]
            if key in seen or any(Path(row[k]).stem != key for k in ("input", "expertC")):
                raise ValueError(key)
            seen.add(key)
        data[split] = rows
    shift = round(np.mean([float(r["expertC_Y"])-float(r["input_Y"]) for r in data["train"]]))
    if shift != 20:
        raise ValueError("Unexpected brightness calibration")
    methods = {m: (lambda rgb, m=m: enhance(rgb, m, shift)) for m in METHODS[:4]}
    meta = dict(hashes=hashes, shift=shift, torch=str(torch.__version__), opencv=cv2.__version__)
    for key, run, loss, weight in [("L1","fivek_l1","l1",0.),("L1+SSIM","fivek_l1_ssim","l1_ssim",.2)]:
        path = WEIGHTS / run / "best.pt"
        net = Enhancer(path)
        if (net.metrics["epoch"] != 14 or net.config["loss"] != loss or net.config["weight"] != weight
                or any(net.config[s+"_sha256"] != hashes[s] for s in ("train", "val"))):
            raise ValueError(run)
        methods[key] = net.predict
        meta[key] = dict(epoch=14, sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    meta["device"] = torch.cuda.get_device_name() if torch.cuda.is_available() else "CPU"
    return data["test"], methods, meta


def main():
    cv2.setNumThreads(1)
    rows, methods, meta = setup()
    print("Verified disjoint splits and checkpoints", meta, flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    warm = np.full((480, 720, 3), 100, dtype=np.uint8)
    for fn in methods.values():
        fn(warm)
    with (OUT / "per_image.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["id","method","psnr","ssim","mae","ms"])
        for n, row in enumerate(rows, 1):
            rgb, target = read(row["input"]), read(row["expertC"])
            for name, fn in methods.items():
                start = perf_counter()
                pred = fn(rgb)
                elapsed = (perf_counter()-start)*1000 if name != "Original" else ""
                score = quality(pred, target)
                writer.writerow([row["id"], name, score["psnr"], score["ssim"], score["mae"], elapsed])
                del pred
            if n % 50 == 0:
                f.flush()
                print(n, "/", len(rows), flush=True)
    (OUT / "protocol.json").write_text(json.dumps(meta, indent=2))
    print("Finished", len(rows))


if __name__ == "__main__":
    main()

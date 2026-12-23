"""Audit recorded runs using only the standard library. Run before regenerating results."""
import argparse
import csv
import hashlib
import json
from math import isclose
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]


def check(condition, label):
    if not condition:
        raise ValueError(label)


def verify(path, digest):
    with (ROOT / path).open("rb") as stream:
        check(hashlib.file_digest(stream, "sha256").hexdigest() == digest, path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", action="store_true", help="Verify prepared split manifests")
    parser.add_argument("--results-only", action="store_true")
    args = parser.parse_args()
    for task, n, fields, models in [
        ("fivek", 498, "psnr ssim mae", {"L1": "enhancement/fivek_l1",
                                         "L1+SSIM": "enhancement/fivek_l1_ssim"}),
        ("gaic", 500, "srcc hit5 hit10 mos area max_area",
         {"visual": "cropping/visual", "geometry": "cropping/geometry"}),
    ]:
        folder = ROOT / "results" / (task + "_test")
        protocol = json.loads((folder / "protocol.json").read_bytes())
        methods = json.loads((folder / "summary.json").read_bytes())["methods"]
        with (folder / "per_image.csv").open(newline="") as stream:
            rows = list(csv.DictReader(stream))
        ids = {r["id"] for r in rows}
        check(len(ids) == n and len(rows) == n * len(methods) == n * 6, task)
        for name, metrics in methods.items():
            group = [r for r in rows if r["method"] == name]
            check({r["id"] for r in group} == ids, name)
            for field in fields.split():
                value = mean(float(r[field]) for r in group)
                check(isclose(value, metrics[field.upper() if task == "fivek" else field],
                              abs_tol=1e-9), (name, field))
        if args.data:
            hashes = protocol["hashes" if task == "fivek" else "sha256"]
            for split in ("train", "val", "test"):
                verify(f"data/splits/{task}_{split}.csv", hashes[split])
        if not args.results_only:
            for name, run in models.items():
                digest = protocol[name]["sha256"] if task == "fivek" else protocol["sha256"][name]
                verify(f"checkpoints/{run}/best.pt", digest)
        print(task, len(rows), "records OK")
    folder = ROOT / "results/combined"
    with (folder / "order.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    summary = json.loads((folder / "summary.json").read_bytes())
    check(len(rows) == summary["n"] == 498, "paired order count")
    check(isclose(mean(float(r["iou"]) for r in rows), summary["mean_iou"]), "IoU")
    print("Order comparison OK")


if __name__ == "__main__":
    main()

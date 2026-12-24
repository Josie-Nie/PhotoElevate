"""One frozen evaluation on the supplied GAIC journal test candidates."""
from pathlib import Path
import sys
import csv
import hashlib
import json
from time import perf_counter

import cv2
import numpy as np
from PIL import Image
import torch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from photoelevate.gaic import GAIC
from photoelevate.crop_training import signature
from photoelevate.baselines import crop_scores, ranking
from photoelevate.crop_score import CandidateScorer, largest_area

OUT = ROOT / "results/gaic_test"
METHODS = ["Random", "Center", "Edge thirds", "Largest area", "visual", "geometry"]


def verify():
    meta = {"sha256": {}}
    seen = set()
    for split, n in [("train",2636), ("val",200), ("test",500)]:
        path = ROOT / f"data/splits/gaic_{split}.csv"
        meta["sha256"][split] = hashlib.sha256(path.read_bytes()).hexdigest()
        with path.open() as f:
            ids = {row["id"] for row in csv.DictReader(f)}
        if len(ids)!=n or ids & seen:
            raise ValueError(split)
        seen.update(ids)
    for variant, epoch in [("visual",10), ("geometry",1)]:
        path = ROOT / "checkpoints/cropping" / variant / "best.pt"
        state = torch.load(path, map_location="cpu", weights_only=True)
        cfg = state["config"]
        if cfg["variant"]!=variant or state["metrics"]["epoch"]!=epoch or any(
                cfg["ft_"+s]!=signature(s) for s in ("train","val")):
            raise ValueError(variant)
        meta["sha256"][variant] = hashlib.sha256(path.read_bytes()).hexdigest()
        meta[variant] = epoch
    return meta


def main():
    cv2.setNumThreads(1)
    torch.set_num_threads(1)
    meta = verify()
    ds = GAIC("test")
    assert len(ds)==43123 and len(ds.groups)==500
    scorer = CandidateScorer(("visual","geometry"))
    meta["device"] = torch.cuda.get_device_name() if torch.cuda.is_available() else "CPU"
    print("Verified",meta,flush=True)
    scorer.score(Image.new("RGB",(256,256)), [(0,0,224,224)]*32)
    OUT.mkdir(parents=True,exist_ok=True)
    rng = np.random.default_rng(5910)
    with (OUT/"per_image.csv").open("w",newline="") as output:
        writer = csv.writer(output)
        writer.writerow("id method srcc hit5 hit10 mos area max_area ms index".split())
        for i,(key,group) in enumerate(ds.groups.items(),1):
            rows = ds.rows[group.start:group.stop]
            with Image.open(ds.directory/f"{key}.jpg") as im:
                image = im.convert("RGB")
            assert (rows[:,0]==int(key)).all() and (rows[:,1:3]==image.size).all()
            boxes = rows[:,3:7].astype(np.int64)
            mos = rows[:,7]
            area = largest_area(boxes)
            rel = area/(image.width*image.height)
            rgb = np.asarray(image)
            start = perf_counter()
            scores = crop_scores(rgb, boxes)
            elapsed = (perf_counter()-start)*1000
            start = perf_counter()
            scores["Largest area"] = largest_area(boxes)
            area_ms = (perf_counter()-start)*1000
            learned,times = scorer.score(image,boxes)
            scores.update(learned)
            times.update({"Edge thirds":elapsed,"Largest area":area_ms})
            for method in METHODS:
                pred = scores[method]
                metrics = ranking(mos,pred)
                winners = np.arange(len(mos)) if pred is None else np.flatnonzero(pred==pred.max())
                writer.writerow([key,method,*(metrics[k] for k in ("srcc","hit5","hit10","mos")),
                                 rel[winners].mean(), (area[winners]==area.max()).mean(),
                                 times.get(method,""),rng.choice(winners)])
            if i%50==0:
                output.flush()
                print(i,"/ 500",flush=True)
    (OUT/"protocol.json").write_text(json.dumps(meta,indent=2))


if __name__=="__main__":
    main()

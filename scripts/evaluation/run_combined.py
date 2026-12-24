"""Compare crop-first and enhancement-first processing on paired inputs."""
import csv
from pathlib import Path
import sys
import json
import random
import hashlib
from PIL import Image
import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/"src"))
from photoelevate.pipeline import PhotoElevate, area, iou
from photoelevate.cropping import BACKBONE

OUT = ROOT/"results/combined"
SEED = 5910
STRENGTH = 0.8


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    torch.set_num_threads(1)
    manifest = ROOT/"data/splits/fivek_test.csv"
    with manifest.open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows)==len({r["id"] for r in rows})==498
    ids = random.Random(SEED).sample(sorted(r["id"] for r in rows),12)
    weights = [ROOT/"checkpoints"/s/"best.pt" for s in ("enhancement/fivek_l1_ssim","cropping/geometry")]
    for file,epoch in zip(weights,(14,1)):
        state = torch.load(file,map_location="cpu",weights_only=True)
        if state["metrics"]["epoch"]!=epoch:
            raise ValueError(file)
    protocol = dict(seed=SEED, sample=ids, strength=STRENGTH, ratio="auto", primary="crop_first",
                    hashes={str(p.relative_to(ROOT).as_posix()):digest(p) for p in weights+[BACKBONE,manifest]})
    editor = PhotoElevate()
    print("Device",editor.enhancer.device,"Comparison sample",ids,flush=True)
    OUT.mkdir(exist_ok=True,parents=True)
    with (OUT/"order.csv").open("w",newline="") as f:
        writer=csv.writer(f)
        writer.writerow("id width height crop_first_box enhance_first_box iou crop_first_area enhance_first_area fixed_box_mae".split())
        for n,row in enumerate(rows,1):
            key=row["id"]
            with Image.open(ROOT/row["input"]) as im:
                original=editor.process(im,False,False).image
            a=editor.process(original,strength=STRENGTH)
            # Reuse the full enhancement for the opposite order and the fixed-box control.
            full=editor.process(original,False,True,STRENGTH).image
            b=editor.process(full,True,False)
            fixed=full.crop(a.box)
            mae=np.abs(np.asarray(a.image,dtype=np.float32)-np.asarray(fixed)).mean()/255
            size=original.width*original.height
            writer.writerow([key,*original.size,json.dumps(a.box),json.dumps(b.box),iou(a.box,b.box),
                             area(a.box)/size,area(b.box)/size,float(mae)])
            if key in ids:
                folder=OUT/key
                folder.mkdir(exist_ok=True)
                for name,img in dict(original=original,crop=original.crop(a.box),enhance=full,
                                     crop_first=a.image,enhance_first=b.image).items():
                    img.save(folder/f"{name}.png")
            if n%50==0:
                f.flush()
                print(n,"/ 498",flush=True)
    (OUT/"protocol.json").write_text(json.dumps(protocol,indent=2))
    print("Completed 498 pairs and 12 galleries.")


if __name__=="__main__":
    main()

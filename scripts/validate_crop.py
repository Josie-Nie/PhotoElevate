"""Paired GAIC validation with separate annotated and editor pools."""
import sys
import csv
import hashlib
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from photoelevate.gaic import GAIC
from photoelevate.smart_crop import candidates, SmartCropper
from photoelevate.protection import STYLES, expanded, coverage, adjust
from photoelevate.baselines import ranking

OUT = ROOT/"results/crop_val"
WEIGHT = ROOT/"checkpoints/cropping/geometry/best.pt"


def main():
    torch.set_num_threads(1)
    cv2.setNumThreads(1)
    ds = GAIC("val")
    assert len(ds.groups)==200
    scorer = SmartCropper().scorer
    digest = hashlib.sha256(WEIGHT.read_bytes()).hexdigest()
    print(scorer.device, digest, len(ds), flush=True)
    OUT.mkdir(exist_ok=True,parents=True)
    rows = []
    for n,(key,indices) in enumerate(ds.groups.items(),1):
        with Image.open(ds.directory/(key+".jpg")) as file:
            image = file.convert("RGB")
        data = ds.rows[indices.start:indices.stop]
        assert np.all(data[:,1:3]==image.size)
        annotated = list(map(tuple,data[:,3:7].astype(int)))
        grid = candidates(image.size)
        auto = expanded(image.size,"auto",grid)
        for pool,boxes in [("rated",annotated),("editor",auto)]:
            scores = scorer.score(image, boxes)[0]["geometry"]
            area,mass = coverage(image,boxes)
            for name in ["legacy","area_only",*STYLES]:
                if name=="legacy":
                    values = scores if pool=="rated" else scores[:len(grid)]
                else:
                    values = adjust(scores,area,mass,"conservative" if name=="area_only" else name,
                                    protect=name!="area_only")
                i = int(values.argmax())
                x,y,r,b = boxes[i]
                result = ranking(data[:,-1],values) if pool=="rated" else {}
                rows.append(dict(id=key,pool=pool,method=name,x=x,y=y,r=r,b=b,
                                 area=area[i],attention=mass[i],keep=int(area[i]==1),**result))
        if n%20==0:
            print(n,flush=True)
    assert hashlib.sha256(WEIGHT.read_bytes()).hexdigest()==digest
    with (OUT/"decisions.csv").open("w",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (OUT/"checkpoint.txt").write_text(digest)


if __name__=="__main__":
    main()

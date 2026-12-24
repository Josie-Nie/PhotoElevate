"""Compare at the website's 80% default on FiveK validation only."""
import sys
from pathlib import Path
import csv
import hashlib
from time import perf_counter
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.evaluation.evaluate_fivek import ROOT, read, quality, Enhancer
from photoelevate.adaptive import finish, luminance

OUT = ROOT/"results/adaptive_val"


def main():
    cv2.setNumThreads(2)
    net = Enhancer()
    path = ROOT/"data/splits/fivek_val.csv"
    assert hashlib.sha256(path.read_bytes()).hexdigest()==net.config["val_sha256"]
    with path.open() as f:
        rows = sorted(csv.DictReader(f),key=lambda row:float(row["input_Y"]))
    assert len(rows)==500
    OUT.mkdir(parents=True,exist_ok=True)
    picks = [10,75,250,450]
    sheet = Image.new("RGB",(1440,1190),"#131821")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("arial.ttf",23)
    for i,text in enumerate(["Input","U-Net 80%","Adaptive 80%","Expert C"]):
        draw.text((20+i*360,20),text,font=font,fill="white")
    records = []
    for n,row in enumerate(rows):
        src,ref = read(row["input"]),read(row["expertC"])
        old = net.predict(src,.8)
        start = perf_counter()
        new = np.asarray(finish(Image.fromarray(old)))
        ms = (perf_counter()-start)*1000
        before,after = luminance(old),luminance(new)
        shadow = (before>=15)&(before<80)
        record = dict(id=row["id"],ms=ms,change=np.abs(new.astype(float)-old).mean(),
                      shadow=(after.astype(float)-before)[shadow].mean() if shadow.any() else np.nan)
        for name,img in [("old",old),("new",new)]:
            scores = quality(img,ref)
            scores["white"] = np.mean(luminance(img)>=250)
            scores["clip"] = np.mean(img==255)
            record.update({name+"_"+k:v for k,v in scores.items()})
        records.append(record)
        if n in picks:
            y=70+picks.index(n)*280
            draw.text((15,y),row["id"],font=font,fill="#9acaff")
            for i,img in enumerate([src,old,new,ref]):
                thumb = Image.fromarray(img)
                thumb.thumbnail((345,240))
                sheet.paste(thumb,(i*360+(360-thumb.width)//2,y+30+(240-thumb.height)//2))
        if n%100==99:
            print(n+1,flush=True)
    sheet.save(OUT/"comparison.png")
    summary = {k:float(np.nanmean([r[k] for r in records])) for k in record if k!="id"}
    for name,items in [("per_image",records),("summary",[summary])]:
        with (OUT/(name+".csv")).open("w",newline="") as f:
            writer=csv.DictWriter(f,fieldnames=list(items[0]))
            writer.writeheader()
            writer.writerows(items)
    print(net.device,summary)


if __name__=="__main__":
    main()

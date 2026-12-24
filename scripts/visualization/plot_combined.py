"""Export labeled comparison sheets and descriptive order metrics."""
import sys
from pathlib import Path
import argparse
import csv
import json
import numpy as np
from PIL import Image,ImageFont,ImageDraw,ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.evaluation.run_combined import OUT, ROOT, STRENGTH, PhotoElevate

NAMES = dict(original="Original",crop="Crop only",enhance="Enhance only",
             crop_first="Crop → Enhance",enhance_first="Enhance → Crop")


def text(d,x,y,s,n=27,c="#e9f1fa"):
    d.text((x,y),s,font=ImageFont.truetype("arial.ttf",n),fill=c)


def main():
    ids=json.loads((OUT/"protocol.json").read_text())["sample"]
    with (OUT/"order.csv").open() as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==len({r["id"] for r in rows})==498
    looks={row["id"]:row for row in rows}
    a=np.array([[float(row[k]) for k in ("iou","crop_first_area","enhance_first_area","fixed_box_mae")] for row in rows])
    assert np.isfinite(a).all() and a.min()>=0 and a.max()<=1
    changed=a[:,0]<1
    summary=dict(n=len(rows),changed=int(changed.sum()),mean_iou=a[:,0].mean(),
                 median_iou=np.median(a[:,0]),changed_iou=a[changed,0].mean(),
                 below_08=int((a[:,0]<.8).sum()),crop_first_area=a[:,1].mean(),
                 enhance_first_area=a[:,2].mean(),fixed_box_mae=a[:,3].mean(),
                 median_mae=np.median(a[:,3]),worst=rows[a[:,0].argmin()]["id"])
    print(summary)
    (OUT/"summary.json").write_text(json.dumps(summary,indent=2))
    ids.sort(key=lambda key:float(looks[key]["iou"]))
    for page in range(4):
        canvas=Image.new("RGB",(1800,1250),"#102539")
        d=ImageDraw.Draw(canvas)
        text(d,34,22,f"PhotoElevate   /   Paired edits      {page+1} of 4",37)
        for j,name in enumerate(NAMES.values()):
            text(d,34+j*351,97,name,26,"#85e7cd")
        for i,key in enumerate(ids[page*3:page*3+3]):
            y=148+i*365
            for j,name in enumerate(NAMES):
                with Image.open(OUT/key/(name+".png")) as photo:
                    tile=ImageOps.pad(photo,(338,303),method=Image.Resampling.LANCZOS,color="#091825")
                canvas.paste(tile,(30+j*351,y))
            text(d,34,y+310,f"{key}    /    Crop overlap {float(looks[key]['iou']):.1%}",22)
        canvas.save(OUT/f"comparison_{page+1}.png")
    img=Image.new("RGB",(1400,780),"#102539")
    d=ImageDraw.Draw(img)
    text(d,60,48,"Does enhancement change the chosen crop?",42)
    text(d,60,120,"FiveK   /   498 photos   /   Automatic crop   /   Enhancement strength 80%",25)
    text(d,60,210,f"{changed.sum()} of 498 selected a different box   •   Mean IoU {a[:,0].mean():.3f}",32,"#85e7cd")
    bins=[0,.6,.7,.8,.9,1]
    counts=[int(((a[:,0]>=l)&(a[:,0]<r)).sum()) for l,r in zip(bins,bins[1:])]+[int((~changed).sum())]
    for i,n in enumerate(counts):
        x=65+i*216
        y=592-255*n/max(counts)
        if n:
            d.rectangle((x,y,x+157,592),fill="#85e7cd" if i==5 else "#71a6d6")
        text(d,x,y-40,str(n))
        text(d,x,616,["< 0.60","0.60–0.70","0.70–0.80","0.80–0.90","0.90–1.00","Identical"][i],24)
    text(d,60,705,"Labels show photo counts. IoU measures overlap, not preference. Each interval excludes its upper bound.",22)
    img.save(OUT/"order.png")


def order_example():
    with (OUT/"order.csv").open() as f:
        row=min(csv.DictReader(f),key=lambda r:float(r["iou"]))
    key=row["id"]
    with (ROOT/"data/splits/fivek_test.csv").open() as f:
        source=next(r["input"] for r in csv.DictReader(f) if r["id"]==key)
    editor=PhotoElevate()
    with Image.open(ROOT/source) as image:
        full=image.convert("RGB")
    sheet=Image.new("RGB",(1540,720),"#102539")
    pen=ImageDraw.Draw(sheet)
    text(pen,30,24,f"Order sensitivity   /   {key}     ·     IoU {float(row['iou']):.1%}",34)
    marked=full.copy()
    draw=ImageDraw.Draw(marked)
    panels=[marked]
    for order,color in [("crop_first","#77ffd7"),("enhance_first","#ffab52")]:
        result=editor.process(full,order=order,strength=STRENGTH)
        assert list(result.box)==json.loads(row[order+"_box"])
        l,t,r,b=result.box
        draw.rectangle((l,t,r-1,b-1),outline=color,width=4)
        panels.append(result.image)
    for i,(photo,title,color) in enumerate(zip(panels,["Original + boxes","Crop first","Enhance first"],
                                               ["white","#77ffd7","#ffab52"])):
        x=25+505*i
        text(pen,x,93,title,26,color)
        photo.thumbnail((480,500))
        sheet.paste(photo,(x+(480-photo.width)//2,145+(500-photo.height)//2))
    text(pen,30,664,"Lowest overlap among 498 photos. This example is separate from the 12 randomly sampled photos.",23)
    assert key not in json.loads((OUT/"protocol.json").read_text())["sample"]
    sheet.save(OUT/"order_example.png")
    print(row)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--example", action="store_true",
                        help="Render only the test image with the lowest crop overlap.")
    if parser.parse_args().example:
        order_example()
    else:
        main()

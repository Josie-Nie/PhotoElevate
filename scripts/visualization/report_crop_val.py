"""Render validation summaries and deliberately contrasting examples."""
import sys
from pathlib import Path
import csv
from collections import defaultdict
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.evaluation.validate_crop import ROOT, OUT
from photoelevate.protection import attention

groups = defaultdict(dict)
with (OUT/"decisions.csv").open() as f:
    for row in csv.DictReader(f):
        groups[row["pool"],row["method"]][row["id"]] = row
keys = list(groups["rated","legacy"])
assert len(keys)==200 and all(list(group)==keys for group in groups.values())


def series(pool, method, metric):
    return np.array([float(row[metric]) for row in groups[pool,method].values()])


def label(x,y,text,size=23,color="#eaf2ff"):
    draw.text((x,y),text,font=ImageFont.truetype("arial.ttf",size),fill=color)


def box(row):
    return tuple(int(row[k]) for k in ("x","y","r","b"))


names = ["Legacy","Area only","Conservative","Balanced","Bold"]
methods = ["legacy","area_only","conservative","balanced","bold"]
canvas = Image.new("RGB",(1320,850),"#101b2d")
draw = ImageDraw.Draw(canvas)
label(40,30,"Smart cropping    /    GAIC validation    ·    200 photographs",35)
with (OUT/"summary.csv").open("w",newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["pool","method","metric","mean"])
    for j,(pool,title,metrics) in enumerate([
        ("rated","Human-rated candidates", [("hit5","Hit@5"),("hit10","Hit@10"),("mos","Selected MOS")]),
        ("editor","Editor Auto candidates", [("area","Area retained"),("attention","Saliency retained"),("keep","Full frame")])]):
        y=108+j*355
        label(40,y,title,26,"#77e4cb")
        for i,name in enumerate(names):
            label(40,y+52+i*47,name)
        for k,(metric,caption) in enumerate(metrics):
            x=380+k*315
            label(x,y,caption)
            for i,method in enumerate(methods):
                a=y+55+i*47
                mean=series(pool,method,metric).mean()
                writer.writerow([pool,method,metric,mean])
                color=["#a4b5cd","#8699bc","#56debd","#69a6ff","#f7b062"][i]
                frac=mean/5 if metric=="mos" else mean
                draw.rectangle((x,a,x+175,a+18),fill="#263753")
                if frac:
                    draw.rectangle((x,a,x+175*frac,a+18),fill=color)
                label(x+185,a-3,f"{mean:.4f}" if metric=="mos" else f"{mean:.2%}",20)
label(40,790,"Saliency is an attention proxy. Editor crops have no human ratings.",22,"#b4c6dd")
canvas.save(OUT/"summary.png")
delta=series("rated","conservative","mos")-series("rated","legacy","mos")
boot=np.random.default_rng(5910).choice(delta,(10000,200)).mean(1)
print("win/tie/loss",sum(delta>0),sum(delta==0),sum(delta<0),"paired CI",np.quantile(boot,[.025,.975]))
for pool in ["rated","editor"]:
    old,new,control=[groups[pool,m] for m in ["legacy","conservative","area_only"]]
    different=[key for key in keys if box(new[key])!=box(control[key])]
    print(pool,"vs area-only",len(different))
    if pool=="rated":
        samples=[keys[delta.argmax()],keys[delta.argmin()]]
        captions=["Largest MOS gain","Largest MOS loss"]
    else:
        samples=[different[0],next(k for k in keys if new[k]["keep"]=="0" and k not in different)]
        captions=["Protection changes selection","Partial crop retained"]
    canvas=Image.new("RGB",(1440,880),"#101b2d")
    draw=ImageDraw.Draw(canvas)
    label(30,24,"GAIC validation   /   "+pool.title()+"   ·   Selected examples",32)
    for j,key in enumerate(samples):
        y=90+395*j
        label(30,y,key+"   /   "+captions[j],23,"#77e4cb")
        image=Image.open(ROOT/f"data/raw/gaic/GAIC/images/val/{key}.jpg").convert("RGB")
        heat=attention(image)
        mask=Image.fromarray((heat*255/max(1,heat.max())).astype("uint8"))
        heatmap=ImageOps.colorize(mask,"#101b2d","#ffd068").resize(image.size)
        for i,(group,name) in enumerate([(None,"Saliency"),(old,"Legacy"),(control,"Area only"),(new,"Conservative")]):
            x=25+i*350
            tile=heatmap if not group else image.copy()
            if group:
                row=group[key]
                l,t,r,b=box(row)
                ImageDraw.Draw(tile).rectangle((l,t,r-1,b-1),outline=["","#f7b062","#69a6ff","#56debd"][i],width=max(3,image.width//100))
                name+=("  %.2f MOS"%float(row["mos"]) if pool=="rated" else "  %.1f%% area"%(100*float(row["area"])))
            tile.thumbnail((330,280))
            canvas.paste(tile,(x+(330-tile.width)//2,y+42+(280-tile.height)//2))
            label(x,y+335,name,20)
    canvas.save(OUT/(pool+".png"))

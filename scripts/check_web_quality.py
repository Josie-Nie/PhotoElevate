"""Check saved FiveK validation metrics and measure warmed CUDA module calls."""
import csv
from statistics import median
from PIL import Image, ImageDraw, ImageFont
import torch
import numpy as np

from benchmark_web import OUT,app
from src.photoelevate.baselines import quality


def main():
    OUT.mkdir(exist_ok=True,parents=True)
    with (app.ROOT/"results/adaptive_val/per_image.csv").open() as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==500
    chosen=[rows[i] for i in range(10,500,40)]
    chosen.append(next(row for row in rows if row["id"]=="a2587"))
    net=app.PhotoElevate("cuda")
    base=app.ROOT/"data/raw/fivek"
    sheet=Image.new("RGB",(960,900),"#131821")
    draw=ImageDraw.Draw(sheet)
    font=ImageFont.truetype("arial.ttf",18)
    examples=["a1464","a3410","a2587"]
    for key in examples:
        row=next(row for row in rows if row["id"]==key)
        if row not in chosen:
            chosen.append(row)
    for row in chosen:
        key=row["id"]
        src,ref=[app.decode((base/d/"JPG/480p"/(key+".jpg")).read_bytes()) for d in ("input","expertC")]
        out=app.finish(net.process(src,smart_crop=False).image)
        metrics=quality(np.asarray(out),np.asarray(ref))
        for k,v in metrics.items():
            assert abs(float(row["new_"+k])-v)<1e-6,(key,k,v)
        if key in examples:
            y=examples.index(key)*300
            for i,(title,img) in enumerate(zip(["Input","Natural 80%","Expert C"],[src,out,ref])):
                img.thumbnail((310,250))
                sheet.paste(img,(i*320+(320-img.width)//2,y+35+(250-img.height)//2))
                draw.text((i*320+15,y+8),key+"   "+title,font=font,fill="white")
    print(len(chosen),"validation images matched",flush=True)
    sheet.save(OUT/"quality.png")
    photo=app.decode((app.WEB/"alpine.png").read_bytes())
    net.process(photo,crop_style="recompose",aspect_ratio="3:4")
    events=[]
    def start(module,args):
        a,b=torch.cuda.Event(enable_timing=True),torch.cuda.Event(enable_timing=True)
        events.append((module,a,b))
        a.record()
    def stop(module,args,result):
        events[-1][2].record()
    modules={"detector":net.cropper.detector.net,"encoder":net.cropper.scorer.encoder,
             "ranker":net.cropper.scorer.heads["geometry"],"enhancer":net.enhancer.model}
    for m in modules.values():
        m.register_forward_pre_hook(start)
        m.register_forward_hook(stop)
    samples=[]
    for i in range(6):
        events.clear()
        result=net.process(photo,crop_style="recompose",aspect_ratio="3:4")
        torch.cuda.synchronize()
        samples.append({k:sum(a.elapsed_time(b) for mod,a,b in events if mod is m)
                        for k,m in modules.items()})
    with (OUT/"cuda.csv").open("w",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=list(modules))
        writer.writeheader()
        writer.writerows(samples)
    print(result.image.size,{k:median(s[k] for s in samples) for k in modules})


if __name__=="__main__":
    main()

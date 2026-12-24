"""Compare recomposition modes on a fixed GAIC validation sample."""
from pathlib import Path
import csv
import sys
from PIL import Image, ImageDraw, ImageFont
import torch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from src.photoelevate.smart_crop import SmartCropper


def main():
    torch.set_num_threads(1)
    out = ROOT/"results/recompose"
    out.mkdir(exist_ok=True,parents=True)
    files = sorted((ROOT/"data/raw/gaic/GAIC/images/val").glob("*.jpg"))
    assert len(files)==200
    model = SmartCropper()
    examples = []
    with (out/"sample.csv").open("w",newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["id","mode","note","area","x","y","r","b"])
        for path in files[::8]:
            with Image.open(path) as image:
                rgb = image.convert("RGB")
            pair = []
            for style in ("conservative","recompose"):
                rec = model.recommend(rgb,style=style)
                share = rec.image.width*rec.image.height/(rgb.width*rgb.height)
                writer.writerow([path.stem,style,rec.note,share,*rec.box])
                pair.append((rec,share))
            if pair[1][0].note=="AI Recompose":
                examples.append((path.stem,rgb,pair))
    print(len(examples),"of 25 detected and reframed")
    chart = Image.new("RGB",(1110,90+265*min(4,len(examples))),"#101927")
    draw = ImageDraw.Draw(chart)
    font = ImageFont.truetype("arial.ttf",19)
    for i,title in enumerate(["GAIC validation / Auto","Smart Crop","AI Recompose"]):
        draw.text((20+i*365,20),title,font=font,fill="white")
    for row,(key,rgb,pair) in enumerate(examples[:4]):
        y=66+row*265
        for i,(im,label) in enumerate([(rgb,key)]+[(v.image,f"{a:.1%} retained") for v,a in pair]):
            tile=im.copy()
            tile.thumbnail((340,220))
            x=20+i*365
            chart.paste(tile,(x+(340-tile.width)//2,y+(220-tile.height)//2))
            draw.text((x,y+226),label,font=font,fill="#89d6ff")
    chart.save(out/"examples.png")


if __name__=="__main__":
    main()

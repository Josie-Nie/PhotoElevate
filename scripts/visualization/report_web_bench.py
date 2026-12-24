"""Compare saved loopback runs and audit decoded output equality."""
import csv
from statistics import median
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path

out=Path(__file__).resolve().parents[2]/"results/web_bench"


def read(name):
    with (out/(name+".csv")).open() as file:
        return list(csv.DictReader(file))


before,after=read("before"),read("after")
assert len(before)==len(after)==32
assert all(a[k]==b[k] for a,b in zip(before,after)
           for k in ("case","round","size","box","pixels"))
chart=Image.new("RGB",(1200,760),"#101927")
draw=ImageDraw.Draw(chart)


def label(x,y,text,size=23,color="#f7f9ff"):
    draw.text((x,y),text,font=ImageFont.truetype("arial.ttf",size),fill=color)


label(40,30,"PhotoElevate    /    Local edit latency",36)
label(40,90,"RTX 5070 Laptop GPU    ·    Median of three warm requests per case",22,"#bbcadb")
label(705,145,"Before",22,"#a4b7cf")
label(865,145,"After",22,"#70e8cf")
label(1010,145,"Reduction",22)
names=["Night street","Smart Crop","Change style","Change strength","AI Recompose","Clarity","Manual crop","12 MP stress"]
for i,case in enumerate(dict.fromkeys(r["case"] for r in before)):
    y=192+i*62
    label(40,y,names[i])
    times=[]
    for j,rows in enumerate((before,after)):
        t=median(float(r["wall_ms"]) for r in rows if r["case"]==case and int(r["round"]))
        times.append(t)
        color=["#a4b7cf","#70e8cf"][j]
        draw.rectangle((258,y+j*16,258+t*.076,y+10+j*16),fill=color)
        label(695+j*155,y,f"{t:,.1f} ms",21,color)
    label(1020,y,f"{1-times[1]/times[0]:.1%}")
label(40,705,"Includes upload, decoding, editing and PNG transfer. All 32 paired outputs matched.",21)
chart.save(out/"latency.png")

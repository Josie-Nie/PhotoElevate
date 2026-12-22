"""Aggregate only complete, matching study sessions; never create sample votes."""
import json
import csv
from collections import Counter
from PIL import Image,ImageDraw,ImageFont
from preference_study import VOTES,OPTIONS,protocol


def aggregate(folder,ids,version):
    counts=Counter()
    total=0
    excluded=0
    for file in folder.glob("*.json"):
        record=json.loads(file.read_text())
        if record["version"]!=version:
            excluded+=1
            continue
        rows=record["trials"]
        if sorted(t["id"] for t in rows)!=sorted(ids):
            raise ValueError(file)
        for t in rows:
            if sorted(t["order"])!=sorted(OPTIONS) or t["choice"] not in (*OPTIONS,None):
                raise ValueError(file)
            counts[t["choice"]]+=1
        total+=1
    return counts,total,excluded


def main():
    ids,version=protocol()
    counts,total,excluded=aggregate(VOTES,ids,version)
    n=sum(counts[k] for k in OPTIONS)
    print("Sessions",total,"valid votes",n,"skipped",counts[None],"other versions",excluded)
    if not n:
        print("No valid votes. No chart generated.")
        return
    out=VOTES/version[:16]
    out.mkdir(exist_ok=True)
    img=Image.new("RGB",(1050,520),"#102539")
    d=ImageDraw.Draw(img)
    f=ImageFont.truetype("arial.ttf",26)
    d.text((38,30),"PhotoElevate  /  Overall preference",font=f,fill="white")
    d.text((38,87),f"{total} sessions   •   {n} votes   •   {counts[None]} skipped",font=f,fill="#88e7ce")
    with (out/"summary.csv").open("w",newline="") as stream:
        w=csv.writer(stream)
        w.writerow(["method","votes","share","sessions","skips"])
        for i,k in enumerate(OPTIONS):
            v=counts[k]/n
            w.writerow([k,counts[k],v,total,counts[None]])
            y=170+80*i
            d.text((38,y),k,font=f,fill="white")
            if v:
                d.rectangle((240,y,240+545*v,y+29),fill="#88e7ce")
            d.text((800,y),f"{v:.1%}  ({counts[k]})",font=f,fill="white")
    img.save(out/"preferences.png")
    print(out)


if __name__=="__main__":
    main()

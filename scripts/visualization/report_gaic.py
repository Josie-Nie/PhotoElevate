"""Compute per-source summaries, paired uncertainty and crop galleries."""
import sys
import csv
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.evaluation.evaluate_gaic import ROOT, OUT, METHODS, GAIC, largest_area, ranking

FIELDS = ["srcc","hit5","hit10","mos","area","max_area"]
DISPLAY = ["Random","Center","Edge thirds","Largest area","Visual","Geometry"]


def summarize(ds):
    with (OUT/"per_image.csv").open() as f:
        rows = list(csv.DictReader(f))
    keys = list(ds.groups)
    assert len(rows)==3000 and len(keys)==500
    data, summary, choices = {}, {}, {}
    for m in METHODS:
        part = [r for r in rows if r["method"]==m]
        assert [r["id"] for r in part]==keys
        data[m] = np.array([[float(r[k]) for k in FIELDS] for r in part])
        choices[m] = np.array([int(r["index"]) for r in part])
        summary[m] = dict(zip(FIELDS,np.nanmean(data[m],axis=0).tolist()))
        summary[m]["undefined"] = int(np.isnan(data[m][:,0]).sum())
        times = [float(r["ms"]) for r in part if r["ms"]]
        if times:
            summary[m]["median_ms"] = float(np.median(times))
        print(m, *(round(v,5) for v in summary[m].values()))
    comparisons = {}
    target = data["geometry"]
    for m in ["visual","Edge thirds","Largest area"]:
        d = target - data[m]
        rng = np.random.default_rng(5910)
        indices = rng.integers(500,size=(10000,500),dtype=np.int32)
        intervals = {}
        for j in [0,3]:
            samples = np.nanmean(d[:,j][indices],axis=1)
            intervals[FIELDS[j]] = np.percentile(samples,[2.5,97.5]).tolist()
        scores = d[:,3]
        counts = [int(v.sum()) for v in (scores>1e-6,abs(scores)<=1e-6,scores< -1e-6)]
        comparisons[m] = dict(delta=dict(zip(FIELDS,np.nanmean(d,axis=0).tolist())),
                              ci95=intervals,wins_ties_losses=counts)
        print(m,counts,intervals)
    association = []
    for j,g in enumerate(ds.groups.values()):
        block = ds.rows[g.start:g.stop]
        mos = block[:,7]
        area = largest_area(block[:,3:7])
        direct = ranking(mos,area)
        np.testing.assert_allclose(data["Largest area"][j,:4],list(direct.values()))
        for m in ("geometry","visual"):
            assert abs(mos[choices[m][j]]-data[m][j,3])<1e-5
        association.append([area.max()/np.prod(block[0,1:3]),mos.max(),mos[area==area.max()].mean()])
    association = np.array(association)
    subgroup = (association[:,1]-association[:,2])>=.5
    print("Suboptimal by >=0.5",subgroup.sum())
    diagnostics = dict(oracle=float(association[:,1].mean()), area_gap_count=int(subgroup.sum()))
    for m in METHODS:
        diagnostics[m] = float(data[m][subgroup,3].mean())
    print(diagnostics)
    (OUT/"summary.json").write_text(json.dumps(dict(methods=summary,geometry_minus=comparisons,
                                                   exploratory=diagnostics),indent=2,allow_nan=False))
    return data,summary,choices


def history():
    runs = {}
    for variant in METHODS[-2:]:
        with (ROOT/f"checkpoints/cropping/{variant}/metrics.csv").open() as f:
            runs[variant]=list(csv.DictReader(f))
        assert len(runs[variant])==15
    return runs

INK,TEAL,GRAY,ORANGE = "#172e41","#007568","#52718c","#af512d"


def board(title,subtitle):
    im=Image.new("RGB",(1680,1080),"#eff4f6")
    d=ImageDraw.Draw(im)
    def t(x,y,s,size=24,color=INK,bold=False,anchor="lm"):
        font=ImageFont.truetype("arialbd.ttf" if bold else "arial.ttf",size)
        d.text((x,y),s,fill=color,font=font,anchor=anchor)
    t(58,60,title,43,bold=True)
    t(60,117,subtitle,25,GRAY)
    return im,d,t


def charts(ds,summary,data):
    im,d,t=board("GAIC   /   Held-out crop selection","500 source photos    •    43,123 rated crops    •    Equal weight per photo")
    for i,(key,title) in enumerate(zip(FIELDS,["Rank correlation (SRCC)","Top-5 hit rate","Top-10 hit rate","Selected human score (MOS)","Retained area","Maximum-area selection"])):
        x,y=40+(i%3)*540,165+(i//3)*420
        d.rounded_rectangle((x,y,x+523,y+402),18,fill="white")
        t(x+24,y+42,title,28,bold=True)
        cap=5 if key=="mos" else 1
        for j,m in enumerate(METHODS):
            h=y+101+j*51
            c=TEAL if m=="geometry" else (ORANGE if m=="Largest area" else GRAY)
            t(x+20,h,DISPLAY[j],21,INK,m=="geometry")
            val=summary[m][key]
            d.rectangle((x+165,h-9,x+400,h+9),fill="#edf2f6")
            if val>0:
                d.rectangle((x+165,h-9,x+165+235*val/cap,h+9),fill=c)
            t(x+502,h,f"{val:.3f}" if key in ("srcc","mos") else f"{val:.1%}",22,c,True,"rm")
    t(50,1040,"Teal = Visual + Geometry    •    Orange = Largest area    •    Area and selection frequency describe behavior, not quality.",23)
    im.save(OUT/"metrics.png")
    runs=history()
    im,d,t=board("GAIC   /   Learning curves and crop size","Blue = Visual only    •    Teal = Visual + Geometry    •    Dots mark the epochs selected by validation MOS")
    for i,(key,title) in enumerate([("train_loss","Training Smooth L1"),("mos","Validation selected MOS"),("srcc","Validation SRCC"),("area","Test selection by retained area")]):
        x,y=45+(i%2)*810,160+(i//2)*424
        d.rounded_rectangle((x,y,x+780,y+395),20,fill="white")
        t(x+26,y+43,title,28,bold=True)
        if i==3:
            for k,m in enumerate(METHODS[-2:]):
                counts,_=np.histogram(data[m][:,4],bins=[0,.5,.6,.7,.8,.9,1.01])
                for j,n in enumerate(counts):
                    a=x+50+114*j+39*k
                    level=y+314-190*n/500
                    if n:
                        d.rectangle((a,level,a+36,y+314),fill=[GRAY,TEAL][k])
                    t(a+18,level-16,str(n),18,anchor="mm")
                    if k==0:
                        t(a+36,y+348,["<50","50–60","60–70","70–80","80–90","90+"][j],19,GRAY,anchor="mm")
            t(x+740,y+43,"Photos / % area",20,GRAY,anchor="rm")
            continue
        low,hi=[(.14,.34),(3.3,3.9),(.4,.65)][i]
        for v in np.linspace(low,hi,5):
            a=y+310-213*(v-low)/(hi-low)
            d.line((x+95,a,x+735,a),fill="#ced9df")
            t(x+80,a,f"{v:.3f}",18,GRAY,anchor="rm")
        for k,m in enumerate(METHODS[-2:]):
            pts=[(x+95+45*j,y+310-213*(float(r[key])-low)/(hi-low)) for j,r in enumerate(runs[m])]
            color=[GRAY,TEAL][k]
            d.line(pts,fill=color,width=5)
            a,b=pts[[9,0][k]]
            d.ellipse((a-7,b-7,a+7,b+7),fill=color)
        for j in [1,5,10,15]:
            t(x+95+45*(j-1),y+346,str(j),19,GRAY,anchor="mm")
    t(55,1035,"Epochs 1–15    /    The test histogram counts one selected crop per source for each network.",22)
    im.save(OUT/"learning.png")

def area_plot(ds):
    # Average within each photo and bin before aggregating, so a source with
    # more candidate boxes cannot dominate a bin.
    bins = [[] for _ in range(5)]
    for g in ds.groups.values():
        block=ds.rows[g.start:g.stop]
        a=largest_area(block[:,3:7])/np.prod(block[0,1:3])
        b=np.digitize(a,[.5,.6,.7,.8])
        for i in np.unique(b):
            bins[i].append(float(block[b==i,7].mean()))
    im,d,t=board("GAIC   /   Retained area and human ratings","Mean within each photo and bin, then across contributing photos. All annotated test candidates.")
    for i,group in enumerate(bins):
        x=130+i*305
        if not group:
            continue
        y=885-135*np.mean(group)
        d.rectangle((x,y,x+180,885),fill=TEAL)
        t(x+90,y-35,f"{np.mean(group):.3f}",30,TEAL,True,"mm")
        t(x+90,925,["<50%","50–60%","60–70%","70–80%","80%+"][i],25,anchor="mm")
        t(x+90,970,f"n = {len(group)}",22,GRAY,anchor="mm")
    t(60,1036,"Bars start at MOS 0. Bins include their lower boundary. This observed relationship does not establish causation.",22,GRAY)
    im.save(OUT/"area_mos.png")
    print("Area bins",[(len(v),round(np.mean(v),3)) for v in bins if v])


def gallery(ds,data,choices):
    gap=data["geometry"][:,3]-data["Largest area"][:,3]
    gain=data["geometry"][:,3]-data["visual"][:,3]
    chosen=[("Geometry beats area",gap.argmax()),("Area beats geometry",gap.argmin()),
            ("Geometry beats visual",gain.argmax()),("Visual beats geometry",gain.argmin())]
    chosen.extend(("Seeded example",j) for j in np.random.default_rng(5910).choice(500,8,replace=False))
    keys=list(ds.groups)
    cases=[]
    for tag,j in chosen:
        key=keys[j]
        if key in [c["id"] for c in cases]:
            continue
        g=ds.groups[key]
        rows=ds.rows[g.start:g.stop]
        with Image.open(ds.directory/f"{key}.jpg") as original:
            image=original.convert("RGB")
        file=key+".jpg"
        image.save(OUT/file,quality=94)
        items=[]
        for i,m in enumerate(METHODS+["Human best"]):
            k=choices[m][j] if m in choices else np.argmax(rows[:,7])
            box=rows[k,3:7].astype(int).tolist()
            area=largest_area([box])[0]/(image.width*image.height)
            items.append(dict(name=(DISPLAY+["Human best"])[i],box=box,mos=float(rows[k,7]),area=float(area)))
        cases.append(dict(id=key,file=file,tag=tag,items=items))
        print(tag,key,[it["mos"] for it in items])
    page=Path(__file__).with_name("gaic_viewer.html").read_text(encoding="utf8")
    (OUT/"index.html").write_text(page.replace("/*DATA*/",json.dumps(cases)),encoding="utf8")
    (OUT/"examples.json").write_text(json.dumps(cases,indent=2))
    sheet=Image.new("RGB",(1620,1110),INK)
    pen=ImageDraw.Draw(sheet)
    for i,c in enumerate(cases[:3]):
        y=20+i*365
        pen.text((20,y),c["id"]+"    /    "+c["tag"],fill="white",font=ImageFont.truetype("arialbd.ttf",26))
        with Image.open(OUT/c["file"]) as image:
            for j,it in enumerate([None]+c["items"][3:]):
                x=18+j*320
                photo=image.copy() if not it else image.crop(it["box"])
                photo.thumbnail((305,250))
                sheet.paste(photo,(x+(305-photo.width)//2,y+47+(250-photo.height)//2))
                cap="Original" if not it else f"{it['name']}   {it['mos']:.2f}"
                pen.text((x,y+306),cap,fill="#86dfca",font=ImageFont.truetype("arialbd.ttf",21))
    sheet.save(OUT/"examples.png")


if __name__=="__main__":
    ds=GAIC("test")
    data,summary,choices=summarize(ds)
    charts(ds,summary,data)
    area_plot(ds)
    gallery(ds,data,choices)

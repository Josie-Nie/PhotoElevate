"""Render paired test statistics, learning curves and a local photo viewer."""
import sys
from pathlib import Path
import csv
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.evaluation.evaluate_fivek import OUT, ROOT, METHODS, WEIGHTS, read, setup

NAMES = ["PSNR", "SSIM", "MAE"]
NAVY, TEAL, RED, GRAY = "#162d42", "#007567", "#b54b30", "#58738a"


def stats():
    with (OUT / "per_image.csv").open() as f:
        rows = list(csv.DictReader(f))
    keys = [r["id"] for r in rows if r["method"] == "Original"]
    assert len(rows) == 498*6 and len(set(keys)) == len(keys) == 498
    arr, summary = {}, {}
    for method in METHODS:
        part = [r for r in rows if r["method"] == method]
        assert [r["id"] for r in part] == keys
        values = np.array([[float(r[k.lower()]) for k in NAMES] for r in part])
        assert np.isfinite(values).all()
        arr[method] = values
        summary[method] = dict(zip(NAMES, values.mean(axis=0).tolist()))
        if method != "Original":
            ms = np.array([float(r["ms"]) for r in part])
            summary[method].update(mean_ms=float(ms.mean()), median_ms=float(np.median(ms)))
    delta = arr["L1+SSIM"] - arr["L1"]
    gain = arr["L1+SSIM"][:, 0] - arr["Original"][:, 0]
    rng = np.random.default_rng(5910)
    boot = np.array([delta[rng.integers(len(keys), size=(200, len(keys)))].mean(1) for _ in range(50)])
    paired = dict(delta=delta.mean(0).tolist(), ci95=np.percentile(boot,[2.5,97.5],axis=(0,1)).tolist(),
                  wins=((delta * [1,1,-1])>0).sum(0).tolist(), positive=int((gain>0).sum()),
                  median=float(np.median(gain)), worst=float(gain.min()), best=float(gain.max()))
    print(summary, paired, flush=True)
    (OUT / "summary.json").write_text(json.dumps(dict(methods=summary, paired=paired), indent=2))
    with (ROOT / "data/splits/fivek_test.csv").open() as f:
        luma = {r["id"]: float(r["expertC_Y"])-float(r["input_Y"]) for r in csv.DictReader(f)}
    dy = np.array([luma[k] for k in keys])
    for group, mask in [("darker", dy<0), ("equal or brighter", dy>=0)]:
        print(group, int(mask.sum()), int((gain[mask]>0).sum()), float(gain[mask].mean()))
    return keys, arr, summary, gain


def canvas(title, sub):
    im = Image.new("RGB", (1680, 1040), "#f4f7fa")
    d = ImageDraw.Draw(im)
    def label(x, y, message, size=24, color=NAVY, bold=False, anchor="lm"):
        font = ImageFont.truetype("arialbd.ttf" if bold else "arial.ttf", size)
        d.text((x,y),message,fill=color,font=font,anchor=anchor)
    label(60,64,title,44,bold=True)
    label(60,123,sub,26,GRAY)
    return im,d,label


def charts(summary, gain):
    im,d,t = canvas("FiveK   /   Held-out test", "498 paired photographs   •   Native 480p   •   Expert C reference   •   Mean per image")
    for i, (k,title) in enumerate(zip(NAMES+["median_ms"],["PSNR · dB   ↑","SSIM   ↑","MAE   ↓","Median latency · ms   ↓"])):
        x,y = 50+805*(i%2), 174+394*(i//2)
        d.rounded_rectangle((x,y,x+776,y+374),20,fill="white")
        t(x+25,y+41,title,29,bold=True)
        values = [v[k] for v in summary.values() if k in v]
        best = (max if i<2 else min)(values)
        for j,m in enumerate(METHODS):
            h = y+95+47*j
            t(x+25,h,m,22)
            if k not in summary[m]:
                t(x+748,h,"—",25,GRAY,anchor="rm")
                continue
            v = summary[m][k]
            c = TEAL if v==best else GRAY
            d.rectangle((x+185,h-9,x+185+425*v/max(values),h+9),fill=c)
            t(x+748,h,f"{v:.4f}" if i in (1,2) else f"{v:.2f}",24,c,True,"rm")
    t(55,995,"Best per panel in teal. CPU baselines vs GPU networks with transfers. No file I/O or scoring in latency.",23,GRAY)
    im.save(OUT/"test_metrics.png")
    im,d,t = canvas("PhotoElevate   /   Learning and generalization", "Validation histories above   •   Held-out per-photo PSNR change below")
    for k,run in enumerate(["fivek_l1","fivek_l1_ssim"]):
        with (WEIGHTS/run/"metrics.csv").open() as f:
            history=list(csv.DictReader(f))
        for j,metric in enumerate(["psnr","ssim"]):
            x=130+j*810
            low,high = [(20,22.5),(.81,.87)][j]
            if not k:
                t(x,195,metric.upper()+(" (dB)" if not j else ""),28,bold=True)
                for v in np.linspace(low,high,4):
                    y=493-245*(v-low)/(high-low)
                    d.line((x,y,x+635,y),fill="#ccd8df")
                    t(x-12,y,f"{v:.2f}",21,GRAY,anchor="rm")
                for ep in (1,5,10,14,15):
                    t(x+(ep-1)*45,525,str(ep),21,GRAY,anchor="mm")
            color=[GRAY,TEAL][k]
            t(x+320+130*k,195,["L1","L1 + SSIM"][k],23,color,True)
            points=[(x+45*i,493-245*(float(r[metric])-low)/(high-low)) for i,r in enumerate(history)]
            d.line(points,fill=color,width=5)
            a,b=points[13]
            d.ellipse((a-7,b-7,a+7,b+7),fill=color)
    t(130,573,"Epoch   /   Dots mark the validation PSNR selection at epoch 14 for both networks.",22,GRAY)
    t(60,650,"Test    /    L1 + SSIM minus original (dB)",29,bold=True)
    counts, edges = np.histogram(gain,bins=np.arange(np.floor(gain.min()),np.ceil(gain.max())+1))
    step=1460/len(counts)
    for i,n in enumerate(counts):
        x=100+i*step
        y=940-208*n/max(counts)
        if n:
            d.rectangle((x+2,y,x+step-2,940),fill=RED if edges[i]<0 else TEAL)
            t(x+step/2,y-16,str(n),16,anchor="mm")
        if int(edges[i])%2==0:
            t(x,966,str(int(edges[i])),19,GRAY,anchor="mm")
    t(100,1010,"One-dB bins   •   Labels show photo counts   •   Red indicates lower PSNR than the original.",20,GRAY)
    im.save(OUT/"curves_and_gains.png")


def gallery(keys, arr, gain):
    rows, methods, meta = setup()
    assert meta == json.loads((OUT / "protocol.json").read_text())
    assert [r["id"] for r in rows] == keys
    diff = arr["L1+SSIM"][:,0]-arr["L1"][:,0]
    choices = [("Largest gain and combined advantage" if gain.argmax()==diff.argmax() else "Largest gain",gain.argmax()), ("Largest drop",gain.argmin()),
               ("Median example",np.argsort(gain)[249]), ("Largest L1 advantage",diff.argmin()),
               ("Largest combined advantage",diff.argmax())]
    choices += [("Seeded example",j) for j in np.random.default_rng(5910).choice(498,6,replace=False)]
    data = []
    for tag,j in choices:
        key = keys[j]
        if any(c["key"] == key for c in data):
            continue
        rgb = read(rows[j]["input"])
        ref = read(rows[j]["expertC"])
        pics = {}
        for name, fn in list(methods.items())+[("Expert C",lambda _:ref)]:
            img = fn(rgb)
            file = f"{key}_{len(pics)}.png"
            Image.fromarray(img).save(OUT/file)
            score = "" if name=="Expert C" else f"{arr[name][j,0]:.2f} dB  /  {arr[name][j,1]:.4f} SSIM"
            pics[name] = [file, score, round(float(img.mean()),1)]
        data.append(dict(tag=tag,key=key,gain=round(float(gain[j]),2),pics=pics))
        print(tag,key,round(gain[j],2),[pics[m][2] for m in ["Original","L1+SSIM","Expert C"]])
    (OUT/"cases.json").write_text(json.dumps(data,indent=2))
    # A compact figure for offline inspection with no browser needed.
    sheet = Image.new("RGB",(1440, 1070),"#112334")
    pen = ImageDraw.Draw(sheet)
    font=ImageFont.truetype("arialbd.ttf",23)
    for i, case in enumerate(data[:3]):
        y=20+i*350
        pen.text((20,y),f"{case['tag']}   /   {case['key']}   /   {case['gain']:+.2f} dB",font=font,fill="white")
        for j,method in enumerate(["Original","L1","L1+SSIM","Expert C"]):
            x=j*355+20
            with Image.open(OUT/case["pics"][method][0]) as im:
                im.thumbnail((345,256))
                sheet.paste(im,(x+(345-im.width)//2, y+40+(256-im.height)//2))
            pen.text((x,y+300),method,font=font,fill="#8adfc9")
    sheet.save(OUT/"examples.png")
    template=Path(__file__).with_name("fivek_viewer.html").read_text(encoding="utf8")
    (OUT/"index.html").write_text(template.replace("/*CASES*/",json.dumps(data)),encoding="utf8")


if __name__ == "__main__":
    keys, arr, summary, gain = stats()
    charts(summary, gain)
    gallery(keys, arr, gain)

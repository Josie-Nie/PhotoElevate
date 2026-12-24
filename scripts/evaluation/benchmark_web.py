"""Local wall times and CUDA allocation statistics for a fixed edit sequence."""
import argparse
import csv
from pathlib import Path
import hashlib
import sys
from contextlib import redirect_stdout
from http.client import HTTPConnection
from io import BytesIO, StringIO
from statistics import median
from threading import Thread
from time import perf_counter
from PIL import Image
import torch
import numpy as np
from PIL import ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts import run_web as app
from src.photoelevate.baselines import quality

OUT = app.ROOT / "results/web_bench"


class Quiet(app.Editor):
    def log_message(self, *args):
        pass


def post(port, data, query, manual=None):
    conn = HTTPConnection("127.0.0.1",port,timeout=120)
    headers = {"Origin":f"http://127.0.0.1:{port}", "X-PhotoElevate":"1"}
    if manual:
        headers["X-Manual-Crop"] = manual
    start = perf_counter()
    try:
        conn.request("POST","/edit?"+query,data,headers)
        res = conn.getresponse()
        body = res.read()
        ms = 1000*(perf_counter()-start)
        assert res.status==200, (res.status,body[:200])
        return res,body,ms
    finally:
        conn.close()


def run(server):
    alpine = (app.WEB/"alpine.png").read_bytes()
    big = BytesIO()
    app.decode(alpine).resize((4000,3000)).save(big,"JPEG",quality=94)
    photos = app.ROOT/"data/raw/fivek/input/JPG/480p"
    cases = [
        ("night",(photos/"a1464.jpg").read_bytes(),"off","night",80),
        ("smart",alpine,"auto","natural",80),
        ("style",alpine,"auto","vivid",80),
        ("strength",alpine,"auto","vivid",40),
        ("recompose",alpine,"3%3A4","cinematic",80),
        ("clarity",alpine,"3%3A4","cinematic",80),
        ("manual",alpine,"off","portrait",80),
        ("12mp",big.getvalue(),"off","landscape",80)]
    rows=[]
    for step in range(4):
        for name,data,ratio,look,strength in cases:
            query = f"crop={ratio}&light=1&strength={strength}&look={look}"
            if name in ("clarity","recompose"):
                query += "&style=recompose"
            if name=="clarity":
                query += "&clarity=enhanced"
            torch.cuda.synchronize()
            torch.cuda.reset_peak_memory_stats()
            res,body,ms = post(server.server_port,data,query,"300,120,975,1020" if name=="manual" else None)
            torch.cuda.synchronize()
            with Image.open(BytesIO(body)) as image:
                digest = hashlib.sha256(image.tobytes()).hexdigest()
                size = "%dx%d"%image.size
            rows.append(dict(case=name,round=step,wall_ms=round(ms,1),process_ms=res.headers["X-Time-Ms"],
                             peak_mib=round(torch.cuda.max_memory_allocated()/2**20,1),
                             live_mib=round(torch.cuda.memory_allocated()/2**20,1),
                             reserved_mib=round(torch.cuda.memory_reserved()/2**20,1),
                             size=size,box=res.headers["X-Crop"],pixels=digest))
        print("round",step, file=sys.stderr,flush=True)
    return rows


def benchmark(name):
    OUT.mkdir(exist_ok=True,parents=True)
    print(torch.cuda.get_device_name())
    with app.ThreadingHTTPServer(("127.0.0.1",0),Quiet) as server:
        server.device = "CUDA"
        server.models = app.PhotoElevate("cuda")
        Thread(target=server.serve_forever,daemon=True).start()
        try:
            with redirect_stdout(StringIO()):
                rows = run(server)
        finally:
            server.shutdown()
    with (OUT/(name+".csv")).open("w",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    for case in dict.fromkeys(r["case"] for r in rows):
        group=[r for r in rows if r["case"]==case and r["round"]]
        print(case,median(r["wall_ms"] for r in group),median(int(r["process_ms"]) for r in group),
              max(r["peak_mib"] for r in group))


def check_quality():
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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("name", nargs="?", help="Output stem for the latency CSV (default: local).")
    mode.add_argument("--quality", action="store_true",
                      help="Check FiveK validation results and measure CUDA module timings.")
    args = parser.parse_args()
    if args.quality:
        check_quality()
    else:
        benchmark(args.name or "local")

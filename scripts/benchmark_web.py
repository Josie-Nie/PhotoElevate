"""Local wall times and CUDA allocation statistics for a fixed edit sequence."""
import csv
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
import run_web as app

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


def main():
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
    name = sys.argv[1] if sys.argv[1:] else "local"
    with (OUT/(name+".csv")).open("w",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    for case in dict.fromkeys(r["case"] for r in rows):
        group=[r for r in rows if r["case"]==case and r["round"]]
        print(case,median(r["wall_ms"] for r in group),median(int(r["process_ms"]) for r in group),
              max(r["peak_mib"] for r in group))


if __name__=="__main__":
    main()

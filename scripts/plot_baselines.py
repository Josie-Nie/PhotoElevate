"""Render validation charts and a local, zoomable comparison gallery."""
from pathlib import Path
import json
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parents[1] / "results/baselines"
INK, TEAL, GRAY = "#182E40", "#007967", "#536E83"


def chart(name, table, metrics, title, subtitle):
    canvas = Image.new("RGB", (1600, 980), "#F3F6F8")
    draw = ImageDraw.Draw(canvas)
    def label(x, y, value, size, color=INK, bold=False, anchor="la"):
        font = ImageFont.truetype("arialbd.ttf" if bold else "arial.ttf", size)
        draw.text((x, y), value, font=font, fill=color, anchor=anchor)
    label(60, 40, title, 46, bold=True)
    label(62, 105, subtitle, 25, GRAY)
    for i, (metric, caption, digits, cap, lower) in enumerate(metrics):
        x, y = 50+760*(i%2), 170+375*(i//2)
        draw.rounded_rectangle((x, y, x+737, y+354), 20, fill="white")
        label(x+28, y+26, caption, 30, bold=True)
        label(x+705, y+32, "Lower is better" if lower else "Higher is better", 21, GRAY, anchor="ra")
        values = [r[metric] for r in table.values()]
        best = (min if lower else max)(values[1:] if metric=="ms" else values)
        for j, (method, v) in enumerate(zip(table, values)):
            t = y+99+j*(240//len(values))
            label(x+28, t, method, 24)
            skip = method=="Original" and metric=="ms"
            if not skip:
                draw.rectangle((x+185,t+4,x+569,t+24), fill="#EDF1F4")
                if v > 0:
                    draw.rectangle((x+185,t+4,x+185+384*v/cap,t+24), fill=TEAL if v==best else "#7994AA")
            text = "N/A" if skip else (f"{v:.2%}" if metric.startswith("hit") else f"{v:.{digits}f}")
            label(x+706, t, text, 24, TEAL if v==best else INK, True, "ra")
    label(60, 929, "PhotoElevate    /    Validation only     •     Bars start at zero. Green marks the best result in each panel.", 22, GRAY)
    canvas.save(OUT / f"{name}_metrics.png")


def main():
    s = json.loads((OUT / "summary.json").read_text())
    chart("fivek", s["fivek"], [
        ("psnr","PSNR (dB)",2,30,False), ("ssim","SSIM",4,1,False),
        ("mae","MAE (0–1)",4,.25,True), ("ms","CPU ms / image",3,max(v["ms"] for v in s["fivek"].values())*1.1,True)],
        "FiveK   /   Photo enhancement", "500 validation pairs   •   Full-resolution RGB vs Expert C   •   CPU time excludes file I/O and metrics")
    chart("gaic", s["gaic"], [
        ("srcc","Mean SRCC",3,1,False), ("mos","Selected MOS",3,5,False),
        ("hit5","Top-5 hit rate",2,1,False), ("hit10","Top-10 hit rate",2,1,False)],
        "GAIC   /   Crop selection", "200 validation photos   •   17,164 candidate crops   •   Equal weight per photo, including ties at the cutoff")
    gallery = json.loads((OUT / "gallery.json").read_text())
    html = ['''<!doctype html><meta charset="utf-8"><title>PhotoElevate | Validation</title>
    <style>body{background:#f3f6f8;color:#182e40;font:17px system-ui;margin:4%}
    section{display:grid;grid-template-columns:repeat(5,1fr);gap:1%}
    img{width:100%;height:19vw;object-fit:contain;background:#182e40}
    .chart{height:auto;max-width:1000px}a{color:#007967;text-decoration:none}
    h2{margin-top:60px}h3{margin-top:36px}dialog{padding:4px;border:none}
    dialog img{width:auto;height:auto;max-width:90vw;max-height:88vh}
    dialog::backdrop{background:#071523dc}</style>
    <h1>PhotoElevate · Validation</h1><a href="#fivek">FiveK</a> &nbsp; <a href="#gaic">GAIC</a>
    <p>Select a photo to enlarge it. Click again to close.</p>''']
    for name, note in [("fivek","PSNR is relative to Expert C. Brightness adds 20 RGB levels. Gamma uses exponent 0.7."),
                       ("gaic","Random scores use exact expectations. Each example shows one seeded draw. Best MOS uses human labels for reference only.")]:
        html.append(f'<h2 id="{name}">{name.upper()}</h2><img class="chart" src="{name}_metrics.png"><p>{note}</p>')
        for key, pics in gallery.items():
            if ("Original" in pics) != (name=="fivek"):
                continue
            html.append(f"<h3>{key}</h3><section>")
            for method, (file, text) in pics.items():
                with Image.open(OUT / file) as im:
                    im.verify()
                html.append(f'<div><strong>{method}</strong><img alt="{method}" src="{file}">{text}</div>')
            html.append("</section>")
    html.append('''<dialog onclick="this.close()"><img></dialog><script>
    const d=document.querySelector("dialog");
    document.querySelectorAll("section img").forEach(im=>im.onclick=()=>{
    d.firstChild.src=im.src; d.showModal()})</script>''')
    (OUT / "index.html").write_text("\n".join(html), encoding="utf-8")


if __name__ == "__main__":
    main()

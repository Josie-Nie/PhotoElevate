"""Illustrate the largest order change separately from the random study sample."""
import csv
import json
from PIL import Image, ImageDraw
from run_combined import PhotoElevate, ROOT, OUT, STRENGTH
from plot_combined import text


def main():
    with (OUT/"order.csv").open() as f:
        row=min(csv.DictReader(f),key=lambda r:float(r["iou"]))
    key=row["id"]
    with (ROOT/"data/splits/fivek_test.csv").open() as f:
        source=next(r["input"] for r in csv.DictReader(f) if r["id"]==key)
    editor=PhotoElevate()
    with Image.open(ROOT/source) as image:
        full=image.convert("RGB")
    sheet=Image.new("RGB",(1540,720),"#102539")
    pen=ImageDraw.Draw(sheet)
    text(pen,30,24,f"Order sensitivity   /   {key}     ·     IoU {float(row['iou']):.1%}",34)
    marked=full.copy()
    draw=ImageDraw.Draw(marked)
    panels=[marked]
    for order,color in [("crop_first","#77ffd7"),("enhance_first","#ffab52")]:
        result=editor.process(full,order=order,strength=STRENGTH)
        assert list(result.box)==json.loads(row[order+"_box"])
        l,t,r,b=result.box
        draw.rectangle((l,t,r-1,b-1),outline=color,width=4)
        panels.append(result.image)
    for i,(photo,title,color) in enumerate(zip(panels,["Original + boxes","Crop first","Enhance first"],
                                               ["white","#77ffd7","#ffab52"])):
        x=25+505*i
        text(pen,x,93,title,26,color)
        photo.thumbnail((480,500))
        sheet.paste(photo,(x+(480-photo.width)//2,145+(500-photo.height)//2))
    text(pen,30,664,"Lowest overlap among 498 photos. This diagnostic was excluded from the preference sample.",23)
    assert key not in json.loads((OUT/"protocol.json").read_text())["sample"]
    sheet.save(OUT/"order_example.png")
    print(row)


if __name__=="__main__":
    main()

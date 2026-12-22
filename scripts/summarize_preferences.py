"""Aggregate only complete, matching study sessions; never create sample votes."""
import json
import csv
from collections import Counter
from PIL import Image,ImageDraw,ImageFont
from preference_study import VOTES,OPTIONS,protocol


def audit(folder, ids, version):
    sessions = []
    seen = set()
    excluded = 0
    for file in sorted(folder.glob("*.json")):
        record = json.loads(file.read_text(encoding="utf-8-sig"))
        if record["version"] != version:
            excluded += 1
            continue
        rows = record["trials"]
        if sorted(t["id"] for t in rows) != sorted(ids):
            raise ValueError(f"Unexpected photo set in {file}")
        for t in rows:
            if sorted(t["order"]) != sorted(OPTIONS) or t["choice"] not in (*OPTIONS, None):
                raise ValueError(f"Invalid options in {file}")
        for slot in range(4):
            if Counter(t["order"][slot] for t in rows) != Counter(dict.fromkeys(OPTIONS, 3)):
                raise ValueError(f"Unbalanced positions in {file}")
        signature = json.dumps(rows, sort_keys=True)
        if signature in seen:
            raise ValueError(f"Possible duplicate session, review {file}")
        seen.add(signature)
        sessions.append(rows)
    return sessions, excluded


def aggregate(folder, ids, version):
    sessions, excluded = audit(folder, ids, version)
    return Counter(t["choice"] for rows in sessions for t in rows), len(sessions), excluded


def breakdown(sessions, ids, out):
    photos = {key: Counter() for key in ids}
    slots = Counter()
    participants = []
    for rows in sessions:
        counts = Counter(t["choice"] for t in rows)
        participants.append(counts)
        for t in rows:
            choice = t["choice"]
            photos[t["id"]][choice] += 1
            if choice is not None:
                slots[t["order"].index(choice) + 1] += 1
    print("Selected positions 1-4", [slots[i] for i in range(1, 5)])
    for method in OPTIONS:
        shares = [c[method] / (12 - c[None]) for c in participants if c[None] < 12]
        print(method, "mean session share", f"{sum(shares)/len(shares):.1%}")
    img = Image.new("RGB", (980, 810), "#102539")
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype("arial.ttf", 23)
    def label(x, y, value):
        draw.text((x, y), value, font=font, fill="white", anchor="mm")
    label(490, 40, "PhotoElevate   /   First choices by photograph")
    for j, name in enumerate(["Photo", "Original", "Crop", "Enhance", "Combined", "Valid"]):
        label(90+160*j, 100, name)
    with (out/"by_photo.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["photo", *OPTIONS, "valid", "skips"])
        for i, (key, counts) in enumerate(photos.items()):
            n = sum(counts[m] for m in OPTIONS)
            writer.writerow([key, *(counts[m] for m in OPTIONS), n, counts[None]])
            y = 155 + i*50
            label(90, y, str(key))
            label(890, y, str(n))
            for j, method in enumerate(OPTIONS):
                x = 250 + j*160
                p = counts[method]/n if n else 0
                draw.rectangle((x-76, y-22, x+76, y+22), (17, 47+int(90*p), 64+int(60*p)))
                label(x, y, f"{p:.1%}" if n else "-")
    label(490, 765, "Shares exclude skips. Combined = crop followed by enhancement.")
    img.save(out/"by_photo.png")


def main():
    ids,version=protocol()
    sessions, excluded = audit(VOTES, ids, version)
    counts = Counter(t['choice'] for rows in sessions for t in rows)
    total = len(sessions)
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
    breakdown(sessions, ids, out)
    print(out)


if __name__=="__main__":
    main()

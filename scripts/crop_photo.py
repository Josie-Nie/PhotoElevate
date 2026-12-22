"""Run a single crop in PyCharm. The source is never overwritten."""
import argparse
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageOps

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from photoelevate.smart_crop import SmartCropper, RATIOS


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--ratio", choices=["auto","original",*RATIOS], default="auto")
    p.add_argument("--preview",type=Path)
    p.add_argument("--model",choices=["visual","geometry"],default="geometry")
    p.add_argument("--cpu", action="store_true")
    args = p.parse_args()
    targets = [args.output]+([args.preview] if args.preview else [])
    if len(set(t.resolve() for t in targets))!=len(targets) or any(
            t.exists() or t.suffix.lower()!=".png" for t in targets):
        p.error("Choose distinct new PNG paths")
    engine = SmartCropper(args.model,"cpu" if args.cpu else None)
    with Image.open(args.source) as im:
        source = ImageOps.exif_transpose(im).convert("RGB")
    result = engine.recommend(source,args.ratio)
    if args.preview:
        l,t,r,b = result.box
        draw = ImageDraw.Draw(source)
        width = max(1,min(source.size)//220)
        for n,color in [(width*2,"#0a202a"),(width,"#5affd0")]:
            draw.rectangle((l,t,r-1,b-1),outline=color,width=n)
    for path,photo in zip(targets,[result.image,source]):
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open("xb") as f:
            photo.save(f,format="PNG")
    print("Candidates",result.count,"Box",result.box,"Size",result.image.size,"Score",result.score)


if __name__=="__main__":
    main()

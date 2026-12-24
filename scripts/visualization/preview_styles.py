"""Compare the six looks at the same framing and strength."""
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.photoelevate.inference import Enhancer
from src.photoelevate.adaptive import LOOKS, finish


def main():
    path = Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/"web/alpine.png"
    with Image.open(path) as photo:
        base = Enhancer().enhance(photo, .8)
    sheet = Image.new("RGB",(1200,660),"#141519")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("arial.ttf",22)
    for i,look in enumerate(LOOKS):
        tile = finish(base,.8,look=look)
        tile.thumbnail((384,270))
        x,y = 400*(i%3),330*(i//3)
        sheet.paste(tile,(x+(400-tile.width)//2,y+10+(270-tile.height)//2))
        draw.text((x+200,y+303),look.title(),anchor="mm",fill="white",font=font)
    out = ROOT/"results/styles"
    out.mkdir(parents=True,exist_ok=True)
    sheet.save(out/(path.stem+"-80.png"))


if __name__=="__main__":
    main()

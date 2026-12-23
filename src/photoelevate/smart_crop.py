"""Score a grid of native-resolution boxes for photographs outside GAIC."""
from dataclasses import dataclass
from itertools import product
import numpy as np
from PIL import Image, ImageOps
from .crop_score import CandidateScorer
from .protection import expanded, coverage, adjust

RATIOS = {"3:4": (3,4), "1:1": (1,1), "4:5": (4,5), "16:9": (16,9), "3:2": (3,2), "4:3": (4,3), "9:16": (9,16)}


def candidates(size, aspect_ratio="auto"):
    w,h = size
    if min(w,h)<8:
        raise ValueError("Image must be at least 8 pixels on each side")
    boxes = {}
    if aspect_ratio == "auto":
        # Three margin positions per side, close to GAIC grid anchors.
        for l,t,r,b in product((1,3,5), repeat=4):
            box = (round(w*l/24), round(h*t/24), w-round(w*r/24), h-round(h*b/24))
            boxes[box] = None
    elif aspect_ratio in RATIOS:
        a,b = RATIOS[aspect_ratio]
        limit = min(w//a,h//b)
        if not limit:
            raise ValueError("Image too small for this exact ratio")
        for scale in (1.,.92,.84,.76,.68):
            unit = max(1,round(limit*scale))
            dx,dy = a*unit,b*unit
            for fx,fy in product((.125,.375,.625,.875),repeat=2):
                x,y = round(fx*(w-dx)),round(fy*(h-dy))
                boxes[(x,y,x+dx,y+dy)] = None
    else:
        raise ValueError("Unsupported aspect ratio")
    return list(boxes)


@dataclass
class Recommendation:
    image: Image.Image
    box: tuple
    score: float | None
    count: int
    note: str = ""


class SmartCropper:
    def __init__(self, variant="geometry", device=None):
        self.detector = None
        self.variant = variant
        self.scorer = CandidateScorer((variant,), device)

    def detect(self, image):
        from .detection import Detector
        if self.detector is None:
            self.detector = Detector(self.scorer.device)
        return self.detector(image)

    def recommend(self, image, aspect_ratio="auto", style="legacy", protect=True):
        image = ImageOps.exif_transpose(image).convert("RGB")
        if aspect_ratio == "original":
            return Recommendation(image,(0,0,*image.size),None,1)
        if style == "recompose":
            from .recompose import select
            objects = self.detect(image)
            choice = select(image, objects, aspect_ratio, RATIOS, protect, self.scorer, self.variant)
            if choice is not None:
                box,score,count = choice
                return Recommendation(image.crop(box),box,score,count,"AI Recompose")
            if objects:
                return Recommendation(image,(0,0,*image.size),None,0,"No safe crop for this ratio")
            result = self.recommend(image,aspect_ratio,"conservative",protect)
            result.note = "No subject detected - Smart Crop"
            return result
        boxes = candidates(image.size, aspect_ratio)
        if style != "legacy":
            boxes = expanded(image.size, aspect_ratio, boxes)
        scores,_ = self.scorer.score(image, boxes)
        values = scores[self.variant]
        policy = values
        if style != "legacy":
            area,mass = coverage(image,boxes)
            policy = adjust(values,area,mass,style,protect,fixed=aspect_ratio!="auto")
        i = int(np.argmax(policy))
        return Recommendation(image.crop(boxes[i]),boxes[i],float(values[i]),len(boxes))

    def crop(self, image, aspect_ratio="auto"):
        return self.recommend(image, aspect_ratio).image

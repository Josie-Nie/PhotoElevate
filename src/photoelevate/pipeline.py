"""Compose the frozen enhancement and crop models on oriented RGB photos."""
from dataclasses import dataclass
from PIL import Image, ImageOps
from .smart_crop import SmartCropper
from .inference import Enhancer


@dataclass
class Edit:
    image: Image.Image
    box: tuple
    note: str = ""


class PhotoElevate:
    def __init__(self, device=None):
        self.enhancer = Enhancer(device=device)
        self.cropper = SmartCropper(device=device)

    def process(self, image, smart_crop=True, enhancement=True, strength=0.8,
                aspect_ratio="auto", order="crop_first", crop_style="legacy", protect=True):
        if order not in ("crop_first", "enhance_first"):
            raise ValueError(order)
        if not 0 <= strength <= 1:
            raise ValueError("Strength must be in [0,1]")
        rgb = ImageOps.exif_transpose(image).convert("RGB")
        note = ""
        box = (0, 0, *rgb.size)
        if enhancement and order == "enhance_first":
            rgb = self.enhancer.enhance(rgb, strength)
        if smart_crop and aspect_ratio != "original":
            options = {} if crop_style == "legacy" else dict(style=crop_style, protect=protect)
            rec = self.cropper.recommend(rgb, aspect_ratio, **options)
            rgb, box = rec.image, rec.box
            note = getattr(rec, "note", "")
        if enhancement and order == "crop_first":
            if min(rgb.size) < 8 and strength:
                raise ValueError("Crop too small for enhancement")
            rgb = self.enhancer.enhance(rgb, strength)
        return Edit(rgb, box, note)


def area(box):
    l, t, r, b = box
    return (r-l)*(b-t)


def iou(a, b):
    overlap = max(0, min(a[2], b[2])-max(a[0], b[0])) * max(0, min(a[3], b[3])-max(a[1], b[1]))
    return overlap / (area(a)+area(b)-overlap)

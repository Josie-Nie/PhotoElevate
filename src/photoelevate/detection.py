"""Local COCO inference for the optional recomposition mode."""
from dataclasses import dataclass
from pathlib import Path
import hashlib
import torch
from torchvision.models.detection import fasterrcnn_mobilenet_v3_large_fpn
from torchvision.transforms.functional import to_tensor

PATH = Path(__file__).resolve().parents[2]/"checkpoints/backbones/fasterrcnn_mobilenet_v3_large_fpn-fb6a3cc7.pth"
DIGEST = "fb6a3cc702b1df54c18a44b26708cd083614211062d0c36d2ca7bf9270df3533"


@dataclass(frozen=True)
class Subject:
    box: tuple
    confidence: float
    label: int


class Detector:
    def __init__(self, device):
        if hashlib.sha256(PATH.read_bytes()).hexdigest() != DIGEST:
            raise ValueError("Unexpected detector weights")
        self.device = device
        net = fasterrcnn_mobilenet_v3_large_fpn(weights=None, weights_backbone=None)
        net.load_state_dict(torch.load(PATH, weights_only=True, map_location="cpu"))
        self.net = net.requires_grad_(False).eval().to(device)

    @torch.inference_mode()
    def __call__(self, image):
        small = image.copy()
        small.thumbnail((1333,1333))
        sx, sy = image.width/small.width, image.height/small.height
        pred = self.net([to_tensor(small).to(self.device)])[0]
        found = []
        for box, score, label in zip(*(pred[k].tolist() for k in ("boxes","scores","labels"))):
            if score < .52:
                continue
            x,y,r,b = [round(q*s) for q,s in zip(box,(sx,sy,sx,sy))]
            if r>x and b>y and (r-x)*(b-y) >= .0008*image.width*image.height:
                found.append(Subject((x,y,r,b),score,label))
        return found[:24]

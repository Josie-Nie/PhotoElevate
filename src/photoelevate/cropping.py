"""GAIC candidate scoring. Geometry order is left, top, width, height, area."""
from pathlib import Path
import hashlib
import torch
from torch import nn
from torchvision.models import resnet18

ROOT = Path(__file__).resolve().parents[2]
BACKBONE = ROOT / "checkpoints/backbones/resnet18-f37072fd.pth"
SHA = "f37072fd47e89c5e827621c5baffa7500819f7896bbacec160b1a16c560e07ec"


def encoder():
    if not BACKBONE.exists():
        raise FileNotFoundError("Run scripts/download_resnet18.py first")
    if hashlib.sha256(BACKBONE.read_bytes()).hexdigest() != SHA:
        raise ValueError("ResNet18 checksum mismatch")
    net = resnet18(weights=None)
    net.load_state_dict(torch.load(BACKBONE, map_location="cpu", weights_only=True))
    net.fc = nn.Identity()
    return net.requires_grad_(False).eval()


class CropHead(nn.Module):
    def __init__(self, variant, hidden=128, dropout=0.2):
        super().__init__()
        if variant not in ("visual", "geometry"):
            raise ValueError(variant)
        self.geometry = variant == "geometry"
        size = 517 if self.geometry else 512
        self.register_buffer("mean", torch.zeros(size))
        self.register_buffer("scale", torch.ones(size))
        self.layers = nn.Sequential(nn.Linear(size, hidden), nn.ReLU(),
                                    nn.Dropout(dropout), nn.Linear(hidden, 1))

    def inputs(self, features, geometry):
        if self.geometry:
            if geometry is None or geometry.shape != (len(features), 5):
                raise ValueError("Expected five geometry values per crop")
            return torch.cat((features, geometry), dim=1)
        return features

    def forward(self, features, geometry=None):
        x = self.inputs(features, geometry)
        return self.layers((x-self.mean)/self.scale).squeeze(-1) + 3.0


class CropScorer(nn.Module):
    """Accepts ImageNet-normalized batches and scores one candidate per row."""
    def __init__(self, head):
        super().__init__()
        self.encoder = encoder()
        self.head = head
        self.eval()

    def train(self, mode=True):
        super().train(mode)
        self.encoder.eval()
        return self

    def forward(self, images, geometry=None):
        return self.head(self.encoder(images), geometry)

    @classmethod
    def load(cls, path, device="cpu"):
        state = torch.load(path, map_location="cpu", weights_only=True)
        cfg = state["config"]
        head = CropHead(cfg["variant"], cfg["hidden"], cfg["dropout"])
        head.load_state_dict(state["head"])
        return cls(head).to(device).eval()

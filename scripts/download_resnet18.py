"""Fetch official ImageNet weights without touching GAIC or training."""
from pathlib import Path
import hashlib
import torch
from torchvision.models import ResNet18_Weights

DEST = Path(__file__).resolve().parents[1] / "checkpoints/backbones/resnet18-f37072fd.pth"


def main():
    DEST.parent.mkdir(parents=True, exist_ok=True)
    url = ResNet18_Weights.IMAGENET1K_V1.url
    if not url.endswith("/" + DEST.name):
        raise ValueError(url)
    if not DEST.exists():
        torch.hub.download_url_to_file(url, str(DEST), hash_prefix="f37072fd", progress=False)
    digest = hashlib.sha256(DEST.read_bytes()).hexdigest()
    if not digest.startswith("f37072fd"):
        raise ValueError("Unexpected backbone file")
    print(url, digest)


if __name__ == "__main__":
    main()

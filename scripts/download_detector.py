"""Install the optional torchvision COCO detector for AI Recompose."""
import hashlib
from pathlib import Path
import torch
from torchvision.models.detection import FasterRCNN_MobileNet_V3_Large_FPN_Weights as Weights

URL = Weights.DEFAULT.url
DEST = Path(__file__).resolve().parents[1] / "checkpoints/backbones" / URL.split("/")[-1]


def main():
    DEST.parent.mkdir(parents=True, exist_ok=True)
    prefix = DEST.stem.split("-")[-1]
    if not DEST.exists():
        torch.hub.download_url_to_file(URL, str(DEST), hash_prefix=prefix, progress=False)
    digest = hashlib.sha256(DEST.read_bytes()).hexdigest()
    if not digest.startswith(prefix):
        raise ValueError("Unexpected detector checkpoint")
    print(URL, digest)


if __name__ == "__main__":
    main()

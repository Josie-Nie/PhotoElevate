"""Extract GAIC features, train a crop ranker or run a synthetic inference check by default."""
import argparse
from pathlib import Path
import sys
import tomllib
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from photoelevate.cropping import CropScorer, CropHead
from photoelevate.crop_training import evaluate, extract, fit


@torch.inference_mode()
def check(cfg):
    torch.manual_seed(cfg["seed"])
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print("Interpreter", sys.executable)
    print("Device", torch.cuda.get_device_name() if device == "cuda" else device)
    images = torch.randn(12, 3, 224, 224, device=device)
    xy = torch.rand(12, 2, device=device)*0.2
    wh = torch.rand(12, 2, device=device)*0.3 + 0.5
    geo = torch.cat((xy, wh, wh.prod(dim=1, keepdim=True)), dim=1)
    labels = torch.linspace(1, 5, 12, device=device)
    for variant in ("visual", "geometry"):
        head = CropHead(variant, cfg["hidden"], cfg["dropout"])
        scorer = CropScorer(head).to(device)
        scores = scorer(images, geo)
        loss = torch.nn.functional.smooth_l1_loss(scores, labels, beta=cfg["beta"])
        if scores.shape != (12,) or not torch.isfinite(loss):
            raise ValueError("Invalid output")
        evaluate(labels.cpu().numpy(), scores.cpu().numpy(), {"synthetic": range(12)})
        print(variant, head.layers[0].in_features, "inputs,", scores.shape, "OK")
    print("Crop ranker inference check passed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--extract", action="store_true")
    mode.add_argument("--train", choices=["visual", "geometry"])
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    if args.resume and not args.train:
        parser.error("--resume requires --train")
    cfg = tomllib.loads((ROOT / "configs/cropping.toml").read_text(encoding="utf8"))
    if not args.train and not args.extract:
        return check(cfg)
    if not torch.cuda.is_available():
        parser.error("CUDA required for feature caching and head training")
    if args.extract:
        return extract(cfg)
    fit(dict(variant=args.train, **cfg), args.resume)


if __name__ == "__main__":
    main()

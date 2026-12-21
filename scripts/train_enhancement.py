"""Default: synthetic inference only. Training requires an explicit opt-in."""
import argparse
from pathlib import Path
import re
import sys
import tomllib

import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from photoelevate.enhancement import ResidualUNet, EnhancementLoss
from photoelevate.training import train


@torch.inference_mode()
def check(config):
    torch.manual_seed(config["seed"])
    model = ResidualUNet(config["width"]).cuda().eval()
    print("Parameters:", sum(p.numel() for p in model.parameters()))
    loss = EnhancementLoss(config["ssim_weight"]).cuda()
    for shape in [(config["batch"], 3, config["crop"], config["crop"]), (1, 3, 481, 719)]:
        x = torch.rand(shape, device="cuda")
        with torch.autocast("cuda", enabled=config["amp"]):
            pred = model(x)
            value = loss(pred, 1-x)
        torch.testing.assert_close(pred, x)
        if not torch.isfinite(value):
            raise ValueError("Loss check failed")
        print("Verified", tuple(pred.shape))
    print("CHECK ONLY: synthetic inference passed. No training or checkpoints.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train", action="store_true")
    parser.add_argument("--loss", choices=["l1", "l1_ssim"])
    parser.add_argument("--run")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    config = tomllib.loads((ROOT / "configs/enhancement.toml").read_text(encoding="utf-8"))
    if not torch.cuda.is_available():
        parser.error("CUDA unavailable. Check the project .venv interpreter.")
    print("Python:", sys.executable, "| GPU:", torch.cuda.get_device_name(0), flush=True)
    if not args.train:
        if args.loss or args.run or args.resume:
            parser.error("Training options require --train")
        check(config)
        return
    if not args.loss or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", args.run or ""):
        parser.error("Specify --loss and a simple --run name")
    config["loss"] = args.loss
    config["weight"] = config["ssim_weight"] if args.loss == "l1_ssim" else 0.
    train(config, args.run, args.resume)


if __name__ == "__main__":
    main()

"""Enhance a local photo without replacing an existing file."""
import argparse
from pathlib import Path
import sys
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from photoelevate.inference import Enhancer, WEIGHTS


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path, help="New PNG file")
    parser.add_argument("--strength", type=float, default=1.)
    parser.add_argument("--model", choices=["fivek_l1", "fivek_l1_ssim"], default="fivek_l1_ssim")
    parser.add_argument("--cpu", action="store_true")
    args = parser.parse_args()
    if args.output.suffix.lower() != ".png" or args.output.exists():
        parser.error("Select a new .png output path.")
    if not 0 <= args.strength <= 1:
        parser.error("Strength must be in [0,1].")
    engine = Enhancer(WEIGHTS / args.model / "best.pt", "cpu" if args.cpu else None)
    with Image.open(args.source) as photo:
        result = engine.enhance(photo, args.strength)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("xb") as f:
        result.save(f, format="PNG")
    print(args.output, result.size, engine.device)


if __name__ == "__main__":
    main()

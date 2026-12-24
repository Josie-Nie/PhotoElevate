"""Verify the project interpreter and CUDA libraries without loading any data."""
import sys
from pathlib import Path

import torch
import torchvision


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    print("Python", sys.version.split()[0], sys.executable)
    print("torch", torch.__version__, "torchvision", torchvision.__version__)
    if Path(sys.prefix).resolve() != (root / ".venv").resolve():
        raise RuntimeError("Expected the Python interpreter from the project's .venv.")
    if torch.version.cuda != "12.8" or not torch.cuda.is_available():
        raise RuntimeError("Expected a CUDA 12.8 build and an accessible NVIDIA GPU.")
    print("GPU", torch.cuda.get_device_name(0))
    with torch.inference_mode():
        x = torch.arange(9, device="cuda", dtype=torch.float32).reshape(1, 1, 3, 3)
        y = torch.nn.functional.conv2d(x, torch.ones(1, 1, 3, 3, device="cuda"))
        torch.testing.assert_close(y.item(), 36.0)
        boxes = torch.tensor([[0., 0., 2., 2.], [0., 0., 2., 2.]], device="cuda")
        keep = torchvision.ops.nms(boxes, torch.tensor([0.9, 0.5], device="cuda"), 0.5)
        if keep.tolist() != [0]:
            raise RuntimeError("Unexpected torchvision CUDA result.")
    print("PASS - CUDA convolution and torchvision NMS")


if __name__ == "__main__":
    main()

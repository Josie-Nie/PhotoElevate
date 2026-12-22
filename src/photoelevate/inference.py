"""Reusable photo enhancement. Accepts PIL images, returns an RGB PIL image."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageOps
import torch
from .enhancement import ResidualUNet

ROOT = Path(__file__).resolve().parents[2]
WEIGHTS = ROOT / "checkpoints/enhancement"


class Enhancer:
    def __init__(self, checkpoint=WEIGHTS / "fivek_l1_ssim/best.pt", device=None):
        self.device = torch.device(device or ("cuda" if torch.cuda.is_available() else "cpu"))
        state = torch.load(checkpoint, map_location="cpu", weights_only=True)
        self.config = state["config"]
        self.metrics = state.get("metrics")
        self.model = ResidualUNet(self.config["width"])
        self.model.load_state_dict(state["model"])
        self.model.to(self.device).eval()

    @torch.inference_mode()
    def predict(self, rgb, strength=1.0):
        """Process one uint8 RGB array, including transfers and rounding."""
        if not 0 <= strength <= 1:
            raise ValueError("strength must be between 0 and 1")
        if rgb.dtype != np.uint8 or rgb.ndim != 3 or rgb.shape[2] != 3:
            raise ValueError("Expected HWC uint8 RGB")
        if strength == 0:
            return rgb.copy()
        h, w = rgb.shape[:2]
        if min(h, w) < 8:
            raise ValueError("Minimum size is 8 x 8")
        # Use aligned tiles with context for large uploads. Native FiveK runs
        # use the entire image. Offsets preserve all three pooling grids.
        out = np.empty_like(rgb)
        block = 768 if max(h, w) > 1024 else 1024
        for i in range(0, h, block):
            for j in range(0, w, block):
                y, x = max(0, i-64), max(0, j-64)
                end, right = min(i+block, h), min(j+block, w)
                patch = np.array(rgb[y:end+64, x:right+64], copy=True, order="C")
                t = torch.from_numpy(patch).permute(2, 0, 1)[None].contiguous().to(self.device).float()/255
                pred = self.model(t)
                if strength != 1:
                    pred = torch.lerp(t, pred, strength)
                crop = pred[0, :, i-y:end-y, j-x:right-x]
                out[i:end, j:right] = crop.permute(1, 2, 0).mul(255).round().byte().cpu().numpy()
        return out

    def enhance(self, image, strength=1.0):
        rgb = ImageOps.exif_transpose(image).convert("RGB")
        return Image.fromarray(self.predict(np.asarray(rgb), strength))

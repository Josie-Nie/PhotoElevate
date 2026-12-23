"""Native RGB crop preprocessing and batched scoring for evaluation and the editor."""
from time import perf_counter
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from contextlib import nullcontext
import numpy as np
import torch
from torchvision.transforms import functional as F
from .cropping import ROOT, CropScorer


def largest_area(boxes):
    """Use integer pixel areas so equally large crops tie exactly."""
    x, y, r, b = np.asarray(boxes, dtype=np.int64).T
    return (r-x)*(b-y)


def geometry(boxes, size):
    w, h = size
    x, y, r, b = np.asarray(boxes, dtype=np.float64).T
    dx, dy = (r-x)/w, (b-y)/h
    return torch.tensor(np.column_stack((x/w, y/h, dx, dy, dx*dy)), dtype=torch.float32)


def resize_crop(image, box):
    return F.resize(image.crop(tuple(box)), [224, 224])


def tensor(image, box):
    return normalize(resize_crop(image,box))


def normalize(cropped):
    return F.normalize(F.to_tensor(cropped), [0.485, 0.456, 0.406], [0.229, 0.224, 0.225])


class CandidateScorer:
    def __init__(self, variants=("geometry",), device=None, batch=32):
        self.device = torch.device(device or ("cuda" if torch.cuda.is_available() else "cpu"))
        self.batch = batch
        self.heads = {}
        for variant in variants:
            if variant not in ("visual", "geometry"):
                raise ValueError(variant)
            net = CropScorer.load(ROOT / "checkpoints/cropping" / variant / "best.pt", self.device)
            self.encoder = net.encoder
            self.heads[variant] = net.head

    @torch.inference_mode()
    def score(self, image, boxes):
        start = perf_counter()
        geo = geometry(boxes, image.size).to(self.device)
        chunks = []
        # Parallelize independent PIL resizes. Keep model operations on this thread.
        parallel = self.device.type=="cuda" and 500000 <= image.width*image.height <= 4_000_000
        workers = ThreadPoolExecutor(max_workers=3) if parallel else nullcontext()
        with workers as pool:
            for i in range(0, len(boxes), self.batch):
                batch = boxes[i:i+self.batch]
                if pool:
                    crops = pool.map(partial(resize_crop,image), batch)
                    inputs = torch.stack([normalize(crop) for crop in crops])
                else:
                    inputs = torch.stack([tensor(image, box) for box in batch])
                chunks.append(self.encoder(inputs.to(self.device)))
        features = torch.cat(chunks)
        if self.device.type == "cuda":
            torch.cuda.synchronize(self.device)
        common = perf_counter()-start
        scores, times = {}, {}
        for key, head in self.heads.items():
            begin = perf_counter()
            scores[key] = head(features, geo).cpu().numpy()
            times[key] = 1000*(common + perf_counter()-begin)
            if not np.isfinite(scores[key]).all():
                raise ValueError("Non-finite scores")
        return scores, times

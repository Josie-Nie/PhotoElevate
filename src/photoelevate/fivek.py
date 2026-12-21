"""Paired RGB tensors. Full resolution by default, or a shared square crop."""
import csv
from pathlib import Path

from PIL import Image
from torch.utils.data import Dataset, DataLoader
from torchvision.transforms import functional as F, RandomCrop

ROOT = Path(__file__).resolve().parents[2]


class FiveK(Dataset):
    def __init__(self, split, size=None):
        if split not in ("train", "val", "test"):
            raise ValueError(split)
        with (ROOT / f"data/splits/fivek_{split}.csv").open(newline="") as f:
            self.rows = list(csv.DictReader(f))
        self.split = split
        self.size = size

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, index):
        row = self.rows[index]
        images = []
        for key in ("input", "expertC"):
            with Image.open(ROOT / row[key]) as im:
                images.append(im.convert("RGB"))
        if self.size:
            size = [self.size, self.size]
            if self.split == "train":
                box = RandomCrop.get_params(images[0], size)
                images = [F.crop(im, *box) for im in images]
            else:
                images = [F.center_crop(im, size) for im in images]
        return F.to_tensor(images[0]), F.to_tensor(images[1]), row["id"]


if __name__ == "__main__":
    for split in ("train", "val", "test"):
        dataset = FiveK(split, 256)
        x, y, ids = next(iter(DataLoader(dataset, batch_size=4)))
        assert x.shape == y.shape == (4, 3, 256, 256)
        assert all(0 <= t.min() <= t.max() <= 1 for t in (x, y))
        print(split, len(dataset), ids, x.shape)

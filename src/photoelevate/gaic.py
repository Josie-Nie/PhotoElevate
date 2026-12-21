"""GAIC journal candidates in source-image order for ranking and regression."""
from pathlib import Path
import csv
import numpy as np
import torch
from PIL import Image
from torch.utils.data import DataLoader, Dataset
from torchvision.transforms import functional as F

ROOT = Path(__file__).resolve().parents[2]


class GAIC(Dataset):
    def __init__(self, split, size=224):
        if split not in ("train", "val", "test"):
            raise ValueError(split)
        self.size = size
        self.directory = ROOT / "data/raw/gaic/GAIC/images" / split
        self.groups = {}
        rows = []
        with (ROOT / f"data/splits/gaic_{split}.csv").open(newline="") as f:
            reader = csv.reader(f)
            next(reader)
            for key, *values in reader:
                if key not in self.groups:
                    self.groups[key] = range(len(rows), len(rows))
                self.groups[key] = range(self.groups[key].start, len(rows)+1)
                rows.append((int(key), *map(int, values[:-1]), float(values[-1])))
        self.rows = np.asarray(rows, dtype=np.float64)
        self._last = None
        self._image = None

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, index):
        row = self.rows[index]
        key, w, h, x, y, r, b = map(int, row[:-1])
        key = str(key)
        if self._last != key:
            with Image.open(self.directory / f"{key}.jpg") as im:
                self._image = im.convert("RGB")
            self._last = key
        crop = self._image.crop((x, y, r, b))
        rgb = F.to_tensor(F.resize(crop, [self.size, self.size]))
        rgb = F.normalize(rgb, [0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
        dx, dy = (r-x)/w, (b-y)/h
        return dict(image=rgb, geometry=torch.tensor([x/w, y/h, dx, dy, dx*dy]),
                    mos=torch.tensor(float(row[-1])), image_id=key, box=torch.tensor([x, y, r, b]))


if __name__ == "__main__":
    for split in ("train", "val", "test"):
        ds = GAIC(split)
        assert sum(map(len, ds.groups.values())) == len(ds)
        for key, indices in ds.groups.items():
            assert str(int(key)) == key and np.all(ds.rows[indices.start:indices.stop, 0] == int(key))
        batch = next(iter(DataLoader(ds, batch_size=4)))
        assert batch["image"].shape == (4, 3, 224, 224)
        assert torch.isfinite(batch["image"]).all()
        assert batch["geometry"].shape == (4, 5)
        for index in (0, len(ds)//2, len(ds)-1):
            item = ds[index]
            file = ROOT / "data/raw/gaic/GAIC/annotations" / split / (item["image_id"]+".txt")
            raw = [list(map(float, line.split())) for line in file.read_text().splitlines() if line.strip()]
            y, x, b, r, mos = [v for v in raw if v[-1] != -2][index-ds.groups[item["image_id"]].start]
            assert item["box"].tolist() == [x, y, r, b]
            assert abs(item["mos"].item()-mos) < 1e-5
        print(split, len(ds.groups), len(ds), batch["image"].shape)

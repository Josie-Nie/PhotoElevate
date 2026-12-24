"""Extract frozen features and fit crop scoring heads on the GAIC training split."""
import csv
import hashlib
import math
from time import perf_counter
import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader

from .cropping import ROOT, SHA, CropHead, encoder
from .gaic import GAIC
from .baselines import ranking
from .training import atomic_save

CACHE = ROOT / "data/processed/gaic_resnet18"
RUNS = ROOT / "checkpoints/cropping"


def signature(split):
    if split not in ("train", "val"):
        raise ValueError(split)
    manifest = ROOT / f"data/splits/gaic_{split}.csv"
    return hashlib.sha256(manifest.read_bytes() + (ROOT / "src/photoelevate/gaic.py").read_bytes()
                          + SHA.encode() + b"RGB224-avgpool-v1").hexdigest()


@torch.inference_mode()
def extract(config):
    print("EXTRACT ONLY |", torch.cuda.get_device_name(), "| batch", config["feature_batch"], flush=True)
    net = encoder().cuda()
    CACHE.mkdir(exist_ok=True, parents=True)
    for split in ("train", "val"):
        dest = CACHE / f"{split}.pt"
        if dest.exists():
            load_cache(split)
            print("Verified existing cache", split)
            continue
        ds = GAIC(split)
        loader = DataLoader(ds, batch_size=config["feature_batch"], shuffle=False,
                            num_workers=0, pin_memory=True)
        x = torch.empty(len(ds), 512)
        offset = 0
        start = perf_counter()
        for i, batch in enumerate(loader, 1):
            z = net(batch["image"].cuda(non_blocking=True))
            x[offset:offset+len(z)] = z.cpu()
            offset += len(z)
            if i == 1 or i % 100 == 0 or offset == len(ds):
                speed = offset / max(perf_counter() - start, 1e-6)
                eta = (len(ds) - offset) / speed
                free, capacity = torch.cuda.mem_get_info()
                print(f"{split} {offset}/{len(ds)} ({offset/len(ds):.1%}) | "
                      f"{speed:.1f} crops/s | split ETA {eta/60:.1f} min | "
                      f"GPU used {(capacity-free)//2**20}/{capacity//2**20} MiB", flush=True)
        if offset != len(ds) or not torch.isfinite(x).all():
            raise ValueError("Incomplete features")
        atomic_save(dict(features=x, signature=signature(split)), dest)
        print("Saved", dest, tuple(x.shape), flush=True)
    print("Feature extraction complete for the training and validation splits.", flush=True)


def load_cache(split):
    sig = signature(split)
    path = CACHE / f"{split}.pt"
    if not path.exists():
        raise FileNotFoundError("Missing cache. Run the separate feature extraction step first.")
    state = torch.load(path, weights_only=True, map_location="cpu")
    ds = GAIC(split)
    x = state["features"]
    if state["signature"] != sig or x.shape != (len(ds), 512) or not torch.isfinite(x).all():
        raise ValueError(f"Stale or invalid {split} cache")
    ids, w, h, l, t, r, b, mos = ds.rows.T
    dx, dy = (r-l)/w, (b-t)/h
    geo = torch.tensor(np.stack([l/w, t/h, dx, dy, dx*dy], axis=1), dtype=torch.float32)
    if any(not (ids[g.start:g.stop] == int(k)).all() for k, g in ds.groups.items()):
        raise ValueError("Non-contiguous source groups")
    return x, geo, torch.tensor(mos, dtype=torch.float32), ds.groups


def evaluate(mos, pred, groups):
    if not np.isfinite(pred).all():
        raise ValueError("Non-finite predictions")
    rows = [ranking(mos[g.start:g.stop], pred[g.start:g.stop]) for g in groups.values()]
    valid = [r["srcc"] for r in rows if np.isfinite(r["srcc"])]
    return dict(mae=float(np.mean(np.abs(mos-pred))),
                srcc=float(np.mean(valid)) if valid else float("nan"),
                undefined=len(rows)-len(valid),
                **{k: float(np.mean([r[k] for r in rows])) for k in ("hit5","hit10","mos")})


def restore(folder, cfg, model, opt):
    state = torch.load(folder / "last.pt", map_location="cpu", weights_only=True)
    if state["config"] != cfg:
        raise ValueError("Configuration or data changed")
    model.load_state_dict(state["head"])
    opt.load_state_dict(state["optimizer"])
    return state["history"]


def fit(cfg, resume):
    folder = RUNS / cfg["variant"]
    if folder.exists() and not resume:
        raise FileExistsError(f"Run already exists: {folder}")
    cfg = dict(ft_train=signature("train"), ft_val=signature("val"), **cfg)
    print("Training", cfg["variant"], "|", torch.cuda.get_device_name(), "| loading cached features", flush=True)
    x, geo, y, train_groups = load_cache("train")
    vx, vg, vy, val_groups = load_cache("val")
    if train_groups.keys() & val_groups.keys():
        raise ValueError("Source overlap")
    torch.manual_seed(cfg["seed"])
    head = CropHead(cfg["variant"], cfg["hidden"], cfg["dropout"])
    with torch.no_grad():
        std, mean = torch.std_mean(head.inputs(x, geo), dim=0, unbiased=False)
        head.mean.copy_(mean)
        head.scale.copy_(std.clamp_min(1e-4))
    head.cuda()
    opt = torch.optim.AdamW(head.parameters(), lr=cfg["lr"], weight_decay=cfg["weight_decay"])
    objective = nn.SmoothL1Loss(beta=cfg["beta"])
    history = restore(folder, cfg, head, opt) if resume else []
    x, geo, y, vx, vg = [t.cuda() for t in (x, geo, y, vx, vg)]
    folder.mkdir(parents=True, exist_ok=resume)
    for epoch in range(len(history)+1, cfg["epochs"]+1):
        torch.manual_seed(cfg["seed"]+epoch)
        head.train()
        total = torch.zeros((), device="cuda")
        batches = torch.randperm(len(x), device="cuda").split(cfg["batch"])
        start = perf_counter()
        for step, idx in enumerate(batches, 1):
            opt.zero_grad(set_to_none=True)
            loss = objective(head(x[idx], geo[idx]), y[idx])
            if not torch.isfinite(loss):
                raise FloatingPointError("Non-finite loss")
            loss.backward()
            opt.step()
            total += loss.detach()*len(idx)
            if step == 1 or step % 200 == 0 or step == len(batches):
                mean_loss = total.item()/min(step*cfg["batch"], len(x))
                print(f"Epoch {epoch}/{cfg['epochs']} | Batch {step}/{len(batches)} | "
                      f"avg loss {mean_loss:.5f} | {perf_counter()-start:.1f}s", flush=True)
        head.eval()
        with torch.inference_mode():
            pred = head(vx, vg).cpu().numpy()
        row = dict(epoch=epoch, train_loss=total.item()/len(x),
                   **evaluate(vy.numpy(), pred, val_groups))
        # Select by average human score of the recommended crop, then SRCC.
        def priority(r):
            return r["mos"], r["srcc"] if math.isfinite(r["srcc"]) else -2
        best = not history or priority(row) > max(map(priority, history))
        history.append(row)
        state = dict(config=cfg, head=head.state_dict(), metrics=row)
        if best:
            atomic_save(state, folder / "best.pt")
        atomic_save(dict(**state, history=history, optimizer=opt.state_dict()), folder / "last.pt")
        with (folder / "metrics.csv").open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(row))
            writer.writeheader()
            writer.writerows(history)
        print(row, "new best" if best else "", flush=True)
    print("Training complete |", folder, flush=True)

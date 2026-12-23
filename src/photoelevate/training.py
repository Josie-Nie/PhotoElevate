"""Training utilities. Importing this module never starts a run."""
import csv
import hashlib
import math
from pathlib import Path
import random

import cv2
import numpy as np
import torch
from torch.utils.data import DataLoader

from .baselines import quality
from .enhancement import EnhancementLoss, ResidualUNet
from .fivek import FiveK, ROOT


def atomic_save(state, path):
    temporary = path.with_suffix(".tmp")
    torch.save(state, temporary)
    temporary.replace(path)


def restore(path, config, model, optimizer, scaler):
    state = torch.load(path, map_location="cpu", weights_only=True)
    if state["config"] != config:
        raise ValueError("Configuration or split changed. Restore the original settings.")
    model.load_state_dict(state["model"])
    optimizer.load_state_dict(state["optimizer"])
    scaler.load_state_dict(state["scaler"])
    return state["history"]


def reports(folder, history):
    with (folder / "metrics.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(history[0]))
        writer.writeheader()
        writer.writerows(history)
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="680" '
           'font-family="Arial" fill="#18334b"><rect width="100%" height="100%" fill="#f6f9fc"/>',
           '<text x="36" y="42" font-size="24">PhotoElevate / FiveK     •     Epoch history</text>']
    for i, (key, title) in enumerate([("train_loss", "Training loss"),
                                      ("val_loss", "Validation loss"),
                                      ("psnr", "Validation PSNR (dB)"),
                                      ("ssim", "Validation SSIM")]):
        x, y = 50 + 505*(i % 2), 90 + 300*(i // 2)
        values = [row[key] for row in history]
        lo, hi = min(values), max(values)
        points = [(x+415*j/max(1, len(values)-1),
                   y+185-145*(v-lo)/(hi-lo) if hi > lo else y+112)
                  for j, v in enumerate(values)]
        coords = " ".join(f"{a},{b}" for a, b in points)
        svg.extend([f'<text x="{x}" y="{y}" font-size="19">{title}   ·   {values[-1]:.5f}</text>',
                    f'<polyline points="{coords}" stroke="#08776e" stroke-width="3" fill="none"/>',
                    f'<circle cx="{points[-1][0]}" cy="{points[-1][1]}" r="5" fill="#08776e"/>',
                    f'<text x="{x}" y="{y+225}">Epoch 1–{len(history)}    |    Range {lo:.5f}–{hi:.5f}</text>'])
    (folder / "curves.svg").write_text("\n".join(svg + ["</svg>"]), encoding="utf-8")


def train_epoch(model, objective, optimizer, scaler, loader, amp):
    model.train()
    total = torch.zeros((), device="cuda")
    for step, (x, target, _) in enumerate(loader, 1):
        x, target = x.cuda(non_blocking=True), target.cuda(non_blocking=True)
        optimizer.zero_grad(set_to_none=True)
        with torch.autocast("cuda", enabled=amp):
            loss = objective(model(x), target)
        if not torch.isfinite(loss):
            raise FloatingPointError("Non-finite training loss")
        scaler.scale(loss).backward()
        scaler.step(optimizer)
        scaler.update()
        total += loss.detach() * len(x)
        if step == 1 or step % 50 == 0:
            print(f"  Batch {step}/{len(loader)} | loss {loss.item():.5f}", flush=True)
    return total.item()/len(loader.dataset)


@torch.inference_mode()
def validate(model, objective, loader):
    model.eval()
    scores = []
    for i, (x, target, _) in enumerate(loader, 1):
        pred = model(x.cuda())
        loss = objective(pred, target.cuda()).item()
        if not math.isfinite(loss):
            raise FloatingPointError("Non-finite validation loss")
        def rgb(t):
            return t[0].permute(1, 2, 0).mul(255).round().byte().cpu().numpy()
        scores.append(dict(val_loss=loss, **quality(rgb(pred), rgb(target))))
        if i % 100 == 0:
            print(f"  Validation {i}/{len(loader)}", flush=True)
    return {key: float(np.mean([s[key] for s in scores])) for key in scores[0]}


def seed_all(seed):
    torch.manual_seed(seed)
    random.seed(seed)
    np.random.seed(seed)


def check_run_folder(folder, resume):
    if resume:
        if not (folder / "last.pt").is_file():
            raise FileNotFoundError(folder / "last.pt")
    elif folder.exists() and (not folder.is_dir() or any(folder.iterdir())):
        raise FileExistsError(f"Run directory is not empty: {folder}. Choose a new name or resume from last.pt.")


def train(config, run, resume):
    folder = ROOT / "checkpoints" / "enhancement" / run
    check_run_folder(folder, resume)
    # Reserve an empty run while training, including before the first checkpoint.
    from tempfile import NamedTemporaryFile
    folder.mkdir(parents=True, exist_ok=True)
    if resume:
        return _run_training(config, folder, resume)
    with NamedTemporaryFile(dir=folder, prefix=".starting-") as marker:
        if any(item != Path(marker.name) for item in folder.iterdir()):
            raise FileExistsError(f"Run directory is in use: {folder}")
        return _run_training(config, folder, resume)


def _run_training(config, folder, resume):
    last = folder / "last.pt"
    cv2.setNumThreads(1)
    seed_all(config["seed"])
    datasets = [FiveK("train", config["crop"]), FiveK("val")]
    for split, ds, size in zip(("train", "val"), datasets, (4000, 500)):
        src = ROOT / f"data/splits/fivek_{split}.csv"
        config[split + "_sha256"] = hashlib.sha256(src.read_bytes()).hexdigest()
        if len({r["id"] for r in ds.rows}) != size or len(ds) != size:
            raise ValueError("Unexpected FiveK manifest")
    if {r["id"] for r in datasets[0].rows} & {r["id"] for r in datasets[1].rows}:
        raise ValueError("Overlapping FiveK splits")
    train_data = DataLoader(datasets[0], batch_size=config["batch"], shuffle=True,
                            num_workers=config["workers"], pin_memory=True)
    val_data = DataLoader(datasets[1], batch_size=1)
    model = ResidualUNet(config["width"]).cuda()
    objective = EnhancementLoss(config["weight"]).cuda()
    optimizer = torch.optim.AdamW(model.parameters(), lr=config["lr"],
                                  weight_decay=config["weight_decay"])
    scaler = torch.amp.GradScaler("cuda", enabled=config["amp"])
    history = restore(last, config, model, optimizer, scaler) if resume else []
    print("Output", folder, flush=True)
    for epoch in range(len(history)+1, config["epochs"]+1):
        # Re-seeding each epoch also aligns shuffle and paired crops after resume.
        seed_all(config["seed"] + epoch)
        print(f"Epoch {epoch}/{config['epochs']}", flush=True)
        loss = train_epoch(model, objective, optimizer, scaler, train_data, config["amp"])
        row = dict(epoch=epoch, train_loss=loss, **validate(model, objective, val_data))
        improved = not history or row["psnr"] > max(h["psnr"] for h in history)
        history.append(row)
        state = dict(config=config, model=model.state_dict(), optimizer=optimizer.state_dict(),
                     scaler=scaler.state_dict(), history=history)
        if improved:
            atomic_save(dict(config=config, model=state["model"], metrics=row), folder / "best.pt")
        atomic_save(state, last)
        reports(folder, history)
        print(row, "new best" if improved else "", flush=True)

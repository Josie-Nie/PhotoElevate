# PhotoElevate

A local photo editor built with Python and PyTorch. A residual U-Net adjusts light and color. A trained regression head ranks candidate crops using frozen ResNet18 features and geometry. The editor supports before/after comparison, six styles, manual cropping and optional subject-aware recomposition.

## Setup

The lock targets Windows x64, Python 3.14 and the CUDA 12.8 builds of PyTorch and torchvision. Install [uv](https://docs.astral.sh/uv/) and run these PowerShell commands from the repository root.

```powershell
uv sync --locked
$py = ".\.venv\Scripts\python.exe"
& $py -m unittest discover -s tests
& $py scripts/verify_submission.py --results-only
```

The verification command recomputes archived metrics from the tracked CSV files. It needs no weights or training images. For a CUDA installation, check the GPU with `& $py scripts/check_environment.py`.

## Run the editor

**Trained weights are excluded from Git.** A fresh checkout needs the two local files below. Train them using the commands in the next section or copy them from an existing run, preserving their paths.

- `checkpoints/enhancement/fivek_l1_ssim/best.pt`
- `checkpoints/cropping/geometry/best.pt`

```powershell
& $py scripts/download_resnet18.py
& $py scripts/download_detector.py  # optional for AI Recompose
& $py scripts/run_web.py
```

Open http://127.0.0.1:8000/ and choose Try sample or upload a photograph. The local server uses CUDA when available and falls back to CPU. Stop it with Ctrl+C. The editor needs no training data after setup.

For single-image inference:

```powershell
& $py scripts/enhance_photo.py "source.jpg" "output.png" --strength 0.8
& $py scripts/crop_photo.py "source.jpg" "crop.png" --ratio auto --preview "box.png"
```

## Data and training

Use CUDA and a fresh run directory for training. Skip downloads when the extracted files are already present. The download scripts fetch external data. Review the applicable usage terms before use or redistribution.

### Enhancement

The [MIT–Adobe FiveK dataset](https://data.csail.mit.edu/graphics/fivek/) supplies expert edits. The downloader uses the [480p mirror](https://www.kaggle.com/datasets/jesucristo/zeng-3lut-fivek-480p) of the [Image-Adaptive-3DLUT](https://github.com/HuiZeng/Image-Adaptive-3DLUT) data. Allow 21 GB of temporary space. The split contains 4,000 training pairs, 500 validation pairs and 498 test pairs. Two unlisted IDs remain unassigned.

```powershell
& $py scripts/download_fivek.py
& $py scripts/prepare_fivek.py
& $py scripts/train_enhancement.py --train --loss l1_ssim --run fivek_l1_ssim
& $py scripts/train_enhancement.py --train --loss l1 --run fivek_l1  # comparison
```

### Cropping

Use the [GAIC journal release](https://github.com/HuiZeng/Grid-Anchor-based-Image-Cropping-Pytorch#usage). All candidates from a source image stay together across the 2,636 training, 200 validation and 500 test photos.

```powershell
& $py scripts/download_gaic.py
& $py scripts/prepare_gaic.py
& $py scripts/download_resnet18.py
& $py scripts/train_cropping.py --extract
& $py scripts/train_cropping.py --train geometry
& $py scripts/train_cropping.py --train visual  # comparison
```

Training settings live in [enhancement.toml](configs/enhancement.toml) and [cropping.toml](configs/cropping.toml).

## Evaluation

The full evaluation uses both prepared datasets, all four checkpoints and their training logs. The evaluation scripts check the original split and checkpoint selection protocol. New training runs can select different epochs. Run in a separate checkout to preserve archived results. Plot scripts use Windows fonts.

```powershell
& $py scripts/run_baselines.py
& $py scripts/plot_baselines.py
& $py scripts/evaluate_fivek.py
& $py scripts/report_fivek.py
& $py scripts/evaluate_gaic.py
& $py scripts/report_gaic.py
& $py scripts/run_combined.py
& $py scripts/plot_combined.py
```

| Experiment | Archived result |
|---|---|
| [FiveK](results/fivek_test/summary.json) | L1 + SSIM reached 21.984 dB PSNR and 0.8582 SSIM before editor adjustments. |
| [GAIC](results/gaic_test/summary.json) | Geometry led on rank correlation (0.6041). Largest area led on selected MOS (3.8228). |
| [Processing order](results/combined/summary.json) | Mean crop IoU was 0.9685 across 498 inputs. This measures framing agreement, not preference. |
| [Local performance](results/web_bench/latency.png) | Median warm Smart Crop latency fell from 1,135 to 740 ms on an RTX 5070 Laptop GPU. |

To audit the original files, use `& $py scripts/verify_submission.py --data` with the original checkpoints and split manifests. For additional experiments, see [adaptive enhancement](scripts/validate_adaptive.py), [crop validation](scripts/validate_crop.py), [web benchmarking](scripts/benchmark_web.py) and the [offline preference study](scripts/preference_study.py).

# PhotoElevate

A local photo editor built with Python and PyTorch. A residual U-Net adjusts light and color. A trained regression head ranks candidate crops using frozen ResNet18 features and geometry. The editor supports before/after comparison, six styles, manual cropping and optional subject-aware recomposition.

## Quick start

**No training or datasets are required to run the editor.** Git includes all four trained checkpoints and their training histories. A first-time setup needs internet access for the Python packages and two public torchvision models.

On Windows x64, install [uv](https://docs.astral.sh/uv/) and Python 3.14. Open PowerShell in the cloned folder containing `pyproject.toml`. The locked environment uses CUDA 12.8 builds and requires several GB of disk space.

```powershell
uv sync --locked
$py = ".\.venv\Scripts\python.exe"
& $py scripts/verify_results.py
& $py scripts/download_resnet18.py
& $py scripts/download_detector.py
& $py scripts/run_web.py
```

Wait for the server URL, open http://127.0.0.1:8000/ and choose **Try sample** or upload a photo. Select **Auto Optimize** to combine cropping and enhancement. Stop the server with Ctrl+C. CUDA is selected automatically with CPU fallback.

The two download scripts fetch about 119 MiB total and check the files before use. ResNet18 provides the frozen features required by the crop ranker. Faster R-CNN is only needed for AI Recompose. Skip the detector download if you only need standard cropping. On later visits, run `.\.venv\Scripts\python.exe scripts/run_web.py` directly.

## Script layout

Run commands from the repository root. The top level of `scripts/` contains the web server, training, inference, checkpoint downloads and verification entry points.

| Directory | Purpose |
|---|---|
| [data](scripts/data) | Download FiveK and GAIC and prepare split manifests. |
| [evaluation](scripts/evaluation) | Score baselines, evaluate checkpoints, compare processing orders and benchmark the editor. |
| [visualization](scripts/visualization) | Render charts, example edits and HTML galleries from the corresponding evaluation outputs. |

## Included checkpoints

Each directory contains the validation-selected `best.pt` and a `metrics.csv` log covering 15 epochs. The four weights use about 14.2 MiB in total.

| Model | Directory | Selected epoch | Role |
|---|---|---:|---|
| Residual U-Net, L1 + SSIM | [fivek_l1_ssim](checkpoints/enhancement/fivek_l1_ssim) | 14 | Editor enhancement |
| Visual + geometry | [geometry](checkpoints/cropping/geometry) | 1 | Editor crop ranking |
| Residual U-Net, L1 | [fivek_l1](checkpoints/enhancement/fivek_l1) | 14 | Comparison |
| Visual only | [visual](checkpoints/cropping/visual) | 10 | Comparison |

The verification script compares all four checkpoint hashes with the evaluation protocols and recomputes archived metrics from CSVs. Run `& $py -m unittest discover -s tests` for the test suite. The optional `& $py scripts/check_environment.py` diagnostic requires an NVIDIA GPU. Optimizer snapshots and third-party weights stay outside Git.


For single-image inference:

```powershell
& $py scripts/enhance_photo.py "source.jpg" "output.png" --strength 0.8
& $py scripts/crop_photo.py "source.jpg" "crop.png" --ratio auto --preview "box.png"
```

## Optional dataset setup and retraining

For evaluation only, run the download and preparation commands below and skip all training commands. To train from scratch, use CUDA in a separate clone. Before training, move the included `checkpoints/enhancement` and `checkpoints/cropping` directories outside that clone. The trainers protect existing run directories. Keep `checkpoints/backbones` in place. Skip downloads when the extracted files are already present. The download scripts fetch external data. Review the applicable usage terms before use or redistribution.

### Enhancement

The [MIT–Adobe FiveK dataset](https://data.csail.mit.edu/graphics/fivek/) supplies expert edits. The downloader uses the [480p mirror](https://www.kaggle.com/datasets/jesucristo/zeng-3lut-fivek-480p) of the [Image-Adaptive-3DLUT](https://github.com/HuiZeng/Image-Adaptive-3DLUT) data. Allow 21 GB of temporary space. The split contains 4,000 training pairs, 500 validation pairs and 498 test pairs. Two unlisted IDs remain unassigned.

```powershell
& $py scripts/data/download_fivek.py
& $py scripts/data/prepare_fivek.py
& $py scripts/train_enhancement.py --train --loss l1_ssim --run fivek_l1_ssim
& $py scripts/train_enhancement.py --train --loss l1 --run fivek_l1  # comparison
```

### Cropping

Use the [GAIC journal release](https://github.com/HuiZeng/Grid-Anchor-based-Image-Cropping-Pytorch#usage). All candidates from a source image stay together across the 2,636 training, 200 validation and 500 test photos.

```powershell
& $py scripts/data/download_gaic.py
& $py scripts/data/prepare_gaic.py
& $py scripts/download_resnet18.py
& $py scripts/train_cropping.py --extract
& $py scripts/train_cropping.py --train geometry
& $py scripts/train_cropping.py --train visual  # comparison
```

Training settings live in [enhancement.toml](configs/enhancement.toml) and [cropping.toml](configs/cropping.toml).

## Evaluation

The full evaluation uses both prepared datasets, all four checkpoints and their training logs. The evaluation scripts check the original split and checkpoint selection protocol. New training runs can select different epochs. Run in a separate checkout to preserve archived results. Plot scripts use Windows fonts.

```powershell
& $py scripts/evaluation/run_baselines.py
& $py scripts/visualization/plot_baselines.py
& $py scripts/evaluation/evaluate_fivek.py
& $py scripts/visualization/report_fivek.py
& $py scripts/evaluation/evaluate_gaic.py
& $py scripts/visualization/report_gaic.py
& $py scripts/evaluation/run_combined.py
& $py scripts/visualization/plot_combined.py
```

| Experiment | Archived result |
|---|---|
| [FiveK](results/fivek_test/summary.json) | L1 + SSIM reached 21.984 dB PSNR and 0.8582 SSIM before editor adjustments. |
| [GAIC](results/gaic_test/summary.json) | Geometry led on rank correlation (0.6041). Largest area led on selected MOS (3.8228). |
| [Processing order](results/combined/summary.json) | Mean crop IoU was 0.9685 across 498 inputs. IoU measures agreement between crop rectangles. |
| [Local performance](results/web_bench/latency.png) | Median warm Smart Crop latency fell from 1,135 to 740 ms on an RTX 5070 Laptop GPU. |

To audit the original files, use `& $py scripts/verify_results.py --data` with the original checkpoints and split manifests. For additional experiments, see [adaptive enhancement](scripts/evaluation/validate_adaptive.py), [crop validation](scripts/evaluation/validate_crop.py) and [web benchmarking](scripts/evaluation/benchmark_web.py).

### Optional diagnostics

- `& $py scripts/visualization/plot_combined.py --example` renders the lowest-overlap example after the combined experiment. It requires the FiveK test images and both models. Without the flag, the script renders the comparison sheets.
- `& $py scripts/evaluation/benchmark_web.py` runs the CUDA latency benchmark with the local models and FiveK inputs. An optional name changes the output CSV stem.
- `& $py scripts/evaluation/benchmark_web.py --quality` checks the saved adaptive validation scores against FiveK images and records CUDA timings. This mode writes `results/web_bench/cuda.csv` and `quality.png`.
- `& $py scripts/visualization/preview_styles.py` renders the six styles using the sample image or an optional input path.

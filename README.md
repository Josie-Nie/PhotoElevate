# PhotoElevate

Can learned tone and color adjustments improve a photograph when combined with automatic crop selection?

PhotoElevate is a local Python/PyTorch editor combining a residual U-Net with a frozen ResNet18 and a trained visual + geometry crop ranker. The editor adds optional subject detection, manual framing, adaptive finishing and six looks.

## Start here

[Course checklist and reproduction paths](docs/submission.md) · [Data and citations](docs/references.md) · [Agent log](docs/ai_usage.md)

Extract the course ZIP fully and open the folder containing pyproject.toml. It includes four trained checkpoints and training histories outside Git. A plain Git checkout requires these files from the ZIP or the separate training path in the checklist. The demo needs no FiveK or GAIC downloads. Install [uv](https://docs.astral.sh/uv/) and Python 3.14 on Windows x64. Allow several GB for the CUDA environment. Run in PowerShell.

```powershell
uv sync --locked
$py = ".\.venv\Scripts\python.exe"
& $py scripts/verify_submission.py
& $py scripts/download_resnet18.py
& $py scripts/download_detector.py
& $py scripts/run_web.py
```

Open http://127.0.0.1:8000/ and select Try sample. Compare the result, then export. Stop with Ctrl+C. The two official downloads total about 119 MiB. The detector is optional for standard cropping. For CPU fallback skip the CUDA diagnostic below. The lock targets Windows only.

## Evidence at a glance

| Evaluation | Recorded outcome | Scope |
|---|---|---|
| [FiveK](docs/fivek_test.md) | L1+SSIM 21.984 dB / 0.8582 SSIM, L1 21.756 / 0.8480 | 498 held-out pairs, model only |
| [GAIC](docs/gaic_test.md) | Geometry SRCC 0.6041 vs largest area 0.3923. Area leads on selected MOS 3.8228 vs 3.7990. | 500 held-out sources, annotated boxes |
| [Processing order](results/combined/summary.json) | Mean box IoU 0.9685 | Reused 498 inputs, no preference inference |
| [Web benchmark](docs/web_benchmark.md) | Median warm Smart Crop 1135 to 740 ms | Local RTX 5070 Laptop, three warm rounds |

![Held-out FiveK metrics](results/fivek_test/test_metrics.png)
![Held-out GAIC metrics](results/gaic_test/metrics.png)

## Run in PyCharm

Open the repository root. Under Python Interpreter select the existing local interpreter `.venv\Scripts\python.exe`. Run `scripts/check_environment.py` directly. Check the printed interpreter path and GPU name. The check uses synthetic tensors only.

## Environment tests on CUDA

The current lock targets Windows x64, Python 3.14 and NVIDIA CUDA 12.8 builds. Install uv and Python 3.14, then run in PowerShell from the repository root.

```powershell
uv sync --locked
.\.venv\Scripts\python.exe scripts\check_environment.py
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

On the original workstation uv is project-local. Use `.\.tools\bin\uv.exe` in place of `uv`. The existing environment is already installed. To inspect changes without applying them run `.\.tools\bin\uv.exe sync --locked --inexact --dry-run`.

## Research notes

- [Data sources and prior work](docs/references.md)
- [Evaluation plan](docs/experiments.md)
- [Coding agent log](docs/ai_usage.md)

Keep source images in `data/raw`, derived images in `data/processed`, splits in `data/splits` and weights in `checkpoints`. These local artifacts are ignored. Review rights before sharing any images.

## FiveK 480p paired data

The author links returned HTTP 404 during setup. We used the [Zeng 3DLUT FiveK 480p mirror](https://www.kaggle.com/datasets/jesucristo/zeng-3lut-fivek-480p) and selected only the input and expertC JPG/480p folders plus three split lists. Consult the original [research licenses](https://data.csail.mit.edu/graphics/fivek/) before use. The mirror was checked for ZIP integrity and pair structure, not byte identity with the author archive.

Run these files in order using the project interpreter in PyCharm.

1. scripts/download_fivek.py downloads about 3.26 GB on a fresh setup. Allow 21 GB of temporary space for the indexed ZIP, resumable ranges and extracted files. Skip this step when the files are already present.
2. scripts/prepare_fivek.py checks JPEG decoding and dimensions, writes data/splits/fivek_*.csv and data/processed/fivek.json, and creates results/fivek.html with eight validation comparisons. Keep the preview beside the local data.
3. src/photoelevate/fivek.py checks one batch per split. FiveK(split) returns full-size RGB tensors in [0,1] plus the ID. Use batch size one at native resolution. FiveK(split, 256) takes paired random training crops or center crops for the smoke test. Use full images for final evaluation.

All 5,000 pairs had a 480-pixel short side. For supervised learning we combined both disjoint 2,250-ID training lists and sampled 500 validation IDs with Python Random(5910) from sorted IDs. This leaves 4,000 training pairs. The supplied test list contains 498 IDs. Unlisted a0160 and a2952 are retained separately. Training mean per-image luma (Pillow L, 0–255) was 84.96 for input and 105.11 for Expert C. This describes the dataset only.

## GAIC journal dataset

Use the [authors' journal release](https://github.com/HuiZeng/Grid-Anchor-based-Image-Cropping-Pytorch#usage). Run scripts/download_gaic.py once, then scripts/prepare_gaic.py and src/photoelevate/gaic.py in PyCharm. The downloader pins the SHA-256 observed on our first download. The archive remains local. Review image permissions before redistribution.

| Source split | Images | Rated boxes | Excluded (-2) | Mean MOS |
|---|---:|---:|---:|---:|
| train | 2636 | 227755 | 3734 | 2.955 |
| val | 200 | 17164 | 181 | 2.951 |
| test | 500 | 43123 | 472 | 2.928 |

Following the author loader, keep six scores below 1 and skip only -2. CSV coordinates are left, top, right, bottom in source pixels. The local summary data/processed/gaic.json uses bins [0,1), [1,2), [2,3), [3,4), [4,5]. Open results/gaic.html locally for eight validation comparisons.

GAIC(split) returns a 224 by 224 ImageNet-normalized crop, relative left/top/width/height/area, raw MOS, source ID and pixel box. Use dataset.groups[image_id] to rank candidates within a photo. No pretrained weights are required for data loading.

## Traditional baselines (validation only)

After preparing both datasets, run scripts/run_baselines.py then scripts/plot_baselines.py with the project interpreter in PyCharm. The Windows chart script uses Arial. Open results/baselines/index.html for six seeded comparisons per task (seed 5910). Each CSV contains one row per photo and method. Local examples stay outside Git. See docs/experiments.md for scoring details.

## Residual U-Net

See the [PyCharm walkthrough](docs/pycharm_enhancement.md). Running scripts/train_enhancement.py without arguments checks synthetic inference only. Training requires --train, --loss and --run together. Configuration lives in configs/enhancement.toml.

## FiveK inference and held-out results

See [the evaluation notes](docs/fivek_test.md). From the project root use the project interpreter and local best.pt files. For PyCharm choose scripts/enhance_photo.py and supply the paths and strength as script parameters.

```powershell
.\.venv\Scripts\python.exe scripts/enhance_photo.py "source.jpg" "output.png" --strength 0.8
```

The default is fivek_l1_ssim. Use --model fivek_l1 to compare or --cpu to force CPU. The command creates an RGB PNG without overwriting an existing file. Use sRGB inputs. EXIF orientation is applied, metadata and transparency are not retained. Strength 0 preserves the oriented RGB pixels. At strength 1 the full prediction is returned. Large photos over 1024 pixels on either side use 768-pixel tiles with 64 pixels of context. Seams and quality at camera resolutions have not been benchmarked.

For a long-running application put src on the Python import path and instantiate once.

```python
from photoelevate.inference import Enhancer
enhancer = Enhancer()
result = enhancer.enhance(pil_image, strength=0.8)
```

Run scripts/evaluate_fivek.py to reproduce the metrics and scripts/report_fivek.py to generate charts and results/fivek_test/index.html locally. Both require local weights, split manifests and data. Chart generation uses Windows Arial and the original validation CSV histories. The timing chart describes this machine. Photo galleries are excluded from Git.

## Smart cropping

See [PyCharm instructions](docs/pycharm_cropping.md). Fetch the [official ResNet18 weights](https://download.pytorch.org/models/resnet18-f37072fd.pth) via scripts/download_resnet18.py on fresh checkouts. Run scripts/train_cropping.py with no flags to check both heads using synthetic inputs. The pretrained backbone is local and excluded from Git.

## Smart crop inference

See [the held-out GAIC analysis](docs/gaic_test.md). From the project root, use local pretrained ResNet18 and checkpoints/cropping/geometry/best.pt. In PyCharm run scripts/crop_photo.py with the arguments following the script name.

```powershell
.\.venv\Scripts\python.exe scripts/crop_photo.py "source.jpg" "crop.png" --ratio auto --preview "box.png"
```

Choose new PNG paths. Ratios are auto, original, 1:1, 4:5 and 16:9. Add --cpu or --model visual if desired. Output preserves native crop pixels after EXIF orientation and RGB conversion. Metadata and transparency are omitted. With src on the import path, instantiate once per application worker.

```python
from photoelevate.smart_crop import SmartCropper
cropper = SmartCropper()
result = cropper.recommend(pil_image, aspect_ratio="4:5")
result.image.save("recommendation.png")
print(result.box, result.score)
```

Run scripts/evaluate_gaic.py then scripts/report_gaic.py with the prepared journal data and both training histories and local weights to rebuild results/gaic_test/index.html. The plot script uses Windows Arial. The local gallery uses relative links. Photos and weights are excluded from Git.

## Combined processing and offline preference study

See [PyCharm instructions](docs/pycharm_study.md) for the local Tkinter study and reproduction steps. No web service is required. With src on the import path, construct the pipeline once and pass a PIL image.

```python
from photoelevate.pipeline import PhotoElevate
editor = PhotoElevate()
edit = editor.process(photo, smart_crop=True, enhancement=True,
                      strength=0.8, aspect_ratio="auto", order="crop_first")
edit.image.save("combined.png")
```

Use enhance_first for the reverse order. The returned box refers to the oriented source image. Image weights and study photos are local. Study Practice and Study Summary do not record responses. Use Study Collect only for consenting participants.

## Local GPU editor

Run `.venv\Scripts\python.exe scripts\run_web.py` from the project root. Wait for the URL and open http://127.0.0.1:8000/ in Edge or Chrome. See the [PyCharm guide](docs/pycharm_web.md). CUDA is selected automatically with CPU fallback. The server binds to loopback only. It needs these local artifacts from the steps above, excluded from Git:

- `checkpoints/backbones/resnet18-f37072fd.pth`
- `checkpoints/cropping/geometry/best.pt`
- `checkpoints/enhancement/fivek_l1_ssim/best.pt`

Home compares the generated alpine example with the real enhancement output at 80% strength. Editor runs the crop ranker first and then the residual U-Net. Auto Optimize restores both defaults. RGB PNG exports omit metadata and transparency. Uploaded images stay in memory on this computer.

### Optional AI Recompose

Run `.venv\Scripts\python.exe scripts\download_detector.py` once for the [torchvision Faster R-CNN MobileNetV3 Large FPN checkpoint](https://download.pytorch.org/models/fasterrcnn_mobilenet_v3_large_fpn-fb6a3cc7.pth). Smart Crop works without it. In Editor choose Smart Cropping → Mode → AI Recompose. The detector loads on first use. No training runs.

Up to eight detections seed crops at seven target areas and center or thirds anchors. Rules score subject prominence, margins, isolation, placement, scale and pixel dimensions. The top 64 proposals receive a bounded frozen GAIC score (28%, rules 72%). Weights are design choices. Protection requires nearly all of the selected detection box. It cannot infer a specific intended person. If no safe proposal exists the image stays intact, even for fixed ratios. Missing detections fall back to Conservative. Deep crops can reduce resolution.

Run `.venv\Scripts\python.exe scripts\check_recompose.py` on the GAIC validation folder for a deterministic smoke check (every eighth filename in sorted order). The first four detected cases appear in results/recompose/examples.png. Of 25 images, 21 used subject proposals (62.64% mean area retained), four used fallback. This is a functional check with no human rating of the new crops.

### Adaptive enhancement (Phase 8C-3)

Web enhancement applies a scene-dependent tone curve, shadow lift, highlight roll-off, vibrance, local contrast and masked detail after the frozen residual U-Net. Strength controls both stages. Image Clarity Enhanced takes over sharpening when enabled. Earlier model-only evaluation scripts are unchanged.

Run `.venv\Scripts\python.exe scripts\validate_adaptive.py` with local FiveK validation files. See results/adaptive_val for 500 paired measurements at 80% strength, native framing and no extra clarity. The local comparison.png uses brightness ranks 11, 76, 251 and 451. Shadow change averages per-image luminance changes for old-output pixels in [15,80). White measures luminance >=250, clip measures channels at 255. Timing covers finishing only. Mean PSNR increased by 0.401 dB, with 296 individual improvements and a largest regression of 6.36 dB on a2587. These validation metrics measure agreement with Expert C. No preference results are reported here.

### Photo styles

AI Enhancement → Photo style selects Natural (unchanged default), Vivid, Cinematic, Portrait, Landscape or Night. All six use the same frozen U-Net with strength-controlled global and local image adjustments. Portrait applies a global grade without facial detection. Night adjusts shadows and bright areas without reconstructing clipped details. Run `.venv\Scripts\python.exe scripts\preview_styles.py` to reproduce the [80% comparison](results/styles/alpine-80.png). An optional input path selects another image.

### Performance and stability

See the [benchmark protocol and limitations](docs/web_benchmark.md) and [latency comparison](results/web_bench/latency.png). Use scripts/benchmark_web.py for a separate local CUDA run. The server serializes inference and reuses the last crop coordinates when only color or clarity changes.

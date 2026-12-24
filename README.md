# PhotoElevate

**Automatic Photo Enhancement and Composition Optimization Using Deep Learning**

PhotoElevate is an AI-powered photo editing web application that automatically improves lighting, color, and composition using deep learning. Users can upload photographs, apply automatic adjustments, compare before-and-after results, and export edited images.

## Features

- **AI Enhancement** — Automatically adjust exposure, contrast, and color.
- **Smart Cropping** — Recommend compositions based on visual and geometric features.
- **AI Recompose** — Identify subjects and reduce distracting backgrounds.
- **Photo Styles** — Natural, Vivid, Cinematic, Portrait, Landscape, and Night.
- **Interactive Editor** — Before-and-after comparison, manual cropping, and image clarity adjustment.

## Models

| Task | Model | Dataset |
|---|---|---|
| Photo Enhancement | Residual U-Net (L1 + SSIM) | MIT-Adobe FiveK |
| Composition Optimization | ResNet18 + Geometry | GAIC |

Two deep learning models were developed for photo enhancement and composition optimization. Each model was evaluated using two experimental configurations. The trained weights and training logs are included in this repository. No additional training is required to run the application.

## Installation

The project was developed using Python 3.14, PyTorch, and CUDA 12.8 on Windows.

Install [uv](https://docs.astral.sh/uv/) and run the following commands in PowerShell.

```powershell
git clone https://github.com/Josie-Nie/PhotoElevate.git
cd PhotoElevate

uv sync --locked

$py = ".\.venv\Scripts\python.exe"

& $py scripts/download_resnet18.py
& $py scripts/download_detector.py
& $py scripts/run_web.py
```

Open **http://127.0.0.1:8000/** in your browser.

The application automatically uses GPU acceleration when available and supports CPU fallback.

## Experimental Results

### Photo Enhancement

Evaluated on 498 MIT-Adobe FiveK test images.

| Method | PSNR ↑ | SSIM ↑ | MAE ↓ |
|---|---:|---:|---:|
| Original | 17.909 | 0.7721 | 0.1223 |
| Brightness | 18.464 | 0.7609 | 0.1098 |
| Gamma | 18.196 | 0.7643 | 0.1110 |
| CLAHE | 17.956 | 0.7743 | 0.1100 |
| Residual U-Net (L1) | 21.756 | 0.8480 | 0.0766 |
| **Residual U-Net (L1 + SSIM)** | **21.984** | **0.8582** | **0.0755** |

### Smart Cropping

Evaluated on 500 GAIC test images.

| Method | SRCC ↑ | Top-5 ↑ | Top-10 ↑ | MOS ↑ |
|---|---:|---:|---:|---:|
| Random | 0.0000 | 7.36% | 13.65% | 2.9288 |
| Center | 0.4331 | 18.63% | 30.77% | 3.3631 |
| Edge Thirds | 0.5162 | **47.60%** | 65.80% | 3.8126 |
| Largest Area | 0.3923 | 47.40% | **66.00%** | **3.8228** |
| Visual Only | 0.4785 | 18.60% | 31.80% | 3.4299 |
| **Visual + Geometry** | **0.6041** | 45.20% | 64.00% | 3.7990 |

## Project Structure

```text
PhotoElevate/
├── checkpoints/    # Trained models and training logs
├── configs/        # Model configurations
├── data/           # Dataset directory
├── results/        # Experimental results and visualizations
├── scripts/        # Training, evaluation, and inference scripts
├── src/            # Core models and algorithms
├── tests/          # Automated tests
└── web/            # Web interface
```

## Datasets

- [MIT-Adobe FiveK](https://data.csail.mit.edu/graphics/fivek/) — Photo enhancement and expert retouching.
- [GAIC](https://github.com/HuiZeng/Grid-Anchor-based-Image-Cropping-Pytorch) — Image cropping and human aesthetic ratings.

## Technologies

Python · PyTorch · Torchvision · OpenCV · NumPy · Pillow · HTML · CSS · JavaScript

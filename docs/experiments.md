# Experiment plan

This chronological log preserves the original plan. See [the submission index](submission.md) for completed evaluations. Record archive versions, split IDs, seed, commit, hyperparameters, validation decisions and hardware before reporting test scores.

## Enhancement

Preserve the supplied test split and reserve validation images from training. Pair by source ID and apply identical spatial transforms. Compare unchanged input, gamma correction, CLAHE and residual U-Net trained with L1 or L1 plus a weighted SSIM penalty. Hold initialization and training budget fixed. Tune on validation only. Average per-image PSNR, SSIM and MAE against Expert C on aligned sRGB images in [0, 1].

## Composition

Keep all candidates from one source in one split. Check box coordinates visually. Compare random and center-based rankings with ResNet18 features alone and with normalized box geometry. Use identical annotated candidates. Average within-image Spearman correlations, reporting undefined cases separately. Report selected mean opinion score and the fraction of top predictions reaching the human fifth or tenth score threshold, including ties.

## Combined output

Randomize four blinded variants per held-out photo (original, crop, enhancement, both). Report real participant and photo counts, preference shares and limitations. Expert C reconstruction scores cannot establish preference for a changed composition.

## Phase 4 validation run

FiveK uses 500 pairs at native 480p. Brightness adds the rounded training mean luma difference (+20) to all channels with saturation. Gamma maps x to x^0.7. CLAHE applies clip limit 2 and an 8 by 8 tile grid to Lab lightness. Compute RGB PSNR and MAE on [0,1]. SSIM uses Gaussian 11-pixel windows, sigma 1.5, population moments, valid interiors and RGB channel averaging. Time is a single warmed CPU pass with one OpenCV thread, excluding decoding, scoring and saving. Small timings vary by machine.

GAIC averages 200 per-source metrics across 17,164 labeled candidates. Center ranks by negative squared normalized center distance. Edge thirds sums Sobel magnitude on a 96 by 96 grid with Gaussian weights near the nearest thirds intersection (sigma 0.15 of each crop extent). The sum can favor larger boxes. SRCC uses average ranks for ties. Tied predicted winners receive uniform selection probability. Random metrics integrate over uniform permutations. The seeded gallery illustrates one draw. Best MOS is a label-based reference only.

Run outputs in results/baselines include summary.json and both metrics PNGs. Brightness improved PSNR for 358 of 500 photos but reduced mean SSIM. No test split was evaluated. These fixed settings were not tuned by grid search.

## Phase 5A protocol (untrained)

Use 32/64/128/256 channels, three skip connections and a zero-initialized RGB correction. Compare L1 with L1 + 0.2 (1 − SSIM), seed 5910, AdamW at 0.0001 and 0.01 weight decay. Plan 15 epochs at batch 8 with paired 256-pixel crops and mixed precision. Use native validation pairs at batch 1 and the Phase 4 RGB metrics after rounding predictions to uint8. Save the best mean validation PSNR. No test data enters the trainer. Runtime, gradient stability and training memory remain unmeasured.

## GAIC head comparison (planned)

A frozen ImageNet ResNet18 encodes each 224-pixel candidate into 512 pooled features. Compare those with the same features plus normalized left, top, width, height and area. Standardize inputs using training rows only. Predict MOS as 3 plus the regression output. Both heads use 128 hidden units, ReLU, dropout 0.2 and Smooth L1 (beta 0.5). Seed 5910, AdamW, 15 epochs. MAE weights candidates equally. Rank metrics weight source photos equally and follow Phase 4 ties. Log undefined correlations separately. Select by validation selected MOS then SRCC. Neither variant uses held-out test data during development.

## Order sensitivity and preference protocol

The frozen Geometry epoch 1 cropper and L1 + SSIM epoch 14 enhancer processed the same 498 FiveK test inputs with 80% strength and automatic framing. These photos were reused for a descriptive order diagnostic, not a newly held-out evaluation. Compare the crop on the source to the crop chosen after enhancement. Intersection over union (IoU) measures box overlap. No aesthetic ground truth is available for these joint outputs.

367 boxes matched exactly. 131 changed (26.3%), including nine with IoU below 0.8. Mean IoU was 0.9685 overall and 0.8802 among changed boxes. Crop-first retained 81.35% on average and enhance-first retained 81.10%. To isolate image context, apply the original crop box to the enhanced full frame and compare with enhancing that same crop directly. Mean per-image RGB MAE was 0.00239 on [0,1]. The lowest overlap case a2073 is shown separately and was outside the seeded study sample.

The study compares four transformations on 12 randomly selected sources, with crop-first fixed before viewing outcomes. The primary descriptive outcome is choice share among non-skipped trials. Distinguish completed sessions, valid votes and unique participants. No human response analysis is included in this repository. The study cannot establish which order is preferred.

# Experiment plan

No experiments have run. Record archive versions, split IDs, seed, commit, hyperparameters, validation decisions and hardware before reporting test scores.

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

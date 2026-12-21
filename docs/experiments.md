# Experiment plan

No experiments have run. Record archive versions, split IDs, seed, commit, hyperparameters, validation decisions and hardware before reporting test scores.

## Enhancement

Preserve the supplied test split and reserve validation images from training. Pair by source ID and apply identical spatial transforms. Compare unchanged input, gamma correction, CLAHE and residual U-Net trained with L1 or L1 plus a weighted SSIM penalty. Hold initialization and training budget fixed. Tune on validation only. Average per-image PSNR, SSIM and MAE against Expert C on aligned sRGB images in [0, 1].

## Composition

Keep all candidates from one source in one split. Check box coordinates visually. Compare random and center-based rankings with ResNet18 features alone and with normalized box geometry. Use identical annotated candidates. Average within-image Spearman correlations, reporting undefined cases separately. Report selected mean opinion score and the fraction of top predictions reaching the human fifth or tenth score threshold, including ties.

## Combined output

Randomize four blinded variants per held-out photo (original, crop, enhancement, both). Report real participant and photo counts, preference shares and limitations. Expert C reconstruction scores cannot establish preference for a changed composition.

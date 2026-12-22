# FiveK held-out evaluation

Both models were fixed at epoch 14 by validation PSNR before evaluation. The primary model was L1 + 0.2 (1 − SSIM). All 498 supplied test IDs were disjoint from training and validation. Predictions use full strength and native 480p, rounded to uint8 before scoring against the aligned Expert C output. Every image has equal weight. See [per-image data](../results/fivek_test/per_image.csv) and [checkpoint and split hashes](../results/fivek_test/protocol.json).

| Method | PSNR dB ↑ | SSIM ↑ | MAE ↓ | Median ms |
|---|---:|---:|---:|---:|
| Original | 17.909 | .7721 | .12231 | — |
| Brightness +20 | 18.464 | .7609 | .10978 | 0.15 |
| Gamma 0.7 | 18.196 | .7643 | .11101 | 0.26 |
| CLAHE | 17.956 | .7743 | .10999 | 2.98 |
| U-Net L1 | 21.756 | .8480 | .07656 | 19.84 |
| U-Net L1 + SSIM | 21.984 | .8582 | .07545 | 19.63 |

Times include array conversion and GPU transfers for the networks. Traditional methods use one CPU thread. File I/O, model loading and metric calculation are excluded. Timing varies across runs and a small latency difference between the identical architectures is not evidence of a speed benefit.

## Loss comparison

Combined minus L1 mean changes with paired 95% percentile bootstrap intervals over photos (10,000 resamples, seed 5910) were +0.228 dB [0.177, 0.280], +0.01021 SSIM [0.00918, 0.01132] and −0.00111 MAE [−0.00154, −0.00069]. The combined model won on 318, 439 and 316 photos respectively. These intervals capture image sampling variability conditional on two fitted networks. Each objective was trained with only one seed. Aesthetic preference has not been measured.

## Where accuracy fell

PSNR improved over the original for 404/498 photos. The median gain was 4.72 dB. On a4832 (+14.69 dB), the brightened clouds and landscape approach the reference. On a2123 (−9.86 dB) both networks brighten the background behind the roses while Expert C darkens it. On a4114 (+4.73 dB), the model recovers rock texture but the lit patch remains darker than the reference.

An exploratory split by Expert C minus input mean luma (Pillow L) found 396/423 improvements when nonnegative (+5.33 dB on average) and 8/75 when negative (−3.01 dB). This post hoc split uses target information unavailable at inference. It identifies a limitation and cannot choose a strength for a new photo. Keep the original available and expose strength controls. Use validation data for any later tuning.

The viewer includes six random photos and four distinct diagnostic examples. The largest gain also had the largest advantage over L1. The best-MOS crop task is outside this evaluation.

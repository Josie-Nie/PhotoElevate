# Phase 8C-1 · GAIC validation

The frozen Visual + Geometry scorer ran on 200 validation images with 17,164 annotated boxes. The validation split was previously used for checkpoint selection. This is an exploratory paired comparison. No new training or test evaluation was performed.

## Protocol

Run scripts/validate_crop.py and then scripts/report_crop_val.py from the project root. Outputs are in results/crop_val. The scorer checkpoint digest is checked before and after. Historical pipeline calls default to legacy so earlier experiments remain reproducible. The editor requests conservative protection by default.

The rated pool uses only annotated candidates. Hit@k includes ties at the human cutoff. MOS is the selected crop's human mean opinion score. The editor pool has no manual ratings. Legacy uses its original grid. The new grid adds small edge trims and the original. Area only uses the conservative policy without saliency. Auto gives the full frame a margin against low-gain crops. Scores on full frames are extrapolations beyond the annotated pool.

The policy uses squared multi-scale Lab contrast and global color deviation, smoothed at thumbnail scale. This is not an object detector. Distracting lights or textures can attract attention. The presets use area floors of 90%, 75%, 55%, saliency targets of 94%, 86%, 72% and score margins of 0.08, 0.045, 0.015. In fixed ratios the area floor is relative to the largest feasible candidate. When no rated crop reaches the floor, only the largest are eligible. Unreachable saliency targets fall back to the highest feasible coverage. The full frame is only available for Auto or a matching ratio.

## Interpretation

Conservative gained 0.0056 MOS over legacy. An image-paired percentile bootstrap with 10,000 resamples and seed 5910 gives a 95% interval of approximately [−0.0265, 0.0378]. There were 30 gains, 140 ties and 30 losses. No clear aesthetic gain is established. Area only selected the same rated boxes as Conservative, so the extra protection cannot be credited for that change. In editor Auto the protection changed 9 of 200 decisions relative to area only. The policy optimizes saliency retention so this metric is not independent evidence of subject integrity.

The rated examples show the largest positive and negative MOS differences. The editor examples show the first case changed by protection and the first partial crop matching area only. Frames are deliberately selected illustrations. The GAIC images are generated locally and excluded from Git. The aggregate chart and CSV files are tracked.


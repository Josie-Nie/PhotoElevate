# GAIC journal test evaluation

## Frozen protocol

500 held-out photos, 43,123 labeled candidates, six methods and 3,000 method-photo rows. The two heads were selected by validation selected MOS (Visual epoch 10, Geometry epoch 1). The test script verifies distinct source IDs across splits and matching training and validation signatures. See [hashes](../results/gaic_test/protocol.json) and [per-source results](../results/gaic_test/per_image.csv). The evaluation uses supplied coordinates. Human MOS is used for scoring only. Largest area ranks exact integer areas, including ties. It was added following a validation observation.

Each source has equal weight. SRCC measures ordering of all candidates within each source, with average tied ranks and no undefined correlations in this run. Hit rates compare a single recommended crop with the fifth or tenth highest MOS, including boundary ties. Equal predicted winners split their weight. Random uses uniform expectations. The index column is a zero-based within-source illustrative draw for ties or random choices (seed 5910).

| Method | SRCC | Top 5 | Top 10 | Selected MOS | Retained area | Largest selected |
|---|---:|---:|---:|---:|---:|---:|
| Random | .0000 | 7.36% | 13.65% | 2.9288 | 58.30% | 1.16% |
| Center | .4331 | 18.63% | 30.77% | 3.3631 | 65.82% | 19.63% |
| Edge thirds | .5162 | 47.60% | 65.80% | 3.8126 | 81.82% | 84.80% |
| Largest area | .3923 | 47.40% | 66.00% | 3.8228 | 84.02% | 100% |
| Visual | .4785 | 18.60% | 31.80% | 3.4299 | 58.64% | 3.40% |
| Geometry | .6041 | 45.20% | 64.00% | 3.7990 | 80.45% | 64.80% |

## Interpretation

Geometry improved the ordering and top recommendation over Visual. The largest candidate had the highest mean selected MOS despite weak full-list ranking. The maximum available human MOS averaged 4.2319. Large crops often scored well, but their advantage was not universal. On 163 photos where the largest box fell at least 0.5 below the best human score, Geometry averaged 3.5344 versus 3.4867 for Largest area. This exploratory subgroup was defined using human scores and cannot serve as a deployment rule.

Paired differences in selected MOS, Geometry minus comparator, with 95% percentile intervals from 10,000 source-level resamples (seed 5910):

| Comparator | Mean difference | Interval | Wins / ties / losses |
|---|---:|---:|---:|
| Visual | +0.3691 | [0.3166, 0.4229] | 335 / 62 / 103 |
| Edge thirds | −0.0136 | [−0.0388, 0.0117] | 88 / 304 / 108 |
| Largest area | −0.0238 | [−0.0433, −0.0048] | 71 / 344 / 85 |

These intervals describe sampling variability across photos for fixed models. They do not include retraining variability or adjust for multiple comparisons. The dataset has no full-frame candidate among these boxes. This benchmark cannot establish that cropping improves the original photo or that changing area causes a rating change.

## Examples and runtime

The local gallery contains eight seeded draws and four extreme pairwise differences. On 286151 Visual loses the bird's head. Geometry and Largest area both retain it. On 315966 both networks crowd the person near the boundary. On 231629 Geometry removes more sky than Largest area and raises MOS from 3.14 to 4.29.

Median time per source on the RTX 5070 Laptop GPU was 192.55 ms for Visual and 192.38 ms for Geometry. Both include the shared preprocessing, transfers, ResNet18 pass and respective head. The CPU combined traditional scoring call took 1.17 ms and integer area alone took 0.0084 ms. The combined time is recorded on the Edge thirds row and includes center scoring. Blank times indicate no separate measurement. Timing excludes decoding, ranking metrics and export. The two GPU figures share the same backbone timing.

## Application scope

The application defaults to the validation-selected Geometry head. Auto generates up to 81 grid boxes. Fixed ratios use a separate scale and offset grid with exact integer aspect ratios. Both grids differ from the labeled benchmark. The model score is a prediction, not a human rating. Use the optional preview to check boundaries and retain an original option. Generated boxes, unusual ratios and user preference require separate evaluation.

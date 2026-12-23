# Course submission checklist

## Reproduction paths

Run from the repository root on Windows x64. Use the locked environment in the [README](../README.md). Use a disposable copy for any experiment that writes CSVs or charts.

1. **Inspect archived evidence** with `python scripts/verify_submission.py --results-only` (standard library, Python 3.14). The script recomputes six methods per task and the combined mean IoU.
2. **Demo** uses the four selected best.pt files and corresponding metrics.csv histories supplied outside Git in the course ZIP. Only fivek_l1_ssim and geometry are required for the editor. Follow the README to fetch the official backbones. No training data is required. Keep paths intact. Git clones alone omit checkpoints. The four expected digests are in [FiveK protocol](../results/fivek_test/protocol.json) and [GAIC protocol](../results/gaic_test/protocol.json).
3. **Re-evaluate archived runs** on CUDA. Prepare the datasets using the README, then run these commands in PowerShell. The first command checks all six split files and four selected weights before metrics are overwritten. Chart scripts use Windows fonts. Local photo galleries are generated from the datasets.

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py scripts/verify_submission.py --data
& $py scripts/run_baselines.py
& $py scripts/plot_baselines.py
& $py scripts/evaluate_fivek.py
& $py scripts/report_fivek.py
& $py scripts/evaluate_gaic.py
& $py scripts/report_gaic.py
& $py scripts/run_combined.py
& $py scripts/plot_combined.py
```

4. **Optional training reproduction** requires a fresh Git clone without previous run directories, prepared datasets, CUDA and ResNet18. The ZIP omits optimizer snapshots. In the new clone, after setup and data preparation, run the following in order. These commands start training. Keep the original evaluation artifacts separate. Hardware and library differences may affect epoch selection and scores. The recorded evaluation scripts enforce the original selection protocol. Inspect any differences before evaluating a new run.

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py scripts/train_enhancement.py --train --loss l1 --run fivek_l1
& $py scripts/train_enhancement.py --train --loss l1_ssim --run fivek_l1_ssim
& $py scripts/train_cropping.py --extract
& $py scripts/train_cropping.py --train visual
& $py scripts/train_cropping.py --train geometry
```

## Rubric evidence (64 possible points)

| Criterion | Points | Evidence and outstanding work |
|---|---:|---|
| Novelty | 10 | [Order experiment](../results/combined/summary.json) and [crop decisions](crop_validation.md). Explain why crop order and retention matter. Avoid claiming a new architecture. |
| Deep learning | 10 | [Enhancement](pycharm_enhancement.md) and [ranking](pycharm_cropping.md). Distinguish trained networks, frozen features and postprocessing. |
| Prior work | 10 | [Sources](references.md). Compare the project choices with LUT enhancement and grid-anchor scoring in the student's own discussion. |
| Report clarity | 10 | Pending individual report of about four pages. Identify questions, splits, comparisons, limitations and conclusions. |
| Visualizations | 4 | [FiveK](../results/fivek_test/test_metrics.png), [GAIC](../results/gaic_test/metrics.png), [order](../results/combined/order.png), [latency](../results/web_bench/latency.png). Label data splits and include a failure case. |
| Coding agents | 10 | [Development log](ai_usage.md) and Git history. Student to review code and describe personal experience, including failures. |
| Evaluation | 10 | [FiveK](fivek_test.md), [GAIC](gaic_test.md), [web](web_benchmark.md). Include the area baseline. Keep held-out network results separate from validation-only refinements. |

## Canvas handoff

- Confirm the Dec 9 proposal separately in Canvas. Submit the individual report by Dec 23 with dataset links and the local repository ZIP including hidden .git history. No public repository is required for this option.
- Preserve authorship metadata in Git. Exclude credentials, private votes, raw datasets, virtual environments and intermediate feature caches. Do not infer preference shares from the order experiment. No response analysis is included.
- The student must contribute original writing and evaluate the agent's work. The checklist does not assess the unwritten report or predict a grade.

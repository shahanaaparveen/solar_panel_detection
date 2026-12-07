# Model comparison report

**Status:** One external PVIS-10K RGB panel box pilot was compared at two input sizes. No baseline checkpoint exists, so no improvement is claimed. Station 024 results are now classified as diagnostic only because the site has been visually inspected; the fresh final nine-station test is pending. The tested candidate remains an evaluation-only artifact outside the repository.

| Role | Baseline | Candidate | Validation comparison | Independent test comparison | Decision |
| --- | --- | --- | --- | --- | --- |
| Panel detection | None established | YOLO11n, same PVIS site split, 640px vs 896px | 640px: best training validation AP50 0.0920 / AP50:95 0.0417; 896px: 0.1665 / 0.1036. Validation on station 033: AP50 0.1604 / AP50:95 0.0991. | Diagnostic station 024 only: 896px, confidence 0.10 frozen from validation, P 0.6181 / R 0.6044 / F1 0.6112 / AP50 0.6098 / AP50:95 0.3945; 7,755 FP / 8,214 FN. Exclude this site from final test. | Pilot is below 0.80 F1 and blocked from deployment by validation limits and licensing. No baseline improvement claim. |
| RGB defect detection | Not established | None | Not run | Not run | Blocked on weights, labels and datasets |
| Thermal anomaly detection | Not established | None verified | Not reproducible; manifest-only figures are unverified | Not reproducible | Blocked on checkpoint, source evaluation assets and thermal labels |

The 640px and 896px runs are input-size candidates trained with the same initialization/data recipe; 896px was selected solely by validation metrics. Station 024 was used for error review and exact rerun, so its metrics do not serve as the fresh final test. The unrelated BagVision and CyplaneX artifacts found elsewhere on disk solve different tasks and are not candidate baselines. Full metrics, hashes and thresholds are in [model_evaluation_report.md](model_evaluation_report.md).

## Required experiment comparison fields

For each role, compare immutable rows by model version, checkpoint hash, dataset version, group split, architecture, image size, preprocessing, augmentation, seed, optimizer, learning rate, batch size, epochs, confidence threshold and NMS. Include per-class precision/recall/F1/AP50/AP50:95, overall metrics, FP/FN counts, latency, hardware and run command. Threshold candidates may be ranked on validation only. Hold test results until the candidate is frozen.

See [model_training_guide.md](model_training_guide.md) for the workflow. RGB defect and thermal anomaly comparisons remain blocked because compatible checkpoints and independently labeled detector data are unavailable.

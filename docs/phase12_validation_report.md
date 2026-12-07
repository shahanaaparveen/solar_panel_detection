# Phase 12 genuine validation report

**Status: NOT RUN — no trained checkpoint exists.** No model was loaded and no validation inference, masks, overlays, or metrics were generated in this phase.

| Metric / artifact | Result |
|---|---|
| Precision / recall / F1 | Not measured |
| Box AP50 / AP50:0.95 | Not measured |
| Mask AP50 / AP50:0.95 | Not measured |
| Mask IoU / Dice | Not measured |
| Inference latency | Not measured |
| Predicted masks / confidence / boxes | None |
| False-positive / false-negative review | Not performed |
| Browser or mapping validation from real predictions | Not performed |

The intended development fit/validation split is station-disjoint: fit 009/018 and validation 033, with other development stations excluded from that experiment. Station 033 was previously used in YOLO threshold exploration; this exposure must be disclosed and prevents describing it as an untouched independent validation. The official all-twelve final-fit config has no validation loop; its checkpoint cannot produce an unbiased 033 validation score after training on all twelve.

Validation may begin only after a real checkpoint is produced from a reviewed split, verified by SHA-256, and loaded with the matching config and preprocessing. Inspect original RGB images with source polygons, predicted masks/boxes/confidences and false positives/negatives. No 80% accuracy or segmentation-performance claim is supported at this time.

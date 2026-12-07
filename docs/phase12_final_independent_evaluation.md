# Phase 12 final independent evaluation

**Status: BLOCKED — no candidate is frozen.** The nine official held-out test stations remain sealed and were not inspected or evaluated in Phase 12.

Required freeze package is absent: trained checkpoint/hash, derived config/hash, dataset-release and lineage hashes, preprocessing version, confidence threshold, tile/stride, mask-merge settings, NMS and evaluation-code version. No test predictions or metrics were generated.

After development validation and model selection are complete, freeze all artifacts first, then run the official large-image evaluation separately on the nine test stations. Report per-station and aggregate box and mask AP, precision, recall, F1, IoU, Dice and inference latency with command, environment and hashes. Never tune against the final test scores. The publisher's benchmark documents starting settings of 512/448 tiling, shared-region mask IoU 0.20, bbox NMS IoU 0.50, containment 0.50 and COCO maxDets 5,000; these are evaluation settings to freeze/verify, not results for this model.

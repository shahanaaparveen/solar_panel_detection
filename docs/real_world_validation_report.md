# Real-world validation report

**Status:** BLOCKED — no representative, labeled solar drone capture set or verified model weights are available in the inspected machine locations.

## Evidence collected

- Browser E2E uses generated `tests/e2e/fixtures/rgb-test.png` and `thermal-test.png` software fixtures. They verify actual upload transport and explicit failure handling, not visual quality, detection, alignment accuracy or AI performance.
- No source RGB/thermal pair with capture provenance, no annotation set and no ground-truth registration correspondences were found.
- The backend reports the three model roles unavailable when their checkpoint files are absent. No prediction overlays have been generated.

## Validation still needed

Provide real inspection flights with paired RGB/thermal frames, original sensor files/metadata, site/flight/camera IDs, environmental conditions and expert labels. Split by site/flight/inspection; keep a final test site or capture group untouched. Include varying arrangements, distance, orientation, shadow, glare, partial panels, small defects, repeated views, thermal sensor settings and negative examples.

For each held-out example retain original image, ground truth, prediction, model/checkpoint hash, preprocessing, confidence, latency, and reviewer notes. For paired imagery, provide trusted correspondences or panel references and review registration overlays. Track panel-level association and deduplication against labeled physical-panel/defect identities. Separate radiometric temperature validation from visual hotspot detection; never infer Celsius from display grayscale values.

Until those files arrive, no visual comparison gallery, real-world success rate, association F1, deduplication precision/recall, or 80% statement can be produced.

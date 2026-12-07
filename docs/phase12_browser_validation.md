# Phase 12 browser validation

**Status: NOT RUN for genuine AI inference.** There is no trained Mask R-CNN checkpoint, no MMDetection runtime on the host and no MMDetection adapter in the app's Ultralytics model-loading path. Running the upload workflow now could only demonstrate unavailable-model/error handling or a different model; it cannot demonstrate the requested genuine Mask R-CNN predictions.

No model-driven browser session, screenshot, Playwright trace, console/network capture, inference log, or real prediction-to-frontend path was produced in Phase 12. No browser AI success is claimed.

After a verified checkpoint and adapter exist, run the existing Playwright workflow on an allowed training-side validation image. Capture upload transfer, inference status, response payload with model/checkpoint provenance, polygon/mask overlay, mapped panel rows/columns, MongoDB records, report output and reload persistence. Actually inspect the screenshot and trace; keep every artifact outside Git. Do not use held-out test imagery in development. The earlier non-AI application health/browser checks are not evidence of genuine model inference.

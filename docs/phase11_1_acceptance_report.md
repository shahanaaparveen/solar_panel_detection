# Phase 11.1 acceptance report

Snapshot: 2026-12-04 09:39 IST. This is a truthful interim acceptance record; the crop worker is still active.

| Gate | Status | Evidence / remaining work |
|---|---|---|
| A. Existing crop worker safely completed | PARTIAL | Worker is still running on 012; no restart/duplicate was issued. |
| B. Station 009 recovery verified | PASS | 6,266 files, 6,264 tiles, all SHA-256 comparisons match; prior geometry audit PASS. |
| C. Station 010 recovery verified | PASS | 39,854 files, 39,852 tiles, all SHA-256 comparisons match; prior geometry audit PASS, two documented size filters. |
| D. Station 012 completed/audited | BLOCKED | Current process at 20,118 / 105,732; incomplete. |
| E. Remaining stations completed/audited | BLOCKED | Nine stations await the existing sequential worker. |
| F. All twelve crop audits passed | BLOCKED | Only 009 and 010 are complete. |
| G. Original manifest hash verified | PASS | Exact 5,266-row v1 SHA-256 matches recorded value; v2 hashes added separately. |
| H. Exact duplicates audited | PASS | Fresh 5,266-image scan found zero duplicate groups and zero image issues. |
| I. Near duplicates visually classified | PASS | Seven candidates reviewed with pHash, dHash, ORB/RANSAC and contact sheets; all related but distinct, no cross-split pairs. |
| J. No unresolved train/validation leakage | PARTIAL | Fresh exact and near-duplicate analysis found no source-level cross-split pairs; derivative lineage for all twelve crop stations remains pending. |
| K. Full crop lineage verified | BLOCKED | 009/010 evidence only; remaining crop outputs incomplete. |
| L. Stratified visual audit completed | BLOCKED | Full twelve-station overlays cannot yet be produced/inspected. |
| M. Dataset statistics validated | PARTIAL | Source and 009/010 crop totals validated; complete crop distributions pending. |
| N. Official Mask R-CNN config verified | PASS | Pinned upstream config and dataset paths inspected; nested-root-safe derived-config wrapper added. |
| O. Linux/CUDA training handoff completed | PARTIAL | Scaffold and path-safety helper prepared; CUDA/MMCV/config smoke test still requires compatible NVIDIA Linux host. |
| P. Genuine segmentation training completed | BLOCKED | No compatible GPU in this environment; no checkpoint exists. |
| Q. Checkpoint SHA-256 verified | BLOCKED | No trained checkpoint exists. |
| R. Genuine validation inference completed | BLOCKED | No checkpoint/predictions exist. |
| S. Solar Inspect mapping accepts real predictions | BLOCKED | Requires genuine Mask R-CNN predictions and end-to-end integration validation. |

Tests run in this continuation: full backend suite `backend\\.venv\\Scripts\\python.exe -m pytest backend\\tests -q` (122 passed, 1 skipped; one NumPy/pycocotools deprecation warning); focused copy/manifest helper tests (5 passed); Python compilation for `backend/training` and `backend/tests`; `git diff --check` (exit 0, existing line-ending warnings only). Fresh full image scan found 0 exact duplicate groups and 7 candidates. Recovery-copy scan verified 46,120 files with 0 mismatches. Frontend/Playwright suites were not rerun because no application code changed in this phase. No model accuracy or readiness is claimed.
